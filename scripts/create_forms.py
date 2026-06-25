"""
Creates Main Forms for imi_delegation and imi_escalationlog via Dataverse Web API.
Adds both forms to the ImmigrationScenario solution and publishes them.

Usage:
    cd "C:\\Users\\roina.bastos\\Projects\\Immigration Scenario"
    python scripts/create_forms.py
"""

import os
import sys
import json
import uuid
import urllib.request
import urllib.error

sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from auth import get_token, get_plugin_headers, load_env

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def new_guid():
    """Return an uppercase GUID string in {xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx} format."""
    return "{" + str(uuid.uuid4()).upper() + "}"


def make_headers(token, solution_name):
    h = get_plugin_headers("dv-metadata", token)
    h.update({
        "Content-Type": "application/json",
        "OData-MaxVersion": "4.0",
        "OData-Version": "4.0",
        "MSCRM.SolutionName": solution_name,
    })
    return h


def post_json(url, body, headers):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            location = resp.headers.get("OData-EntityId", "")
            return resp.status, location
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code}: {detail}") from e


def publish_entity(env, token, entity_logical_name):
    """Publish customizations for one entity so forms take effect."""
    body = json.dumps({
        "ParameterXml": (
            f"<importexportxml><entities>"
            f"<entity>{entity_logical_name}</entity>"
            f"</entities></importexportxml>"
        )
    }).encode("utf-8")
    h = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "OData-MaxVersion": "4.0",
        "OData-Version": "4.0",
    }
    req = urllib.request.Request(f"{env}/api/data/v9.2/PublishXml", data=body, headers=h, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Publish failed HTTP {e.code}: {detail}") from e


# ---------------------------------------------------------------------------
# classid constants
# ---------------------------------------------------------------------------
CLS_TEXT      = "{4273EDBD-AC1D-40d3-9FB2-095C621B552D}"
CLS_MEMO      = "{E0DECE4B-6FC8-4a8f-A065-082708572369}"
CLS_LOOKUP    = "{270BD3DB-D9AF-4782-9025-509E298DEC0A}"
CLS_DATETIME  = "{5B773807-9FB2-42db-97C3-7A91EFF8ADFF}"
CLS_BOOL      = "{67FAC785-CD58-4f9f-ABB3-4B7DDC6ED5ED}"


# ---------------------------------------------------------------------------
# Form XML builders
# ---------------------------------------------------------------------------

def build_cell(field_name, label, classid, disabled=False):
    cell_id = new_guid()
    dis_attr = ' disabled="true"' if disabled else ""
    return f"""                <row>
                  <cell id="{cell_id}">
                    <labels><label description="{label}" languagecode="1033" /></labels>
                    <control id="{field_name}" classid="{classid}"
                             datafieldname="{field_name}"{dis_attr} />
                  </cell>
                </row>"""


def build_form_xml(rows_xml):
    tab_id = new_guid()
    sec_id = new_guid()
    return f"""<form>
  <tabs>
    <tab verticallayout="true" id="{tab_id}" IsUserDefined="1">
      <labels><label description="General" languagecode="1033" /></labels>
      <columns>
        <column width="100%">
          <sections>
            <section showlabel="false" showbar="false" IsUserDefined="0" id="{sec_id}">
              <labels><label description="General" languagecode="1033" /></labels>
              <rows>
{rows_xml}
              </rows>
            </section>
          </sections>
        </column>
      </columns>
    </tab>
  </tabs>
</form>"""


# ---------------------------------------------------------------------------
# Form 1: Delegation Form  (imi_delegation)
# ---------------------------------------------------------------------------

def build_delegation_form_xml():
    rows = "\n".join([
        build_cell("imi_name",                 "Name",           CLS_TEXT),
        build_cell("imi_caseid",               "Case",           CLS_LOOKUP),
        build_cell("imi_delegatedfromuserid",  "Delegated From", CLS_LOOKUP),
        build_cell("imi_delegatedtouserid",    "Delegated To",   CLS_LOOKUP),
        build_cell("imi_reason",               "Reason",         CLS_MEMO),
        build_cell("imi_delegatedat",          "Delegated At",   CLS_DATETIME, disabled=True),
        build_cell("imi_isactive",             "Is Active",      CLS_BOOL),
    ])
    return build_form_xml(rows)


# ---------------------------------------------------------------------------
# Form 2: Escalation Log Form  (imi_escalationlog)
# ---------------------------------------------------------------------------

def build_escalation_form_xml():
    rows = "\n".join([
        build_cell("imi_name",                    "Name",                   CLS_TEXT),
        build_cell("imi_caseid",                  "Case",                   CLS_LOOKUP),
        build_cell("imi_escalatedtouserid",       "Escalated To",           CLS_LOOKUP),
        build_cell("imi_escalatedat",             "Escalated At",           CLS_DATETIME, disabled=True),
        build_cell("imi_issupervisoracknowledged","Supervisor Acknowledged", CLS_BOOL),
        build_cell("imi_acknowledgedat",          "Acknowledged At",        CLS_DATETIME, disabled=True),
        build_cell("imi_resolutionnote",          "Resolution Note",        CLS_MEMO),
    ])
    return build_form_xml(rows)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    load_env()
    env           = os.environ["DATAVERSE_URL"].rstrip("/")
    solution_name = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")

    print(f"Environment : {env}")
    print(f"Solution    : {solution_name}")
    print("Acquiring token …")
    token = get_token()
    headers = make_headers(token, solution_name)

    forms_url = f"{env}/api/data/v9.2/systemforms"

    # ---- Delegation Form ------------------------------------------------
    print("\n[1/2] Creating Delegation Form …")
    del_xml = build_delegation_form_xml()
    del_body = {
        "name"          : "Delegation Form",
        "objecttypecode": "imi_delegation",
        "type"          : 2,            # Main form
        "formxml"       : del_xml,
        "iscustomizable": {"Value": True},
    }
    status, location = post_json(forms_url, del_body, headers)
    del_form_id = location.split("(")[-1].rstrip(")")
    print(f"  ✓ Created  status={status}")
    print(f"  Form GUID : {del_form_id}")

    # ---- Escalation Log Form --------------------------------------------
    print("\n[2/2] Creating Escalation Log Form …")
    esc_xml = build_escalation_form_xml()
    esc_body = {
        "name"          : "Escalation Log Form",
        "objecttypecode": "imi_escalationlog",
        "type"          : 2,            # Main form
        "formxml"       : esc_xml,
        "iscustomizable": {"Value": True},
    }
    status, location = post_json(forms_url, esc_body, headers)
    esc_form_id = location.split("(")[-1].rstrip(")")
    print(f"  ✓ Created  status={status}")
    print(f"  Form GUID : {esc_form_id}")

    # ---- Publish both entities ------------------------------------------
    print("\nPublishing imi_delegation …")
    pub_status = publish_entity(env, token, "imi_delegation")
    print(f"  ✓ Published  status={pub_status}")

    print("Publishing imi_escalationlog …")
    pub_status = publish_entity(env, token, "imi_escalationlog")
    print(f"  ✓ Published  status={pub_status}")

    # ---- Summary --------------------------------------------------------
    print("\n" + "=" * 60)
    print("FORMS CREATED SUCCESSFULLY")
    print("=" * 60)
    print(f"  Delegation Form    | imi_delegation    | {del_form_id}")
    print(f"  Escalation Log Form| imi_escalationlog | {esc_form_id}")
    print()
    print("NOTE: Business rules must be created in Power Apps Maker Portal.")
    print("  BR-Delegation : If imi_isactive = false → lock all fields")
    print("  BR-Escalation1: If imi_issupervisoracknowledged set true AND")
    print("                  imi_resolutionnote is empty → show error")
    print("  BR-Escalation2: If imi_issupervisoracknowledged = true → lock all fields")


if __name__ == "__main__":
    main()
