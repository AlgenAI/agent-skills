# Infrastructure and deployment

## Where authentication lives
- Security groups, bucket policies, `publicly_accessible`, public ACLs and CloudFront origins
  decide who reaches data before the app does (C1, C2).
- Reverse proxies (Caddy, nginx) may add basic auth, IP allowlists or headers; read them before
  counting a route as public.

## Where personal data hides
- Logs: CloudWatch log groups (`retention_in_days`; none means kept forever), load-balancer and
  S3 access logs, Caddy and nginx access logs (IP addresses), docker's default `json-file` logs
  with no rotation (C3, C4, C6). The GDPR sets no log period: each log needs a documented one
  that fits its purpose (Art. 5(1)(e)). The French authority's 2021 logging recommendation of 6
  to 12 months for security logs is an example of good practice, not a rule; sector law may
  require longer.
- Backups and snapshots (RDS backups, EBS snapshots, bucket versioning) that bring erased data
  back unless they expire (E3, C5).
- Buckets with documents, uploads and exports; lifecycle rules count from upload, not from the
  decision that ends the purpose (E2).
- Regions: AWS `eu-*` regions (for example `eu-central-1`, `eu-west-1`, `eu-north-1`,
  `eu-south-1`), Google Cloud `europe-*` regions and Azure's European regions (for example West
  Europe, North Europe) keep data in the EEA; check any other region against the transfer
  register (G3), including log, backup, CDN and replica regions. Regions outside the EEA in
  countries with an adequacy decision still need that decision recorded. A global service
  (some CDNs, DNS, email) may process everywhere: read its region settings.

## What the scanner sees, and misses
- Sees: every log retention set, backups off, encryption off, public access, deletion
  protection off, secrets as plain container variables, regions, no CloudTrail, no log group,
  Caddyfiles without `log`, compose files without `logging:`, lifecycle rules, systemd timers
  and crontab files.
- Misses: settings made in the console or by scripts outside the repository, organisation-
  level CloudTrail, Kubernetes manifests' log shipping, modules pulled from a registry, and
  where vendor support staff access data from. Ask for the deployed configuration (Needs a
  human) when the code does not define it.
  When the user asks, read the deployed account instead (`references/cloud/aws.md`).

## Fix shapes
- One log group per service with `retention_in_days` set to the documented period; CloudTrail
  for the account; lifecycle rules on backups; tags plus a job for erasure timed from the
  decision.
- Regions pinned in one variable shared by infrastructure and deploy workflows, with a CI check
  that fails on a region not in the transfer register.
