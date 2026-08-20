import re
from datetime import datetime


def normalize_name(value):
    if not value:
        return None

    value = value.strip().lower()

    # Collapse multiple spaces
    value = re.sub(r"\s+", " ", value)

    return value


def normalize_email(value):
    if not value:
        return None

    return value.strip().lower()


def normalize_phone(value):
    if not value:
        return None

    # Keep digits only
    digits = re.sub(r"\D", "", value)

    # Handle common Indian phone formats
    # +91XXXXXXXXXX / 91XXXXXXXXXX
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]

    # Leading zero + 10-digit number
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]

    return digits


def normalize_city(value):
    if not value:
        return None

    value = value.strip().lower()

    city_aliases = {
        "bangalore": "bengaluru",
        "gurgaon": "gurugram",
        "new delhi": "delhi",
        "delhi ncr": "delhi",
    }

    return city_aliases.get(value, value)


def normalize_status(value):
    if not value:
        return None

    return value.strip().lower()


def normalize_verified(value):
    if not value:
        return None

    value = value.strip().lower()

    true_values = {"y", "yes", "true", "1"}
    false_values = {"n", "no", "false", "0"}

    if value in true_values:
        return True

    if value in false_values:
        return False

    return None


def normalize_skills(value):
    if not value:
        return []

    skills = [
        skill.strip().lower()
        for skill in value.split(",")
        if skill.strip()
    ]

    # Remove duplicates while keeping predictable ordering
    return sorted(set(skills))


def normalize_date(value):
    if not value:
        return None

    value = value.strip()

    formats = [
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d %b %Y",
    ]

    for date_format in formats:
        try:
            parsed = datetime.strptime(value, date_format)
            return parsed.date().isoformat()
        except ValueError:
            continue

    return None


def normalize_number(value):
    if not value:
        return None

    try:
        return float(value.strip())
    except ValueError:
        return None