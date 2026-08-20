PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS people (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT,
    normalized_name TEXT,

    email TEXT,
    normalized_email TEXT,

    phone TEXT,
    normalized_phone TEXT,

    city TEXT,
    normalized_city TEXT,

    skills TEXT,

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE IF NOT EXISTS source_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    person_id INTEGER NOT NULL,

    source_name TEXT NOT NULL,
    source_row_number INTEGER,

    original_name TEXT,
    original_email TEXT,
    original_phone TEXT,
    original_city TEXT,

    raw_json TEXT NOT NULL,

    match_method TEXT,
    match_confidence TEXT,

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (person_id)
        REFERENCES people(id)
        ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS audio_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    person_id INTEGER,

    name TEXT NOT NULL,
    phone TEXT NOT NULL,

    audio_path TEXT NOT NULL,

    duration_seconds REAL,
    sample_rate_khz REAL,
    bitrate_kbps REAL,
    loudness_db REAL,
    quality_score REAL,

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (person_id)
        REFERENCES people(id)
        ON DELETE SET NULL
);


CREATE INDEX IF NOT EXISTS idx_people_email
ON people(normalized_email);


CREATE INDEX IF NOT EXISTS idx_people_phone
ON people(normalized_phone);


CREATE INDEX IF NOT EXISTS idx_people_name
ON people(normalized_name);