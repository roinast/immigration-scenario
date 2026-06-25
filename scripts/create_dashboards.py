"""
create_dashboards.py — Create 2 system dashboards for ImmConnect:
  1. IMI - My Workload Dashboard  (Officer personal dashboard)
  2. IMI - Team Workload Dashboard (Manager team dashboard)

Steps:
  1. Create 4 chart visualizations (savedqueryvisualization) — idempotent
  2. Build FormXML for each dashboard
  3. POST systemform records — idempotent
  4. Add both to ImmigrationScenario solution via AddSolutionComponent
"""

import os
import sys
import json
import uuid
import urllib.request
import urllib.error
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth import get_token, get_plugin_headers, load_env

load_env()
ENV = os.environ["DATAVERSE_URL"].rstrip("/")
SOLUTION = "ImmigrationScenario"

token = get_token()
_BASE_HEADERS = get_plugin_headers("dv-metadata", token)
_BASE_HEADERS.update({
    "Content-Type": "application/json; charset=utf-8",
    "OData-MaxVersion": "4.0",
    "OData-Version": "4.0",
    "Accept": "application/json",
    "Prefer": "return=representation",
})
_SOL_HEADERS = {**_BASE_HEADERS, "MSCRM.SolutionName": SOLUTION}

# ── Pre-created view IDs (from create_case_views.py / create_views.py) ────────
VIEW_MY_ACTIVE    = "d741269e-3a6f-f111-ab0c-000d3a3827c9"
VIEW_ALL_TEAM     = "7b2672a4-3a6f-f111-ab0c-000d3a3827c9"
VIEW_UNASSIGNED   = "7e2672a4-3a6f-f111-ab0c-000d3a3827c9"
VIEW_ESCALATED    = "812672a4-3a6f-f111-ab0c-000d3a3827c9"
VIEW_SLA_WARNING  = "852672a4-3a6f-f111-ab0c-000d3a3827c9"
VIEW_DELEGATIONS  = "11f8ea97-3a6f-f111-ab0c-000d3a3827c9"
VIEW_ESCLOG       = "8bc713c2-3a6f-f111-ab0c-000d3a3827c9"

# D365 control classid used for both chart and list cells on dashboards
CHART_CLASSID = "{E7A81278-8635-4d9e-8D4D-59480B391C5B}"


# ── Low-level HTTP helpers ────────────────────────────────────────────────────

def api_get(path: str, params: dict = None) -> dict:
    url = f"{ENV}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=_BASE_HEADERS, method="GET")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode("utf-8"))


def api_post(path: str, body: dict, use_sol: bool = False) -> dict:
    h = _SOL_HEADERS if use_sol else _BASE_HEADERS
    req = urllib.request.Request(
        f"{ENV}{path}",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers=h,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return json.loads(raw.decode("utf-8")) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", errors="replace")
        print(f"  HTTP {e.code} on POST {path}:\n  {msg[:600]}", file=sys.stderr)
        raise


# ── GUID helpers ──────────────────────────────────────────────────────────────

def wrap_guid(g: str) -> str:
    """Ensure a GUID is wrapped in curly braces for D365 XML attributes/elements."""
    return "{" + str(g).strip("{} ").upper() + "}"


def new_guid() -> str:
    return wrap_guid(str(uuid.uuid4()))


# ── Chart visualization (savedqueryvisualization) ─────────────────────────────

def find_viz(name: str) -> dict | None:
    result = api_get("/api/data/v9.2/savedqueryvisualizations", {
        "$filter": f"name eq '{name}'",
        "$select": "savedqueryvisualizationid,name,datadescription,presentationdescription",
    })
    items = result.get("value", [])
    return items[0] if items else None


def ensure_viz(name: str, entity: str, data_desc: str, pres_desc: str) -> tuple:
    """Return (viz_id, data_desc, pres_desc), creating the chart if it doesn't exist."""
    existing = find_viz(name)
    if existing:
        vid = existing["savedqueryvisualizationid"]
        print(f"  SKIPPED (exists)  | {name} | {vid}", flush=True)
        return vid, existing.get("datadescription") or data_desc, existing.get("presentationdescription") or pres_desc
    result = api_post("/api/data/v9.2/savedqueryvisualizations", {
        "name": name,
        "primaryentitytypecode": entity,
        "datadescription": data_desc,
        "presentationdescription": pres_desc,
        "isdefault": False,
    }, use_sol=True)
    vid = result["savedqueryvisualizationid"]
    print(f"  OK Created        | {name} | {vid}", flush=True)
    return vid, data_desc, pres_desc


# ── Dashboard FormXML cell builders ──────────────────────────────────────────

def _control_params_chart(viz_id: str, view_id: str, entity: str) -> str:
    v_id = wrap_guid(viz_id)
    vw_id = wrap_guid(view_id)
    return (
        f'<TargetEntityType>{entity}</TargetEntityType>'
        f'<ChartGridMode>JustChart</ChartGridMode>'
        f'<EnableQuickFind>false</EnableQuickFind>'
        f'<EnableViewPicker>false</EnableViewPicker>'
        f'<EnableJumpBar>false</EnableJumpBar>'
        f'<RecordsPerPage>10</RecordsPerPage>'
        f'<HeaderColorCode>#F3F3F3</HeaderColorCode>'
        f'<ViewId>{vw_id}</ViewId>'
        f'<IsUserView>false</IsUserView>'
        f'<ViewIds />'
        f'<AutoExpand>Fixed</AutoExpand>'
        f'<VisualizationId>{v_id}</VisualizationId>'
        f'<IsUserChart>false</IsUserChart>'
        f'<EnableChartPicker>false</EnableChartPicker>'
        f'<RelationshipName />'
    )


def _control_params_list(view_id: str, entity: str) -> str:
    vw_id = wrap_guid(view_id)
    return (
        f'<TargetEntityType>{entity}</TargetEntityType>'
        f'<ChartGridMode>Grid</ChartGridMode>'
        f'<EnableQuickFind>true</EnableQuickFind>'
        f'<EnableViewPicker>false</EnableViewPicker>'
        f'<EnableJumpBar>true</EnableJumpBar>'
        f'<RecordsPerPage>5</RecordsPerPage>'
        f'<HeaderColorCode>#F3F3F3</HeaderColorCode>'
        f'<ViewId>{vw_id}</ViewId>'
        f'<IsUserView>false</IsUserView>'
        f'<ViewIds />'
        f'<AutoExpand>Fixed</AutoExpand>'
        f'<IsUserChart>false</IsUserChart>'
        f'<EnableChartPicker>false</EnableChartPicker>'
        f'<RelationshipName />'
    )


def _cell_xml(label: str, params_xml: str, rowspan: int = 6) -> str:
    """Build a <cell>…</cell> fragment with its control inside."""
    cell_id = new_guid()
    ctrl_id = "Component" + str(uuid.uuid4()).replace("-", "")[:8]
    ctrl_uid = new_guid()
    classid = "{E7A81278-8635-4d9e-8D4D-59480B391C5B}"
    return (
        f'<cell colspan="1" rowspan="{rowspan}" showlabel="true" id="{cell_id}" auto="false">'
        f'<labels><label description="{label}" languagecode="1033" /></labels>'
        f'<control id="{ctrl_id}" uniqueid="{ctrl_uid}" classid="{classid}" indicationOfSubgrid="true">'
        f'<parameters>{params_xml}</parameters>'
        f'</control>'
        f'</cell>'
    )


def chart_cell(label: str, viz_id: str, view_id: str, entity: str, rowspan: int = 6) -> str:
    return _cell_xml(label, _control_params_chart(viz_id, view_id, entity), rowspan)


def list_cell(label: str, view_id: str, entity: str, rowspan: int = 6) -> str:
    return _cell_xml(label, _control_params_list(view_id, entity), rowspan)


def build_formxml(rows: list, rowspan: int = 6) -> str:
    """
    Build complete D365 dashboard FormXML from row definitions.

    rows: list of lists of cell XML strings (one inner list per content row).
    rowspan: how many row units each cell occupies (rowspan-1 empty rows follow each content row).
    """
    tab_id = new_guid()
    section_id = new_guid()

    all_rows_xml = ""
    for cells in rows:
        # Content row with all cells side-by-side
        all_rows_xml += "<row>" + "".join(cells) + "</row>"
        # Filler rows needed because each cell has rowspan > 1
        for _ in range(rowspan - 1):
            all_rows_xml += "<row />"

    return (
        "<form>"
        "<tabs>"
        f'<tab showlabel="false" verticallayout="true" id="{tab_id}">'
        '<labels><label description="Tab" languagecode="1033" /></labels>'
        "<columns>"
        '<column width="100%">'
        "<sections>"
        f'<section showlabel="false" showbar="false" columns="111" id="{section_id}">'
        '<labels><label description="Section" languagecode="1033" /></labels>'
        f"<rows>{all_rows_xml}</rows>"
        "</section>"
        "</sections>"
        "</column>"
        "</columns>"
        "</tab>"
        "</tabs>"
        "</form>"
    )


# ── System dashboard (systemform type=0) ─────────────────────────────────────

def find_dashboard(name: str) -> str | None:
    result = api_get("/api/data/v9.2/systemforms", {
        "$filter": f"name eq '{name}' and type eq 0",
        "$select": "formid,name",
    })
    items = result.get("value", [])
    return items[0]["formid"] if items else None


def ensure_dashboard(name: str, description: str, formxml: str) -> str:
    existing = find_dashboard(name)
    if existing:
        print(f"  SKIPPED (exists)  | {name} | {existing}", flush=True)
        return existing
    result = api_post("/api/data/v9.2/systemforms", {
        "name": name,
        "description": description,
        "type": 0,
        "objecttypecode": "",
        "formxml": formxml,
    }, use_sol=True)
    fid = result["formid"]
    print(f"  OK Created        | {name} | {fid}", flush=True)
    return fid


def add_to_solution(component_id: str, component_type: int = 60) -> None:
    """Add a component to ImmigrationScenario. ComponentType 60 = SystemForm/Dashboard."""
    # Strip braces if present — AddSolutionComponent expects a bare GUID
    clean_id = component_id.strip("{} ")
    try:
        api_post("/api/data/v9.2/AddSolutionComponent", {
            "ComponentId": clean_id,
            "ComponentType": component_type,
            "SolutionUniqueName": SOLUTION,
            "AddRequiredComponents": False,
        })
        print(f"  Added to solution | {clean_id}", flush=True)
    except Exception as exc:
        print(f"  WARNING: Could not add {clean_id} to solution: {exc}", flush=True)


# ── Chart data/presentation XML definitions ───────────────────────────────────
#
# datadescription: <datadefinition> root with FetchXML aggregate + categorycollection.
# presentationdescription: <Chart> root (no wrapper element).
# {0} in font strings is a D365 runtime placeholder for the font family.

# Shared chart presentation base helpers
_PIE_PRES = (
    '<Chart Palette="BrightPastel">'
    '<Series><Series ChartType="Pie" IsValueShownAsLabel="True"'
    ' Font="{0}, 9.5px" LabelForeColor="59, 59, 59"'
    ' CustomProperties="PieLabelStyle=Outside, PieLineColor=Black, PieDrawingStyle=Default">'
    '<SmartLabelStyle Enabled="True" /><Points /></Series></Series>'
    '<ChartAreas><ChartArea BorderColor="White" BorderDashStyle="Solid">'
    '<AxisY LabelAutoFitMinFontSize="8" TitleForeColor="59, 59, 59"'
    ' TitleFont="{0}, 10.5px" LineColor="165, 172, 181">'
    '<MajorGrid LineColor="239, 242, 246" />'
    '<MajorTickMark LineColor="165, 172, 181" />'
    '<LabelStyle Font="{0}, 10.5px" ForeColor="59, 59, 59" /></AxisY>'
    '<AxisX LabelAutoFitMinFontSize="8" TitleForeColor="59, 59, 59"'
    ' TitleFont="{0}, 10.5px" LineColor="165, 172, 181">'
    '<MajorGrid Enabled="False" /><MajorTickMark Enabled="False" />'
    '<LabelStyle Font="{0}, 10.5px" ForeColor="59, 59, 59" /></AxisX>'
    '</ChartArea></ChartAreas>'
    '<Titles><Title Alignment="TopLeft" DockingOffset="-3"'
    ' Font="{0}, 13px" ForeColor="59, 59, 59" /></Titles>'
    '</Chart>'
)
_BAR_PRES = (
    '<Chart Palette="BrightPastel">'
    '<Series><Series ChartType="Bar" IsValueShownAsLabel="True"'
    ' Font="{0}, 9.5px" LabelForeColor="59, 59, 59"'
    ' CustomProperties="PointWidth=0.75, MaxPixelPointWidth=40">'
    '<SmartLabelStyle Enabled="True" /><Points /></Series></Series>'
    '<ChartAreas><ChartArea BorderColor="White" BorderDashStyle="Solid">'
    '<AxisY LabelAutoFitMinFontSize="8" TitleForeColor="59, 59, 59"'
    ' TitleFont="{0}, 10.5px" LineColor="165, 172, 181">'
    '<MajorGrid LineColor="239, 242, 246" />'
    '<MajorTickMark LineColor="165, 172, 181" />'
    '<LabelStyle Font="{0}, 10.5px" ForeColor="59, 59, 59" /></AxisY>'
    '<AxisX LabelAutoFitMinFontSize="8" TitleForeColor="59, 59, 59"'
    ' TitleFont="{0}, 10.5px" LineColor="165, 172, 181">'
    '<MajorGrid Enabled="False" /><MajorTickMark Enabled="False" />'
    '<LabelStyle Font="{0}, 10.5px" ForeColor="59, 59, 59" /></AxisX>'
    '</ChartArea></ChartAreas>'
    '<Titles><Title Alignment="TopLeft" DockingOffset="-3"'
    ' Font="{0}, 13px" ForeColor="59, 59, 59" /></Titles>'
    '</Chart>'
)

# Chart 1 — Pie: Cases by Status (incident grouped by statuscode, active only)
DATA_STATUS = (
    '<datadefinition>'
    '<fetchcollection>'
    '<fetch mapping="logical" aggregate="true">'
    '<entity name="incident">'
    '<attribute alias="agg_count" name="incidentid" aggregate="count" />'
    '<attribute groupby="true" alias="grp_statuscode" name="statuscode" />'
    '<filter type="and"><condition attribute="statecode" operator="eq" value="0" /></filter>'
    '</entity>'
    '</fetch>'
    '</fetchcollection>'
    '<categorycollection>'
    '<category><measurecollection><measure alias="agg_count" /></measurecollection></category>'
    '</categorycollection>'
    '</datadefinition>'
)
PRES_STATUS = _PIE_PRES

# Chart 2 — Bar: Case Type Breakdown (incident grouped by imi_casetype, active only)
DATA_CASETYPE = (
    '<datadefinition>'
    '<fetchcollection>'
    '<fetch mapping="logical" aggregate="true">'
    '<entity name="incident">'
    '<attribute alias="agg_count" name="incidentid" aggregate="count" />'
    '<attribute groupby="true" alias="grp_casetype" name="imi_casetype" />'
    '<filter type="and"><condition attribute="statecode" operator="eq" value="0" /></filter>'
    '</entity>'
    '</fetch>'
    '</fetchcollection>'
    '<categorycollection>'
    '<category><measurecollection><measure alias="agg_count" /></measurecollection></category>'
    '</categorycollection>'
    '</datadefinition>'
)
PRES_CASETYPE_BAR = _BAR_PRES

# Chart 3 — Bar: Team Caseload by Officer (incident grouped by ownerid, active only)
DATA_CASELOAD = (
    '<datadefinition>'
    '<fetchcollection>'
    '<fetch mapping="logical" aggregate="true" count="15">'
    '<entity name="incident">'
    '<order alias="agg_count" descending="true" />'
    '<attribute alias="agg_count" name="incidentid" aggregate="count" />'
    '<attribute groupby="true" alias="grp_owner" name="ownerid" />'
    '<filter type="and"><condition attribute="statecode" operator="eq" value="0" /></filter>'
    '</entity>'
    '</fetch>'
    '</fetchcollection>'
    '<categorycollection>'
    '<category><measurecollection><measure alias="agg_count" /></measurecollection></category>'
    '</categorycollection>'
    '</datadefinition>'
)
PRES_CASELOAD = _BAR_PRES

# Chart 4 — Pie: Case Type Distribution (team, same data as chart 2, pie presentation)
PRES_CASETYPE_PIE = _PIE_PRES


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

print("\n-- Step 1: Chart Visualizations -------------------------------------------------")

print("Creating IMI - Cases by Status (pie, incident/statuscode) ...")
viz_status_id, _, _ = ensure_viz(
    "IMI - Cases by Status", "incident", DATA_STATUS, PRES_STATUS
)

print("Creating IMI - My Case Type Breakdown (bar, incident/imi_casetype) ...")
viz_casetype_bar_id, _, _ = ensure_viz(
    "IMI - My Case Type Breakdown", "incident", DATA_CASETYPE, PRES_CASETYPE_BAR
)

print("Creating IMI - Team Caseload by Officer (bar, incident/ownerid) ...")
viz_caseload_id, _, _ = ensure_viz(
    "IMI - Team Caseload by Officer", "incident", DATA_CASELOAD, PRES_CASELOAD
)

print("Creating IMI - Team Case Type Distribution (pie, incident/imi_casetype) ...")
viz_casetype_pie_id, _, _ = ensure_viz(
    "IMI - Team Case Type Distribution", "incident", DATA_CASETYPE, PRES_CASETYPE_PIE
)

print("\n-- Step 2: Build FormXML --------------------------------------------------------")

# ── Dashboard 1: IMI - My Workload Dashboard (Officer, 3-col × 2-row) ────────
#
# Row 1: [Pie: Cases by Status] [List: SLA Warning Cases] [Bar: Case Type Breakdown]
# Row 2: [List: Active Delegations] [List: Unacknowledged Escalations] [List: Escalated Cases]

officer_row1 = [
    chart_cell(
        label="My Open Cases by Status",
        viz_id=viz_status_id,
        view_id=VIEW_MY_ACTIVE,
        entity="incident",
    ),
    list_cell(
        label="My SLA Warning Cases",
        view_id=VIEW_SLA_WARNING,
        entity="incident",
    ),
    chart_cell(
        label="My Case Type Breakdown",
        viz_id=viz_casetype_bar_id,
        view_id=VIEW_MY_ACTIVE,
        entity="incident",
    ),
]

officer_row2 = [
    list_cell(
        label="Active Delegations (Sent)",
        view_id=VIEW_DELEGATIONS,
        entity="imi_delegation",
    ),
    list_cell(
        label="Recent Escalations",
        view_id=VIEW_ESCLOG,
        entity="imi_escalationlog",
    ),
    list_cell(
        label="Escalated Cases (My Cases)",
        view_id=VIEW_ESCALATED,
        entity="incident",
    ),
]

officer_formxml = build_formxml([officer_row1, officer_row2])
print("  Officer dashboard FormXML built.", flush=True)

# ── Dashboard 2: IMI - Team Workload Dashboard (Manager, 3-col × 2-row) ──────
#
# Row 1: [Bar: Team Caseload by Officer] [List: Escalated Cases] [Pie: Case Type Distribution]
# Row 2: [List: Unacknowledged Escalations] [List: All Team Cases] [List: Unassigned Cases]

manager_row1 = [
    chart_cell(
        label="Team Caseload by Officer",
        viz_id=viz_caseload_id,
        view_id=VIEW_ALL_TEAM,
        entity="incident",
    ),
    list_cell(
        label="Overdue / Escalated Cases",
        view_id=VIEW_ESCALATED,
        entity="incident",
    ),
    chart_cell(
        label="Case Type Distribution (Team)",
        viz_id=viz_casetype_pie_id,
        view_id=VIEW_ALL_TEAM,
        entity="incident",
    ),
]

manager_row2 = [
    list_cell(
        label="Unacknowledged Escalations",
        view_id=VIEW_ESCLOG,
        entity="imi_escalationlog",
    ),
    list_cell(
        label="All Team Cases",
        view_id=VIEW_ALL_TEAM,
        entity="incident",
    ),
    list_cell(
        label="Unassigned Cases",
        view_id=VIEW_UNASSIGNED,
        entity="incident",
    ),
]

manager_formxml = build_formxml([manager_row1, manager_row2])
print("  Manager dashboard FormXML built.", flush=True)

print("\n-- Step 3: Create System Dashboards --------------------------------------------")

print("Creating IMI - My Workload Dashboard ...")
dash_officer_id = ensure_dashboard(
    name="IMI - My Workload Dashboard",
    description=(
        "Officer personal workload dashboard. "
        "Shows open cases by status, SLA warning cases, case type breakdown, "
        "active delegations, escalation log, and escalated cases."
    ),
    formxml=officer_formxml,
)

print("Creating IMI - Team Workload Dashboard ...")
dash_manager_id = ensure_dashboard(
    name="IMI - Team Workload Dashboard",
    description=(
        "Manager team workload dashboard. "
        "Shows team caseload by officer, escalated/overdue cases, case type distribution, "
        "unacknowledged escalations, all team cases, and unassigned cases."
    ),
    formxml=manager_formxml,
)

print("\n-- Step 4: Add to Solution ------------------------------------------------------")
# ComponentType 60 = SystemForm (covers dashboards)
add_to_solution(dash_officer_id, component_type=60)
add_to_solution(dash_manager_id, component_type=60)

print("\n-- Summary ----------------------------------------------------------------------")
print(f"  IMI - My Workload Dashboard   | formid: {dash_officer_id}")
print(f"  IMI - Team Workload Dashboard | formid: {dash_manager_id}")
print(f"  Chart: IMI - Cases by Status               | {viz_status_id}")
print(f"  Chart: IMI - My Case Type Breakdown        | {viz_casetype_bar_id}")
print(f"  Chart: IMI - Team Caseload by Officer      | {viz_caseload_id}")
print(f"  Chart: IMI - Team Case Type Distribution   | {viz_casetype_pie_id}")
print(f"  Solution: {SOLUTION}")
print("--------------------------------------------------------------------------------")
