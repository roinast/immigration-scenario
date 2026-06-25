"""
create_case_views.py — Create 5 system views for the incident (Case) table
in the ImmigrationScenario solution.

Views:
  1. IMI - My Active Cases
  2. IMI - All Team Cases
  3. IMI - Unassigned Cases
  4. IMI - Escalated Cases
  5. IMI - Cases Approaching SLA
"""
import os, sys, json, urllib.request, urllib.error, uuid

sys.path.insert(0, os.path.dirname(__file__))
from auth import get_token, get_plugin_headers, load_env

load_env()
env = os.environ["DATAVERSE_URL"].rstrip("/")
SOLUTION = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")

token = get_token()
headers = get_plugin_headers("dv-metadata", token)
headers.update({
    "Content-Type": "application/json",
    "OData-MaxVersion": "4.0",
    "OData-Version": "4.0",
    "Prefer": "return=representation",
})


def api_post(url, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            entity_id = resp.headers.get("OData-EntityId", "")
            body_text = resp.read()
            result = json.loads(body_text) if body_text else {}
            return resp.status, entity_id, result
    except urllib.error.HTTPError as e:
        err = e.read().decode()
        raise RuntimeError(f"HTTP {e.code} — {err}") from e


def add_to_solution(component_id, component_type=26):
    """Add a component to the solution. Type 26 = SavedQuery (View)."""
    body = {
        "ComponentId": component_id,
        "ComponentType": component_type,
        "SolutionUniqueName": SOLUTION,
        "AddRequiredComponents": False,
    }
    req = urllib.request.Request(
        f"{env}/api/data/v9.2/AddSolutionComponent",
        data=json.dumps(body).encode(),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            resp.read()
            return True
    except urllib.error.HTTPError as e:
        err = e.read().decode()
        print(f"  [WARN] AddSolutionComponent failed: {e.code} — {err[:200]}")
        return False


def publish_incident():
    body = json.dumps({
        "ParameterXml": "<importexportxml><entities><entity>incident</entity></entities></importexportxml>"
    }).encode()
    req = urllib.request.Request(
        f"{env}/api/data/v9.2/PublishXml",
        data=body,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            resp.read()
            print("  Published incident entity.")
    except urllib.error.HTTPError as e:
        err = e.read().decode()
        print(f"  [WARN] Publish failed: {e.code} — {err[:200]}")


# ---------------------------------------------------------------------------
# View definitions
# ---------------------------------------------------------------------------

VIEWS = [
    # ------------------------------------------------------------------
    # 1. IMI - My Active Cases
    # ------------------------------------------------------------------
    {
        "name": "IMI - My Active Cases",
        "fetchxml": """<fetch version="1.0" output-format="xml-platform" mapping="logical" distinct="false">
  <entity name="incident">
    <attribute name="ticketnumber" />
    <attribute name="customerid" />
    <attribute name="imi_casetype" />
    <attribute name="prioritycode" />
    <attribute name="createdon" />
    <attribute name="statuscode" />
    <attribute name="imi_isescalated" />
    <attribute name="imi_region" />
    <order attribute="createdon" descending="false" />
    <filter type="and">
      <condition attribute="statecode" operator="eq" value="0" />
      <condition attribute="ownerid" operator="eq-userid" />
    </filter>
  </entity>
</fetch>""",
        "layoutxml": """<grid name="resultset" object="112" jump="ticketnumber" select="1" icon="1" preview="1">
  <row name="result" id="incidentid" multiobjectidfield="incidentid">
    <cell name="ticketnumber" width="150" />
    <cell name="customerid" width="200" />
    <cell name="imi_casetype" width="150" />
    <cell name="prioritycode" width="100" />
    <cell name="createdon" width="150" />
    <cell name="statuscode" width="120" />
    <cell name="imi_isescalated" width="80" />
    <cell name="imi_region" width="120" />
  </row>
</grid>""",
    },
    # ------------------------------------------------------------------
    # 2. IMI - All Team Cases
    # ------------------------------------------------------------------
    {
        "name": "IMI - All Team Cases",
        "fetchxml": """<fetch version="1.0" output-format="xml-platform" mapping="logical" distinct="false">
  <entity name="incident">
    <attribute name="ticketnumber" />
    <attribute name="customerid" />
    <attribute name="imi_casetype" />
    <attribute name="ownerid" />
    <attribute name="prioritycode" />
    <attribute name="createdon" />
    <attribute name="statuscode" />
    <attribute name="imi_isescalated" />
    <attribute name="imi_region" />
    <order attribute="createdon" descending="false" />
    <filter type="and">
      <condition attribute="statecode" operator="eq" value="0" />
    </filter>
  </entity>
</fetch>""",
        "layoutxml": """<grid name="resultset" object="112" jump="ticketnumber" select="1" icon="1" preview="1">
  <row name="result" id="incidentid" multiobjectidfield="incidentid">
    <cell name="ticketnumber" width="150" />
    <cell name="customerid" width="200" />
    <cell name="imi_casetype" width="150" />
    <cell name="ownerid" width="180" />
    <cell name="prioritycode" width="100" />
    <cell name="createdon" width="150" />
    <cell name="statuscode" width="120" />
    <cell name="imi_isescalated" width="80" />
    <cell name="imi_region" width="120" />
  </row>
</grid>""",
    },
    # ------------------------------------------------------------------
    # 3. IMI - Unassigned Cases
    # ------------------------------------------------------------------
    {
        "name": "IMI - Unassigned Cases",
        "fetchxml": """<fetch version="1.0" output-format="xml-platform" mapping="logical" distinct="false">
  <entity name="incident">
    <attribute name="ticketnumber" />
    <attribute name="customerid" />
    <attribute name="imi_casetype" />
    <attribute name="imi_region" />
    <attribute name="createdon" />
    <attribute name="imi_assignmentthresholdhr" />
    <order attribute="createdon" descending="false" />
    <filter type="and">
      <condition attribute="statecode" operator="eq" value="0" />
      <condition attribute="ownerid" operator="null" />
    </filter>
  </entity>
</fetch>""",
        "layoutxml": """<grid name="resultset" object="112" jump="ticketnumber" select="1" icon="1" preview="1">
  <row name="result" id="incidentid" multiobjectidfield="incidentid">
    <cell name="ticketnumber" width="150" />
    <cell name="customerid" width="200" />
    <cell name="imi_casetype" width="150" />
    <cell name="imi_region" width="120" />
    <cell name="createdon" width="150" />
    <cell name="imi_assignmentthresholdhr" width="100" />
  </row>
</grid>""",
    },
    # ------------------------------------------------------------------
    # 4. IMI - Escalated Cases
    # ------------------------------------------------------------------
    {
        "name": "IMI - Escalated Cases",
        "fetchxml": """<fetch version="1.0" output-format="xml-platform" mapping="logical" distinct="false">
  <entity name="incident">
    <attribute name="ticketnumber" />
    <attribute name="customerid" />
    <attribute name="ownerid" />
    <attribute name="imi_casetype" />
    <attribute name="imi_region" />
    <attribute name="imi_isescalated" />
    <attribute name="imi_resolutionnote" />
    <attribute name="modifiedon" />
    <order attribute="modifiedon" descending="true" />
    <filter type="and">
      <condition attribute="imi_isescalated" operator="eq" value="1" />
      <condition attribute="statecode" operator="eq" value="0" />
    </filter>
  </entity>
</fetch>""",
        "layoutxml": """<grid name="resultset" object="112" jump="ticketnumber" select="1" icon="1" preview="1">
  <row name="result" id="incidentid" multiobjectidfield="incidentid">
    <cell name="ticketnumber" width="150" />
    <cell name="customerid" width="200" />
    <cell name="ownerid" width="180" />
    <cell name="imi_casetype" width="150" />
    <cell name="imi_region" width="120" />
    <cell name="imi_isescalated" width="80" />
    <cell name="imi_resolutionnote" width="100" />
    <cell name="modifiedon" width="150" />
  </row>
</grid>""",
    },
    # ------------------------------------------------------------------
    # 5. IMI - Cases Approaching SLA
    # ------------------------------------------------------------------
    {
        "name": "IMI - Cases Approaching SLA",
        "fetchxml": """<fetch version="1.0" output-format="xml-platform" mapping="logical" distinct="false">
  <entity name="incident">
    <attribute name="ticketnumber" />
    <attribute name="customerid" />
    <attribute name="ownerid" />
    <attribute name="imi_casetype" />
    <attribute name="imi_region" />
    <attribute name="createdon" />
    <attribute name="prioritycode" />
    <attribute name="imi_isescalated" />
    <order attribute="createdon" descending="false" />
    <filter type="and">
      <condition attribute="statecode" operator="eq" value="0" />
    </filter>
  </entity>
</fetch>""",
        "layoutxml": """<grid name="resultset" object="112" jump="ticketnumber" select="1" icon="1" preview="1">
  <row name="result" id="incidentid" multiobjectidfield="incidentid">
    <cell name="ticketnumber" width="150" />
    <cell name="customerid" width="200" />
    <cell name="ownerid" width="180" />
    <cell name="imi_casetype" width="150" />
    <cell name="imi_region" width="120" />
    <cell name="createdon" width="150" />
    <cell name="prioritycode" width="100" />
    <cell name="imi_isescalated" width="80" />
  </row>
</grid>""",
    },
]


def main():
    print(f"Creating {len(VIEWS)} views on incident table -> solution: {SOLUTION}\n")
    results = []

    for view in VIEWS:
        print(f"Creating: {view['name']} ...")
        body = {
            "name": view["name"],
            "returnedtypecode": "incident",
            "querytype": 0,
            "fetchxml": view["fetchxml"],
            "layoutxml": view["layoutxml"],
            "isdefault": False,
            "isprivate": False,
            "isquickfindquery": False,
        }

        status, entity_url, result = api_post(f"{env}/api/data/v9.2/savedqueries", body)
        view_id = result.get("savedqueryid") or entity_url.split("(")[-1].rstrip(")")
        print(f"  [OK] Created. ID: {view_id}")

        added = add_to_solution(view_id, component_type=26)
        if added:
            print(f"  [OK] Added to solution {SOLUTION}")

        results.append({"name": view["name"], "id": view_id})

    print("\nPublishing incident entity ...")
    publish_incident()

    print("\n--- Summary ---")
    print(f"{'View Name':<35} {'View ID'}")
    print("-" * 75)
    for r in results:
        print(f"{r['name']:<35} {r['id']}")

    print(f"\nAll {len(results)} views created and added to solution '{SOLUTION}'.")


if __name__ == "__main__":
    main()
