import json
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_PATH = PROJECT_ROOT / "data" / "consultbae.db"

SCHEMA_PATH = PROJECT_ROOT / "pipeline" / "schema.sql"


def initialize_database():
    """
    Create the SQLite database and all required tables/indexes
    from schema.sql.

    Safe to run every time because schema.sql uses
    CREATE TABLE/INDEX IF NOT EXISTS.
    """

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        SCHEMA_PATH,
        "r",
        encoding="utf-8",
    ) as file:
        schema = file.read()

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.executescript(schema)
        connection.commit()

    finally:
        connection.close()

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection



def non_empty_values(records, key):
    """Return unique non-empty values while preserving order."""

    values = []

    for record in records:
        value = record.get(key)

        if value in (None, "", []):
            continue

        if value not in values:
            values.append(value)

    return values


def choose_best_name(records):
    """
    Prefer a fuller human-readable name.

    Example:
    R. Verma     -> Rohit Verma
    RITU SHARMA  -> Ritu Sharma
    """

    names = non_empty_values(records, "name")

    if not names:
        return None

    def score(name):
        cleaned = name.strip()

        abbreviated_parts = sum(
            1
            for part in cleaned.split()
            if len(part.replace(".", "")) <= 1
        )

        return (
            -abbreviated_parts,
            len(cleaned),
        )

    best = max(names, key=score)

    # Standardize display casing
    return best.title()


def choose_best_email(records):
    """
    Prefer a normal-looking email over obvious alternate aliases.
    """

    emails = non_empty_values(
        records,
        "normalized_email",
    )

    if not emails:
        return None

    def score(email):
        local_part = email.split("@", 1)[0]

        alternate_penalty = (
            1
            if local_part.startswith(("alt.", "alternate."))
            else 0
        )

        return (
            -alternate_penalty,
            -len(email),
        )

    return max(emails, key=score)


def choose_best_phone(records):
    """
    Store the normalized 10-digit phone in the clean people table.
    Original formatting remains available in source_records.
    """

    phones = non_empty_values(
        records,
        "normalized_phone",
    )

    if not phones:
        return None

    return phones[0]


def choose_best_city(records):
    """
    Use the normalized city for a consistent display value.
    """

    cities = non_empty_values(
        records,
        "normalized_city",
    )

    if not cities:
        return None

    return cities[0].title()


def merge_skills(records):
    skills = set()

    for record in records:
        for skill in record.get("skills", []):
            skills.add(skill)

    return sorted(skills)


def insert_person(connection, cluster):
    records = cluster.records

    name = choose_best_name(records)

    normalized_name = (
        name.strip().lower()
        if name
        else None
    )

    email = choose_best_email(records)
    normalized_email = email

    phone = choose_best_phone(records)
    normalized_phone = phone

    city = choose_best_city(records)

    normalized_city = (
        city.strip().lower()
        if city
        else None
    )

    skills = merge_skills(records)

    skills_text = (
        ", ".join(skills)
        if skills
        else None
    )

    cursor = connection.execute(
        """
        INSERT INTO people (
            name,
            normalized_name,
            email,
            normalized_email,
            phone,
            normalized_phone,
            city,
            normalized_city,
            skills
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            name,
            normalized_name,
            email,
            normalized_email,
            phone,
            normalized_phone,
            city,
            normalized_city,
            skills_text,
        ),
    )

    return cursor.lastrowid


def insert_source_record(
    connection,
    person_id,
    record,
):
    connection.execute(
        """
        INSERT INTO source_records (
            person_id,
            source_name,
            source_row_number,
            original_name,
            original_email,
            original_phone,
            original_city,
            raw_json,
            match_method,
            match_confidence
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            person_id,
            record["source"],
            record["source_row"],
            record.get("name"),
            record.get("email"),
            record.get("phone"),
            record.get("city"),
            json.dumps(
                record["raw"],
                ensure_ascii=False,
            ),
            record.get("match_method"),
            record.get("match_confidence"),
        ),
    )


def clear_merge_tables(connection):
    """
    Makes the merge pipeline safely rerunnable.
    Audio submissions are intentionally preserved.
    """

    connection.execute(
        "DELETE FROM source_records"
    )

    connection.execute(
        """
        DELETE FROM people
        WHERE id NOT IN (
            SELECT person_id
            FROM audio_submissions
            WHERE person_id IS NOT NULL
        )
        """
    )


def save_clusters(clusters):
    connection = get_connection()

    try:
        clear_merge_tables(connection)

        people_inserted = 0
        source_records_inserted = 0

        for cluster in clusters:
            person_id = insert_person(
                connection,
                cluster,
            )

            people_inserted += 1

            for record in cluster.records:
                insert_source_record(
                    connection,
                    person_id,
                    record,
                )

                source_records_inserted += 1

        connection.commit()

        return (
            people_inserted,
            source_records_inserted,
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()