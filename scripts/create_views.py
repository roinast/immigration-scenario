"""
create_views.py — Create two system views for ImmConnect:
  1. IMI - Active Delegations (imi_delegation)
  2. IMI - Unacknowledged Escalations (imi_escalationlog)

Uses raw Web API (the SDK does not support savedqueries).
MSCRM.SolutionName header adds each view to the ImmigrationScenario solution automatically.
"""

import os
import sys
import json
import urllib.request
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth import get_token, get_plugin_headers, load_env

load_env()
env = os.environ["DATAVERSE_URL"].rstrip("/")
token = get_token()

headers = get_plugin_headers("dv-metadata", token)
headers.update({
    "Content-Type": "application/json",
    "OData-MaxVersion": "4.0",
    "OData-Version": "4.0",
    "Accept": "application/json",
    "MSCRM.SolutionName": "ImmigrationScenario",
    "Prefer": "return=representation",
})


def post_view(body: dict) -> dict:
    req = urllib.request.Request(
        f"{env}/api/data/v9.2/savedqueries",
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            return result
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        print(f"HTTP {e.code}: {error_body}", file=sys.stderr)
        raise


# ──────────────────────────────────────────────────────────────────────────────
# View 1: IMI - Active Delegations
# ──────────────────────────────────────────────────────────────────────────────
fetch_delegation = """\
<fetch version="1.0" output-format="xml-platform" mapping="logical" no-lock="false">
  <entity name="imi_delegation">
    <attribute name="imi_name" />
    <attribute name="imi_caseid" />
    <attribute name="imi_delegatedfromuserid" />
    <attribute name="imi_delegatedtouserid" />
    <attribute name="imi_delegatedat" />
    <attribute name="imi_isactive" />
    <order attribute="imi_delegatedat" descending="true" />
    <filter type="and">
      <condition attribute="imi_isactive" operator="eq" value="1" />
    </filter>
  </entity>
</fetch>"""

layout_delegation = """\
<grid name="resultset" object="11407" jump="imi_name" select="1" icon="1" preview="1">
  <row name="result" id="imi_delegationid">
    <cell name="imi_name" width="200" />
    <cell name="imi_caseid" width="200" />
    <cell name="imi_delegatedfromuserid" width="180" />
    <cell name="imi_delegatedtouserid" width="180" />
    <cell name="imi_delegatedat" width="150" />
    <cell name="imi_isactive" width="80" />
  </row>
</grid>"""

view1_body = {
    "name": "IMI - Active Delegations",
    "returnedtypecode": "imi_delegation",
    "querytype": 0,
    "fetchxml": fetch_delegation,
    "layoutxml": layout_delegation,
    "isdefault": False,
    "isprivate": False,
    "isquickfindquery": False,
    "description": "Shows all currently active delegation records, sorted by delegation date (newest first).",
}

def check_existing_view(name, entity):
    """Return the savedqueryid if a view with this name already exists, else None."""
    import urllib.parse
    params = urllib.parse.urlencode({
        "$filter": f"name eq '{name}' and returnedtypecode eq '{entity}'",
        "$select": "savedqueryid,name",
    })
    url = f"{env}/api/data/v9.2/savedqueries?{params}"
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        items = data.get("value", [])
        return items[0]["savedqueryid"] if items else None


print("Creating View 1: IMI - Active Delegations ...", flush=True)
existing1 = check_existing_view("IMI - Active Delegations", "imi_delegation")
if existing1:
    view1_id = existing1
    print(f"  SKIPPED (already exists)  |  ID: {view1_id}", flush=True)
else:
    result1 = post_view(view1_body)
    view1_id = result1.get("savedqueryid", "<unknown>")
    print(f"  OK Created  |  Name: {result1.get('name')}  |  ID: {view1_id}", flush=True)


# ──────────────────────────────────────────────────────────────────────────────
# View 2: IMI - Unacknowledged Escalations
# ──────────────────────────────────────────────────────────────────────────────
fetch_escalation = """\
<fetch version="1.0" output-format="xml-platform" mapping="logical" no-lock="false">
  <entity name="imi_escalationlog">
    <attribute name="imi_name" />
    <attribute name="imi_caseid" />
    <attribute name="imi_escalatedat" />
    <attribute name="imi_escalatedtouserid" />
    <attribute name="imi_issupervisoracknowledged" />
    <attribute name="imi_acknowledgedat" />
    <order attribute="imi_escalatedat" descending="false" />
    <filter type="and">
      <condition attribute="imi_issupervisoracknowledged" operator="eq" value="0" />
    </filter>
  </entity>
</fetch>"""

layout_escalation = """\
<grid name="resultset" object="11393" jump="imi_name" select="1" icon="1" preview="1">
  <row name="result" id="imi_escalationlogid">
    <cell name="imi_name" width="200" />
    <cell name="imi_caseid" width="200" />
    <cell name="imi_escalatedat" width="150" />
    <cell name="imi_escalatedtouserid" width="180" />
    <cell name="imi_issupervisoracknowledged" width="80" />
    <cell name="imi_acknowledgedat" width="150" />
  </row>
</grid>"""

view2_body = {
    "name": "IMI - Unacknowledged Escalations",
    "returnedtypecode": "imi_escalationlog",
    "querytype": 0,
    "fetchxml": fetch_escalation,
    "layoutxml": layout_escalation,
    "isdefault": False,
    "isprivate": False,
    "isquickfindquery": False,
    "description": "Shows escalation records not yet acknowledged by a supervisor, sorted oldest first (most urgent).",
}

print("Creating View 2: IMI - Unacknowledged Escalations ...", flush=True)
existing2 = check_existing_view("IMI - Unacknowledged Escalations", "imi_escalationlog")
if existing2:
    view2_id = existing2
    print(f"  SKIPPED (already exists)  |  ID: {view2_id}", flush=True)
else:
    result2 = post_view(view2_body)
    view2_id = result2.get("savedqueryid", "<unknown>")
    print(f"  OK Created  |  Name: {result2.get('name')}  |  ID: {view2_id}", flush=True)


print("\n-- Summary ------------------------------------------------------------------")
print(f"  IMI - Active Delegations          | savedqueryid: {view1_id}")
print(f"  IMI - Unacknowledged Escalations  | savedqueryid: {view2_id}")
print("  Both views added to solution: ImmigrationScenario")
print("-----------------------------------------------------------------------------")
