import json
import sqlite3
import subprocess
import uuid
from pathlib import Path

from flask import Flask, render_template, request
from werkzeug.utils import secure_filename


app = Flask(__name__)


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

UPLOAD_FOLDER = PROJECT_ROOT / "app" / "uploads"

DATABASE_PATH = PROJECT_ROOT / "data" / "consultbae.db"

UPLOAD_FOLDER.mkdir(
    parents=True,
    exist_ok=True,
)


# --------------------------------------------------
# PHONE NORMALIZATION
# --------------------------------------------------

def normalize_phone(phone):
    """
    Keep only numeric digits.

    For Indian phone numbers, if more than 10 digits
    are supplied, keep the last 10 digits.

    Example:
    +91 9692249896 -> 9692249896
    09692249896    -> 9692249896
    """

    if not phone:
        return ""

    digits = "".join(
        character
        for character in str(phone)
        if character.isdigit()
    )

    if len(digits) > 10:
        digits = digits[-10:]

    return digits


# --------------------------------------------------
# PERSON LOOKUP
# --------------------------------------------------

def find_person_id_by_phone(phone):
    """
    Find an existing person using normalized phone.

    Returns:
        person id if found
        None if no person matches
    """

    normalized_phone = normalize_phone(phone)

    if not normalized_phone:
        return None

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id
            FROM people
            WHERE normalized_phone = ?
            LIMIT 1
            """,
            (normalized_phone,),
        )

        row = cursor.fetchone()

        if row:
            return row[0]

        return None

    finally:
        connection.close()


# --------------------------------------------------
# AUDIO METADATA
# --------------------------------------------------

def extract_audio_metadata(audio_path):
    """
    Extract:
    - duration
    - sample rate
    - bitrate

    using ffprobe.
    """

    command = [
        "ffprobe",
        "-v",
        "quiet",
        "-show_entries",
        "format=duration,bit_rate",
        "-show_entries",
        "stream=sample_rate",
        "-of",
        "json",
        str(audio_path),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
        )

        data = json.loads(
            result.stdout
        )

    except (
        subprocess.CalledProcessError,
        json.JSONDecodeError,
    ):
        return {
            "duration_seconds": None,
            "sample_rate_khz": None,
            "bitrate_kbps": None,
        }

    duration_seconds = None
    bitrate_kbps = None
    sample_rate_khz = None

    format_data = data.get(
        "format",
        {},
    )

    streams = data.get(
        "streams",
        [],
    )

    duration = format_data.get(
        "duration"
    )

    if duration:
        try:
            duration_seconds = float(
                duration
            )
        except ValueError:
            duration_seconds = None

    bit_rate = format_data.get(
        "bit_rate"
    )

    if bit_rate:
        try:
            bitrate_kbps = (
                float(bit_rate)
                / 1000
            )
        except ValueError:
            bitrate_kbps = None

    if streams:
        sample_rate = streams[0].get(
            "sample_rate"
        )

        if sample_rate:
            try:
                sample_rate_khz = (
                    float(sample_rate)
                    / 1000
                )
            except ValueError:
                sample_rate_khz = None

    return {
        "duration_seconds": duration_seconds,
        "sample_rate_khz": sample_rate_khz,
        "bitrate_kbps": bitrate_kbps,
    }


# --------------------------------------------------
# AUDIO LOUDNESS
# --------------------------------------------------

def extract_loudness(audio_path):
    """
    Extract average loudness using FFmpeg volumedetect.

    Returns mean volume in dB.
    """

    command = [
        "ffmpeg",
        "-i",
        str(audio_path),
        "-af",
        "volumedetect",
        "-f",
        "null",
        "/dev/null",
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
        )

    except Exception:
        return None

    output = result.stderr

    for line in output.splitlines():

        if "mean_volume:" in line:

            try:
                value = (
                    line
                    .split("mean_volume:")[1]
                    .strip()
                    .replace(" dB", "")
                )

                return float(value)

            except (
                IndexError,
                ValueError,
            ):
                return None

    return None


# --------------------------------------------------
# QUALITY SCORE
# --------------------------------------------------

def calculate_quality_score(
    duration_seconds,
    sample_rate_khz,
    bitrate_kbps,
    loudness_db,
):
    """
    Rule-based audio quality score out of 100.

    Duration    -> 20 points
    Sample rate -> 25 points
    Bitrate     -> 25 points
    Loudness    -> 30 points
    """

    score = 0

    # ------------------------------
    # Duration
    # ------------------------------

    if duration_seconds is not None:

        if duration_seconds >= 10:
            score += 20

        elif duration_seconds >= 5:
            score += 10

    # ------------------------------
    # Sample rate
    # ------------------------------

    if sample_rate_khz is not None:

        if sample_rate_khz >= 44.1:
            score += 25

        elif sample_rate_khz >= 32:
            score += 15

        elif sample_rate_khz >= 16:
            score += 8

    # ------------------------------
    # Bitrate
    # ------------------------------

    if bitrate_kbps is not None:

        if bitrate_kbps >= 128:
            score += 25

        elif bitrate_kbps >= 96:
            score += 18

        elif bitrate_kbps >= 64:
            score += 10

    # ------------------------------
    # Loudness
    # ------------------------------

    if loudness_db is not None:

        if -24 <= loudness_db <= -14:
            score += 30

        elif -30 <= loudness_db <= -10:
            score += 20

        else:
            score += 8

    return float(score)


# --------------------------------------------------
# SAVE AUDIO SUBMISSION
# --------------------------------------------------

def save_audio_submission(
    person_id,
    name,
    phone,
    audio_path,
    duration_seconds,
    sample_rate_khz,
    bitrate_kbps,
    loudness_db,
    quality_score,
):
    """
    Save audio submission into SQLite.
    """

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO audio_submissions (
                person_id,
                name,
                phone,
                audio_path,
                duration_seconds,
                sample_rate_khz,
                bitrate_kbps,
                loudness_db,
                quality_score
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                person_id,
                name,
                phone,
                str(audio_path),
                duration_seconds,
                sample_rate_khz,
                bitrate_kbps,
                loudness_db,
                quality_score,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


# --------------------------------------------------
# FORMAT DISPLAY VALUES
# --------------------------------------------------

def format_number(
    value,
    decimals=1,
    fallback="Unavailable",
):
    if value is None:
        return fallback

    return f"{value:.{decimals}f}"


def get_person_by_id(person_id):
    if person_id is None:
        return None

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id, name, phone
            FROM people
            WHERE id = ?
            LIMIT 1
            """,
            (person_id,),
        )

        row = cursor.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "name": row[1],
            "phone": row[2],
        }

    finally:
        connection.close()


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template(
        "index.html"
    )


# --------------------------------------------------
# AUDIO SUBMISSION
# --------------------------------------------------

@app.route(
    "/submit",
    methods=["POST"],
)
def submit_audio():

    name = request.form.get(
        "name",
        "",
    ).strip()

    phone = request.form.get(
        "phone",
        "",
    ).strip()

    audio = request.files.get(
        "audio"
    )

    # ------------------------------
    # Validation
    # ------------------------------

    if not name:
        return (
            "Name is required",
            400,
        )

    if not phone:
        return (
            "Phone number is required",
            400,
        )

    normalized_phone = normalize_phone(
        phone
    )

    if len(normalized_phone) != 10:
        return (
            "Please enter a valid phone number",
            400,
        )

    if (
        audio is None
        or audio.filename == ""
    ):
        return (
            "Audio file is required",
            400,
        )

    # ------------------------------
    # Prepare filename
    # ------------------------------

    original_filename = secure_filename(
        audio.filename
    )

    extension = Path(
        original_filename
    ).suffix.lower()

    allowed_extensions = {
        ".mp3",
        ".wav",
        ".m4a",
        ".aac",
        ".ogg",
        ".flac",
        ".webm",
    }

    if extension not in allowed_extensions:
        return (
            "Unsupported audio file format",
            400,
        )

    unique_filename = (
        f"{uuid.uuid4().hex}"
        f"{extension}"
    )

    save_path = (
        UPLOAD_FOLDER
        / unique_filename
    )

    # ------------------------------
    # Save audio
    # ------------------------------

    audio.save(
        save_path
    )

    # ------------------------------
    # Extract metadata
    # ------------------------------

    metadata = extract_audio_metadata(
        save_path
    )

    loudness_db = extract_loudness(
        save_path
    )

    # ------------------------------
    # Quality scoring
    # ------------------------------

    quality_score = calculate_quality_score(
        metadata["duration_seconds"],
        metadata["sample_rate_khz"],
        metadata["bitrate_kbps"],
        loudness_db,
    )

    # ------------------------------
    # Match existing person
    # ------------------------------

    person_id = find_person_id_by_phone(
        phone
    )

    matched_person = get_person_by_id(
        person_id
    )

    name_warning = ""

    if matched_person is not None:
        submitted_name_normalized = (
            name.strip().lower()
        )

        database_name_normalized = (
            matched_person["name"]
            .strip()
            .lower()
        )

        if (
            submitted_name_normalized
            != database_name_normalized
        ):
            name_warning = (
                f"<br><strong>Warning:</strong> "
                f"Phone matches "
                f"{matched_person['name']}, "
                f"but submitted name is {name}."
            )

    # ------------------------------
    # Save database record
    # ------------------------------

    submission_id = save_audio_submission(
        person_id=person_id,
        name=name,
        phone=phone,
        audio_path=save_path,
        duration_seconds=metadata[
            "duration_seconds"
        ],
        sample_rate_khz=metadata[
            "sample_rate_khz"
        ],
        bitrate_kbps=metadata[
            "bitrate_kbps"
        ],
        loudness_db=loudness_db,
        quality_score=quality_score,
    )

    # ------------------------------
    # Format display values
    # ------------------------------

    duration_display = format_number(
        metadata["duration_seconds"],
        decimals=2,
    )

    sample_rate_display = format_number(
        metadata["sample_rate_khz"],
        decimals=1,
    )

    bitrate_display = format_number(
        metadata["bitrate_kbps"],
        decimals=1,
    )

    loudness_display = format_number(
        loudness_db,
        decimals=1,
    )

    matched_person_display = (
        person_id
        if person_id is not None
        else "Not found"
    )

    # ------------------------------
    # Result
    # ------------------------------

    warning_text = ""

    if matched_person is not None:
        if name_warning:
            warning_text = (
                f"Phone matches {matched_person['name']}, "
                f"but submitted name is {name}."
            )

    return render_template(
        "result.html",
        name=name,
        phone=phone,
        normalized_phone=normalized_phone,
        filename=unique_filename,
        duration=duration_display,
        sample_rate=sample_rate_display,
        bitrate=bitrate_display,
        loudness=loudness_display,
        quality_score=f"{quality_score:.0f}",
        matched_person_id=matched_person_display,
        submission_id=submission_id,
        warning=warning_text,
    )


# --------------------------------------------------
# RUN APP
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
    )