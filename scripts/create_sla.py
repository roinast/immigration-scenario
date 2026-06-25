"""
create_sla.py — Create Enhanced SLA (Unified Interface / Copilot Service admin
center compatible) for ImmConnect and enrol it in ImmigrationScenario solution.

SLA spec:
  - Name              : IMI - Standard Case SLA
  - Type              : Enhanced (slatype=1)
  - Entity            : incident / Case  (primaryentityotc=112)
  - Applicable from   : CreatedOn  (applicablefrompicklist=1)  — BRule-03
  - Allow pause/resume: True
  - Pause condition   : statuscode = 6 (On Hold)

KPI items:
  1. IMI - First Response         failure=120 min  warning=60 min   field=firstresponsebykpiid
  2. IMI - Case Resolution        failure=2880 min  warning=1440 min  field=resolvebykpiid
  3. IMI - Case Resolution (Urgent) failure=480 min warning=240 min   field=resolvebykpiid

Idempotent — checks for existing SLA/items by name before creating.
Does NOT attempt API activation (Enhanced SLAs must be activated through UCI).

Usage:
    python scripts/create_sla.py
"""

import os
import sys

# Ensure Unicode output works on Windows consoles (cp1252 → utf-8)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import requests

sys.path.insert(0, os.path.dirname(__file__))
from auth import get_token, get_plugin_headers

# ── Config ────────────────────────────────────────────────────────────────────
DATAVERSE_URL = "https://org1b64fa35.crm.dynamics.com/"
SOLUTION      = "ImmigrationScenario"
API_BASE      = DATAVERSE_URL.rstrip("/") + "/api/data/v9.2"

token   = get_token()
headers = get_plugin_headers("dv-metadata", token)
headers.update({
    "Content-Type":     "application/json",
    "OData-MaxVersion": "4.0",
    "OData-Version":    "4.0",
    "Prefer":           "return=representation",
})


# ── FetchXML fragments ────────────────────────────────────────────────────────

# Applicable when: case is active (statecode = 0)
_WHEN_ACTIVE = (
    '<fetch><entity name="incident"><filter>'
    '<condition attribute="statecode" operator="eq" value="0"/>'
    '</filter></entity></fetch>'
)

# Applicable when: case is active AND high-priority (urgent)
_WHEN_URGENT = (
    '<fetch><entity name="incident"><filter>'
    '<condition attribute="statecode" operator="eq" value="0"/>'
    '<condition attribute="prioritycode" operator="eq" value="1"/>'
    '</filter></entity></fetch>'
)

# Success: first response sent
_SUCCESS_FIRST_RESPONSE = (
    '<fetch><entity name="incident"><filter>'
    '<condition attribute="firstresponsesent" operator="eq" value="1"/>'
    '</filter></entity></fetch>'
)

# Success: case resolved/closed (statecode = 1)
_SUCCESS_RESOLVED = (
    '<fetch><entity name="incident"><filter>'
    '<condition attribute="statecode" operator="eq" value="1"/>'
    '</filter></entity></fetch>'
)

# Pause condition: case is On Hold (statuscode = 6)
_PAUSE_CONDITIONS = (
    '<fetch><entity name="incident"><filter>'
    '<condition attribute="statuscode" operator="eq" value="6"/>'
    '</filter></entity></fetch>'
)


# ── Helpers ───────────────────────────────────────────────────────────────────
def get(path, params=None):
    resp = requests.get(f"{API_BASE}/{path}", headers=headers, params=params)
    resp.raise_for_status()
    return resp.json()


def post(path, payload):
    resp = requests.post(f"{API_BASE}/{path}", json=payload, headers=headers)
    if not resp.ok:
        print(f"  HTTP {resp.status_code} for POST {path}:", flush=True)
        print(f"  {resp.text[:600]}", flush=True)
    resp.raise_for_status()
    return resp


def entity_id_from(resp):
    """Extract GUID from OData-EntityId header or response body."""
    entity_id = resp.headers.get("OData-EntityId", "")
    if "(" in entity_id:
        return entity_id.split("(")[1].rstrip(")")
    body = resp.json()
    for key in ("slaid", "slaitemid"):
        if key in body:
            return body[key]
    raise ValueError(f"Cannot extract entity ID — headers: {entity_id!r}, body keys: {list(body)}")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — Create (or reuse) the SLA record
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("STEP 1 -- SLA record")
print("=" * 60)

sla_name    = "IMI - Standard Case SLA"
existing    = get("slas", {"$filter": f"name eq '{sla_name}'", "$select": "slaid,name,statecode"})
sla_created = False

if existing.get("value"):
    sla_id = existing["value"][0]["slaid"]
    print(f"  ⚠  Already exists — reusing  [{sla_id}]")
else:
    sla_payload = {
        "name":                   sla_name,
        "description":            "Standard SLA for ImmConnect cases. Timer starts at creation (BRule-03).",
        "slatype":                1,          # Enhanced SLA
        "primaryentityotc":       112,        # incident / Case
        "applicablefrom":         "createdon", # string field name (required)
        "applicablefrompicklist": 1,           # 1 = CreatedOn picklist value (BRule-03)
        "allowpauseresume":       True,
        "isdefault":              False,
    }
    resp = post("slas", sla_payload)
    sla_id = entity_id_from(resp)
    sla_created = True
    print(f"  ✓  Created: {sla_name}  [{sla_id}]")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — Create SLA KPI items
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("STEP 2 -- KPI items")
print("=" * 60)

kpi_specs = [
    {
        "name":                   "IMI - First Response",
        "slaid@odata.bind":       f"/slas({sla_id})",
        "relatedfield":           "firstresponsebykpiid",
        "failureafter":           120,    # 2 h
        "warnafter":              60,     # 1 h
        "sequencenumber":         1,
        "applicablewhenxml":      _WHEN_ACTIVE,
        "successconditionsxml":   _SUCCESS_FIRST_RESPONSE,
    },
    {
        "name":                   "IMI - Case Resolution",
        "slaid@odata.bind":       f"/slas({sla_id})",
        "relatedfield":           "resolvebykpiid",
        "failureafter":           2880,   # 48 h
        "warnafter":              1440,   # 24 h
        "sequencenumber":         2,
        "applicablewhenxml":      _WHEN_ACTIVE,
        "successconditionsxml":   _SUCCESS_RESOLVED,
    },
    {
        "name":                   "IMI - Case Resolution (Urgent)",
        "slaid@odata.bind":       f"/slas({sla_id})",
        "relatedfield":           "resolvebykpiid",
        "failureafter":           480,    # 8 h
        "warnafter":              240,    # 4 h
        "sequencenumber":         3,
        "applicablewhenxml":      _WHEN_URGENT,
        "successconditionsxml":   _SUCCESS_RESOLVED,
    },
]

kpi_item_ids = {}
for spec in kpi_specs:
    existing_items = get("slaitems", {
        "$filter": f"name eq '{spec['name']}' and _slaid_value eq {sla_id}",
        "$select": "slaitemid,name",
    })
    if existing_items.get("value"):
        item_id = existing_items["value"][0]["slaitemid"]
        kpi_item_ids[spec["name"]] = item_id
        print(f"  ⚠  {spec['name']}: already exists — reusing  [{item_id}]")
        continue
    try:
        resp = post("slaitems", spec)
        item_id = entity_id_from(resp)
        kpi_item_ids[spec["name"]] = item_id
        print(f"  ✓  {spec['name']}  [{item_id}]  "
              f"fail={spec['failureafter']}min / warn={spec['warnafter']}min")
    except requests.HTTPError as e:
        print(f"  ✗  {spec['name']} FAILED ({e.response.status_code}): {e.response.text[:400]}")


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — Enrol SLA in ImmigrationScenario solution
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print(f"STEP 3 -- Enrol in {SOLUTION} solution")
print("=" * 60)

try:
    resp = post("AddSolutionComponent", {
        "ComponentId":           sla_id,
        "ComponentType":         152,    # SLA
        "SolutionUniqueName":    SOLUTION,
        "AddRequiredComponents": False,
    })
    print(f"  ✓  SLA enrolled in {SOLUTION}  (ComponentType=152)")
    enrolment_status = "enrolled"
except requests.HTTPError as e:
    body = e.response.text[:400]
    if "already" in body.lower() or "duplicate" in body.lower():
        print(f"  ⚠  SLA already in {SOLUTION} (or Default layer)")
        enrolment_status = "already enrolled"
    else:
        print(f"  ✗  Enrolment failed ({e.response.status_code}): {body}")
        enrolment_status = f"failed: {e.response.status_code}"


# ══════════════════════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
print(f"\n  SLA Name   : {sla_name}")
print(f"  SLA GUID   : {sla_id}")
print(f"  Status     : Draft  (activate manually through UCI — see note below)")
print(f"  Solution   : {SOLUTION}  [{enrolment_status}]")
print()
print("  KPI items:")
for spec in kpi_specs:
    item_id = kpi_item_ids.get(spec["name"], "FAILED")
    print(f"    {spec['name']}")
    print(f"      GUID     : {item_id}")
    print(f"      Field    : {spec['relatedfield']}")
    print(f"      Failure  : {spec['failureafter']} min")
    print(f"      Warning  : {spec['warnafter']} min")
print()
print("  NOTE: Enhanced SLAs cannot be activated via the Web API.")
print("  To activate, open Customer Service Hub (or Copilot Service")
print("  admin center -> Service Terms -> SLAs), open")
print(f"  '{sla_name}', and click Activate.")
print()
print(f"  env var  imi_SLAId = {sla_id}")
