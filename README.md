# ConsultBae AI Automation Take-Home Assignment

This repository contains my implementation for the ConsultBae AI Automation take-home assignment.

The solution covers five main areas:

- **Task 1:** Merge and deduplicate three messy CSV datasets
- **Task 2:** Build an n8n duplicate-detection automation
- **Task 3:** Build an audio collection and quality-analysis application
- **Task 4:** Document the data-quality problems and decisions
- **Task 5:** Explain how the prototype could scale to 5,000 workers

The implementation focuses on working end-to-end behavior, conservative identity matching, traceability, and clear technical decisions.

---

## Project Structure

```text
consultbae-ai-automation/
├── app/
│   ├── app.py
│   ├── templates/
│   │   ├── index.html
│   │   └── submissions.html
│   └── uploads/
│       └── .gitkeep
│
├── data/
│   ├── raw/
│   │   ├── source1_naukri_applicants.csv
│   │   ├── source2_gig_workers.csv
│   │   └── source3_cbnexus_contacts.csv
│   └── consultbae.db
│
├── n8n/
│   └── duplicate_check_workflow.json
│
├── pipeline/
│   ├── api.py
│   ├── database.py
│   ├── find_matches.py
│   ├── inspect_data.py
│   ├── matcher.py
│   ├── merge.py
│   ├── normalize.py
│   └── schema.sql
│
├── reports/
│   ├── data_quality_report.md
│   └── scaling_design.md
│
├── .gitignore
├── requirements.txt
└── README.md
```

---

# Task 1 — Data Merge and Deduplication

The first task merges three CSV datasets representing people from different systems.

The source files are:

```text
data/raw/source1_naukri_applicants.csv
data/raw/source2_gig_workers.csv
data/raw/source3_cbnexus_contacts.csv
```

The sources contain inconsistent schemas and formatting, so the pipeline performs normalization before attempting identity matching.

The pipeline performs:

1. CSV loading
2. Invalid-row detection
3. Field normalization
4. Identity matching
5. Canonical record creation
6. SQLite persistence
7. Source-record audit tracking

Run the merge pipeline using:

```bash
python3 pipeline/merge.py
```

The resulting SQLite database is:

```text
data/consultbae.db
```

The source files remain unchanged under:

```text
data/raw/
```

This preserves the original input data for auditing and debugging.

---

## Data Normalization

Different sources represent the same values differently. Before matching records, important fields are normalized.

### Phone Numbers

Different representations of Indian phone numbers are converted into a comparable normalized form.

For example:

```text
+91 9000000288
91-9000000288
09000000288
9000000288
```

can be normalized to:

```text
9000000288
```

The original phone value is still preserved separately where required.

---

### Email Addresses

Email addresses are trimmed and converted to lowercase.

Example:

```text
ROHIT.VERMA13@MAILTEST.EXAMPLE.ORG
```

becomes:

```text
rohit.verma13@mailtest.example.org
```

---

### Names

Names are normalized for comparison by handling whitespace and capitalization consistently.

The system does **not** merge records using name alone because multiple different people can legitimately share the same name.

---

### Cities

City names are normalized so common aliases can be compared more consistently.

Examples include:

```text
Bangalore -> bengaluru
Gurgaon   -> gurugram
New Delhi -> delhi
Delhi NCR -> delhi
```

---

# Identity Matching Strategy

Because the three sources do not share one universal ID, identity resolution uses multiple fields.

The strategy intentionally prioritizes precision over aggressive merging.

## Confirmed Match

Strong identifiers are checked first.

The strongest matching rules are:

```text
Exact normalized email -> confirmed
Exact normalized phone -> confirmed
```

These provide high-confidence evidence that two source records represent the same person.

---

## Probable Match

When strong identifiers are unavailable, weaker evidence may be considered.

For example:

```text
normalized name + normalized city
```

may indicate a probable match when there is no conflicting email or phone evidence.

These records can be marked with:

```text
confidence = probable
```

instead of silently treating them as confirmed.

---

## Ambiguous Match

If more than one existing person could reasonably match an incoming record, the system should avoid automatically assigning it.

Such a case can be represented as:

```text
confidence = ambiguous
```

This prevents uncertain identity resolution from silently corrupting the merged dataset.

---

# SQLite Database

The project uses SQLite for the prototype.

Database:

```text
data/consultbae.db
```

The main tables are:

```text
people
source_records
audio_submissions
```

---

## `people`

The `people` table stores canonical merged person records.

Important fields include:

```text
id
name
normalized_name
email
normalized_email
phone
normalized_phone
city
normalized_city
skills
created_at
updated_at
```

Indexes are created on important normalized identity fields such as:

```text
normalized_email
normalized_phone
normalized_name
```

to make lookups more efficient.

---

## `source_records`

The source-record layer preserves information about imported records and how they were matched.

This allows the merge process to remain auditable instead of losing the relationship between canonical people and their source data.

---

## `audio_submissions`

The `audio_submissions` table stores audio uploads collected by the Flask application.

Important fields include:

```text
id
person_id
name
phone
audio_path
duration_seconds
sample_rate_khz
bitrate_kbps
loudness_db
quality_score
created_at
```

`person_id` is a foreign key to the `people` table.

This allows an uploaded audio sample to be associated with an existing person when the submitted phone number matches a known record.

---

# Task 2 — n8n Duplicate Detection Workflow

The exported n8n workflow is stored at:

```text
n8n/duplicate_check_workflow.json
```

The workflow implements a webhook-based duplicate check.

The workflow structure is:

```text
Webhook
   ↓
Code in JavaScript
   ↓
HTTP Request
   ↓
IF
  ↙ ↘
TRUE FALSE
 ↓     ↓
Duplicate response
      No-duplicate response
```

The JavaScript step prepares and normalizes the incoming webhook data.

The HTTP Request node sends the person information to the local duplicate-check API.

The IF node determines whether the API found an existing person.

Separate webhook-response nodes return the appropriate response.

---

## Duplicate API

The duplicate-check API is implemented in:

```text
pipeline/api.py
```

The API reads from:

```text
data/consultbae.db
```

and checks incoming identity information against existing people.

Start the API with:

```bash
python3 pipeline/api.py
```

The API runs locally at:

```text
http://127.0.0.1:8000
```

The duplicate-check endpoint is:

```text
POST /check-duplicate
```

Example request:

```bash
curl -X POST http://127.0.0.1:8000/check-duplicate \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Rohit Verma",
    "email": "rohit.verma13@mailtest.example.org",
    "phone": "9000000294"
  }'
```

An example successful duplicate response is:

```json
{
  "duplicate": true,
  "message": "Duplicate person found",
  "matched_by": "exact_email",
  "confidence": "confirmed",
  "person": {
    "id": 80,
    "name": "Rohit Verma",
    "email": "rohit.verma13@mailtest.example.org",
    "phone": "9000000294",
    "city": "Bengaluru"
  }
}
```

The response explains both whether a duplicate was found and what evidence produced the match.

---

# Running the n8n Workflow

Start n8n locally.

For example:

```bash
n8n start
```

Open n8n in the browser:

```text
http://localhost:5678
```

Import:

```text
n8n/duplicate_check_workflow.json
```

For test execution, the webhook URL is:

```text
http://localhost:5678/webhook-test/duplicate-check
```

Example test:

```bash
curl -X POST http://localhost:5678/webhook-test/duplicate-check \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Rohit Verma",
    "email": "rohit.verma13@mailtest.example.org",
    "phone": "9000000294"
  }'
```

A tested duplicate response was:

```json
{
  "duplicate": true,
  "message": "Duplicate person found",
  "matched_by": "exact_email",
  "confidence": "confirmed",
  "person": {
    "id": 80,
    "name": "Rohit Verma",
    "email": "rohit.verma13@mailtest.example.org",
    "phone": "9000000294",
    "city": "Bengaluru"
  }
}
```

---

# Task 3 — Audio Collection Application

The project includes a small Flask web application for collecting worker audio samples.

The application is implemented in:

```text
app/app.py
```

Templates:

```text
app/templates/index.html
app/templates/submissions.html
```

Uploaded files are stored under:

```text
app/uploads/
```

Actual audio uploads are ignored by Git.

---

## Audio Submission Form

The form allows a user to provide:

```text
Name
Phone Number
Audio File
```

After submission, the application:

1. validates the input
2. stores the audio using a unique filename
3. extracts audio metadata
4. calculates mean loudness
5. calculates a quality score
6. attempts to match the submitted phone to an existing person
7. stores the submission in SQLite
8. displays the result

---

# Audio Metadata Analysis

The application uses **FFprobe** and **FFmpeg** directly through Python subprocess calls.

No Python audio-processing library is required.

---

## FFprobe

FFprobe extracts:

```text
Duration
Sample Rate
Bitrate
```

For example, one tested file produced:

```text
Duration: 42.01 seconds
Sample Rate: 44.1 kHz
Bitrate: 139.7 kbps
```

---

## FFmpeg Loudness Analysis

FFmpeg's `volumedetect` filter is used to calculate mean volume.

Example:

```text
Loudness: -20.5 dB
```

---

# Audio Quality Score

The application also calculates a simple rule-based quality score.

Maximum:

```text
100 points
```

The current scoring system considers:

```text
Duration      -> maximum 20 points
Sample Rate   -> maximum 25 points
Bitrate       -> maximum 25 points
Loudness      -> maximum 30 points
```

Total:

```text
100 points
```

For example, a tested audio file produced:

```text
Duration: 42.01 seconds
Sample Rate: 44.1 kHz
Bitrate: 139.7 kbps
Loudness: -20.5 dB
Quality Score: 100/100
```

The score is intentionally a transparent heuristic for the assignment and is not presented as a production-grade speech-quality model.

---

# Linking Audio to Existing People

Before storing an audio submission, the application normalizes the submitted phone number.

It then checks:

```text
people.normalized_phone
```

If a matching person exists, that person's ID is stored in:

```text
audio_submissions.person_id
```

For example, a test using:

```text
9000000288
```

matched:

```text
Person ID: 61
Database Person: Amit Agarwal
```

When a different submitted name was used with the same phone number, the application displayed a warning rather than silently assuming the names were equivalent.

Example:

```text
Phone matches Amit Agarwal, but submitted name is Kishan.
```

This helps expose potentially incorrect identity information.

---

# Running the Audio Application

## 1. Create a virtual environment

```bash
python3 -m venv .venv
```

## 2. Activate it

On macOS/Linux:

```bash
source .venv/bin/activate
```

## 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

The current Flask dependency is:

```text
Flask==3.1.3
```

---

## 4. Install FFmpeg

FFmpeg and FFprobe must be available on the machine.

Check:

```bash
ffmpeg -version
ffprobe -version
```

On macOS with Homebrew:

```bash
brew install ffmpeg
```

---

## 5. Run the application

```bash
python app/app.py
```

The application runs at:

```text
http://127.0.0.1:5001
```

Open that address in a browser to access the audio submission form.

---

# Task 4 — Data Quality Report

A detailed description of the data-quality problems found during implementation is available at:

```text
reports/data_quality_report.md
```

Examples of issues handled include:

- blank source rows
- repeated CSV header rows
- inconsistent phone formats
- inconsistent email casing
- abbreviated names
- inconsistent capitalization
- people sharing the same name
- city aliases
- location variants
- inconsistent status values
- inconsistent verification values
- multiple date formats
- inconsistent skill formatting
- different schemas across sources
- missing universal identity fields

The report also documents the decisions made when handling these issues.

---

# Task 5 — Scaling Design

The prototype scaling discussion is available at:

```text
reports/scaling_design.md
```

The current implementation intentionally uses lightweight components appropriate for a take-home assignment:

```text
Python
SQLite
Flask
n8n
Local filesystem
FFmpeg / FFprobe
```

For approximately 5,000 workers, the architecture should evolve.

Important improvements would include:

- replacing SQLite with PostgreSQL
- storing audio in object storage
- introducing background workers
- adding a message/job queue
- running stateless API instances
- moving audio processing outside the web request
- implementing authentication and authorization
- improving upload validation
- adding monitoring and alerting
- adding retries and failure handling
- using production n8n webhooks
- adding database backups
- introducing structured logging

See:

```text
reports/scaling_design.md
```

for the detailed design.

---

# Data Quality and Engineering Decisions

Several decisions were intentionally conservative.

## Do not merge by name alone

Two people may share the same name.

Therefore:

```text
name == name
```

is not sufficient evidence for an automatic merge.

---

## Preserve Raw Data

Original source information is preserved so normalization does not destroy audit information.

This makes it possible to understand:

```text
what came from the source
what was normalized
how the record was matched
```

---

## Prefer Strong Identifiers

Email and phone are treated as stronger identity signals than names.

This reduces false-positive merges.

---

## Expose Conflicts

When information conflicts, the application attempts to expose the problem instead of silently hiding it.

The audio application's name/phone warning is one example.

---

# Challenges Encountered

## Repeated CSV Header

One source contained a repeated header row inside the CSV data.

This caused a numeric conversion failure because text such as:

```text
Projects Completed
```

appeared where a number was expected.

The pipeline was updated to recognize and ignore the repeated header row.

The malformed row was not converted into fake data.

---

## Cross-Source Identity Resolution

The three systems did not provide one common ID.

Some sources contained email addresses, some contained phone numbers, and formatting varied.

The solution was to normalize fields first and use a hierarchy of identity evidence rather than relying on one raw field.

---

## n8n Integration

The duplicate-check workflow required communication between n8n and the SQLite-backed Python logic.

A lightweight HTTP API was introduced so that:

```text
n8n
   ↓ HTTP
Python API
   ↓
SQLite
```

could remain cleanly separated.

This also makes the duplicate logic independently testable with `curl`.

---

## Python 3.14 Audio Compatibility

`pydub` was initially considered for audio processing.

During testing with Python 3.14, its dependency on the removed `audioop` module caused an import failure.

Instead of adding another compatibility dependency, the implementation uses FFmpeg and FFprobe directly.

This reduced Python dependencies and provided the metadata required by the assignment.

---

# Known Prototype Limitations

This repository represents a working technical-assignment prototype rather than a production deployment.

Current limitations include:

- SQLite database
- local audio storage
- synchronous audio analysis
- local Flask development server
- local n8n execution
- no worker authentication
- limited upload validation
- no background processing queue
- no cloud object storage
- no dedicated manual identity-review interface
- rule-based audio quality scoring

The proposed production improvements are documented in:

```text
reports/scaling_design.md
```

---

# Quick Start

## 1. Clone the repository

```bash
git clone <repository-url>
cd consultbae-ai-automation
```

---

## 2. Create the database

```bash
python3 pipeline/merge.py
```

---

## 3. Start the duplicate-check API

```bash
python3 pipeline/api.py
```

---

## 4. Start n8n

In another terminal:

```bash
n8n start
```

Then import:

```text
n8n/duplicate_check_workflow.json
```

---

## 5. Start the audio application

In another terminal:

```bash
source .venv/bin/activate
python app/app.py
```

Open:

```text
http://127.0.0.1:5001
```

---

# Useful Commands

Run the merge pipeline:

```bash
python3 pipeline/merge.py
```

Inspect source data:

```bash
python3 pipeline/inspect_data.py
```

Run match investigation:

```bash
python3 pipeline/find_matches.py
```

Start duplicate API:

```bash
python3 pipeline/api.py
```

Start Flask audio app:

```bash
source .venv/bin/activate
python app/app.py
```

Inspect merged people:

```bash
sqlite3 -header -column data/consultbae.db "
SELECT id, name, email, phone, city
FROM people
LIMIT 20;
"
```

Inspect audio submissions:

```bash
sqlite3 -header -column data/consultbae.db "
SELECT
    id,
    person_id,
    name,
    phone,
    duration_seconds,
    quality_score
FROM audio_submissions
ORDER BY id DESC;
"
```

---

# Reports

Detailed supporting documentation is available in:

```text
reports/data_quality_report.md
reports/scaling_design.md
```

---

# Repository Contents Summary

| Component | Purpose |
|---|---|
| `pipeline/merge.py` | CSV ingestion and merge pipeline |
| `pipeline/normalize.py` | Data normalization |
| `pipeline/matcher.py` | Identity matching |
| `pipeline/database.py` | Database operations |
| `pipeline/api.py` | Duplicate-check API |
| `n8n/duplicate_check_workflow.json` | n8n automation |
| `app/app.py` | Audio collection Flask application |
| `app/templates/` | Audio application UI |
| `reports/data_quality_report.md` | Data-quality documentation |
| `reports/scaling_design.md` | Scaling architecture discussion |
| `data/consultbae.db` | SQLite database |

---

# Final Notes

The implementation prioritizes:

- working end-to-end functionality
- conservative identity resolution
- normalized data
- traceability to source records
- explainable matching decisions
- testable components
- simple prototype architecture
- clear scaling considerations

The solution is intentionally straightforward so that each technical decision can be explained, tested, and extended during a technical discussion.