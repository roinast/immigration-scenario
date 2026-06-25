"""
create_app.py -- Create the ImmConnect model-driven app for the Immigration Bureau.

Steps performed:
  0. Ensure app icon webresource exists
  1. Ensure ImmConnect sitemap exists (pre-create before the app)
  2. Clean up any ghost appmodule records for imi_ImmConnect
  3. Create the appmodule (ImmConnect / imi_ImmConnect)
  4. Immediately bind the sitemap to the app via AddAppComponents
  5. Call PublishXml to transition the app from draft (componentstate=1) to published (0)
  6. Add view and form components via AddAppComponents
  7. Associate security roles with the app via N:N $ref
  8. Add the app module to the ImmigrationScenario solution

Key findings:
  - Apps are created in componentstate=1 (draft); the standard /appmodules endpoint
    only returns componentstate=0 (published) records.
  - PublishXml transitions the app to componentstate=0, making it accessible.
  - PublishXml fails if the app has no sitemap, so bind the sitemap BEFORE publishing.
  - Do NOT use MSCRM.SolutionName header on appmodule POST.
  - Do NOT use Prefer: return=representation on appmodule POST.

Reference:
  docs/FDD.md  Â§ 4 -- functional areas & personas
  docs/TDD.md  Â§ 5 -- security roles & GUIDs
               Â§ 6 -- views & dashboards
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from auth import get_plugin_headers, get_token, load_env

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------

load_env()
ENV = os.environ["DATAVERSE_URL"].rstrip("/")
SOLUTION = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")

token = get_token()
_base_headers = get_plugin_headers("dv-metadata", token)
_base_headers.update(
    {
        "Content-Type": "application/json",
        "OData-MaxVersion": "4.0",
        "OData-Version": "4.0",
        "Accept": "application/json",
    }
)

# ---------------------------------------------------------------------------
# Known GUIDs (all already deployed to the solution)
# ---------------------------------------------------------------------------

VIEW_IDS = {
    "IMI - My Active Cases":            "d741269e-3a6f-f111-ab0c-000d3a3827c9",
    "IMI - All Team Cases":             "7b2672a4-3a6f-f111-ab0c-000d3a3827c9",
    "IMI - Unassigned Cases":           "7e2672a4-3a6f-f111-ab0c-000d3a3827c9",
    "IMI - Escalated Cases":            "812672a4-3a6f-f111-ab0c-000d3a3827c9",
    "IMI - Cases Approaching SLA":      "852672a4-3a6f-f111-ab0c-000d3a3827c9",
    "IMI - Active Delegations":         "11f8ea97-3a6f-f111-ab0c-000d3a3827c9",
    "IMI - Unacknowledged Escalations": "8bc713c2-3a6f-f111-ab0c-000d3a3827c9",
}

FORM_IDS = {
    "ImmConnect Case Form (incident)":  "58d54201-406f-f111-ab0c-000d3a3827c9",
    "Delegation Form (imi_delegation)": "3874773f-3b6f-f111-ab0c-000d3a3827c9",
    "Escalation Log Form":              "4fc6ac02-3f6f-f111-ab0c-000d3a3827c9",
}

ROLE_IDS = {
    "Immigration Officer":    "f659a3fb-1d6f-f111-ab0c-000d3a3827c9",
    "Team Lead / Supervisor": "89782058-1e6f-f111-ab0c-000d3a3827c9",
}

# Default system app-module icon (already in org; avoids creating a custom webresource)
_SYSTEM_ICON_WR_ID = "953b9fac-1e5e-e611-80d6-00155ded156f"

# ---------------------------------------------------------------------------
# Sitemap XML  (4 areas: My Work Â· Team Management Â· KPI Reports Â· Admin)
# ---------------------------------------------------------------------------
# "Delegations & Escalations" uses &amp; because this string is embedded
# inside an XML attribute value.
SITEMAP_XML = """\
<SiteMap>
  <Area Id="imi_area_mywork" Title="My Work" ShowGroups="true">
    <Group Id="imi_group_cases" Title="Cases">
      <SubArea Id="imi_sub_myactivecases"   Entity="incident"        Title="My Active Cases"          />
      <SubArea Id="imi_sub_unassignedcases" Entity="incident"        Title="Unassigned Cases"         />
      <SubArea Id="imi_sub_approachingsla"  Entity="incident"        Title="Cases Approaching SLA"    />
    </Group>
    <Group Id="imi_group_delegations" Title="My Delegations">
      <SubArea Id="imi_sub_mydelegations"    Entity="imi_delegation"  Title="My Delegations"           />
      <SubArea Id="imi_sub_escalated_off"    Entity="incident"        Title="Escalated Cases"          />
    </Group>
  </Area>

  <Area Id="imi_area_team" Title="Team Management" ShowGroups="true">
    <Group Id="imi_group_teamcases" Title="Team Cases">
      <SubArea Id="imi_sub_allteamcases"      Entity="incident"          Title="All Team Cases"             />
      <SubArea Id="imi_sub_unassigned_team"   Entity="incident"          Title="Unassigned Cases"           />
      <SubArea Id="imi_sub_escalated_team"    Entity="incident"          Title="Escalated Cases"            />
      <SubArea Id="imi_sub_approachingsla_tm" Entity="incident"          Title="Cases Approaching SLA"      />
    </Group>
    <Group Id="imi_group_delegesc" Title="Delegations &amp; Escalations">
      <SubArea Id="imi_sub_delegations_team"  Entity="imi_delegation"    Title="Delegations"                />
      <SubArea Id="imi_sub_escalationlogs"    Entity="imi_escalationlog" Title="Escalation Logs"            />
    </Group>
  </Area>

  <Area Id="imi_area_kpi" Title="KPI Reports" ShowGroups="true">
    <Group Id="imi_group_dashboards" Title="Dashboards">
      <SubArea Id="imi_sub_officer_dash"  Entity="incident" Title="Officer Dashboard"  />
      <SubArea Id="imi_sub_manager_dash"  Entity="incident" Title="Manager Dashboard"  />
    </Group>
    <Group Id="imi_group_reports" Title="Reports">
      <SubArea Id="imi_sub_allcases_rpt"  Entity="incident" Title="All Cases"          />
    </Group>
  </Area>

  <Area Id="imi_area_admin" Title="Admin" ShowGroups="true">
    <Group Id="imi_group_officers" Title="Officer Management">
      <SubArea Id="imi_sub_officers" Entity="systemuser" Title="Officers" />
    </Group>
    <Group Id="imi_group_config" Title="Configuration">
      <SubArea Id="imi_sub_queues" Entity="queue" Title="Queues"     />
      <SubArea Id="imi_sub_sla"    Entity="sla"   Title="SLA Rules"  />
    </Group>
  </Area>
</SiteMap>"""

# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------


def _call(method, url, body=None, extra_headers=None, headers_override=None):
    """Raw HTTP call.  Returns (status_int, response_dict, odata_entity_id)."""
    if headers_override is not None:
        hdrs = dict(headers_override)
    else:
        hdrs = dict(_base_headers)
        if extra_headers:
            hdrs.update(extra_headers)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            result = json.loads(raw) if raw.strip() else {}
            return resp.status, result, resp.headers.get("OData-EntityId", "")
    except urllib.error.HTTPError as exc:
        err = exc.read().decode()
        return exc.code, {"_error": err}, ""


def _post(url, body, extra_headers=None, headers_override=None):
    return _call("POST", url, body, extra_headers, headers_override)


def _patch(url, body, extra_headers=None):
    return _call("PATCH", url, body, extra_headers)


def _get(url):
    return _call("GET", url)


def _delete(url):
    return _call("DELETE", url)


def _guid_from_entity_id(entity_id: str) -> str:
    """Extract bare GUID from OData-EntityId like '.../appmodules(guid)'."""
    if entity_id and "(" in entity_id:
        return entity_id.rsplit("(", 1)[-1].rstrip(")")
    return entity_id



# ---------------------------------------------------------------------------
# Step 0 -- Ensure sitemap exists (must exist before app is created)
# ---------------------------------------------------------------------------


def ensure_sitemap() -> str:
    """Return the sitemapid for ImmConnect, creating it if necessary."""
    print("\n-- Step 0: Ensure ImmConnect sitemap exists ----------------------")

    qs = urllib.parse.urlencode({
        "$filter": "sitemapname eq 'imi_ImmConnect_SiteMap'",
        "$select": "sitemapid,sitemapname",
        "$top": "1",
    })
    status, result, _ = _get(f"{ENV}/api/data/v9.2/sitemaps?{qs}")
    if status == 200 and result.get("value"):
        sm_id = result["value"][0]["sitemapid"]
        print(f"  [OK] Existing sitemap: {sm_id}")
        # Update it with the latest XML
        ps, _, _ = _patch(f"{ENV}/api/data/v9.2/sitemaps({sm_id})", {"sitemapxml": SITEMAP_XML})
        if ps in (200, 201, 204):
            print("  [OK] Sitemap XML updated")
        else:
            print(f"  [WARN] Could not update sitemap XML: HTTP {ps}")
        return sm_id

    print("  No ImmConnect sitemap found -- creating one ...")
    body = {
        "sitemapname": "imi_ImmConnect_SiteMap",
        "sitemapnameunique": "imi_ImmConnect_SiteMap",
        "sitemapxml": SITEMAP_XML,
        "isappaware": True,
    }
    status, result, entity_id = _post(f"{ENV}/api/data/v9.2/sitemaps", body)
    if status in (200, 201, 204):
        sm_id = result.get("sitemapid") or _guid_from_entity_id(entity_id)
        print(f"  [OK] Sitemap created: {sm_id}")
        return sm_id

    raise RuntimeError(
        f"Failed to create sitemap: HTTP {status} -- "
        f"{result.get('_error', str(result))[:300]}"
    )


# ---------------------------------------------------------------------------
# Step 1 -- Clean ghost appmodule records, then create / retrieve the app
# ---------------------------------------------------------------------------


def _clean_ghost_apps():
    """Delete draft (componentstate=1) appmodule records for imi_ImmConnect."""
    print("  Scanning for ghost appmodule records ...")
    qs = urllib.parse.urlencode({"$filter": "componenttype eq 80", "$select": "objectid,solutionid"})
    status, result, _ = _get(f"{ENV}/api/data/v9.2/solutioncomponents?{qs}")
    if status != 200:
        print(f"  [WARN] Could not scan solution components: HTTP {status}")
        return

    for sc in result.get("value", []):
        oid = sc.get("objectid", "")
        if not oid:
            continue
        # Check if this appmodule ID is inaccessible (ghost = draft state)
        gs, gr, _ = _get(f"{ENV}/api/data/v9.2/appmodules({oid})?%24select=uniquename")
        if gs == 404:
            print(f"  Ghost found: {oid} -- deleting ...")
            ds, _, _ = _delete(f"{ENV}/api/data/v9.2/appmodules({oid})")
            if ds in (200, 204):
                print(f"  [OK] Ghost {oid} deleted")
            else:
                print(f"  [WARN] Could not delete ghost {oid}: HTTP {ds}")
        elif gs == 200 and gr.get("uniquename") == "imi_ImmConnect":
            print(f"  [OK] App already exists and accessible: {oid}")


def create_app() -> str:
    print("\n-- Step 1: Create appmodule --------------------------------------")

    # Check if a published app already exists
    qs = urllib.parse.urlencode({
        "$filter": "uniquename eq 'imi_ImmConnect'",
        "$select": "appmoduleid,uniquename",
    })
    status, result, _ = _get(f"{ENV}/api/data/v9.2/appmodules?{qs}")
    if status == 200 and result.get("value"):
        app_id = result["value"][0]["appmoduleid"]
        print(f"  [OK] App already published -- appmoduleid: {app_id}")
        return app_id

    _clean_ghost_apps()

    body = {
        "name": "ImmConnect",
        "uniquename": "imi_ImmConnect",
        "description": "ImmConnect Workload Management Module -- Immigration Bureau",
        "clienttype": 4,       # Unified Interface
        "formfactor": 1,       # Desktop
        "navigationtype": 0,
        "isdefault": False,
        # Use the system default app-module icon â€” avoids creating a custom webresource
        "webresourceid": _SYSTEM_ICON_WR_ID,
    }
    status, result, entity_id = _post(f"{ENV}/api/data/v9.2/appmodules", body)

    if status in (200, 201):
        app_id = result.get("appmoduleid") or _guid_from_entity_id(entity_id)
        print(f"  [OK] App created -- appmoduleid: {app_id}")
        return app_id

    if status == 204:
        app_id = _guid_from_entity_id(entity_id)
        print(f"  [OK] App created (204) -- appmoduleid: {app_id}")
        return app_id

    if status == 409 or (status >= 400 and "duplicate" in str(result).lower()):
        print("  App already exists -- fetching ...")
        qs2 = urllib.parse.urlencode({
            "$filter": "uniquename eq 'imi_ImmConnect'",
            "$select": "appmoduleid",
        })
        s2, r2, _ = _get(f"{ENV}/api/data/v9.2/appmodules?{qs2}")
        if s2 == 200 and r2.get("value"):
            return r2["value"][0]["appmoduleid"]

    # D365 may return 400 with the new record's GUID in the error message
    err_txt = result.get("_error", str(result))
    m = re.search(
        r"Id\s*=\s*([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})",
        err_txt, re.I,
    )
    if m:
        app_id = m.group(1)
        print(f"  [WARN] POST HTTP {status} -- ID extracted from error: {app_id}")
        return app_id

    raise RuntimeError(
        f"Failed to create appmodule: HTTP {status} -- {err_txt[:300]}"
    )


# ---------------------------------------------------------------------------
# Step 2 -- Bind sitemap + publish (transitions app to componentstate=0)
# ---------------------------------------------------------------------------


def bind_sitemap_and_publish(app_id: str, sitemap_id: str):
    print("\n-- Step 2: Bind sitemap to app -----------------------------------")
    comp_body = {
        "AppId": app_id,
        "Components": [{"@odata.type": "Microsoft.Dynamics.CRM.sitemap", "sitemapid": sitemap_id}],
    }
    status, result, _ = _post(f"{ENV}/api/data/v9.2/AddAppComponents", comp_body)
    if status in (200, 201, 204):
        print("  [OK] Sitemap bound to app")
    else:
        print(f"  [WARN] Sitemap bind returned HTTP {status}: {result.get('_error', str(result))[:200]}")

    print("\n-- Step 3: Publish app (componentstate 1 -> 0) -------------------")
    xml = f"<importexportxml><appmodules><appmodule>{app_id}</appmodule></appmodules></importexportxml>"
    status, result, _ = _post(f"{ENV}/api/data/v9.2/PublishXml", {"ParameterXml": xml})
    if status in (200, 201, 204):
        print("  [OK] App published")
    else:
        print(f"  [WARN] PublishXml returned HTTP {status}: {result.get('_error', str(result))[:300]}")

    # Verify the app is now accessible
    for attempt in range(1, 4):
        time.sleep(2)
        s, r, _ = _get(f"{ENV}/api/data/v9.2/appmodules({app_id})?%24select=uniquename,componentstate,statuscode")
        if s == 200:
            print(f"  [OK] App accessible: uniquename={r.get('uniquename')} "
                  f"componentstate={r.get('componentstate')} statuscode={r.get('statuscode')}")
            return
        print(f"  App not yet accessible (attempt {attempt}/3): HTTP {s}")

    raise RuntimeError(
        f"App {app_id} still not accessible after publish + 3 retries. "
        "Check the app in Power Apps maker portal."
    )


# ---------------------------------------------------------------------------
# Step 4 -- Add views and forms as app components
# ---------------------------------------------------------------------------


def add_app_components(app_id: str):
    print("\n-- Step 4: Add views and forms -----------------------------------")

    view_components = [
        {"@odata.type": "Microsoft.Dynamics.CRM.savedquery", "savedqueryid": vid}
        for vid in VIEW_IDS.values()
    ]
    form_components = [
        {"@odata.type": "Microsoft.Dynamics.CRM.systemform", "formid": fid}
        for fid in FORM_IDS.values()
    ]

    all_components = view_components + form_components
    status, result, _ = _post(
        f"{ENV}/api/data/v9.2/AddAppComponents",
        {"AppId": app_id, "Components": all_components},
    )
    if status in (200, 201, 204):
        print(f"  [OK] {len(view_components)} views + {len(form_components)} forms added")
        return

    print(f"  [WARN] Batch add failed (HTTP {status}): {result.get('_error', str(result))[:200]}")
    print("  Retrying views-only ...")
    s2, r2, _ = _post(
        f"{ENV}/api/data/v9.2/AddAppComponents",
        {"AppId": app_id, "Components": view_components},
    )
    if s2 in (200, 201, 204):
        print(f"  [OK] Views added ({len(view_components)})")
    else:
        print(f"  [ERROR] Views retry failed: HTTP {s2} -- {r2.get('_error', str(r2))[:200]}")


# ---------------------------------------------------------------------------
# Step 5 -- Associate security roles
# ---------------------------------------------------------------------------


def assign_security_roles(app_id: str):
    print("\n-- Step 5: Assign security roles ---------------------------------")
    for role_name, role_id in ROLE_IDS.items():
        ref_url = f"{ENV}/api/data/v9.2/appmodules({app_id})/appmoduleroles_association/$ref"
        ref_body = {"@odata.id": f"{ENV}/api/data/v9.2/roles({role_id})"}
        status, result, _ = _post(ref_url, ref_body)
        if status in (200, 201, 204):
            print(f"  [OK] Role '{role_name}' associated")
        else:
            print(f"  [WARN] Could not assign '{role_name}': HTTP {status} -- "
                  f"{result.get('_error', str(result))[:150]}")


# ---------------------------------------------------------------------------
# Step 6 -- Add app to solution
# ---------------------------------------------------------------------------


def add_to_solution(app_id: str):
    print(f"\n-- Step 6: Add app to solution '{SOLUTION}' ----------------------")
    body = {
        "ComponentId": app_id,
        "ComponentType": 80,
        "SolutionUniqueName": SOLUTION,
        "AddRequiredComponents": False,
    }
    status, result, _ = _post(f"{ENV}/api/data/v9.2/AddSolutionComponent", body)
    if status in (200, 201, 204):
        print(f"  [OK] App added to solution '{SOLUTION}'")
    else:
        print(f"  [WARN] AddSolutionComponent HTTP {status}: "
              f"{result.get('_error', str(result))[:300]}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main():
    print("=" * 60)
    print("  ImmConnect -- Model-Driven App Creation")
    print("=" * 60)

    sitemap_id = ensure_sitemap()
    app_id = create_app()
    bind_sitemap_and_publish(app_id, sitemap_id)
    add_app_components(app_id)
    assign_security_roles(app_id)
    add_to_solution(app_id)

    print("\n" + "=" * 60)
    print("  ImmConnect app creation complete")
    print("=" * 60)
    print(f"  App Module ID : {app_id}")
    print(f"  Sitemap ID    : {sitemap_id}")
    print(f"  Solution      : {SOLUTION}")
    print(f"  App URL       : {ENV}/main.aspx?appid={app_id}")
    print("=" * 60)

    return app_id


if __name__ == "__main__":
    main()

