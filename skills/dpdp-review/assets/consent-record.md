# Consent record template (DPDP Act s. 6(1), 6(4), 6(6), 6(10); Rules r. 3)

What a fiduciary must be able to prove (s. 6(10)): who agreed, to which notice, for which
purposes, when, how, and every withdrawal. Adapt the shapes below to the repository's ORM and
migration tool; keep names in its conventions. Consent only for purposes that rest on consent:
a s. 7 legitimate use needs a recorded ground, not a consent row.

## Tables

```sql
-- One row per published notice text. Never edit a published row; publish a new version.
CREATE TABLE privacy_notices (
  id            BIGSERIAL PRIMARY KEY,
  version       TEXT NOT NULL UNIQUE,         -- e.g. "2027-01-v3"
  language      TEXT NOT NULL,                -- "en", "hi", ...
  body_sha256   TEXT NOT NULL,                -- hash of the exact text shown
  body          TEXT NOT NULL,
  published_at  TIMESTAMPTZ NOT NULL
);

-- The purposes a notice asks consent for; one consent decision per purpose.
CREATE TABLE consent_purposes (
  code          TEXT PRIMARY KEY,             -- "marketing_email", "talent_pool"
  description   TEXT NOT NULL,
  data_items    TEXT[] NOT NULL,              -- itemised personal data (r. 3(b))
  optional      BOOLEAN NOT NULL              -- true: service works without it
);

-- Append-only event log: grants and withdrawals. Current state = latest event per
-- (subject, purpose). No UPDATE or DELETE through application paths.
CREATE TABLE consent_events (
  id            BIGSERIAL PRIMARY KEY,
  subject_id    TEXT NOT NULL,                -- internal id, not the email itself
  purpose_code  TEXT NOT NULL REFERENCES consent_purposes(code),
  action        TEXT NOT NULL CHECK (action IN ('granted', 'withdrawn')),
  notice_id     BIGINT REFERENCES privacy_notices(id),   -- required for 'granted'
  channel       TEXT NOT NULL,                -- "web_signup", "app_settings", "consent_manager"
  consent_manager_ref TEXT,                   -- artefact id when given through a Consent Manager
  actor         TEXT NOT NULL,                -- "subject", "parent:<id>", "nominee:<id>"
  occurred_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (action = 'withdrawn' OR notice_id IS NOT NULL)
);
CREATE INDEX ON consent_events (subject_id, purpose_code, occurred_at DESC);
```

Keep request metadata (IP, user agent) only if you need it to prove the event, and give it the
same retention as the record.

## Rules the code must enforce

- Default is "not granted". No pre-ticked boxes; no consent inferred from using the service
  (s. 6(1)). Optional purposes are separate controls, and refusing one does not block the
  service.
- Each grant stores the notice version shown and the purposes chosen, itemised.
- Every check of "may we do X for this person?" reads the latest event for that purpose, at the
  moment of processing, not a copy cached at sign-up.
- Withdrawal is reachable in as few steps as the grant (s. 6(4)): a settings toggle for a
  checkbox grant, not an email to support. It writes a `withdrawn` event, stops the purpose
  within a reasonable time, and tells processors to stop (s. 6(6)): an outbox job per processor,
  with retries and a record of each acknowledgement.
- Processing done before withdrawal stays lawful (s. 6(5)); erase what the purpose no longer
  needs (s. 8(7), the erasure service in fix-patterns.md).
- A changed notice creates a new version; people who agreed to an older version see the new one
  at their next visit, and their consent for a changed purpose is asked again.
- Children: the actor is the verified parent (r. 10); store which verification route was used
  (details held, details provided and checked, or a DigiLocker token), not the documents.

## Tests to write

- A new account has no consent events; optional purposes do not run.
- Granting stores the current notice version; granting with an unknown version fails.
- After withdrawal the purpose stops, and a processor stop request is queued.
- Consent events cannot be edited or deleted through the API.
- The service works with every optional purpose refused.
