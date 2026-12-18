# LLM agent frameworks and runtimes

## Where authentication lives
- The agent acts with some identity: a service account (sees everything) or the signed-in
  user's. Tools that read the database must be limited by the database, not by the prompt
  (M1). Text-to-SQL needs a read-only role on views without contact and identity columns.
- Approvals and human-in-the-loop steps decide who may let a tool act; check who can approve,
  and whether a person can really change an outcome that affects someone (H1).

## Where personal data hides
- The runtime's own tables: runs, steps, events, tool calls and results, approvals,
  checkpoints (LangGraph checkpointers), conversation memory. They hold prompts and answers, so
  retention and erasure must reach them (E3, M3); housekeeping is often off until configured
  (for example a `maintenance:` block in `agent.yaml`).
- Vector stores and embeddings of documents about people: deleting the source does not delete
  the vectors (E3).
- Tracing: OpenTelemetry GenAI content capture, Langfuse, LangSmith and similar send prompts and
  completions to a processor (M4, G1); check the production setting, the pinned SDK's
  defaults and the tracing vendor's region.
- Reversible redaction maps, conversation titles from the first question, cached answers keyed
  by content hash (M3, E3).
- The model provider itself is a processor, usually outside the EEA: a transfer that needs a
  tool unless an EU-region endpoint is used (G1, G3, M5). Check whether the provider keeps
  prompts, for how long, and whether it may train on them.

## What the scanner sees, and misses
- Sees: LLM and observability SDKs, tracing content-capture switches, `agent.yaml` without
  housekeeping, AI governance services, and a note that runtime-created tables are not
  visible in the code.
- Misses: tables the framework creates at run time, provider-side retention and region
  settings, and prompts assembled at run time. List the runtime's tables from the running
  database and read the prompt templates.

## Fix shapes
- Delete a conversation through the runtime's own API and then check each store it reached;
  a scheduled purge of runs and events; tracing with content capture off in production.
- A provider and region allow-list per environment, checked at start-up, matching the transfer
  register.
