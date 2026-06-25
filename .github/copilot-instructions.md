# Copilot Instructions — ImmConnect (Immigration Scenario)

## Project Overview

**ImmConnect** is a Workload Management Module for the Immigration Bureau (IB), built on **Microsoft Dynamics 365 / Power Platform / Dataverse**. The system handles case assignment automation, officer/manager dashboards, SLA tracking, escalation, delegation, and KPI reporting.

- **Target environment:** `https://org1b64fa35.crm.dynamics.com/`
- **Dataverse solution:** `NewImmigrationScenario` (unmanaged)
- **Publisher:** `Immigration` | **Custom field prefix:** `imi` | **Option value prefix:** `82613`
- **Solution path:** `solutions/ImmigrationScenario/`

## Preferred Skills & Agents

Always prefer specialised skills and agents over doing work manually:

### awesome-copilot (Dataverse skills)
Use the **`dv-*` Dataverse skills** for all Power Platform / Dataverse work — they handle auth, SDK setup, error handling, and attribution automatically. Never write raw `urllib`/`requests` code or PAC CLI one-liners when a skill covers the scenario.

| Skill | When to use |
|---|---|
| `dv-connect` | Start of every session — authenticate and set solution context |
| `dv-metadata` | Create/modify tables, columns, lookups, forms, views |
| `dv-data` | Create, update, delete, bulk-import records; generate sample data |
| `dv-query` | Read, filter, aggregate, analyse records |
| `dv-security` | Assign roles to users; manage app users |
| `dv-solution` | Export, import, promote solutions across environments |
| `dv-admin` | Org settings, bulk delete, audit, retention |

### ai-team-orchestration
Use the **ai-team agents** for feature development, QA, and project coordination — they specialise and collaborate automatically:

| Agent | When to use |
|---|---|
| `ai-team-dev` (Nova/Sage/Milo) | Building features, Power Automate flows, UI components, fixing bugs, writing scripts |
| `ai-team-qa` (Ivy) | Testing features, filing bug reports, E2E validation, QA sign-off |
| `ai-team-producer` (Remy) | Sprint planning, issue triage, PR coordination, project context recovery |

**Rule:** If a task maps to a skill or agent above, invoke it — do not attempt the work inline. Only fall back to direct tool calls if no skill/agent covers the scenario.

### Fleet Mode

Use **fleet mode** (multiple background agents in parallel) when a task can be decomposed into independent workstreams. Launch all agents simultaneously and consolidate results — do not run them sequentially.

**When to use fleet mode:**

| Scenario | Agents to run in parallel |
|---|---|
| Building a new feature end-to-end | `ai-team-dev` (implementation) + `ai-team-qa` (test plan) |
| Creating tables + flows + UI together | `dv-metadata` (schema) + `ai-team-dev` (Power Automate flows) |
| Sprint kickoff | `ai-team-producer` (planning) + `dv-query` (data analysis) |
| Security + data model review | `dv-metadata` (schema review) + `dv-security` (role setup) |

**Fleet mode rules:**
- Launch all independent agents in the **same response** using `mode: "background"`
- After launching, continue doing independent work yourself — do **not** poll with `read_agent`
- Wait for all agents to complete before consolidating and presenting results
- If agents produce conflicting outputs, resolve manually before committing



Every working session should start with these steps (in order):

1. **Connect** — run `dv-connect` to authenticate and register the MCP server against `https://org1b64fa35.crm.dynamics.com/`
2. **Set solution context** — set the active solution to `NewImmigrationScenario` so all new components are automatically added to it
3. **Begin work** — use the appropriate `dv-*` skill for the task

> The solution schema is currently in its initial state (no tables, roles, or workflows yet deployed). All domain entities listed below need to be built from scratch.

## Key Domain Entities

Before creating any custom table, check if an out-of-the-box Dataverse/Dynamics 365 standard table covers the need.

Based on the BRD (`brd.md`), the core Dataverse tables are:

| Entity | Notes |
|---|---|
| Case | Central record: case type, received date, priority, assigned officer, status, SLA timer |
| Officer | Roster, region, language skills, caseload capacity |
| Team | Regional/programme grouping of officers |
| Assignment | Links cases to officers; supports auto-assignment rules |
| SLA Rule | Configurable SLA thresholds per case type/priority |
| Delegation | Formal case transfer record: from, to, reason, timestamp |
| Escalation Log | Immutable log of escalations with supervisor acknowledgement |

## Business Rules (implement these accurately)

- `BRule-01`: Every case must be assigned within 2 hours of creation or flagged to team lead.
- `BRule-02`: Officer caseload must not exceed the per-officer-type maximum (admin-configurable).
- `BRule-03`: SLA timer starts at case **creation**, not at assignment.
- `BRule-04`: "Urgent" cases are always top priority in the assignment queue.
- `BRule-05`: Delegation is only valid if the receiving officer is available, within caseload limits, and meets skill requirements.
- `BRule-06`: Escalated cases cannot be de-escalated without supervisor acknowledgement + recorded resolution note.
- `BRule-07`: Officers cannot close a case without adding a mandatory resolution note.
- `BRule-08`: Case history records (status changes, notes, assignments) are **immutable** — no deletion permitted.

## Authentication & Dataverse Access

Authentication is handled by `scripts/auth.py`. Resolution order:

1. **Service principal** — `CLIENT_ID` + `CLIENT_SECRET` in `.env` (non-interactive; use for CI)
2. **Shared DataverseCLI MSAL cache** — populated by `dataverse auth create --environment <url>`; silent reuse; preferred for interactive dev
3. **Device-code fallback** — interactive on first login, then cached silently

`.env` (repo root, gitignored) must contain:
```
DATAVERSE_URL=https://org1b64fa35.crm.dynamics.com/
TENANT_ID=<your-tenant-id>
MCP_CLIENT_ID=<mcp-client-id>
DATAVERSE_PLUGIN_VERSION=1.6.0
DATAVERSE_PLUGIN_AGENT=copilot
SOLUTION_NAME=NewImmigrationScenario
PUBLISHER_PREFIX=imi
PAC_AUTH_PROFILE=<pac-auth-profile-name>
# Optional — enables service principal / non-interactive auth:
# CLIENT_ID=...
# CLIENT_SECRET=...
```

Run `dataverse auth create --environment https://org1b64fa35.crm.dynamics.com/` once to populate the shared cache. All Dataverse skills and Python scripts reuse it.

When a `dv-*` skill does not cover the scenario, use `scripts/auth.py` directly:

```python
# SDK calls with plugin attribution
from auth import get_client
client = get_client("dv-data")

# Raw Web API only (forms, views, $apply, N:N $expand, unbound actions)
from auth import get_token, get_plugin_headers
headers = get_plugin_headers("dv-metadata", get_token())
```

## Solution Management

- Solution XML is tracked at `solutions/ImmigrationScenario/Other/`
- Solution zip exports are gitignored (`solutions/*.zip`)
- All customizations must be added to the `NewImmigrationScenario` solution before export
- Use the `dv-solution` skill to export/import/promote the solution

## Security Model

Three security roles are required:

- **Immigration Officer** — access to own cases and personal dashboard only; region-scoped
- **Team Lead / Supervisor** — team-level access; can reassign, escalate, de-escalate
- **System Administrator** — full access; manages assignment rules and SLA configurations

Officers must **only** see cases within their assigned region and programme (`BAC-07`).

## Dataverse Customization Conventions

- Custom field/table logical names use prefix `imi_` (e.g., `imi_casetype`, `imi_slathreshold`)
- Assignment rules must be **configurable by an administrator without a deployment** (`BR-08`)
- SLA thresholds are defined per case type and stored in the SLA Rule table, not hardcoded
