# Data Quality Report

This report documents the data-quality issues found while ingesting and merging the three ConsultBae source files.

Source files:

- `source1_naukri_applicants.csv`
- `source2_gig_workers.csv`
- `source3_cbnexus_contacts.csv`

The original files are preserved unchanged under `data/raw/`.

---

## 1. Completely blank row in Gig Workers source

### Problem

`source2_gig_workers.csv` contained one completely empty row.

The row had no values for:

- email
- worker name
- rate
- location
- status
- skill tags

### Handling

The ingestion pipeline detects rows where every field is blank and skips them.

### Reasoning

An entirely empty row carries no identity or business data, so creating a person record from it would be incorrect.

---

## 2. Repeated header row inside CBNexus data

### Problem

`source3_cbnexus_contacts.csv` contained an embedded header row inside the data.

The row contained values equivalent to:

- `Name`
- `Phone Number`
- `City`
- `Verified`
- `Projects Completed`

This initially caused the pipeline to fail when attempting to convert the text `Projects Completed` into an integer.

### Handling

The ingestion pipeline explicitly detects and skips the repeated header row.

### Reasoning

The row is metadata accidentally included as data and should not become a person record.

---

## 3. Inconsistent phone-number formats

### Problem

The datasets contained the same style of Indian phone numbers in multiple formats, including examples such as:

- `9000000131`
- `09000000131`
- `+91-9000000131`
- `919000000131`
- `+919000000254`

### Handling

Phone values are normalized by:

1. removing non-numeric characters,
2. removing a leading Indian country code `91` when present,
3. removing a leading `0` where applicable,
4. storing a comparable 10-digit normalized value.

Original phone formatting is preserved in `source_records`.

### Reasoning

Phone formatting differences should not prevent the same person from being matched across systems.

---

## 4. Inconsistent email casing

### Problem

Email values appeared with inconsistent capitalization.

Example:

- `DEEPAK.NAIR44@EXAMPLE.COM`
- `deepak.nair44@example.com`

### Handling

Emails are trimmed and converted to lowercase before comparison.

### Reasoning

Email addresses are treated case-insensitively for identity matching in this dataset.

---

## 5. Alternate email alias for the same person

### Problem

Two Naukri rows for `Nikhil Chopra` had:

- `alt.nikhil.chopra70@example.com`
- `nikhil.chopra70@example.com`

Both rows otherwise shared the same phone, city, experience, CTC, application date, and skills.

### Handling

The rows were merged based on their exact normalized phone number.

For the final canonical person record, the non-`alt.` email is preferred.

### Reasoning

The phone number provides stronger identity evidence than the differing email aliases.

---

## 6. Abbreviated name variation

### Problem

The same person appeared as:

- `R. Verma`
- `Rohit Verma`

Both rows had the same email, phone, city, experience, CTC, date, and skills.

### Handling

The rows were merged using exact normalized email.

The fuller name `Rohit Verma` is selected as the canonical display name.

### Reasoning

Exact email and phone agreement provide strong evidence that the abbreviated and full names refer to the same person.

---

## 7. Inconsistent name capitalization

### Problem

Names appeared with inconsistent casing, including examples such as:

- `RITU SHARMA`
- `Ritu Sharma`
- `SAHIL MALHOTRA`
- `Sahil Malhotra`

### Handling

Names are trimmed and converted to lowercase for comparison.

A title-cased form is used for the canonical display value.

### Reasoning

Capitalization should not affect identity matching.

---

## 8. Same name does not always mean same person

### Problem

Some names were repeated but represented different people.

Examples included multiple records named:

- `Deepak Nair`
- `Arjun Mehta`

The records had different strong identifiers such as email or phone.

### Handling

The matcher does not merge people based on name alone.

Exact normalized email and phone are treated as strong identifiers.

Name and city are only used as weaker supporting evidence when strong identifiers do not conflict.

### Reasoning

Merging on name alone would create false positives.

---

## 9. Inconsistent city capitalization and whitespace

### Problem

Cities appeared in different formats, including:

- `Noida`
- `NOIDA`
- `Noida `
- `Pune`
- `PUNE`
- `pune`
- `Bangalore`
- `bangalore`
- `Bengaluru`
- `GURGAON`
- `Gurgaon`
- `gurugram`

### Handling

City values are:

1. trimmed,
2. converted to lowercase,
3. mapped through selected aliases.

Examples:

- `bangalore` → `bengaluru`
- `gurgaon` → `gurugram`

### Reasoning

Formatting and common city aliases should not prevent useful comparison.

---

## 10. Delhi location variants

### Problem

Related Delhi location values included:

- `Delhi`
- `New Delhi`
- `new delhi`
- `Delhi NCR`

### Handling

These values are normalized to a common comparison value of `delhi`.

Original values remain available in the source audit records.

### Reasoning

For this assignment's identity-resolution purpose, these variants are treated as the same broad location signal.

---

## 11. Inconsistent status casing

### Problem

Gig worker status values included:

- `Active`
- `active`
- `ACTIVE`
- `Inactive`
- `paused`

### Handling

Status values are trimmed and converted to lowercase.

Examples:

- `Active` → `active`
- `ACTIVE` → `active`

### Reasoning

Capitalization differences should not create separate status categories.

---

## 12. Inconsistent verification values

### Problem

The CBNexus `Verified` column used multiple representations:

- `Y`
- `yes`
- `Yes`
- `N`
- `No`

### Handling

Values are normalized to Boolean values:

- `Y`, `yes`, `Yes` → `True`
- `N`, `No` → `False`

### Reasoning

A Boolean representation is cleaner and easier to query consistently.

---

## 13. Mixed application date formats

### Problem

The Naukri source used multiple date formats, including:

- `24-07-2026`
- `2026-08-08`
- `01-08-2026`
- `7 Jul 2026`
- `07/03/2026`
- `08/13/2026`

### Handling

The normalization layer attempts known source date formats and converts valid dates to ISO format:

`YYYY-MM-DD`

### Reasoning

A single date representation makes sorting and downstream processing reliable.

---

## 14. Skills formatting and casing differences

### Problem

Skills appeared as comma-separated text with inconsistent casing.

Examples:

- `n8n`
- `React`
- `react`
- `FastAPI`
- `fastapi`

### Handling

Skills are:

1. split on commas,
2. trimmed,
3. converted to lowercase,
4. deduplicated,
5. sorted for predictable storage.

### Reasoning

This avoids duplicate skill labels caused only by formatting differences.

---

## 15. Different source schemas

### Problem

The three systems do not share the same schema.

Examples:

### Naukri
Contains:

- name
- email
- phone
- city
- experience
- CTC
- application date
- skills

### Gig Workers
Contains:

- email
- worker name
- rate
- location
- status
- skills

It does not contain phone numbers.

### CBNexus
Contains:

- name
- phone
- city
- verification status
- projects completed

It does not contain email addresses.

### Handling

Each source is mapped into a common internal record representation before matching.

### Reasoning

A shared normalized model allows identity resolution even when no single ID exists across all three systems.

---

## 16. No universal identity field exists

### Problem

There is no identifier common to all three files.

For example:

- Gig Workers has email but no phone.
- CBNexus has phone but no email.

### Handling

The matching hierarchy is:

1. exact normalized email → confirmed match,
2. exact normalized phone → confirmed match,
3. normalized name + normalized city → probable match only when strong identifiers do not conflict,
4. otherwise create a new person.

### Reasoning

This conservative approach reduces false-positive merges.

---

## 17. Probable matches versus confirmed matches

### Problem

Some cross-source records cannot be confirmed using email or phone because one source lacks the corresponding identifier.

### Handling

Matches are explicitly assigned a confidence classification.

- `confirmed` — exact normalized email or phone
- `probable` — normalized name + city with no strong-identifier conflict
- `ambiguous` — multiple plausible candidates
- `new` — no existing identity match

### Result

The final run produced:

- 103 usable source records
- 56 merged people
- 42 confirmed matched records
- 5 probable matched records
- 0 ambiguous records

### Reasoning

Recording confidence makes the merge auditable instead of pretending every match has equal certainty.

---

## 18. Original source data must remain auditable

### Problem

Cleaning and merging data can hide which original values produced the final record.

### Handling

Every usable original row is stored in `source_records`, including:

- source file/system,
- source row number,
- original name,
- original email,
- original phone,
- original city,
- complete source row as JSON,
- match method,
- match confidence.

### Reasoning

This provides traceability for debugging and manual review.

---

## 19. Canonical display values after merging

### Problem

When multiple records merge, choosing the first value can produce poor canonical data.

Examples encountered:

- `R. Verma` instead of `Rohit Verma`
- `alt.nikhil.chopra70@example.com` instead of `nikhil.chopra70@example.com`

### Handling

Canonical-value selection prefers:

- fuller names over abbreviated names,
- normalized email values,
- non-`alt.` email aliases where possible,
- normalized phone values,
- normalized city values,
- the union of skills from all matched records.

### Reasoning

The final `people` table should be clean while the original source values remain preserved separately.

---

## Summary

The pipeline intentionally separates three concepts:

1. **raw source records** — preserved for audit,
2. **normalized values** — used for comparison,
3. **canonical person records** — clean merged output.

The source files contain 105 physical rows in total.

After removing:

- one completely blank Gig Workers row,
- one repeated CBNexus header row,

the pipeline processes 103 usable source records and resolves them into 56 person records.