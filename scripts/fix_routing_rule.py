"""
fix_routing_rule.py — Fix IMI - Case Intake Routing rule set in org1b64fa35.

The rule set was previously created with rule items referencing queue GUIDs
from ccenter.crm.dynamics.com. This script:
  1. Deletes the stale rule items
  2. Activates the (now-empty) rule set
  3. Recreates rule items with the correct org1b64fa35 queue GUIDs
"""

import json, os, sys
import urllib.request, urllib.error, urllib.parse
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
from auth import get_token, get_plugin_headers, load_env

load_env()
DATAVERSE_URL = os.environ["DATAVERSE_URL"].rstrip("/")
API_BASE = f"{DATAVERSE_URL}/api/data/v9.2"

# Known GUIDs in org1b64fa35
RULE_SET_ID       = "63e2d5f1-eb6f-f111-ab0c-002248094847"
QUEUE_NEW_CASES   = "f52794ad-0570-f111-ab0d-6045bd0a8c1b"
QUEUE_URGENT      = "fc2794ad-0570-f111-ab0d-6045bd0a8c1b"

_URGENT_CONDITION_XML = (
    "<fetch><entity name=\"incident\">"
    "<filter type=\"and\">"
    "<condition attribute=\"imi_casetype\" operator=\"eq\" value=\"100000006\" />"
    "</filter></entity></fetch>"
)


def _headers(token):
    h = get_plugin_headers("dv-metadata", token)
    h["Content-Type"] = "application/json; charset=utf-8"
    h["Accept"] = "application/json"
    h["OData-MaxVersion"] = "4.0"
    h["OData-Version"] = "4.0"
    return h


def api_get(token, path):
    # Use requests to handle URL encoding properly
    import requests as req_lib
    url = f"{API_BASE}/{path}"
    r = req_lib.get(url, headers=_headers(token))
    r.raise_for_status()
    return r.json()


def api_post(token, path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"{API_BASE}/{path}", data=data, headers=_headers(token), method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            entity_id = r.headers.get("OData-EntityId", "")
            raw = r.read()
            body = json.loads(raw) if raw else None
            return r.status, entity_id, body
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"POST {path} -> HTTP {e.code}: {e.read().decode()}") from e


def api_patch(token, path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"{API_BASE}/{path}", data=data, headers=_headers(token), method="PATCH")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"PATCH {path} -> HTTP {e.code}: {e.read().decode()}") from e


def api_delete(token, path):
    req = urllib.request.Request(f"{API_BASE}/{path}", headers=_headers(token), method="DELETE")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"DELETE {path} -> HTTP {e.code}: {e.read().decode()}") from e


def extract_guid(entity_id_header, id_field, body):
    if entity_id_header:
        s = entity_id_header.rfind("(") + 1
        e = entity_id_header.rfind(")")
        if 0 < s < e:
            return entity_id_header[s:e]
    if body and id_field in body:
        return body[id_field]
    return None


def main():
    print("=" * 60)
    print("Fix IMI - Case Intake Routing Rule Set")
    print("=" * 60)
    token = get_token()
    print(f"[OK] Token acquired ({DATAVERSE_URL})\n")

    # Step 1 — Deactivate rule set if active (needed to allow item deletion)
    print("STEP 1: Checking rule set status ...")
    rrs_data = api_get(token, f"routingrules({RULE_SET_ID})?$select=name,statecode")
    print(f"  Rule set: {rrs_data['name']} | statecode={rrs_data['statecode']}")
    if rrs_data["statecode"] == 1:
        print("  Deactivating to allow item deletion ...")
        api_patch(token, f"routingrules({RULE_SET_ID})", {"statecode": 0, "statuscode": 1})
        print("  [OK] Deactivated")
    else:
        print("  Already Draft — no deactivation needed")

    # Step 2 — Delete existing rule items
    print("\nSTEP 2: Deleting stale rule items ...")
    result = api_get(token, f"routingruleitems?$select=routingruleitemid,name&$filter=_routingruleid_value eq {RULE_SET_ID}")
    items = result.get("value", [])
    if not items:
        print("  No existing items found")
    for item in items:
        api_delete(token, f"routingruleitems({item['routingruleitemid']})")
        print(f"  [DELETE] {item['name']} ({item['routingruleitemid']})")

    # Step 3 — Activate the (now-empty) rule set
    print("\nSTEP 3: Activating empty rule set ...")
    try:
        api_patch(token, f"routingrules({RULE_SET_ID})", {"statecode": 1, "statuscode": 2})
        print("  [OK] Rule set activated")
    except RuntimeError as e:
        print(f"  [FAIL] {e}")
        return

    # Step 4 — Create new rule items with correct org1b64fa35 queue GUIDs
    print("\nSTEP 4: Creating new rule items ...")
    rule_items = [
        {
            "name": "Route Urgent Cases to IMI - Urgent Cases Queue",
            "routingruleid@odata.bind": f"/routingrules({RULE_SET_ID})",
            "sequencenumber": 1,
            "routedqueueid@odata.bind": f"/queues({QUEUE_URGENT})",
            "conditionxml": _URGENT_CONDITION_XML,
        },
        {
            "name": "Route All Cases to IMI - New Cases Queue",
            "routingruleid@odata.bind": f"/routingrules({RULE_SET_ID})",
            "sequencenumber": 2,
            "routedqueueid@odata.bind": f"/queues({QUEUE_NEW_CASES})",
            "conditionxml": "",
        },
    ]
    for item in rule_items:
        try:
            status, eid, body = api_post(token, "routingruleitems", item)
            item_id = extract_guid(eid, "routingruleitemid", body)
            print(f"  [CREATE] {item['name']} -> {item_id}")
        except RuntimeError as e:
            print(f"  [FAIL] {item['name']}: {e}")

    # Step 5 — Verify
    print("\nSTEP 5: Verifying ...")
    rrs_check = api_get(token, f"routingrules({RULE_SET_ID})?$select=name,statecode,statuscode")
    items_check = api_get(token, f"routingruleitems?$select=name,routingruleitemid&$filter=_routingruleid_value eq {RULE_SET_ID}")
    state = "Active" if rrs_check["statecode"] == 1 else "Draft"
    print(f"  Rule set status : {state}")
    print(f"  Rule items      : {len(items_check.get('value', []))}")
    for i in items_check.get("value", []):
        print(f"    - {i['name']}")

    print("\n" + "=" * 60)
    if rrs_check["statecode"] == 1 and len(items_check.get("value", [])) == 2:
        print("SUCCESS — IMI - Case Intake Routing is Active with 2 rule items")
    else:
        print("WARNING — Check output above for errors")
    print("=" * 60)


if __name__ == "__main__":
    main()
