"""
create_queues_routing.py - Idempotent setup of IMI queues and routing rules.

Creates (or reuses if already present):
  - 4 queues: IMI - New Cases, IMI - Urgent Cases, IMI - Escalated Cases, IMI - Unassigned Cases
  - 1 routing rule set: IMI - Case Intake Routing  (bound to incident / Case)
  - 2 routing rule items under that set
  - Activates the routing rule set

Auth: scripts/auth.py -> get_token() + get_plugin_headers("dv-metadata", token)

IMPORTANT — Entity endpoint discovery (2026-06):
  The Classic Routing Rule Set entity is accessed via ``routingrules`` (NOT ``routingrulesets``).
  - Entity logical name : routingrule       (DisplayName: "Routing Rule Set")
  - Entity set name     : routingrules
  - Items entity        : routingruleitem   (EntitySetName: routingruleitems)
  - Items bind field    : routingruleid@odata.bind  (NOT routingrulesetid@odata.bind)
  - conditionxml format : full FetchXML fragment wrapped in <fetch><entity>
  - Activation          : PATCH routingrules({id}) statecode=1, statuscode=2
                          Must activate BEFORE adding items (activating an empty rule set
                          succeeds; then items can be added to the active set).
"""

import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

# ---------------------------------------------------------------------------
# Bootstrap: resolve repo root so this script works from any cwd
# ---------------------------------------------------------------------------
SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT   = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from auth import get_token, get_plugin_headers, load_env

load_env()

DATAVERSE_URL   = os.environ["DATAVERSE_URL"].rstrip("/")
SOLUTION_NAME   = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")
API_BASE        = f"{DATAVERSE_URL}/api/data/v9.2"

# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def _headers(token, extra=None):
    h = get_plugin_headers("dv-metadata", token)
    h["Content-Type"]  = "application/json; charset=utf-8"
    h["Accept"]        = "application/json"
    h["OData-MaxVersion"] = "4.0"
    h["OData-Version"]    = "4.0"
    if extra:
        h.update(extra)
    return h


def api_get(token, path, *, params=""):
    import urllib.parse
    url = f"{API_BASE}/{path}"
    if params:
        # Split on '&' to preserve OData operators, encode each segment safely
        def _encode_segment(seg):
            if "=" in seg:
                key, _, val = seg.partition("=")
                return key + "=" + urllib.parse.quote(val, safe="$(),._'*-+:@/")
            return seg
        encoded = "&".join(_encode_segment(s) for s in params.split("&"))
        url += ("&" if "?" in url else "?") + encoded
    req = urllib.request.Request(url, headers=_headers(token), method="GET")
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GET {path} -> HTTP {e.code}: {body}") from e


def api_post(token, path, payload, *, return_header="OData-EntityId", prefer_repr=False):
    """POST and return (status_code, entity_id_or_none, body_or_none)."""
    url = f"{API_BASE}/{path}"
    data = json.dumps(payload).encode("utf-8")
    hdrs = _headers(token)
    if prefer_repr:
        hdrs["Prefer"] = "return=representation"
    req = urllib.request.Request(url, data=data, headers=hdrs, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            entity_id = resp.headers.get(return_header, "")
            raw = resp.read()
            body = json.loads(raw) if raw else None
            return resp.status, entity_id, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"POST {path} -> HTTP {e.code}: {body}") from e


def api_patch(token, path, payload):
    url = f"{API_BASE}/{path}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=_headers(token), method="PATCH")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"PATCH {path} -> HTTP {e.code}: {body}") from e


def extract_id_from_odata(entity_id_header, fallback_id_field, body):
    """Extract GUID from OData-EntityId header or response body."""
    if entity_id_header:
        # Format: https://.../queues(<guid>)
        start = entity_id_header.rfind("(") + 1
        end   = entity_id_header.rfind(")")
        if 0 < start < end:
            return entity_id_header[start:end]
    if body and fallback_id_field in body:
        return body[fallback_id_field]
    return None


def add_to_solution(token, component_id, component_type, label="component"):
    """Try to add a component to the solution; returns (success, message)."""
    payload = {
        "ComponentId": component_id,
        "ComponentType": component_type,
        "SolutionUniqueName": SOLUTION_NAME,
        "AddRequiredComponents": False,
    }
    try:
        status, _, _ = api_post(token, "AddSolutionComponent", payload)
        return True, f"HTTP {status}"
    except RuntimeError as e:
        return False, str(e)


# ---------------------------------------------------------------------------
# Queue helpers
# ---------------------------------------------------------------------------
QUEUES = [
    {
        "name": "IMI - New Cases",
        "description": "Intake queue for all newly received cases. Monitored by the Auto-Assignment Engine.",
        "queuetypecode": 1,
        "statuscode": 1,
    },
    {
        "name": "IMI - Urgent Cases",
        "description": "Fast-track queue for Urgent case type. Processed with priority by the Auto-Assignment Engine.",
        "queuetypecode": 1,
        "statuscode": 1,
    },
    {
        "name": "IMI - Escalated Cases",
        "description": "Holds escalated cases awaiting Team Lead / Supervisor action. Populated by the SLA Breach flow.",
        "queuetypecode": 1,
        "statuscode": 1,
    },
    {
        "name": "IMI - Unassigned Cases",
        "description": "Overflow queue for cases where auto-assignment failed. Requires Team Lead manual assignment.",
        "queuetypecode": 1,
        "statuscode": 1,
    },
]

ROUTING_RULE_SET_NAME = "IMI - Case Intake Routing"


def get_existing_queues(token):
    """Return {name: queueid} for all IMI queues that already exist."""
    result = api_get(
        token,
        "queues",
        params="$select=queueid,name&$filter=startswith(name,'IMI - ')",
    )
    return {q["name"]: q["queueid"] for q in result.get("value", [])}


def create_queue(token, queue_def):
    status, entity_id, body = api_post(token, "queues", queue_def, prefer_repr=True)
    return extract_id_from_odata(entity_id, "queueid", body)


def ensure_queues(token):
    """Create missing queues and return {name: queueid} for all 4."""
    existing = get_existing_queues(token)
    queue_ids = {}
    for q in QUEUES:
        name = q["name"]
        if name in existing:
            print(f"  [SKIP] Queue already exists: {name} ({existing[name]})")
            queue_ids[name] = existing[name]
        else:
            qid = create_queue(token, q)
            print(f"  [CREATE] Queue: {name} -> {qid}")
            # Queues are data records, not metadata components - AddSolutionComponent
            # may reject them; log result but don't fail.
            ok, msg = add_to_solution(token, qid, 19, label="queue")
            if ok:
                print(f"           Added to solution (ComponentType=19)")
            else:
                print(f"           [NOTE] Could not add queue to solution (queues are data records, not metadata): {msg}")
            queue_ids[name] = qid
    return queue_ids


# ---------------------------------------------------------------------------
# Routing rule set helpers
# ---------------------------------------------------------------------------
# NOTE: Classic Routing Rule Sets use the `routingrules` entity set (not
# `routingrulesets` which returns 404). Rule items bind to the rule set via
# the `routingruleid` navigation property (not `routingrulesetid`).
# Activation requires PATCHing statecode=1 on an empty rule set BEFORE
# adding rule items — adding items to an already-active set also works.

ROUTING_RULE_SET_NAME = "IMI - Case Intake Routing"

# FetchXML conditionxml for the Urgent case type rule item.
# The server transforms this into an internal <and><condition> format.
_URGENT_CONDITION_XML = (
    "<fetch>"
    "<entity name=\"incident\">"
    "<filter type=\"and\">"
    "<condition attribute=\"imi_casetype\" operator=\"eq\" value=\"100000006\" />"
    "</filter>"
    "</entity>"
    "</fetch>"
)


def get_existing_routing_rule_set(token):
    """Return the routing rule set record if it exists, or None.
    Returns None also if the routingrules entity itself is unavailable (404).
    """
    try:
        result = api_get(
            token,
            "routingrules",
            params=f"$select=routingruleid,name,statecode&$filter=name eq '{ROUTING_RULE_SET_NAME}'",
        )
        items = result.get("value", [])
        return items[0] if items else None
    except RuntimeError as e:
        if "404" in str(e) or "not found" in str(e).lower():
            return "ENTITY_NOT_FOUND"
        raise


def create_routing_rule_set(token):
    payload = {
        "name": ROUTING_RULE_SET_NAME,
        "description": (
            "Routes newly created cases to IMI queues. "
            "Urgent cases -> IMI - Urgent Cases; all others -> IMI - New Cases."
        ),
        "msdyn_entitylogicalname": "incident",
    }
    status, entity_id, body = api_post(token, "routingrules", payload, prefer_repr=True)
    return extract_id_from_odata(entity_id, "routingruleid", body)


def activate_routing_rule_set(token, rule_set_id):
    """PATCH statecode=1 (Active). Works reliably when the rule set has no items.
    Call this BEFORE creating rule items, then add items to the active set."""
    try:
        code = api_patch(token, f"routingrules({rule_set_id})", {"statecode": 1, "statuscode": 2})
        return True, f"PATCH returned HTTP {code}"
    except RuntimeError as patch_err:
        return False, f"PATCH activation failed: {patch_err}"


def get_rule_items(token, rule_set_id):
    try:
        result = api_get(
            token,
            "routingruleitems",
            params=f"$select=routingruleitemid,name&$filter=_routingruleid_value eq {rule_set_id}",
        )
        return result.get("value", [])
    except RuntimeError as e:
        if "404" in str(e) or "not found" in str(e).lower():
            return []
        raise


def create_rule_items(token, rule_set_id, queue_ids):
    """Create the 2 routing rule items under the given rule set.

    Items can be added to an already-active rule set (activation happens before
    item creation to avoid the conditionxml validation on activation).
    """
    urgent_qid    = queue_ids["IMI - Urgent Cases"]
    new_cases_qid = queue_ids["IMI - New Cases"]

    items = [
        {
            "name": "Route Urgent Cases to IMI - Urgent Cases Queue",
            "routingruleid@odata.bind": f"/routingrules({rule_set_id})",
            "sequencenumber": 1,
            "routedqueueid@odata.bind": f"/queues({urgent_qid})",
            "conditionxml": _URGENT_CONDITION_XML,
        },
        {
            "name": "Route All Cases to IMI - New Cases Queue",
            "routingruleid@odata.bind": f"/routingrules({rule_set_id})",
            "sequencenumber": 2,
            "routedqueueid@odata.bind": f"/queues({new_cases_qid})",
            "conditionxml": "",
        },
    ]

    results = []
    for item in items:
        try:
            status, entity_id, body = api_post(token, "routingruleitems", item, prefer_repr=True)
            item_id = extract_id_from_odata(entity_id, "routingruleitemid", body)
            print(f"  [CREATE] Rule item: {item['name']} -> {item_id}")
            results.append({"name": item["name"], "id": item_id})
        except RuntimeError as e:
            print(f"  [FAIL] Rule item '{item['name']}': {e}")
            results.append({"name": item["name"], "id": None, "error": str(e)})
    return results


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 64)
    print("ImmConnect - Queue & Routing Rule Setup")
    print("=" * 64)

    token = get_token()
    print(f"[OK] Token acquired ({DATAVERSE_URL})\n")

    # ── Step 1: Queues ────────────────────────────────────────────────────
    print("STEP 1: Ensuring queues ...")
    queue_ids = ensure_queues(token)
    print()

    # ── Step 2: Routing rule set ──────────────────────────────────────────
    # Entity: routingrule  |  Endpoint: routingrules  |  NOT routingrulesets
    print("STEP 2: Ensuring routing rule set ...")
    existing_rrs  = get_existing_routing_rule_set(token)
    rule_set_id   = None
    newly_created = False
    rrs_unavailable = False

    if existing_rrs == "ENTITY_NOT_FOUND":
        rrs_unavailable = True
        print("  [NOTE] 'routingrules' entity returned 404 — unexpected in this environment.")
        print("         -> Skipping routing rule set and rule item creation.")
    elif existing_rrs:
        rule_set_id = existing_rrs["routingruleid"]
        print(f"  [SKIP] Rule set already exists: {ROUTING_RULE_SET_NAME} ({rule_set_id}, "
              f"statecode={existing_rrs.get('statecode')})")
    else:
        try:
            rule_set_id = create_routing_rule_set(token)
            print(f"  [CREATE] Rule set: {ROUTING_RULE_SET_NAME} -> {rule_set_id}")
            newly_created = True
        except RuntimeError as e:
            rrs_unavailable = True
            print(f"  [FAIL] Could not create routing rule set: {e}")
    print()

    # ── Step 3: Activate BEFORE adding items ─────────────────────────────
    # Activation of an empty rule set succeeds. Items added afterwards are
    # accepted by an already-active rule set without re-activation.
    print("STEP 3: Activating routing rule set ...")
    activated, act_msg = False, "N/A - routing rule set not available"
    if rrs_unavailable or rule_set_id is None:
        print("  [SKIP] No routing rule set to activate.")
    else:
        current = get_existing_routing_rule_set(token)
        if isinstance(current, dict) and current.get("statecode") == 1:
            print("  [SKIP] Already active (statecode=1).")
            activated, act_msg = True, "Already active"
        elif newly_created:
            activated, act_msg = activate_routing_rule_set(token, rule_set_id)
            label = "[OK] Activated" if activated else "[FAIL] Activation failed"
            print(f"  {label}: {act_msg}")
        else:
            # Pre-existing rule set in Draft — try to activate
            activated, act_msg = activate_routing_rule_set(token, rule_set_id)
            label = "[OK] Activated" if activated else "[WARN] Could not activate"
            print(f"  {label}: {act_msg}")
    print()

    # ── Step 4: Rule items ────────────────────────────────────────────────
    print("STEP 4: Ensuring routing rule items ...")
    rule_items = []
    if rrs_unavailable or rule_set_id is None:
        print("  [SKIP] No routing rule set available; skipping rule item creation.")
    else:
        existing_items = get_rule_items(token, rule_set_id)
        if existing_items and not newly_created:
            print(f"  [SKIP] Rule set already has {len(existing_items)} item(s); skipping creation.")
            rule_items = existing_items
        else:
            rule_items = create_rule_items(token, rule_set_id, queue_ids)
    print()

    # ── Summary ───────────────────────────────────────────────────────────
    print("=" * 64)
    print("SUMMARY")
    print("=" * 64)
    print("\nQueues:")
    for name, qid in queue_ids.items():
        print(f"  {name:<35} {qid}")

    print(f"\nRouting Rule Set:")
    if rule_set_id:
        print(f"  {ROUTING_RULE_SET_NAME:<35} {rule_set_id}")
    else:
        print(f"  {ROUTING_RULE_SET_NAME:<35} NOT CREATED (routingrules entity unavailable)")

    print(f"\nRouting Rule Items:")
    if rule_items:
        for item in rule_items:
            item_name = item.get("name", "-")
            item_id   = item.get("id") or item.get("routingruleitemid", "-")
            print(f"  {item_name:<50} {item_id}")
    else:
        print(f"  No rule items created (routing rule set unavailable)")

    print(f"\nActivation status  : {'Active' if activated else 'FAILED'} - {act_msg}")
    print()


if __name__ == "__main__":
    main()
