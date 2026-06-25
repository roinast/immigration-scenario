"""
IMI - Unassigned Case Alert
Scheduled Cloud Flow (every 30 min) — BRule-01 enforcement.

Creates, activates, and adds the flow to the ImmigrationScenario solution.
"""

import sys
import json
import requests

sys.path.insert(0, r"C:\Users\roina.bastos\Projects\Immigration Scenario\scripts")
from auth import get_token, get_plugin_headers

DATAVERSE_URL = "https://org1b64fa35.crm.dynamics.com/"
SOLUTION_NAME = "ImmigrationScenario"
ALERT_EMAIL = "admin@M365x22055936.onmicrosoft.com"

# ---------------------------------------------------------------------------
# Flow definition
# ---------------------------------------------------------------------------
flow_clientdata = {
    "schemaVersion": "1.0.0.0",
    "properties": {
        "connectionReferences": {
            "shared_commondataservice": {
                "runtimeSource": "embedded",
                "connection": {},
                "api": {"name": "shared_commondataservice"},
            },
            "shared_office365": {
                "runtimeSource": "embedded",
                "connection": {},
                "api": {"name": "shared_office365"},
            },
        },
        "definition": {
            "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
            "contentVersion": "1.0.0.0",
            "parameters": {
                "$connections": {"defaultValue": {}, "type": "Object"},
                "$authentication": {"defaultValue": {}, "type": "SecureObject"},
            },
            "triggers": {
                "Recurrence": {
                    "type": "Recurrence",
                    "recurrence": {
                        "frequency": "Minute",
                        "interval": 30,
                        "startTime": "2026-01-01T00:00:00Z",
                        "timeZone": "UTC",
                    },
                }
            },
            "actions": {
                # STEP 1 — compute cutoff (utcNow - 2 h)
                "Initialize_cutoffTime": {
                    "type": "InitializeVariable",
                    "inputs": {
                        "variables": [
                            {
                                "name": "cutoffTime",
                                "type": "string",
                                "value": "@{addHours(utcNow(), -2)}",
                            }
                        ]
                    },
                    "runAfter": {},
                },
                # STEP 2a — empty alert basket
                "Initialize_alertCases": {
                    "type": "InitializeVariable",
                    "inputs": {
                        "variables": [
                            {"name": "alertCases", "type": "array", "value": []}
                        ]
                    },
                    "runAfter": {"Initialize_cutoffTime": ["Succeeded"]},
                },
                # STEP 2b — query unassigned active cases older than cutoff
                "List_Unassigned_Cases": {
                    "type": "OpenApiConnection",
                    "inputs": {
                        "host": {
                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                            "connectionName": "shared_commondataservice",
                            "operationId": "ListRecords",
                        },
                        "parameters": {
                            "entityName": "incidents",
                            "$filter": "statecode eq 0 and _ownerid_value eq null and createdon lt @{variables('cutoffTime')}",
                            "$select": "incidentid,title,imi_casetype,imi_region,createdon,imi_assignmentthresholdhr",
                            "$orderby": "createdon asc",
                            "$top": 100,
                        },
                        "authentication": "@parameters('$authentication')",
                    },
                    "runAfter": {"Initialize_alertCases": ["Succeeded"]},
                },
                # STEP 3 — per-case threshold refinement (sequential)
                "For_Each_Unassigned_Case": {
                    "type": "Foreach",
                    "foreach": "@outputs('List_Unassigned_Cases')?['body/value']",
                    "actions": {
                        "Check_Case_Threshold": {
                            "type": "If",
                            "expression": {
                                "greater": [
                                    "@utcNow()",
                                    "@addHours(items('For_Each_Unassigned_Case')?['createdon'], if(equals(items('For_Each_Unassigned_Case')?['imi_assignmentthresholdhr'], null), 2, items('For_Each_Unassigned_Case')?['imi_assignmentthresholdhr']))",
                                ]
                            },
                            "actions": {
                                "Append_to_alertCases": {
                                    "type": "AppendToArrayVariable",
                                    "inputs": {
                                        "name": "alertCases",
                                        "value": {
                                            "incidentid": "@items('For_Each_Unassigned_Case')?['incidentid']",
                                            "title": "@items('For_Each_Unassigned_Case')?['title']",
                                            "casetype": "@items('For_Each_Unassigned_Case')?['imi_casetype']",
                                            "region": "@items('For_Each_Unassigned_Case')?['imi_region']",
                                            "createdon": "@items('For_Each_Unassigned_Case')?['createdon']",
                                            "threshold": "@if(equals(items('For_Each_Unassigned_Case')?['imi_assignmentthresholdhr'], null), 2, items('For_Each_Unassigned_Case')?['imi_assignmentthresholdhr'])",
                                        },
                                    },
                                }
                            },
                            "else": {"actions": {}},
                        }
                    },
                    "runtimeConfiguration": {"concurrency": {"repetitions": 1}},
                    "runAfter": {"List_Unassigned_Cases": ["Succeeded"]},
                },
                # STEP 4 — send alert email if any cases breached threshold
                "Check_Alert_Cases": {
                    "type": "If",
                    "expression": {
                        "greater": ["@length(variables('alertCases'))", 0]
                    },
                    "actions": {
                        "Send_Alert_Email": {
                            "type": "OpenApiConnection",
                            "inputs": {
                                "host": {
                                    "apiId": "/providers/Microsoft.PowerApps/apis/shared_office365",
                                    "connectionName": "shared_office365",
                                    "operationId": "SendEmailV2",
                                },
                                "parameters": {
                                    "emailMessage/To": ALERT_EMAIL,
                                    "emailMessage/Subject": "[ALERT] @{length(variables('alertCases'))} Unassigned Case(s) Exceeding Assignment Threshold",
                                    "emailMessage/Body": (
                                        "<p><strong>ImmConnect — Unassigned Case Alert</strong></p>"
                                        "<p>The following cases have exceeded their assignment threshold and require immediate action:</p>"
                                        "<table border='1' cellpadding='5' cellspacing='0' style='border-collapse:collapse;font-family:Segoe UI,sans-serif;font-size:13px'>"
                                        "<thead style='background:#0078d4;color:#fff'>"
                                        "<tr><th>Case ID</th><th>Title</th><th>Type</th><th>Region</th><th>Created (UTC)</th><th>Threshold (hrs)</th></tr>"
                                        "</thead>"
                                        "<tbody>"
                                        "@{join(variables('alertCases'), '')}"
                                        "</tbody>"
                                        "</table>"
                                        "<p>Please assign these cases or adjust officer caseload limits.</p>"
                                        "<p style='color:#666;font-size:11px'>Generated by ImmConnect · BRule-01 enforcement</p>"
                                    ),
                                    "emailMessage/IsHtml": True,
                                },
                                "authentication": "@parameters('$authentication')",
                            },
                        }
                    },
                    "else": {"actions": {}},
                    "runAfter": {"For_Each_Unassigned_Case": ["Succeeded"]},
                },
            },
        },
        "runtimeConfiguration": {
            "concurrency": {"runs": 1}  # single-instance — prevent overlapping runs
        },
    }
}

flow_payload = {
    "name": "IMI - Unassigned Case Alert",
    "description": (
        "Scheduled flow (every 30 min) that checks for cases unassigned past their "
        "assignment threshold and notifies the team lead. Enforces BRule-01."
    ),
    "category": 5,      # Modern Flow
    "type": 1,
    "scope": 4,
    "primaryentity": "none",   # required for non-entity-triggered flows
    "statecode": 0,
    "statuscode": 1,
    "clientdata": json.dumps(flow_clientdata),
}


def check_solution_managed(headers):
    """Return True if ImmigrationScenario is a managed solution in this env."""
    r = requests.get(
        DATAVERSE_URL + "api/data/v9.2/solutions?"
        "%24filter=uniquename%20eq%20%27ImmigrationScenario%27"
        "&%24select=ismanaged",
        headers=headers,
    )
    if r.ok:
        values = r.json().get("value", [])
        if values:
            return values[0].get("ismanaged", False)
    return False


def create_flow():
    token = get_token()
    headers = get_plugin_headers("dv-metadata", token)
    headers["Content-Type"] = "application/json"

    # ------------------------------------------------------------------
    # 0. Pre-flight — check solution managed state
    # ------------------------------------------------------------------
    sol_managed = check_solution_managed(headers)
    if sol_managed:
        print(
            f"  NOTE: '{SOLUTION_NAME}' is a MANAGED solution in this environment.\n"
            "  The flow will be created in the Default Solution; manual export/import\n"
            "  via an unmanaged/dev environment is required to add it to the solution.\n"
        )
    else:
        # Only pass the solution name header when the solution is unmanaged
        headers["MSCRM.SolutionName"] = SOLUTION_NAME

    # ------------------------------------------------------------------
    # 1. Create the workflow record
    # ------------------------------------------------------------------
    print("Creating flow record...")
    resp = requests.post(
        f"{DATAVERSE_URL}api/data/v9.2/workflows",
        json=flow_payload,
        headers=headers,
    )

    if not resp.ok:
        print(f"  ERROR {resp.status_code}: {resp.text}")
        resp.raise_for_status()

    entity_id_header = resp.headers.get("OData-EntityId", "")
    flow_id = entity_id_header.split("(")[1].rstrip(")") if "(" in entity_id_header else None
    if not flow_id:
        body = resp.json()
        flow_id = body.get("workflowid")

    print(f"  Flow record created — GUID: {flow_id}")

    # ------------------------------------------------------------------
    # 2. Activate (requires connections; skipped if managed-solution env)
    # ------------------------------------------------------------------
    activated = False
    if sol_managed:
        print(
            "  Skipping auto-activation: connections must be bound manually\n"
            "  before the flow can be turned on (see Manual Steps below)."
        )
    else:
        print("Activating flow...")
        activate_resp = requests.patch(
            f"{DATAVERSE_URL}api/data/v9.2/workflows({flow_id})",
            json={"statecode": 1, "statuscode": 2},
            headers=headers,
        )
        if activate_resp.ok or activate_resp.status_code == 204:
            activated = True
            print("  Flow activated (statecode=1 / statuscode=2).")
        else:
            print(
                f"  WARNING: Activation returned {activate_resp.status_code}. "
                "Connections need to be bound manually first.\n"
                f"  Detail: {activate_resp.text}"
            )

    # ------------------------------------------------------------------
    # 3. Add to solution (only possible when unmanaged)
    # ------------------------------------------------------------------
    in_solution = False
    if sol_managed:
        print(
            f"  Skipping AddSolutionComponent: '{SOLUTION_NAME}' is managed here.\n"
            "  Add the flow via the unmanaged/dev environment solution."
        )
    else:
        print(f"Adding flow to solution '{SOLUTION_NAME}'...")
        sol_resp = requests.post(
            f"{DATAVERSE_URL}api/data/v9.2/AddSolutionComponent",
            json={
                "ComponentId": flow_id,
                "ComponentType": 29,  # Workflow
                "SolutionUniqueName": SOLUTION_NAME,
                "AddRequiredComponents": False,
            },
            headers=headers,
        )
        if sol_resp.ok:
            in_solution = True
            print(f"  Flow added to solution '{SOLUTION_NAME}'.")
        else:
            print(
                f"  WARNING: AddSolutionComponent returned {sol_resp.status_code} — "
                f"{sol_resp.text}"
            )

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("  SUMMARY — IMI - Unassigned Case Alert")
    print("=" * 60)
    print(f"  Flow GUID   : {flow_id}")
    print(f"  Category    : 5 (Modern Flow / Scheduled)")
    print(f"  Schedule    : Every 30 min from 2026-01-01T00:00:00Z (UTC)")
    print(f"  Status      : {'Active' if activated else 'Draft'}")
    print(f"  In Solution : {'Yes' if in_solution else 'No — see manual steps below'}")

    if not activated or not in_solution:
        print("\n  MANUAL STEPS REQUIRED:")
        print("  1. Open Power Automate → My Flows → find 'IMI - Unassigned Case Alert'")
        print("  2. Edit the flow and connect:")
        print("     • Microsoft Dataverse (shared_commondataservice)")
        print("     • Office 365 Outlook (shared_office365)")
        print("  3. Save and then Turn On the flow")
        if sol_managed:
            print(f"  4. To include in the solution: open the unmanaged dev environment,")
            print(f"     recreate/import the flow there, and export '{SOLUTION_NAME}'.")
        print("  Flow URL: https://make.powerautomate.com/")

    return flow_id


if __name__ == "__main__":
    create_flow()
