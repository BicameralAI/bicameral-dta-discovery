# Daemon path vs DTA path

Date: 2026-08-21
Status: draft (MVP mapping)
Repo: [BicameralAI/bicameral-dta-discovery](https://github.com/BicameralAI/bicameral-dta-discovery)
Related: [bicameral-bot#1150](https://github.com/BicameralAI/bicameral-bot/issues/1150)

High-level contract for two install paths that must not share a backend.
This is not a factory feature-proposal for Bot/Cloud and does not reverse
ADR-0025 for `app.bicameral-ai.com`. Hosted DTA history is a **labeled
deployment config** on this service.

## Invariant

Two host MCP server ids. Two writers. Two backends.

| | Daemon path | DTA path |
|---|---|---|
| Host server id | `bicameral` | `bicameral-dta` |
| Who writes host config | Bot setup / MCP host adapters | Skill / plugin install |
| Process | stdio `bicameral-mcp` | Streamable HTTP to this service |
| Backend | Local daemon ToolRequest (`127.0.0.1:37373` or `BICAMERAL_DAEMON_URL`) | `https://mcp.bicameral-ai.com/mcp` |
| Authority | Daemon + `Promote` | This service + optional hosted receipts |
| Canonical Decisions | Yes, on operator event store | No. Receipts are not Decisions. |

Adapters that install/uninstall `bicameral` must not create, edit, or delete
`bicameral-dta`. The DTA plugin must not edit `bicameral`.

## Serving domain

Public MCP origin: **`https://mcp.bicameral-ai.com`**.

| URL | Role |
|---|---|
| `https://mcp.bicameral-ai.com/mcp` | Streamable HTTP MCP (`POST`) |
| `https://mcp.bicameral-ai.com/health` | Liveness |
| `https://mcp.bicameral-ai.com/stats` | Hit counts only (no payloads) |

Cloud Run in GCP project `bicameral-mcp` is the origin behind that hostname.
DNS / load balancer / IAM for anonymous invoker is operator config (org
policy currently blocks `allUsers` on Cloud Run). Plugin and `server.json`
must advertise the **domain**, not the `*.run.app` URL, once the mapping
exists.

## Flow map

```text
CODING AGENT
    │
    ├─ skill/plugin install ──► host mcp.json key bicameral-dta
    │                               │
    │                               ▼
    │                         mcp.bicameral-ai.com/mcp
    │                               │
    │                               ▼
    │                         DTA verify  →  ungrounded | overlap
    │                         optional receipt store (dedicated Supabase)
    │
    └─ daemon setup ──────────► host mcp.json key bicameral
                                    │
                                    ▼
                              stdio bicameral-mcp
                                    │
                                    ▼
                              local daemon ToolRequest
                                    │
                                    ▼
                              preflight / ingest / review
                              Promote → Decision on operator ledger
```

## Tool mapping

DTA does not implement v0.2 daemon tools. Names stay distinct so the agent
cannot confuse discovery with governance.

| Job | Daemon path (`bicameral`) | DTA path (`bicameral-dta`) |
|---|---|---|
| Before implementing a fork | `bicameral.preflight` → `preflight.run` | `verify` |
| Submit session evidence | `bicameral.ingest` / `capture_context` | not offered |
| Accept / reject candidate | `bicameral.review.*` | not offered |
| Promote to Decision | `bicameral.review.promote_candidate` | **never** |
| Signoff | `bicameral.review.approve_signoff` | **never** |
| History / search ledger | `history` / `lookup` | overlap list on `verify` only |
| “How do I get a real ledger?” | daemon already running | `deployment_options` on every `verify` |

`verify` result classes: `ungrounded` (no corpus / no opt-in history),
`overlap` (prior receipts in the same workspace/org for this config),
never `all-clear`. Conflict with a **Promoted Decision** is daemon-only.

## Persistence mapping

| Data | Daemon | DTA |
|---|---|---|
| Decision events | Operator event store (git/Drive) | not stored |
| Source bodies / diffs | Local / operator | not stored on discovery; hosted-history config may store **digests** + optional bounded excerpt if that config is explicitly selected |
| Pairing / Cloud account | Cloud Supabase (existing, ADR-0006) | **not this DB** |
| Hit counts | n/a | DTA counters (no payloads) |
| Hosted receipts (MVP history) | n/a | **New** Supabase project for DTA only |

Existing Cloud Supabase (`app.bicameral-ai.com`) stays auth/pairing/coordination.
DTA receipts must not land there.

Hosted receipts are Confidential for that config. First `verify` on that
endpoint must say so. Local/self-host remain the default for teams that
will not send claims off-machine.

## Skill vs daemon install

| Step | Daemon path | DTA path |
|---|---|---|
| Discover | Setup CLI / docs | `npx skills add BicameralAI/bicameral-dta-discovery` or Claude/Cursor plugin |
| Host config | Adapter writes `bicameral` stdio + daemon URL | Plugin writes `bicameral-dta` `url: https://mcp.bicameral-ai.com/mcp` |
| `npx skills add` alone | does not write host MCP | copies `SKILL.md` only — **plugin** is what auto-sets the URL |
| After local daemon exists | `preflight` is the real tool | Skill: do not treat DTA `verify` as preflight |

## Out of scope here

- Changing `daemon_client.py` to dual-backend.
- Reusing Cloud design-partner allowlist for anonymous agents.
- Multi-tenant daemon shard / v0.2 ToolRequest on this host.
- Emailing org-domain coworkers from public `verify`.

## Deploy notes (for `mcp.bicameral-ai.com`)

1. Keep serving Cloud Run in `bicameral-mcp`.
2. Map `mcp.bicameral-ai.com` → that service (LB or Cloud Run domain mapping).
3. Anonymous MCP needs `roles/run.invoker` for unauthenticated callers **or** a
   public front that does not use domain-restricted IAM.
4. Plugin / `server.json` `remotes[0].url` = `https://mcp.bicameral-ai.com/mcp`.
