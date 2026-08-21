# Scaling Design — Launching to 5,000 Workers

## Current Prototype

The current assignment implementation is intentionally lightweight:

- Python data normalization and deduplication
- SQLite database
- n8n duplicate-check workflow
- Flask audio collection application
- Audio files stored on the local filesystem
- FFprobe/FFmpeg used for audio analysis

This architecture is appropriate for a prototype and technical assignment, but it would need several changes before supporting thousands of workers reliably.

---

## What Would Break First?

The first major limitation would likely be the single-machine architecture.

Currently:

- Flask handles uploads directly.
- Audio processing happens during the HTTP request.
- FFmpeg/FFprobe run synchronously.
- SQLite handles all database writes.
- Uploaded audio is stored on the same machine.

With 5,000 workers submitting audio, concurrent uploads and audio processing could consume CPU, memory, disk I/O, and request-worker capacity.

Users could experience slow responses or request timeouts.

---

## 1. Move Audio Processing to Background Jobs

The current flow is:

User Upload
→ Flask
→ Save Audio
→ FFprobe
→ FFmpeg
→ Calculate Score
→ Database
→ Response

For production, I would change it to:

User Upload
→ API
→ Object Storage
→ Job Queue
→ Immediate Submission Response

Then:

Background Worker
→ FFprobe / FFmpeg
→ Quality Analysis
→ Database Update

Possible technologies include:

- Celery or RQ for Python background jobs
- Redis as a queue/broker
- managed cloud queue services for larger deployments

This prevents expensive audio analysis from blocking web requests.

---

## 2. Replace SQLite with PostgreSQL

SQLite is useful for this assignment because it requires almost no infrastructure.

For production, I would use PostgreSQL.

Reasons include:

- better concurrent writes,
- stronger production operations,
- connection pooling,
- backup and replication options,
- better scaling for larger datasets,
- more flexible indexing and querying.

Important indexes would include:

- normalized email
- normalized phone
- normalized name
- submission status
- person ID
- created timestamp

---

## 3. Move Audio Files to Object Storage

The prototype stores files under:

`app/uploads/`

This would not be appropriate across multiple application servers.

For production, audio should be stored in object storage such as:

- Amazon S3
- Google Cloud Storage
- Azure Blob Storage

The database should store an object key or storage URL rather than depending on a local filesystem path.

Benefits include:

- scalable storage,
- durability,
- easier backups,
- independent application servers,
- lifecycle/retention policies.

---

## 4. Make the API Stateless

The Flask application should not depend on local state.

Multiple API instances could then run behind a load balancer:

Load Balancer
→ API Instance 1
→ API Instance 2
→ API Instance 3

All instances would use shared:

- PostgreSQL
- object storage
- job queue

This allows horizontal scaling.

---

## 5. Improve Duplicate Detection

The current matching strategy is deliberately conservative:

1. exact normalized email,
2. exact normalized phone,
3. name + city as probable evidence,
4. otherwise create a new person.

At larger scale I would retain deterministic matching for strong identifiers, but add a dedicated review process for uncertain matches.

Possible improvements:

- fuzzy name similarity,
- phone/email verification,
- address or organization signals,
- weighted identity scoring,
- manual review queue,
- merge/unmerge audit history.

Automatic fuzzy matching should not silently merge people when confidence is low.

---

## 6. Handle Concurrent Duplicate Requests

At higher traffic, two requests for the same new person could arrive simultaneously.

Both requests might check for a duplicate before either inserts the person.

Production protection should include:

- database transactions,
- unique indexes where appropriate,
- idempotency keys,
- atomic insert/update logic.

The database must be the final protection against race conditions.

---

## 7. Add Submission States

Audio processing should have explicit states such as:

- `uploaded`
- `queued`
- `processing`
- `completed`
- `failed`
- `needs_review`

The web application could return a submission ID immediately.

The client could then request:

`GET /submissions/{id}`

to retrieve processing status and results.

---

## 8. Validate Uploads More Strictly

The prototype checks the file extension and then analyzes the file with FFmpeg.

Production validation should additionally include:

- MIME/type validation,
- maximum upload size,
- maximum audio duration,
- supported codec validation,
- corrupted-file handling,
- filename sanitization,
- rate limiting.

Files should never be trusted solely because of their extension.

---

## 9. Authentication and Authorization

The assignment prototype does not require a full authentication system.

A production system should identify who is submitting or reviewing data.

Possible roles:

- worker
- recruiter
- operations/admin
- reviewer

API access should use authenticated sessions or tokens, and authorization should restrict access to sensitive records.

---

## 10. Observability

For 5,000 workers, failures cannot be debugged only from terminal output.

I would add:

- structured application logs,
- request IDs,
- job IDs,
- processing duration metrics,
- upload failure metrics,
- queue-depth monitoring,
- database monitoring,
- error tracking and alerts.

This would make production failures traceable.

---

## 11. n8n Production Considerations

The current n8n workflow is useful for demonstrating automation and routing.

For production I would:

- run n8n persistently rather than in test mode,
- use production webhook URLs,
- secure webhook endpoints,
- configure retries,
- define timeout/error branches,
- persist execution data appropriately,
- monitor failed executions,
- use environment variables for service URLs and secrets.

Critical identity logic should remain in a tested backend service rather than being duplicated across many workflow nodes.

---

## 12. Data Privacy and Retention

Audio and contact information are sensitive user data.

A production launch should define:

- why audio is collected,
- how long it is retained,
- who can access it,
- how deletion requests are handled,
- encryption in transit,
- encryption at rest,
- audit logs for administrative access.

Only data necessary for the product should be retained.

---

## Proposed Production Architecture

A production version could use:

Client / Worker
↓
Load Balancer
↓
Stateless API Service
↓
PostgreSQL

For audio:

Client
↓
API / Signed Upload
↓
Object Storage
↓
Job Queue
↓
Audio Processing Workers
↓
PostgreSQL

Automation:

Backend Events
↓
n8n
↓
Notifications / Operational Workflows

---

## Rollout Strategy

I would not move all 5,000 workers onto the system at once.

A safer rollout would be:

1. internal testing,
2. 50-worker pilot,
3. 250-worker rollout,
4. 1,000-worker rollout,
5. 5,000-worker launch.

At each stage I would monitor:

- API latency,
- upload success rate,
- audio-processing time,
- queue depth,
- duplicate-match accuracy,
- database load,
- failure rate.

---

## Conclusion

The current solution is intentionally optimized for clarity and rapid implementation.

For 5,000 workers, the most important architectural changes would be:

1. move from SQLite to PostgreSQL,
2. move audio from local disk to object storage,
3. process audio asynchronously,
4. run multiple stateless API instances,
5. add database-level concurrency protection,
6. strengthen upload validation and security,
7. add monitoring and operational visibility.

The core normalization, identity-resolution, and audio-quality logic can remain conceptually similar while the surrounding infrastructure is upgraded for reliability and scale.