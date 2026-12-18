# Stack notes

One note per framework or platform: where authentication lives, where personal data hides,
what the scanner sees and what it misses. Read the note for each stack the scan found, before
the checks. A stack with no note gets the checklist alone.

| Note | Covers |
|---|---|
| `nextjs.md` | Next.js App Router and Pages Router, Server Actions, middleware or proxy, tags and consent |
| `python-web.md` | FastAPI, Starlette, Flask, Django and Django REST framework |
| `infrastructure.md` | Terraform and CloudFormation on AWS, docker compose, Caddy, systemd; regions and transfers |
| `agent-runtimes.md` | LLM agent frameworks and runtimes, tracing, vector stores, model providers |

Adding a note: copy the shape of an existing one (the same four headings), keep it under about
60 lines, cite checklist IDs, and add it to the table. If the scanner should find something new
for the stack, add a detector too (`scripts/privacy_scan/detectors/__init__.py` says how; the
scanner is shared, so edit its canonical copy in the repository's `shared/` folder).
