# Infrastructure and deployment

## Where authentication lives
- Security groups, bucket policies, `publicly_accessible`, public ACLs and CloudFront origins
  decide who reaches data before the app does (C1, C2).
- Reverse proxies (Caddy, nginx) may add basic auth, IP allowlists or headers; read them before
  counting a route as public.

## Where personal data hides
- Logs: CloudWatch log groups (`retention_in_days`; none means kept forever), load-balancer and
  S3 access logs, Caddy and nginx access logs (IP addresses), docker's default `json-file` logs
  with no rotation (C3, C4, C6). CERT-In needs 180 days of logs kept in India now; DPDP r. 8(3)
  needs one year from 13 May 2027.
- Backups and snapshots (RDS backups, EBS snapshots, bucket versioning) that bring erased data
  back unless they expire (E3, C5).
- Buckets with résumés, documents and exports; lifecycle rules count from upload, not from the
  decision that ends the purpose (E2).
- Regions: `ap-south-1` (Mumbai) and `ap-south-2` (Hyderabad) are in India; anything else is a
  transfer to note (G3), including log and backup regions.

## What the scanner sees, and misses
- Sees: log retention under a year, backups off, encryption off, public access, deletion
  protection off, secrets as plain container variables, regions, no CloudTrail, no log group,
  Caddyfiles without `log`, compose files without `logging:`, lifecycle rules, systemd timers
  and crontab files.
- Misses: settings made in the console or by scripts outside the repository, organisation-
  level CloudTrail, Kubernetes manifests' log shipping, and modules pulled from a registry.
  Ask for the deployed configuration (Needs a human) when the code does not define it.
  When the user asks, read the deployed account instead (`references/cloud/aws.md`).

## Fix shapes
- One log group per service with `retention_in_days` of at least 365 (r. 8(3)) in an Indian
  region; CloudTrail for the account; lifecycle rules on backups; tags plus a job for erasure
  timed from the decision.
