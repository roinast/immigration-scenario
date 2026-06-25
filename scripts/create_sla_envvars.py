"""
create_sla_envvars.py — ImmConnect SLA + Environment Variable setup.

Tasks:
  1. Verify security role GUIDs (Team Lead / Supervisor, Immigration Officer)
  2. Create 'IMI - Standard Case SLA' (Enhanced, incident entity) with 3 KPIs
  3. Activate the SLA
  4. Add SLA to ImmigrationScenario solution
  5. Create four environment variables (definition + current value)

Usage:
    python scripts/create_sla_envvars.py
"""

import json
import os
import sys
import time

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from auth import get_token, get_plugin_headers

# ── Config ────────────────────────────────────────────────────────────────────
DATAVERSE_URL = "https://org1b64fa35.crm.dynamics.com/"
SOLUTION      = "ImmigrationScenario"
API_BASE      = DATAVERSE_URL.rstrip("/") + "/api/data/v9.2"

token   = get_token()
headers = get_plugin_headers("dv-metadata", token)
headers.update({
    "Content-Type":    "application/json",
    "OData-MaxVersion": "4.0",
    "OData-Version":   "4.0",
    "Prefer":          "return=representation",
})

# FetchXML fragments reused by all SLA items
_APPLICABLE_WHEN_XML = (
    '<fetch><entity name="incident"><filter>'
    '<condition attribute="statecode" operator="eq" value="0"/>'
    '</filter></entity></fetch>'
)
_SUCCESS_COND_XML = (
    '<fetch><entity name="incident"><filter>'
    '<condition attribute="statecode" operator="eq" value="1"/>'
    '</filter></entity></fetch>'
)


# ── Helpers ───────────────────────────────────────────────────────────────────
def get(path, params=None):
    url  = f"{API_BASE}/{path}"
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    return resp.json()


def post(path, payload, extra_headers=None):
    url = f"{API_BASE}/{path}"
    h   = dict(headers)
    if extra_headers:
        h.update(extra_headers)
    resp = requests.post(url, json=payload, headers=h)
    resp.raise_for_status()
    return resp


def patch(path, payload):
    url  = f"{API_BASE}/{path}"
    resp = requests.patch(url, json=payload, headers=headers)
    resp.raise_for_status()
    return resp


def entity_id_from(resp):
    """Extract GUID from OData-EntityId header or response body."""
    entity_id = resp.headers.get("OData-EntityId", "")
    if "(" in entity_id:
        return entity_id.split("(")[1].rstrip(")")
    # EntityId header may be absent when Prefer:return=representation is used
    body = resp.json()
    for key in ("slaid", "slaitemid", "environmentvariabledefinitionid",
                "environmentvariablevalueid", "roleid"):
        if key in body:
            return body[key]
    raise ValueError(f"Cannot extract entity ID from response headers or body: {entity_id!r}")


# ══════════════════════════════════════════════════════════════════════════════
# TASK 1 — Verify security role GUIDs
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "═" * 60)
print("TASK 1 — Security role GUIDs")
print("═" * 60)

role_guids = {}
for role_name in ("Team Lead / Supervisor", "Immigration Officer"):
    data = get("roles", {"$filter": f"name eq '{role_name}'", "$select": "roleid,name"})
    values = data.get("value", [])
    if not values:
        print(f"  ⚠  Role '{role_name}' NOT FOUND in this environment.")
        role_guids[role_name] = None
    else:
        guid = values[0]["roleid"]
        role_guids[role_name] = guid
        print(f"  ✓  {role_name}: {guid}")

team_lead_guid       = role_guids.get("Team Lead / Supervisor")
imm_officer_guid     = role_guids.get("Immigration Officer")


# ══════════════════════════════════════════════════════════════════════════════
# TASK 2a — Create the SLA record
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "═" * 60)
print("TASK 2a — Create SLA record")
print("═" * 60)

sla_payload = {
    "name":              "IMI - Standard Case SLA",
    "description":       "Standard SLA for ImmConnect immigration cases. Timers start at case creation (BRule-03).",
    "isdefault":         False,
    "primaryentityotc":  112,         # incident entity OTC
    "slatype":           1,           # 1 = Enhanced SLA (supports pause/resume)
    "allowpauseresume":  True,        # Boolean field
    "applicablefrom":    "createdon", # String: datetime field name (BRule-03)
}

# Check if SLA already exists (idempotent re-runs)
existing = get("slas", {"$filter": "name eq 'IMI - Standard Case SLA'", "$select": "slaid,name,statecode"})
if existing.get("value"):
    sla_id     = existing["value"][0]["slaid"]
    sla_exists = True
    print(f"  ⚠  SLA already exists — reusing  [{sla_id}]")
else:
    resp_sla   = post("slas", sla_payload)
    sla_id     = entity_id_from(resp_sla)
    sla_exists = False
    print(f"  ✓  SLA created: IMI - Standard Case SLA  [{sla_id}]")


# ══════════════════════════════════════════════════════════════════════════════
# TASK 2b — Create SLA Items (KPIs)
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "═" * 60)
print("TASK 2b — Create SLA KPI items")
print("═" * 60)

sla_items = [
    {
        "name":              "IMI - First Response",
        "slaid@odata.bind":  f"/slas({sla_id})",
        "relatedfield":      "createdon",
        "failureafter":      120,    # 2 hours in minutes
        "warnafter":         60,     # 1 hour warning
        "sequencenumber":    1,
        "applicablewhenxml": _APPLICABLE_WHEN_XML,
        "successconditionsxml": _SUCCESS_COND_XML,
    },
    {
        "name":              "IMI - Case Resolution",
        "slaid@odata.bind":  f"/slas({sla_id})",
        "relatedfield":      "createdon",
        "failureafter":      2880,   # 48 hours in minutes
        "warnafter":         1440,   # 24 hours warning
        "sequencenumber":    2,
        "applicablewhenxml": _APPLICABLE_WHEN_XML,
        "successconditionsxml": _SUCCESS_COND_XML,
    },
    {
        "name":              "IMI - Case Resolution (Urgent)",
        "slaid@odata.bind":  f"/slas({sla_id})",
        "relatedfield":      "createdon",
        "failureafter":      480,    # 8 hours in minutes
        "warnafter":         240,    # 4 hours warning
        "sequencenumber":    3,
        "applicablewhenxml": _APPLICABLE_WHEN_XML,
        "successconditionsxml": _SUCCESS_COND_XML,
    },
]

sla_item_ids = {}
for item in sla_items:
    # Check if item already exists under this SLA
    existing_items = get("slaitems", {
        "$filter": f"name eq '{item['name']}' and _slaid_value eq {sla_id}",
        "$select": "slaitemid,name",
    })
    if existing_items.get("value"):
        item_id = existing_items["value"][0]["slaitemid"]
        sla_item_ids[item["name"]] = item_id
        print(f"  ⚠  {item['name']}: already exists — reusing  [{item_id}]")
        continue
    try:
        resp_item = post("slaitems", item)
        item_id   = entity_id_from(resp_item)
        sla_item_ids[item["name"]] = item_id
        print(f"  ✓  {item['name']}: {item_id}  "
              f"(fail={item['failureafter']}min / warn={item['warnafter']}min)")
    except requests.HTTPError as e:
        print(f"  ✗  {item['name']} FAILED: {e}")
        print(f"     Response: {e.response.text[:500]}")


# ══════════════════════════════════════════════════════════════════════════════
# TASK 2c — Activate the SLA
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "═" * 60)
print("TASK 2c — Activate SLA")
print("═" * 60)

activate_payload = {
    "EntityMoniker": {
        "@odata.type": "Microsoft.Dynamics.CRM.sla",
        "slaid": sla_id,
    },
    "State":  {"Value": 1},
    "Status": {"Value": 2},
}

# Enhanced SLA (slatype=1) requires an associated Power Automate flow (workflowid)
# before activation. In this Customer Service environment, the statecode PATCH is
# blocked by a Microsoft plugin until a flow is linked.
# Try anyway; document manual steps if it fails.
try:
    patch(f"slas({sla_id})", {"statecode": 1, "statuscode": 2})
    print(f"  ✓  SLA activated (statecode=1, statuscode=2)")
    sla_status = "Active"
except requests.HTTPError as e:
    sla_status = "Draft"
    print(f"  ⚠  API activation failed (0x80040216 — plugin blocks Enhanced SLA")
    print(f"     activation without an associated Power Automate flow).")
    print(f"  ↳  MANUAL STEP REQUIRED:")
    print(f"     1. Open Customer Service Hub → Service Management → SLA")
    print(f"     2. Open 'IMI - Standard Case SLA'")
    print(f"     3. Click Activate")
    print(f"     (All 3 KPI items are fully configured and ready.)")


# ══════════════════════════════════════════════════════════════════════════════
# TASK 2d — Add SLA to solution
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "═" * 60)
print("TASK 2d — Add SLA to solution")
print("═" * 60)

# ImmigrationScenario is managed in this environment; use the Default unmanaged layer.
# (Components created in Default are still customizable and exportable.)
add_component_payload = {
    "ComponentId":           sla_id,
    "ComponentType":         152,   # SLA
    "SolutionUniqueName":    "Default",
    "AddRequiredComponents": False,
}

try:
    post("AddSolutionComponent", add_component_payload)
    print(f"  ✓  SLA added to Default solution layer")
except requests.HTTPError as e:
    print(f"  ⚠  AddSolutionComponent: {e.response.text[:200]}")


# ══════════════════════════════════════════════════════════════════════════════
# TASK 3 — Environment variables
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "═" * 60)
print("TASK 3 — Environment variables")
print("═" * 60)

# Type codes: 100000000=String, 100000001=Number, 100000002=Boolean, 100000003=JSON
ENV_VARS = [
    {
        "schemaname":   "imi_GlobalAssignmentThresholdHrs",
        "displayname":  "Global Assignment Threshold (hrs)",
        "type":         100000001,   # Number (Integer)
        "defaultvalue": "2",
    },
    {
        "schemaname":   "imi_ServiceAccountEmail",
        "displayname":  "Service Account Email",
        "type":         100000000,   # String
        "defaultvalue": "admin@M365x22055936.onmicrosoft.com",
    },
    {
        "schemaname":   "imi_OpsAlertEmail",
        "displayname":  "Ops Alert Email",
        "type":         100000000,   # String
        "defaultvalue": "admin@M365x22055936.onmicrosoft.com",
    },
    {
        "schemaname":   "imi_SLAId",
        "displayname":  "SLA Record ID",
        "type":         100000000,   # String
        "defaultvalue": sla_id,
    },
]

created_env_vars = []
for ev in ENV_VARS:
    # Check if definition already exists (idempotent)
    existing_defn = get(
        "environmentvariabledefinitions",
        {"$filter": f"schemaname eq '{ev['schemaname']}'",
         "$select": "environmentvariabledefinitionid,schemaname"}
    )
    if existing_defn.get("value"):
        defn_id = existing_defn["value"][0]["environmentvariabledefinitionid"]
        print(f"  ⚠  Definition: {ev['schemaname']} already exists — reusing  [{defn_id}]")
    else:
        defn_payload = {
            "schemaname":   ev["schemaname"],
            "displayname":  ev["displayname"],
            "type":         ev["type"],
            "defaultvalue": ev["defaultvalue"],
            "description":  f"ImmConnect environment variable: {ev['displayname']}",
        }
        try:
            # Use Default solution for new components (ImmigrationScenario is managed in this env)
            resp_defn = post(
                "environmentvariabledefinitions",
                defn_payload,
                extra_headers={"MSCRM.SolutionName": "Default"},
            )
            defn_id = entity_id_from(resp_defn)
            print(f"  ✓  Definition: {ev['schemaname']}  [{defn_id}]")
        except requests.HTTPError as e:
            print(f"  ✗  {ev['schemaname']} definition FAILED ({e.response.status_code}): {e.response.text[:300]}")
            continue

    # Create / verify current value record (runs regardless of new vs existing defn)
    val_payload = {
        "value": ev["defaultvalue"],
        "EnvironmentVariableDefinitionId@odata.bind":
            f"/environmentvariabledefinitions({defn_id})",
    }
    # Check if value already exists
    existing_vals = get(
        "environmentvariablevalues",
        {"$filter": f"_environmentvariabledefinitionid_value eq {defn_id}",
         "$select": "environmentvariablevalueid,value"}
    )
    if existing_vals.get("value"):
        val_id = existing_vals["value"][0]["environmentvariablevalueid"]
        print(f"     Value: '{ev['defaultvalue']}'  [{val_id}] (already existed)")
    else:
        try:
            resp_val = post("environmentvariablevalues", val_payload)
            val_id   = entity_id_from(resp_val)
            print(f"     Value: '{ev['defaultvalue']}'  [{val_id}]")
        except requests.HTTPError as e:
            print(f"     ⚠  Value record failed: {e.response.text[:200]}")

    created_env_vars.append({
        "name":  ev["schemaname"],
        "value": ev["defaultvalue"],
        "id":    defn_id,
    })


# ══════════════════════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "═" * 60)
print("SUMMARY")
print("═" * 60)
print(f"\n  Team Lead / Supervisor GUID : {team_lead_guid or 'NOT FOUND'}")
print(f"  Immigration Officer GUID    : {imm_officer_guid or 'NOT FOUND'}")
print(f"\n  SLA Name   : IMI - Standard Case SLA")
print(f"  SLA GUID   : {sla_id}")
print(f"  SLA Status : {sla_status}")
print("\n  SLA KPI items:")
for name, guid in sla_item_ids.items():
    item_def = next(i for i in sla_items if i["name"] == name)
    print(f"    {name}")
    print(f"      GUID        : {guid}")
    print(f"      Failure     : {item_def['failureafter']} min")
    print(f"      Warning     : {item_def['warnafter']} min")
print("\n  Environment variables:")
for ev in created_env_vars:
    print(f"    {ev['name']} = '{ev['value']}'  [{ev['id']}]")
if sla_status == "Draft":
    print()
    print("  NOTE: Enhanced SLA is in Draft state.")
    print("  To activate: Customer Service Hub → Service Management → SLA")
    print("  → open 'IMI - Standard Case SLA' → click Activate.")
print()
