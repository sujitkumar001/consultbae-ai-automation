import csv
from pathlib import Path

from normalize import (
    normalize_name,
    normalize_email,
    normalize_phone,
    normalize_city,
    normalize_skills,
    normalize_date,
    normalize_number,
    normalize_status,
    normalize_verified,
)

from matcher import (
    cluster_records,
    print_cluster_summary,
)

from database import (
    initialize_database,
    save_clusters,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


def load_naukri():
    path = RAW_DATA_DIR / "source1_naukri_applicants.csv"
    records = []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=2):
            records.append({
                "source": "naukri",
                "source_row": row_number,

                "name": row["Full Name"].strip(),
                "normalized_name": normalize_name(row["Full Name"]),

                "email": row["Email"].strip(),
                "normalized_email": normalize_email(row["Email"]),

                "phone": row["Phone"].strip(),
                "normalized_phone": normalize_phone(row["Phone"]),

                "city": row["City"].strip(),
                "normalized_city": normalize_city(row["City"]),

                "skills": normalize_skills(row["Skills"]),

                "experience_years": normalize_number(
                    row["Experience (Years)"]
                ),

                "current_ctc": normalize_number(
                    row["Current CTC"]
                ),

                "applied_date": normalize_date(
                    row["Applied Date"]
                ),

                "rate": None,
                "status": None,
                "verified": None,
                "projects_completed": None,

                "raw": row,
            })

    return records


def load_gig_workers():
    path = RAW_DATA_DIR / "source2_gig_workers.csv"
    records = []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=2):

            # Skip completely blank rows
            if not any(
                value and value.strip()
                for value in row.values()
            ):
                continue

            records.append({
                "source": "gig",
                "source_row": row_number,

                "name": row["worker_name"].strip(),
                "normalized_name": normalize_name(
                    row["worker_name"]
                ),

                "email": row["email_id"].strip(),
                "normalized_email": normalize_email(
                    row["email_id"]
                ),

                "phone": None,
                "normalized_phone": None,

                "city": row["location"].strip(),
                "normalized_city": normalize_city(
                    row["location"]
                ),

                "skills": normalize_skills(
                    row["skill_tags"]
                ),

                "experience_years": None,
                "current_ctc": None,
                "applied_date": None,

                "rate": row["rate"].strip(),
                "status": normalize_status(
                    row["status"]
                ),

                "verified": None,
                "projects_completed": None,

                "raw": row,
            })

    return records


def load_cbnexus():
    path = RAW_DATA_DIR / "source3_cbnexus_contacts.csv"
    records = []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=2):

            # Skip an accidentally repeated header row inside the CSV
            if (
                row["Name"].strip().lower() == "name"
                and row["Phone Number"].strip().lower() == "phone number"
            ):
                continue

            records.append({
                "source": "cbnexus",
                "source_row": row_number,

                "name": row["Name"].strip(),
                "normalized_name": normalize_name(
                    row["Name"]
                ),

                "email": None,
                "normalized_email": None,

                "phone": row["Phone Number"].strip(),
                "normalized_phone": normalize_phone(
                    row["Phone Number"]
                ),

                "city": row["City"].strip(),
                "normalized_city": normalize_city(
                    row["City"]
                ),

                "skills": [],

                "experience_years": None,
                "current_ctc": None,
                "applied_date": None,
                "rate": None,
                "status": None,

                "verified": normalize_verified(
                    row["Verified"]
                ),

                "projects_completed": int(
                    row["Projects Completed"]
                ),

                "raw": row,
            })

    return records


def load_all_records():
    return (
        load_naukri()
        + load_gig_workers()
        + load_cbnexus()
    )


def main():
    initialize_database()
    records = load_all_records()

    print(f"Total usable records: {len(records)}")

    source_counts = {}

    for record in records:
        source = record["source"]

        source_counts[source] = (
            source_counts.get(source, 0) + 1
        )

    print("\nRecords by source:")

    for source, count in source_counts.items():
        print(f"  {source}: {count}")

    print("\nFirst normalized record from each source:")

    seen_sources = set()

    for record in records:
        source = record["source"]

        if source not in seen_sources:
            seen_sources.add(source)

            print("\n" + "=" * 70)
            print(source.upper())
            print("=" * 70)

            for key, value in record.items():
                if key != "raw":
                    print(f"{key}: {value}")
    
    clusters, ambiguous_records = cluster_records(records)

    print_cluster_summary(
        clusters,
        ambiguous_records,
    )

    people_inserted, source_records_inserted = save_clusters(
        clusters
    )

    print("\nDATABASE WRITE COMPLETE")
    print(f"People inserted: {people_inserted}")
    print(
        "Source records inserted: "
        f"{source_records_inserted}"
    )

if __name__ == "__main__":
    main()