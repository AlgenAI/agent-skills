# Consent record template (GDPR Art. 4(11), 7; ePD Art. 5(3))

What a controller must be able to show (Art. 7(1)): who agreed, to which text, for which
purposes, when, how, and every withdrawal. Adapt the shapes below to the repository's ORM and
migration tool; keep names in its conventions. Use consent only for purposes that rest on it: a
purpose on contract, legal obligation or legitimate interests needs a recorded basis in the
purpose register, not a consent row. Mark any user-facing text as a draft for legal review.

## Tables

```sql
-- One row per published text (privacy notice, consent request, cookie banner).
-- Never edit a published row; publish a new version.
CREATE TABLE consent_texts (
  id            BIGSERIAL PRIMARY KEY,
  kind          TEXT NOT NULL CHECK (kind IN ('notice', 'consent_request', 'cookie_banner')),
  version       TEXT NOT NULL,                -- e.g. "2026-12-v3"
  language      TEXT NOT NULL,                -- "en", "de", "fr", ...
  body_sha256   TEXT NOT NULL,                -- hash of the exact text shown
  body          TEXT NOT NULL,
  published_at  TIMESTAMPTZ NOT NULL,
  UNIQUE (kind, version, language)
);

-- The purposes or cookie categories consent is asked for; one decision per purpose.
CREATE TABLE consent_purposes (
  code          TEXT PRIMARY KEY,             -- "marketing_email", "analytics", "ads"
  description   TEXT NOT NULL,
  is_cookie_category BOOLEAN NOT NULL DEFAULT false,
  third_parties TEXT[] NOT NULL DEFAULT '{}'  -- named in the request (Planet49 C-673/17)
);

-- Append-only event log: grants and withdrawals. Current state = latest event per
-- (subject, purpose). No UPDATE or DELETE through application paths.
CREATE TABLE consent_events (
  id            BIGSERIAL PRIMARY KEY,
  subject_id    TEXT NOT NULL,                -- internal id, or a random first-party cookie id
                                              -- for visitors who are not signed in
  purpose_code  TEXT NOT NULL REFERENCES consent_purposes(code),
  action        TEXT NOT NULL CHECK (action IN ('granted', 'refused', 'withdrawn')),
  text_id       BIGINT NOT NULL REFERENCES consent_texts(id),
  channel       TEXT NOT NULL,                -- "web_signup", "cookie_banner", "app_settings"
  actor         TEXT NOT NULL,                -- "subject", "parent:<id>"
  occurred_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

- Record refusals too: they show the banner offered a real choice and stop re-asking on every
  page.
- Keep the evidence for as long as you rely on the consent plus the period in which a claim
  could be made (a controller decision), then erase it with the rest of the person's data.
- No IP address or user agent unless the controller decides they are needed as proof; if kept,
  give them the same retention.
- A subject's erasure removes their consent events unless kept to defend a claim (Art. 17(3)(e)).

## Rules the code enforces

- A `granted` event needs an explicit action: an unticked box ticked, a button pressed. No
  defaults, no "by continuing", no inference from scrolling (B2).
- Optional purposes are never a condition of the service (Art. 7(4)).
- Withdrawal is offered where consent was given and takes the same number of steps (Art. 7(3));
  it appends `withdrawn` and calls the stop-processing hook (fix-patterns.md, pattern 1).
- A new text version does not carry old consent over to a new purpose (B4).
- Children: below the age of digital consent in the user's Member State, the actor is the
  holder of parental responsibility, verified with reasonable efforts (Art. 8).

## Texts (drafts for legal review)

Consent request, one per optional purpose:

> [ ] I would like [ORGANISATION] to send me [WHAT: product news, offers] by [CHANNEL]. I can
> unsubscribe at any time from any message or in [SETTINGS LINK]. [Privacy notice link]

Cookie banner, first layer:

> **Cookies on [PRODUCT]**
> We use cookies that are necessary for the site to work. With your permission we would also
> use cookies for [analytics: understanding how the site is used] and [advertising: measuring
> and personalising ads], set by us and by [NAMED THIRD PARTIES]. You can change your choice at
> any time from "[COOKIE SETTINGS]" at the bottom of every page. [Cookie notice link]
>
> [Accept all]   [Reject all]   [Settings]

Settings layer: one switch per category, off by default, each with its purpose, third parties
and how long the cookies last.

Withdrawal confirmation:

> You have withdrawn your consent to [PURPOSE]. We have stopped [WHAT], and [PROCESSORS] have
> been told. This does not affect what we did before you withdrew.
