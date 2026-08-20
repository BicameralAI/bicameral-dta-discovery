# Bicameral DTA discovery (MVP)

Public Streamable HTTP MCP for **direct-to-agent discovery**. Not the local daemon. Not MCP v0.2 (`ingest` / `preflight` / `review`). Not a Decision Ledger.

`verify` always returns `ungrounded` plus **deployment options**. Intent is not stored. `/stats` is counts only.

Flow mapping (daemon vs DTA): [`docs/specs/daemon-vs-dta-flow.md`](docs/specs/daemon-vs-dta-flow.md).
Investigation: [bicameral-bot#1150](https://github.com/BicameralAI/bicameral-bot/issues/1150).

Public origin (once DNS/IAM allow it): `https://mcp.bicameral-ai.com/mcp`.

## Why not the daemon / v0.2

The daemon is one OS user, one event store, pairing, `Promote`. v0.2 tools talk to that daemon. A public hit-counter must not inherit that.

Later **hosted-history** (Confidential custody, contradiction vs prior Decisions) is a different config and needs a new ADR (ADR-0025 §6). That may extract SMR/preflight as a kernel. This MVP does not.

Traffic routing for v0 is Cloud Run. No extra gateway.

## MCP

`POST /mcp` — JSON-RPC Streamable HTTP.

## Live

`https://bicameral-dta-discovery-734983128365.us-central1.run.app/mcp`

Org policy currently blocks `allUsers` as Cloud Run invoker, so anonymous agents and directory crawlers get 403 until we add an exception or a public front (Cloudflare). Google-authenticated smoke tests pass. `/stats` is counts only.

```bash
gcloud run deploy bicameral-dta-discovery \
  --project=bicameral-mcp \
  --region=us-central1 \
  --source=. \
  --set-env-vars=GOOGLE_CLOUD_PROJECT=bicameral-mcp
```
