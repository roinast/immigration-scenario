"""
create_automation_solution.py
─────────────────────────────
Idempotent script to create the ImmigrationScenarioAutomation unmanaged
solution in https://org1b64fa35.crm.dynamics.com/ and enroll all automation
components (flows, SLA, environment variable definitions + values) into it.

Safe to run multiple times — skips creation if the solution already exists
and re-calls AddSolutionComponent for each component (the API is idempotent).

Usage:
    python scripts/create_automation_solution.py
"""

import sys
import requests

sys.path.insert(0, "scripts")
from auth import get_token, load_env

load_env()

BASE_URL = "https://org1b64fa35.crm.dynamics.com/api/data/v9.2"
SOLUTION_UNIQUE_NAME = "ImmigrationScenarioAutomation"
SOLUTION_FRIENDLY_NAME = "Immigration Scenario - Automation"
SOLUTION_VERSION = "1.0.0.0"
PUBLISHER_UNIQUE_NAME = "immigration"

# ── Component registry ────────────────────────────────────────────────────────
# ComponentType reference:
#   29  = Power Automate cloud flow
#   152 = SLA
#   380 = Environment Variable Definition
#   381 = Environment Variable Value  (resolved dynamically at runtime)

STATIC_COMPONENTS = [
    # Flows
    {"id": "3c7d091d-fb6f-f111-ab0d-6045bd0a8c1b", "type": 29,  "name": "IMI - Auto-Assignment Engine"},
    {"id": "0650bb67-fc6f-f111-ab0d-6045bd0a8c1b", "type": 29,  "name": "IMI - SLA Breach and Escalation"},
    {"id": "145cf0f3-f96f-f111-ab0d-6045bd0a8c1b", "type": 29,  "name": "IMI - Unassigned Case Alert"},
    {"id": "7957b816-fa6f-f111-ab0d-6045bd0a8c1b", "type": 29,  "name": "IMI - Delegation Validation"},
    # SLA
    {"id": "41320835-fa6f-f111-ab0d-6045bd0a8c1b", "type": 152, "name": "IMI - Standard Case SLA"},
    # Environment Variable Definitions
    {"id": "ddbfd399-fa6f-f111-ab0d-6045bd0a8c1b", "type": 380, "name": "imi_GlobalAssignmentThresholdHrs"},
    {"id": "e1bfd399-fa6f-f111-ab0d-6045bd0a8c1b", "type": 380, "name": "imi_ServiceAccountEmail"},
    {"id": "e6bfd399-fa6f-f111-ab0d-6045bd0a8c1b", "type": 380, "name": "imi_OpsAlertEmail"},
    {"id": "ebbfd399-fa6f-f111-ab0d-6045bd0a8c1b", "type": 380, "name": "imi_SLAId"},
]

# Env var definition GUIDs whose value records (ComponentType=381) are also enrolled.
ENV_VAR_DEF_IDS = [
    ("ddbfd399-fa6f-f111-ab0d-6045bd0a8c1b", "imi_GlobalAssignmentThresholdHrs"),
    ("e1bfd399-fa6f-f111-ab0d-6045bd0a8c1b", "imi_ServiceAccountEmail"),
    ("e6bfd399-fa6f-f111-ab0d-6045bd0a8c1b", "imi_OpsAlertEmail"),
    ("ebbfd399-fa6f-f111-ab0d-6045bd0a8c1b", "imi_SLAId"),
]


def _headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "OData-MaxVersion": "4.0",
        "OData-Version": "4.0",
        "Accept": "application/json",
    }


def get_publisher_id(session: requests.Session, token: str) -> str:
    r = session.get(
        f"{BASE_URL}/publishers",
        params={
            "$filter": f"uniquename eq '{PUBLISHER_UNIQUE_NAME}'",
            "$select": "publisherid,uniquename,customizationprefix",
        },
        headers=_headers(token),
    )
    r.raise_for_status()
    pubs = r.json().get("value", [])
    if not pubs:
        raise RuntimeError(f"Publisher '{PUBLISHER_UNIQUE_NAME}' not found in this environment.")
    pub = pubs[0]
    print(f"  Publisher: {pub['uniquename']}  ID={pub['publisherid']}  prefix={pub['customizationprefix']}")
    return pub["publisherid"]


def ensure_solution(session: requests.Session, token: str, publisher_id: str) -> str:
    """Return the solutionid, creating the solution if it does not exist."""
    r = session.get(
        f"{BASE_URL}/solutions",
        params={
            "$filter": f"uniquename eq '{SOLUTION_UNIQUE_NAME}'",
            "$select": "solutionid,uniquename,version",
        },
        headers=_headers(token),
    )
    r.raise_for_status()
    sols = r.json().get("value", [])
    if sols:
        sid = sols[0]["solutionid"]
        print(f"  Solution already exists — ID: {sid}  version: {sols[0]['version']}")
        return sid

    payload = {
        "uniquename": SOLUTION_UNIQUE_NAME,
        "friendlyname": SOLUTION_FRIENDLY_NAME,
        "version": SOLUTION_VERSION,
        "publisherid@odata.bind": f"/publishers({publisher_id})",
    }
    r = session.post(f"{BASE_URL}/solutions", headers=_headers(token), json=payload)
    r.raise_for_status()
    entity_id_header = r.headers.get("OData-EntityId", "")
    sid = entity_id_header.split("(")[-1].rstrip(")")
    print(f"  Solution CREATED — ID: {sid}")
    return sid


def resolve_env_var_values(session: requests.Session, token: str) -> list:
    """Query current value records for each env var definition, return list of components."""
    value_components = []
    for def_id, def_name in ENV_VAR_DEF_IDS:
        r = session.get(
            f"{BASE_URL}/environmentvariablevalues",
            params={
                "$filter": f"_environmentvariabledefinitionid_value eq '{def_id}'",
                "$select": "environmentvariablevalueid",
            },
            headers=_headers(token),
        )
        if not r.ok:
            print(f"    WARNING: Could not query values for {def_name}: {r.status_code}")
            continue
        for v in r.json().get("value", []):
            val_id = v["environmentvariablevalueid"]
            value_components.append({"id": val_id, "type": 381, "name": f"{def_name} (value)"})
            print(f"    Found env var value: {def_name} -> {val_id}")
    return value_components


def add_solution_component(session: requests.Session, token: str, component: dict) -> bool:
    """Call AddSolutionComponent. Returns True on success."""
    body = {
        "ComponentId": component["id"],
        "ComponentType": component["type"],
        "SolutionUniqueName": SOLUTION_UNIQUE_NAME,
        "AddRequiredComponents": False,
        "DoNotIncludeSubcomponents": False,
    }
    r = session.post(f"{BASE_URL}/AddSolutionComponent", headers=_headers(token), json=body)
    if r.ok:
        return True
    print(f"    ERROR enrolling [{component['type']}] {component['name']}: {r.status_code} — {r.text[:200]}")
    return False


def verify_enrollment(session: requests.Session, token: str) -> list:
    """Fetch and return all components currently in the solution."""
    r = session.get(
        f"{BASE_URL}/solutions",
        params={
            "$filter": f"uniquename eq '{SOLUTION_UNIQUE_NAME}'",
            "$expand": "solution_solutioncomponent($select=componenttype,objectid)",
        },
        headers=_headers(token),
    )
    r.raise_for_status()
    return r.json()["value"][0].get("solution_solutioncomponent", [])


def main():
    print("=" * 60)
    print(f"ImmigrationScenarioAutomation — solution setup")
    print("=" * 60)

    token = get_token()
    session = requests.Session()

    # Step 1 — Publisher
    print("\n[1] Resolving publisher ...")
    publisher_id = get_publisher_id(session, token)

    # Step 2 — Solution
    print("\n[2] Ensuring solution exists ...")
    solution_id = ensure_solution(session, token, publisher_id)

    # Step 3 — Build component list (static + dynamic env var values)
    print("\n[3] Resolving environment variable value records ...")
    all_components = STATIC_COMPONENTS + resolve_env_var_values(session, token)

    # Step 4 — Enroll
    print(f"\n[4] Enrolling {len(all_components)} components ...")
    successes, failures = [], []
    type_labels = {29: "Flow", 152: "SLA", 380: "EnvVarDef", 381: "EnvVarVal"}

    for comp in all_components:
        label = type_labels.get(comp["type"], str(comp["type"]))
        ok = add_solution_component(session, token, comp)
        if ok:
            print(f"  OK  [{label:<10}] {comp['name']}")
            successes.append(comp)
        else:
            failures.append(comp)

    # Step 5 — Verify
    print("\n[5] Verifying enrollment ...")
    enrolled = verify_enrollment(session, token)

    # ── Summary ───────────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Solution unique name : {SOLUTION_UNIQUE_NAME}")
    print(f"  Solution GUID        : {solution_id}")
    print(f"  Components enrolled  : {len(enrolled)}")
    print(f"  Successes            : {len(successes)}")
    print(f"  Failures             : {len(failures)}")

    if failures:
        print("\n  FAILED components:")
        for f in failures:
            label = type_labels.get(f["type"], str(f["type"]))
            print(f"    [{label}] {f['name']} ({f['id']})")

    print("\n  Final component list:")
    for c in enrolled:
        label = type_labels.get(c["componenttype"], str(c["componenttype"]))
        print(f"    [{label:<10}] {c['objectid']}")

    if failures:
        print("\n  Some components failed to enroll. Check errors above.")
        sys.exit(1)
    else:
        print("\n  All components enrolled successfully.")


if __name__ == "__main__":
    main()
