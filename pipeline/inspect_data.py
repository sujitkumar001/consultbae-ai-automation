import csv
from pathlib import Path


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Directory containing the original CSV files
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


FILES = [
    "source1_naukri_applicants.csv",
    "source2_gig_workers.csv",
    "source3_cbnexus_contacts.csv",
]


def inspect_csv(file_name):
    """Inspect one CSV file without changing its contents."""

    file_path = RAW_DATA_DIR / file_name

    print("\n" + "=" * 70)
    print(f"FILE: {file_name}")
    print("=" * 70)

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        rows = list(reader)

        print(f"Rows: {len(rows)}")
        print(f"Columns: {len(reader.fieldnames)}")

        print("\nColumn names:")
        for column in reader.fieldnames:
            print(f"  - {column}")

        print("\nMissing values:")

        for column in reader.fieldnames:
            missing_count = 0

            for row in rows:
                value = row.get(column)

                if value is None or value.strip() == "":
                    missing_count += 1

            print(f"  {column}: {missing_count}")

        # Convert each row into a tuple so exact duplicate
        # rows can be detected.
        row_tuples = [
            tuple(row.get(column, "") for column in reader.fieldnames)
            for row in rows
        ]

        duplicate_count = len(row_tuples) - len(set(row_tuples))

        print(f"\nExact duplicate rows: {duplicate_count}")

        print("\nUnique values per column:")

        for column in reader.fieldnames:
            unique_values = {
                row.get(column, "").strip()
                for row in rows
                if row.get(column, "").strip()
            }

            print(f"  {column}: {len(unique_values)}")



def inspect_suspicious_records(file_name):
    """Show missing rows and repeated values inside one CSV."""

    file_path = RAW_DATA_DIR / file_name

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        columns = reader.fieldnames

    print("\n" + "#" * 70)
    print(f"SUSPICIOUS RECORDS: {file_name}")
    print("#" * 70)

    # ---------------------------------------------------------
    # 1. Find rows containing one or more missing values
    # ---------------------------------------------------------
    print("\nROWS WITH MISSING VALUES:")

    missing_found = False

    for row_number, row in enumerate(rows, start=2):
        missing_columns = []

        for column in columns:
            value = row.get(column)

            if value is None or value.strip() == "":
                missing_columns.append(column)

        if missing_columns:
            missing_found = True

            print(f"\nCSV row {row_number}")
            print(f"Missing: {missing_columns}")
            print(f"Data: {row}")

    if not missing_found:
        print("  None")

    # ---------------------------------------------------------
    # 2. Find repeated non-empty values in every column
    # ---------------------------------------------------------
    print("\nREPEATED VALUES:")

    repeated_found = False

    for column in columns:
        value_locations = {}

        for row_number, row in enumerate(rows, start=2):
            value = row.get(column, "").strip()

            if not value:
                continue

            value_locations.setdefault(value, []).append(row_number)

        duplicates = {
            value: locations
            for value, locations in value_locations.items()
            if len(locations) > 1
        }

        if duplicates:
            repeated_found = True

            print(f"\nColumn: {column}")

            for value, locations in duplicates.items():
                print(
                    f"  Value: {repr(value)} "
                    f"-> CSV rows: {locations}"
                )

    if not repeated_found:
        print("  None")


def inspect_candidate_duplicates():
    """Print records that may represent duplicate people."""

    checks = [
        (
            "source1_naukri_applicants.csv",
            "Full Name",
            ["Nikhil Chopra"],
        ),
        (
            "source1_naukri_applicants.csv",
            "Email",
            ["rohit.verma13@mailtest.example.org"],
        ),
        (
            "source2_gig_workers.csv",
            "worker_name",
            ["Deepak Nair"],
        ),
        (
            "source3_cbnexus_contacts.csv",
            "Name",
            ["Arjun Mehta"],
        ),
    ]

    print("\n" + "=" * 70)
    print("CANDIDATE DUPLICATE RECORDS")
    print("=" * 70)

    for file_name, field_name, values in checks:
        file_path = RAW_DATA_DIR / file_name

        with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            rows = list(reader)

        print(f"\nFILE: {file_name}")

        for target_value in values:
            print(f"\nMatching {field_name} = {target_value!r}")

            found = False

            for row_number, row in enumerate(rows, start=2):
                value = row.get(field_name, "").strip()

                if value == target_value:
                    found = True
                    print(f"CSV row {row_number}:")
                    print(row)

            if not found:
                print("No matching records found.")



def main():
    print("ConsultBae Dataset Inspection")

    for file_name in FILES:
        inspect_csv(file_name)

    print("\n\nDETAILED DATA QUALITY INSPECTION")

    for file_name in FILES:
        inspect_suspicious_records(file_name)

    inspect_candidate_duplicates()


    
if __name__ == "__main__":
    main()