import csv
from pathlib import Path
from collections import defaultdict

from normalize import (
    normalize_name,
    normalize_email,
    normalize_phone,
    normalize_city,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


def load_source1():
    path = RAW_DATA_DIR / "source1_naukri_applicants.csv"

    records = []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=2):
            records.append({
                "source": "naukri",
                "row": row_number,
                "name": row["Full Name"].strip(),
                "email": row["Email"].strip(),
                "phone": row["Phone"].strip(),
                "city": row["City"].strip(),
                "normalized_name": normalize_name(row["Full Name"]),
                "normalized_email": normalize_email(row["Email"]),
                "normalized_phone": normalize_phone(row["Phone"]),
                "normalized_city": normalize_city(row["City"]),
            })

    return records


def load_source2():
    path = RAW_DATA_DIR / "source2_gig_workers.csv"

    records = []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=2):

            # Ignore completely blank rows
            if not any(
                value and value.strip()
                for value in row.values()
            ):
                continue

            records.append({
                "source": "gig",
                "row": row_number,
                "name": row["worker_name"].strip(),
                "email": row["email_id"].strip(),
                "phone": None,
                "city": row["location"].strip(),
                "normalized_name": normalize_name(row["worker_name"]),
                "normalized_email": normalize_email(row["email_id"]),
                "normalized_phone": None,
                "normalized_city": normalize_city(row["location"]),
            })

    return records


def load_source3():
    path = RAW_DATA_DIR / "source3_cbnexus_contacts.csv"

    records = []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=2):
            records.append({
                "source": "cbnexus",
                "row": row_number,
                "name": row["Name"].strip(),
                "email": None,
                "phone": row["Phone Number"].strip(),
                "city": row["City"].strip(),
                "normalized_name": normalize_name(row["Name"]),
                "normalized_email": None,
                "normalized_phone": normalize_phone(row["Phone Number"]),
                "normalized_city": normalize_city(row["City"]),
            })

    return records


def find_shared_values(records, field):
    groups = defaultdict(list)

    for record in records:
        value = record.get(field)

        if value:
            groups[value].append(record)

    matches = {}

    for value, grouped_records in groups.items():

        sources = {
            record["source"]
            for record in grouped_records
        }

        # Only show values appearing across different systems
        if len(sources) > 1:
            matches[value] = grouped_records

    return matches


def print_matches(title, matches):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)

    if not matches:
        print("No cross-source matches found.")
        return

    for value, records in matches.items():

        print(f"\nNormalized value: {value!r}")

        for record in records:
            print(
                f"  {record['source']:8} "
                f"row={record['row']:<3} "
                f"name={record['name']!r} "
                f"email={record['email']!r} "
                f"phone={record['phone']!r} "
                f"city={record['city']!r}"
            )


def main():
    records = (
        load_source1()
        + load_source2()
        + load_source3()
    )

    print(f"Usable source records: {len(records)}")

    name_matches = find_shared_values(
        records,
        "normalized_name"
    )

    email_matches = find_shared_values(
        records,
        "normalized_email"
    )

    phone_matches = find_shared_values(
        records,
        "normalized_phone"
    )

    print_matches(
        "CROSS-SOURCE EXACT NORMALIZED NAME MATCHES",
        name_matches,
    )

    print_matches(
        "CROSS-SOURCE EXACT NORMALIZED EMAIL MATCHES",
        email_matches,
    )

    print_matches(
        "CROSS-SOURCE EXACT NORMALIZED PHONE MATCHES",
        phone_matches,
    )


if __name__ == "__main__":
    main()