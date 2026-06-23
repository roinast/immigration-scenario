#!/usr/bin/env python3
"""
create_case_form.py
Create the ImmConnect Case Form (Main form) on the incident table,
along with supporting views for the delegation and escalation subgrids,
and add everything to the ImmigrationScenario solution.

Usage:
    cd "C:/Users/roina.bastos/Projects/Immigration Scenario"
    python scripts/create_case_form.py
"""

import os, sys, json, uuid, re, urllib.request, urllib.error, urllib.parse

sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from auth import get_token, get_plugin_headers, load_env

load_env()
env      = os.environ["DATAVERSE_URL"].rstrip("/")
solution = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")
token    = get_token()

h = get_plugin_headers("dv-metadata", token)
h.update({
    "Content-Type":    "application/json",
    "OData-MaxVersion": "4.0",
    "OData-Version":    "4.0",
    "Accept":           "application/json",
})


# ── Helpers ───────────────────────────────────────────────────────────────────

def G():
    """New GUID in {XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX} format."""
    return "{" + str(uuid.uuid4()).upper() + "}"


def api_get(path):
    # Split path and query, encode spaces in the query string
    if "?" in path:
        base, qs = path.split("?", 1)
        url = f"{env}/api/data/v9.2/{base}?{urllib.parse.quote(qs, safe='=&$,')}"
    else:
        url = f"{env}/api/data/v9.2/{path}"
    req = urllib.request.Request(
        url,
        headers={k: v for k, v in h.items() if k != "Content-Type"},
        method="GET",
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def api_post(path, body):
    req = urllib.request.Request(
        f"{env}/api/data/v9.2/{path}",
        data=json.dumps(body).encode(),
        headers=h,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.headers.get("OData-EntityId", ""), r.read()
    except urllib.error.HTTPError as e:
        print(f"  HTTP {e.code}: {e.read().decode()[:600]}")
        raise


def add_to_solution(component_id, component_type):
    try:
        api_post("AddSolutionComponent", {
            "ComponentId":          component_id,
            "ComponentType":        component_type,
            "SolutionUniqueName":   solution,
            "AddRequiredComponents": False,
        })
        print(f"    Added to solution (type={component_type}).")
    except Exception as ex:
        print(f"    Warning — could not add to solution: {ex}")


# ── Step 1: Create views for delegation and escalation subgrids ───────────────

def create_view_if_missing(name, entity, fetchxml, layoutxml, querytype=0):
    """Create a saved query only if one with this name doesn't already exist."""
    try:
        existing = api_get(
            f"savedqueries?$filter=returnedtypecode eq '{entity}'"
            f" and name eq '{name}'&$select=savedqueryid,name&$top=1"
        )
        if existing.get("value"):
            vid = existing["value"][0]["savedqueryid"]
            print(f"  View '{name}' already exists ({vid}).")
            return vid
    except Exception:
        pass

    print(f"  Creating view '{name}'...")
    body = {
        "name":              name,
        "returnedtypecode":  entity,
        "querytype":         querytype,
        "fetchxml":          fetchxml,
        "layoutxml":         layoutxml,
        "isdefault":         False,
        "isprivate":         False,
        "isquickfindquery":  False,
    }
    loc, _ = api_post("savedqueries", body)
    m = re.search(r"savedqueries\(([^)]+)\)", loc)
    vid = m.group(1) if m else None
    print(f"    Created. GUID: {vid}")
    if vid:
        add_to_solution(vid, 26)   # 26 = SavedQuery (View)
    return vid


print("=" * 60)
print("ImmConnect Case Form — Setup Script")
print("=" * 60)
print()

# ── Delegation view ───────────────────────────────────────────────────────────
print("Step 1a: Delegation subgrid view")
del_fetch = """<fetch version="1.0" output-format="xml-platform" mapping="logical">
  <entity name="imi_delegation">
    <attribute name="imi_name" />
    <attribute name="imi_delegatedfromuserid" />
    <attribute name="imi_delegatedtouserid" />
    <attribute name="imi_delegatedat" />
    <attribute name="imi_isactive" />
    <order attribute="imi_delegatedat" descending="true" />
    <filter type="and">
      <condition attribute="statecode" operator="eq" value="0" />
    </filter>
  </entity>
</fetch>"""

del_layout = """<grid name="resultset" object="11407" jump="imi_name" select="1" icon="1" preview="1">
  <row name="result" id="imi_delegationid">
    <cell name="imi_name"                 width="200" />
    <cell name="imi_delegatedfromuserid"  width="160" />
    <cell name="imi_delegatedtouserid"    width="160" />
    <cell name="imi_delegatedat"          width="140" />
    <cell name="imi_isactive"             width="100" />
  </row>
</grid>"""

del_view_id = create_view_if_missing(
    "ImmConnect Delegation List", "imi_delegation", del_fetch, del_layout
)

# ── Escalation log view ───────────────────────────────────────────────────────
print("Step 1b: Escalation Log subgrid view")
esc_fetch = """<fetch version="1.0" output-format="xml-platform" mapping="logical">
  <entity name="imi_escalationlog">
    <attribute name="imi_name" />
    <attribute name="imi_escalatedat" />
    <attribute name="imi_escalatedtouserid" />
    <attribute name="imi_issupervisoracknowledged" />
    <attribute name="imi_acknowledgedat" />
    <order attribute="imi_escalatedat" descending="true" />
    <filter type="and">
      <condition attribute="statecode" operator="eq" value="0" />
    </filter>
  </entity>
</fetch>"""

esc_layout = """<grid name="resultset" object="11393" jump="imi_name" select="1" icon="1" preview="1">
  <row name="result" id="imi_escalationlogid">
    <cell name="imi_name"                      width="200" />
    <cell name="imi_escalatedat"               width="140" />
    <cell name="imi_escalatedtouserid"         width="160" />
    <cell name="imi_issupervisoracknowledged"  width="140" />
    <cell name="imi_acknowledgedat"            width="140" />
  </row>
</grid>"""

esc_view_id = create_view_if_missing(
    "ImmConnect Escalation Log List", "imi_escalationlog", esc_fetch, esc_layout
)

# ── Get OOB annotation view as fallback for Notes subgrid ────────────────────
print("Step 1c: Notes (annotation) subgrid view")
try:
    ann_data = api_get(
        "savedqueries?$filter=returnedtypecode eq 'annotation' and querytype eq 0"
        "&$select=savedqueryid,name&$top=1"
    )
    ann_rows = ann_data.get("value", [])
    ann_view_id = ann_rows[0]["savedqueryid"] if ann_rows else None
    if ann_view_id:
        print(f"  Using OOB annotation view: '{ann_rows[0]['name']}'")
except Exception:
    ann_view_id = None

# Wrap view IDs in braces for use in form XML
def brace(vid):
    if not vid:
        return "{00000000-0000-0000-0000-000000000000}"
    v = vid.upper().strip("{}")
    return "{" + v + "}"

DEL_VIEW = brace(del_view_id)
ESC_VIEW = brace(esc_view_id)
ANN_VIEW = brace(ann_view_id)

print(f"\n  DEL_VIEW = {DEL_VIEW}")
print(f"  ESC_VIEW = {ESC_VIEW}")
print(f"  ANN_VIEW = {ANN_VIEW}")


# ── Step 2: Check for existing form ──────────────────────────────────────────
print("\nStep 2: Checking for existing ImmConnect Case Form...")
existing_check = api_get(
    "systemforms?$filter=objecttypecode eq 'incident' and type eq 2"
    " and name eq 'ImmConnect Case Form'&$select=formid,name"
)
if existing_check.get("value"):
    existing_fid = existing_check["value"][0]["formid"]
    print(f"  Form already exists (formid={existing_fid}).")
    print("  Delete it first if you want to recreate it. Exiting.")
    sys.exit(0)
print("  No existing form — proceeding to create.")


# ── Step 3: Build form XML ────────────────────────────────────────────────────
print("\nStep 3: Building form XML...")

# ── Control classids ──
TEXT   = "{4273EDBD-AC1D-40d3-9FB2-095C621B552D}"
MEMO   = "{E0DECE4B-6FC8-4a8f-A065-082708572369}"
CHOICE = "{3EF39988-22BB-4f0b-BBBE-64B5A3748AEE}"
LOOKUP = "{270BD3DB-D9AF-4782-9025-509E298DEC0A}"
DTIME  = "{5B773807-9FB2-42db-97C3-7A91EFF8ADFF}"
INTFLD = "{C6D124CA-7EDA-4a60-AEA9-7FB8D318B68F}"
TOGGLE = "{67FAC785-CD58-4f9f-ABB3-4B7DDC6ED5ED}"
SGRID  = "{E7A81278-8635-4d9e-8D4D-59480B391C5B}"
TLINE  = "{F3D68EAB-6BCC-4cdd-A8F5-92D9DC9B4AA8}"


# ── XML builder helpers ───────────────────────────────────────────────────────

def ctrl(cid, cls, field, disabled="false"):
    """Minimal valid <control> element (no uniqueid needed for standard controls)."""
    return f'<control id="{cid}" classid="{cls}" datafieldname="{field}" disabled="{disabled}" />'


def cell(cid, label, ctrl_xml, colspan=1, rowspan=1, showlabel="true"):
    """Build a validated <cell> with all required attributes."""
    return (
        f'<cell id="{cid}" showlabel="{showlabel}" locklevel="0"'
        f' labelid="{G()}" colspan="{colspan}" rowspan="{rowspan}">'
        f'<labels><label description="{label}" languagecode="1033" /></labels>'
        f'{ctrl_xml}</cell>'
    )


def section(sid, name, title, rows_xml, columns="1", showlabel="true"):
    """Build a validated <section>."""
    return (
        f'<section name="{name}" showlabel="{showlabel}" labelwidth="115" showbar="false"'
        f' id="{sid}" IsUserDefined="1" locklevel="0" celllabelposition="Top"'
        f' labelid="{G()}" columns="{columns}">'
        f'<labels><label description="{title}" languagecode="1033" /></labels>'
        f'<rows>{rows_xml}</rows>'
        f'</section>'
    )


def sgrid_ctrl(cid, entity, rel, view, uid):
    """Subgrid control with parameters."""
    return (
        f'<control id="{cid}" classid="{SGRID}" disabled="false" uniqueid="{uid}">'
        f'<parameters>'
        f'<TargetEntityType>{entity}</TargetEntityType>'
        f'<RelationshipName>{rel}</RelationshipName>'
        f'<ViewId>{view}</ViewId>'
        f'<ViewIds>{view}</ViewIds>'
        f'<EnableViewPicker>true</EnableViewPicker>'
        f'</parameters></control>'
    )


# ── Build the form XML ────────────────────────────────────────────────────────

# Persistent GUIDs (all generated once before the f-string)
FORM_ID  = G()
ANCESTOR = G()

# Tab IDs & labelids
T1_ID, T1_LBL = G(), G()
T2_ID, T2_LBL = G(), G()
T3_ID, T3_LBL = G(), G()

# Header / Footer IDs
HDR_ID = G()
FTR_ID = G()

# Header cell IDs
HC1, HC2 = G(), G()

# Subgrid unique-IDs (needed for controlDescription / PCF pairing)
U_DEL  = G()
U_ESC  = G()
U_NOTE = G()
U_TL   = G()

# ── Tab 1 sections
S1 = G(); S2 = G(); S3 = G(); S_TL = G()

# ── Tab 1 / section 1 cell IDs
C_TITLE, C_CASEID, C_CLIENT, C_CASETYPE = G(), G(), G(), G()

# ── Tab 1 / section 2 cell IDs
C_PRIO, C_STAT  = G(), G()
C_REG,  C_RCVD  = G(), G()
C_OWN,  C_THOLD = G(), G()
C_ESCF, C_SLA   = G(), G()

# ── Tab 1 / section 3 cell IDs
C_RESNOTE, C_DESC = G(), G()

# Timeline cell
C_TL = G()

# ── Tab 2 section / cell IDs
S4, C_DEL = G(), G()
S5, C_ESC = G(), G()

# ── Tab 3 section / cell IDs
S6, C_NOTES = G(), G()


# -- Assemble rows for each section -------------------------------------------

# Section 1 rows: Case Identification
sec1_rows = (
    f'<row>{cell(C_TITLE,   "Case Title",   ctrl("title",       TEXT,   "title"),            colspan=2)}</row>'
    f'<row>'
    f'{cell(C_CASEID, "Case ID",     ctrl("ticketnumber",TEXT,   "ticketnumber","true"), colspan=1)}'
    f'{cell(C_CLIENT, "Client Name", ctrl("customerid",  LOOKUP, "customerid"),          colspan=1)}'
    f'</row>'
    f'<row>{cell(C_CASETYPE,"Case Type",    ctrl("imi_casetype",CHOICE, "imi_casetype"),       colspan=2)}</row>'
)

# Section 2 rows: Assignment & Status
sec2_rows = (
    f'<row>'
    f'{cell(C_PRIO,  "Priority",                ctrl("prioritycode",            CHOICE, "prioritycode"))}'
    f'{cell(C_STAT,  "Status",                  ctrl("statuscode",              CHOICE, "statuscode"))}'
    f'</row>'
    f'<row>'
    f'{cell(C_REG,   "Region",                  ctrl("imi_region",              TEXT,   "imi_region"))}'
    f'{cell(C_RCVD,  "Received Date",           ctrl("createdon",               DTIME,  "createdon", "true"))}'
    f'</row>'
    f'<row>'
    f'{cell(C_OWN,   "Assigned Officer",        ctrl("ownerid",                 LOOKUP, "ownerid"))}'
    f'{cell(C_THOLD, "Assignment Threshold hrs",ctrl("imi_assignmentthresholdhr",INTFLD,"imi_assignmentthresholdhr"))}'
    f'</row>'
    f'<row>'
    f'{cell(C_ESCF,  "Is Escalated",            ctrl("imi_isescalated",         TOGGLE, "imi_isescalated"))}'
    f'{cell(C_SLA,   "SLA",                     ctrl("slainvokedid",            LOOKUP, "slainvokedid", "true"))}'
    f'</row>'
)

# Section 3 rows: Case Notes (multiline fields)
sec3_rows = (
    f'<row>{cell(C_RESNOTE,"Resolution Note",  ctrl("imi_resolutionnote", MEMO, "imi_resolutionnote"))}</row>'
    f'<row>{cell(C_DESC,   "Case Description", ctrl("description",        MEMO, "description"))}</row>'
)

# Timeline section (right column)
_tl_ctrl = f'<control id="notescontrol" classid="{TLINE}" disabled="false" />'
tl_rows = (
    f'<row>{cell(C_TL, "Activity Timeline", _tl_ctrl, showlabel="false", rowspan=12)}</row>'
)

# Tab 2 rows
del_rows = f'<row>{cell(C_DEL,"Delegations",    sgrid_ctrl("subgrid_delegations","imi_delegation","incident_imi_delegation_imi_CaseId",DEL_VIEW,U_DEL),showlabel="false")}</row>'
esc_rows = f'<row>{cell(C_ESC,"Escalation Log", sgrid_ctrl("subgrid_escalations","imi_escalationlog","imi_incident_escalationlog_case",ESC_VIEW,U_ESC),showlabel="false")}</row>'

# Tab 3 rows
notes_rows = f'<row>{cell(C_NOTES,"Notes",sgrid_ctrl("subgrid_notes","annotation","Incident_Annotation",ANN_VIEW,U_NOTE),showlabel="false")}</row>'

# Header rows
hdr_rows = (
    f'<row>'
    f'{cell(HC1, "Case ID", ctrl("ticketnumber_h", TEXT,   "ticketnumber","true"))}'
    f'{cell(HC2, "Status",  ctrl("statuscode_h",  CHOICE, "statuscode"))}'
    f'</row>'
)

# -- Assemble the full form XML ------------------------------------------------

form_xml = (
    f'<form enablerelatedinformation="false" shownavigationbar="true" hasmargin="false">'
    f'<ancestor id="{ANCESTOR}" />'
    f'<tabs showlabels="true">'

    # ── Tab 1: Case Details
    f'<tab name="tab_case_details" verticallayout="true" id="{T1_ID}" IsUserDefined="1" labelid="{T1_LBL}" showlabel="true">'
    f'<labels><label description="Case Details" languagecode="1033" /></labels>'
    f'<columns>'
    f'<column width="65%"><sections>'
    + section(S1, "case_identification",  "Case Identification",  sec1_rows, columns="11") +
    section(S2, "assignment_status",     "Assignment and Status", sec2_rows, columns="11") +
    section(S3, "case_notes_section",    "Case Notes",           sec3_rows, columns="1") +
    f'</sections></column>'
    f'<column width="35%"><sections>'
    + section(S_TL, "timeline_section", "Activity Timeline", tl_rows, columns="1", showlabel="false") +
    f'</sections></column>'
    f'</columns></tab>'

    # ── Tab 2: Delegation and Escalation
    f'<tab name="tab_delegation" id="{T2_ID}" IsUserDefined="1" labelid="{T2_LBL}" locklevel="0" showlabel="true">'
    f'<labels><label description="Delegation and Escalation" languagecode="1033" /></labels>'
    f'<columns><column width="100%"><sections>'
    + section(S4, "delegations_section", "Delegations",    del_rows, columns="1", showlabel="true") +
    section(S5, "escalations_section", "Escalation Log", esc_rows, columns="1", showlabel="true") +
    f'</sections></column></columns></tab>'

    # ── Tab 3: Documents
    f'<tab name="tab_documents" id="{T3_ID}" IsUserDefined="1" labelid="{T3_LBL}" locklevel="0" showlabel="true">'
    f'<labels><label description="Documents" languagecode="1033" /></labels>'
    f'<columns><column width="100%"><sections>'
    + section(S6, "notes_section", "Notes and Attachments", notes_rows, columns="1", showlabel="false") +
    f'</sections></column></columns></tab>'

    f'</tabs>'
    f'<header id="{HDR_ID}" celllabelposition="Top" columns="11" labelwidth="115">'
    f'<rows>{hdr_rows}</rows>'
    f'</header>'
    f'<footer id="{FTR_ID}" celllabelposition="Top" columns="111" labelwidth="115">'
    f'<rows /></footer>'
    f'</form>'
)


# ── Step 4: POST the form ─────────────────────────────────────────────────────
print("\nStep 4: Creating form via Dataverse Web API...")
create_body = {
    "name":             "ImmConnect Case Form",
    "objecttypecode":   "incident",
    "type":             2,
    "formxml":          form_xml,
    "iscustomizable":   {"Value": True},
}
loc, _ = api_post("systemforms", create_body)
print(f"  Created. OData-EntityId: {loc}")

m = re.search(r"systemforms\(([^)]+)\)", loc)
form_guid = m.group(1) if m else None
print(f"  Form GUID: {form_guid}")


# ── Step 5: Add form to solution ──────────────────────────────────────────────
print(f"\nStep 5: Adding form to solution '{solution}'...")
if form_guid:
    add_to_solution(form_guid, 60)   # 60 = SystemForm


# ── Step 6: Publish ───────────────────────────────────────────────────────────
print("\nStep 6: Publishing incident customisations...")
try:
    api_post("PublishXml", {
        "ParameterXml":
            "<importexportxml><entities><entity>incident</entity></entities></importexportxml>"
    })
    print("  Published successfully.")
except Exception as ex:
    print(f"  Warning — publish step returned: {ex}")


# ── Summary ───────────────────────────────────────────────────────────────────
print()
print("=" * 60)
print("  ImmConnect Case Form — CREATED SUCCESSFULLY")
print("=" * 60)
print(f"  Form Name  : ImmConnect Case Form")
print(f"  Table      : incident (Case)")
print(f"  Type       : Main Form (type=2)")
print(f"  Form ID    : {form_guid}")
print(f"  Solution   : {solution}")
print()
print("  Tabs created:")
print("    1. Case Details   — 14 fields + Activity Timeline (right panel)")
print("    2. Delegation and Escalation — 2 subgrids")
print("    3. Documents      — Notes/Attachments subgrid")
print()
print("  Subgrid views created/reused:")
print(f"    imi_delegation    : {DEL_VIEW}")
print(f"    imi_escalationlog : {ESC_VIEW}")
print(f"    annotation        : {ANN_VIEW}")
print()
print("  MANUAL STEP REQUIRED - Business Rules (Power Apps Maker Portal):")
print("  -----------------------------------------------------------------")
print("  1. BRule-07 (Resolution Note gate):")
print("     Condition : statuscode equals 5 (Resolved)")
print("                 AND imi_resolutionnote is blank")
print("     Action    : Show error message:")
print('                 "A Resolution Note is required before closing this case."')
print("     Prevent   : save")
print()
print("  2. Escalation Banner:")
print("     Condition : imi_isescalated equals Yes (true)")
print("     Action    : Show notification:")
print('                 "This case has been escalated.')
print('                  Supervisor acknowledgement required."')
print("     Visibility: Error (red banner)")
print()
print("  Navigate to: make.powerapps.com > Tables > Case > Business Rules")
print("=" * 60)
