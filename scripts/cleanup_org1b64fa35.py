"""
cleanup_org1b64fa35.py — Remove all IMI artefacts from org1b64fa35 for a clean slate.

Deletes:
  1. ImmigrationScenarioAutomation (unmanaged solution)
  2. ImmigrationScenario (managed solution)
  3. Stray Default-layer items: 4 flows, SLAs (IMI*), routing rule + items, queues (IMI*), env var defs (imi_*)
"""
import sys, os, json
import urllib.request, urllib.error
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
from auth import get_token, get_plugin_headers, load_env

load_env()
DATAVERSE_URL = os.environ["DATAVERSE_URL"].rstrip("/")
API_BASE = f"{DATAVERSE_URL}/api/data/v9.2"


def _headers(token):
    h = get_plugin_headers("dv-metadata", token)
    h["Content-Type"] = "application/json; charset=utf-8"
    h["Accept"] = "application/json"
    h["OData-MaxVersion"] = "4.0"
    h["OData-Version"] = "4.0"
    return h


def _get(token, path):
    import requests
    r = requests.get(f"{API_BASE}/{path}", headers=_headers(token))
    r.raise_for_status()
    return r.json()


def _delete(token, path):
    import requests
    r = requests.delete(f"{API_BASE}/{path}", headers=_headers(token))
    if r.status_code == 204:
        return True
    raise RuntimeError(f"DELETE {path} -> HTTP {r.status_code}: {r.text[:300]}")


def _patch(token, path, payload):
    import requests
    r = requests.patch(f"{API_BASE}/{path}", headers=_headers(token), json=payload)
    if r.status_code in (200, 204):
        return True
    raise RuntimeError(f"PATCH {path} -> HTTP {r.status_code}: {r.text[:300]}")


def delete_solution(token, unique_name, label):
    data = _get(token, f"solutions?$filter=uniquename eq '{unique_name}'&$select=solutionid,uniquename,ismanaged")
    items = data.get("value", [])
    if not items:
        print(f"  [SKIP] {label} not found")
        return
    sol = items[0]
    sid = sol["solutionid"]
    managed = sol.get("ismanaged", False)
    print(f"  [DELETE] {label} ({sid}, managed={managed}) ...")
    _delete(token, f"solutions({sid})")
    print(f"  [OK] Deleted {label}")


def delete_matching(token, entity_set, id_field, name_field, filter_expr, label):
    data = _get(token, f"{entity_set}?$filter={filter_expr}&$select={id_field},{name_field}")
    items = data.get("value", [])
    if not items:
        print(f"  [SKIP] No {label} found")
        return
    for item in items:
        name = item.get(name_field, "?")
        eid = item[id_field]
        try:
            _delete(token, f"{entity_set}({eid})")
            print(f"  [DELETE] {label}: {name}")
        except RuntimeError as e:
            print(f"  [WARN] Could not delete {name}: {e}")


def deactivate_then_delete_routing_rules(token):
    data = _get(token, "routingrules?$select=routingruleid,name,statecode")
    items = [r for r in data.get("value", []) if "IMI" in r.get("name", "")]
    if not items:
        print("  [SKIP] No IMI routing rules found")
        return
    for rr in items:
        rid = rr["routingruleid"]
        name = rr["name"]
        # Delete items first
        sub = _get(token, f"routingruleitems?$filter=_routingruleid_value eq {rid}&$select=routingruleitemid,name")
        for item in sub.get("value", []):
            try:
                _delete(token, f"routingruleitems({item['routingruleitemid']})")
                print(f"  [DELETE] Rule item: {item['name']}")
            except RuntimeError as e:
                print(f"  [WARN] {e}")
        # Deactivate if active
        if rr["statecode"] == 1:
            try:
                _patch(token, f"routingrules({rid})", {"statecode": 0, "statuscode": 1})
            except RuntimeError:
                pass
        try:
            _delete(token, f"routingrules({rid})")
            print(f"  [DELETE] Routing rule set: {name}")
        except RuntimeError as e:
            print(f"  [WARN] {e}")


def deactivate_then_delete_flows(token):
    data = _get(token, "workflows?$filter=category eq 5&$select=workflowid,name,statecode")
    items = [f for f in data.get("value", []) if "IMI" in f.get("name", "")]
    if not items:
        print("  [SKIP] No IMI flows found")
        return
    for flow in items:
        fid = flow["workflowid"]
        name = flow["name"]
        # Deactivate first if active
        if flow["statecode"] == 1:
            try:
                _patch(token, f"workflows({fid})", {"statecode": 0, "statuscode": 1})
            except RuntimeError:
                pass
        try:
            _delete(token, f"workflows({fid})")
            print(f"  [DELETE] Flow: {name}")
        except RuntimeError as e:
            print(f"  [WARN] {e}")


def main():
    print("=" * 60)
    print("Cleanup org1b64fa35 — IMI artefacts")
    print("=" * 60)
    token = get_token()
    print(f"[OK] Token ({DATAVERSE_URL})\n")

    print("STEP 1: Delete ImmigrationScenarioAutomation (unmanaged) ...")
    delete_solution(token, "ImmigrationScenarioAutomation", "ImmigrationScenarioAutomation")

    print("\nSTEP 2a: Deactivate + delete IMI flows (must happen before managed solution delete) ...")
    deactivate_then_delete_flows(token)

    print("\nSTEP 2b: Delete ImmigrationScenario (managed) ...")
    delete_solution(token, "ImmigrationScenario", "ImmigrationScenario")

    print("\nSTEP 4: Delete IMI SLAs ...")
    delete_matching(token, "slas", "slaid", "name", "contains(name,'IMI')", "SLA")

    print("\nSTEP 5: Delete IMI routing rules ...")
    deactivate_then_delete_routing_rules(token)

    print("\nSTEP 6: Delete IMI queues ...")
    delete_matching(token, "queues", "queueid", "name", "startswith(name,'IMI')", "Queue")

    print("\nSTEP 7: Delete IMI env var definitions ...")
    delete_matching(token, "environmentvariabledefinitions", "environmentvariabledefinitionid",
                    "schemaname", "startswith(schemaname,'imi_')", "EnvVar")

    print("\n" + "=" * 60)
    print("Cleanup complete")
    print("=" * 60)


if __name__ == "__main__":
    main()
