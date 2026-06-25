"""
create_flow_sla_breach.py — Creates IMI - SLA Breach and Escalation
Power Automate cloud flow.

Enforces:
  BRule-03: SLA timer starts at case creation (slakpiinstances tracks this).
  BRule-06: Escalation log created with imi_isacknowledged=false —
            cannot be de-escalated without supervisor acknowledgement.

Trigger: When slakpiinstance row is updated — status column changed
         status=3 (Warning) → send warning email
         status=4 (Breached) → escalate case, create escalation log, alert team lead
"""

import sys
import json
import requests

sys.path.insert(0, r"C:\Users\roina.bastos\Projects\Immigration Scenario\scripts")
from auth import get_token, get_plugin_headers, load_env

load_env()

import os

DATAVERSE_URL = os.environ.get("DATAVERSE_URL", "https://org1b64fa35.crm.dynamics.com/")
if not DATAVERSE_URL.endswith("/"):
    DATAVERSE_URL += "/"

SOLUTION_NAME         = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")
ALERT_EMAIL           = "admin@M365x22055936.onmicrosoft.com"
ESCALATED_QUEUE_GUID  = "4d2979eb-1070-f111-ab0d-6045bd0a8c1b"
TEAM_LEAD_ROLE_GUID   = "89782058-1e6f-f111-ab0c-000d3a3827c9"
FLOW_NAME             = "IMI - SLA Breach and Escalation"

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
                # Trigger: when a slakpiinstance row is updated (message=3, scope=4)
                "When_SLA_KPI_is_updated": {
                    "type": "OpenApiConnectionWebhook",
                    "inputs": {
                        "host": {
                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                            "connectionName": "shared_commondataservice",
                            "operationId": "SubscribeWebhookTrigger",
                        },
                        "parameters": {
                            "subscriptionRequest/message": 3,       # Update
                            "subscriptionRequest/entityname": "slakpiinstance",
                            "subscriptionRequest/scope": 4,         # Organization
                            "subscriptionRequest/filterexpression": "status ne null",
                        },
                        "authentication": "@parameters('$authentication')",
                    },
                }
            },
            "actions": {
                # ----------------------------------------------------------------
                # STEP 1 — Check if status is Warning (3) or Breached (4)
                # ----------------------------------------------------------------
                "Check_SLA_Status": {
                    "type": "If",
                    "expression": {
                        "or": [
                            {"equals": ["@triggerOutputs()?['body/status']", 4]},
                            {"equals": ["@triggerOutputs()?['body/status']", 3]},
                        ]
                    },
                    "actions": {
                        # ------------------------------------------------------------
                        # STEP 2 — Get the parent Case from incidents
                        # ------------------------------------------------------------
                        "Get_Parent_Case": {
                            "type": "OpenApiConnection",
                            "inputs": {
                                "host": {
                                    "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                                    "connectionName": "shared_commondataservice",
                                    "operationId": "GetItem",
                                },
                                "parameters": {
                                    "entityName": "incidents",
                                    "recordId": "@triggerOutputs()?['body/_regardingobjectid_value']",
                                    "$select": "incidentid,title,ticketnumber,imi_casetype,imi_region,imi_isescalated,prioritycode,createdon,_ownerid_value",
                                },
                                "authentication": "@parameters('$authentication')",
                            },
                            "runAfter": {},
                        },
                        # ------------------------------------------------------------
                        # STEP 3 — Check if case is already escalated
                        # ------------------------------------------------------------
                        "Check_Already_Escalated": {
                            "type": "If",
                            "expression": {
                                "equals": [
                                    "@outputs('Get_Parent_Case')?['body/imi_isescalated']",
                                    True,
                                ]
                            },
                            "actions": {
                                # Already escalated — skip silently
                                "Terminate_Already_Escalated": {
                                    "type": "Terminate",
                                    "inputs": {"runStatus": "Succeeded"},
                                    "runAfter": {},
                                }
                            },
                            "else": {
                                "actions": {
                                    # ------------------------------------------------
                                    # STEP 4 — Branch: Breach (4) vs Warning (3)
                                    # ------------------------------------------------
                                    "Branch_Breach_Or_Warning": {
                                        "type": "If",
                                        "expression": {
                                            "equals": [
                                                "@triggerOutputs()?['body/status']",
                                                4,
                                            ]
                                        },
                                        # ---- TRUE: SLA Breached (status=4) ----
                                        "actions": {
                                            # 4a. Update case: mark escalated + set High priority
                                            "Update_Case_Escalated": {
                                                "type": "OpenApiConnection",
                                                "inputs": {
                                                    "host": {
                                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                                                        "connectionName": "shared_commondataservice",
                                                        "operationId": "UpdateRecord",
                                                    },
                                                    "parameters": {
                                                        "entityName": "incidents",
                                                        "recordId": "@outputs('Get_Parent_Case')?['body/incidentid']",
                                                        "item/imi_isescalated": True,
                                                        "item/prioritycode": 1,  # High
                                                    },
                                                    "authentication": "@parameters('$authentication')",
                                                },
                                                "runAfter": {},
                                            },
                                            # 4b. Add case to IMI - Escalated Cases queue
                                            "Add_To_Escalated_Queue": {
                                                "type": "OpenApiConnection",
                                                "inputs": {
                                                    "host": {
                                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                                                        "connectionName": "shared_commondataservice",
                                                        "operationId": "PerformBoundAction",
                                                    },
                                                    "parameters": {
                                                        "entityName": "queues",
                                                        "actionName": "Microsoft.Dynamics.CRM.AddToQueue",
                                                        "recordId": ESCALATED_QUEUE_GUID,
                                                        "item/Target/@odata.type": "Microsoft.Dynamics.CRM.incident",
                                                        "item/Target/incidentid": "@outputs('Get_Parent_Case')?['body/incidentid']",
                                                    },
                                                    "authentication": "@parameters('$authentication')",
                                                },
                                                "runAfter": {"Update_Case_Escalated": ["Succeeded"]},
                                            },
                                            # 4c. Create escalation log record (BRule-06)
                                            "Create_Escalation_Log": {
                                                "type": "OpenApiConnection",
                                                "inputs": {
                                                    "host": {
                                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                                                        "connectionName": "shared_commondataservice",
                                                        "operationId": "CreateItem",
                                                    },
                                                    "parameters": {
                                                        "entityName": "imi_escalationlogs",
                                                        "item/imi_caseid@odata.bind": "/incidents(@{outputs('Get_Parent_Case')?['body/incidentid']})",
                                                        "item/imi_escalatedat": "@{utcNow()}",
                                                        "item/imi_reason": "SLA Breached - Automated escalation",
                                                        "item/imi_isacknowledged": False,  # BRule-06
                                                    },
                                                    "authentication": "@parameters('$authentication')",
                                                },
                                                "runAfter": {
                                                    "Add_To_Escalated_Queue": [
                                                        "Succeeded",
                                                        "Failed",
                                                    ]
                                                },
                                            },
                                            # 4d. Get first active Team Lead/Supervisor user
                                            "Get_Team_Lead_Users": {
                                                "type": "OpenApiConnection",
                                                "inputs": {
                                                    "host": {
                                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                                                        "connectionName": "shared_commondataservice",
                                                        "operationId": "ListRecords",
                                                    },
                                                    "parameters": {
                                                        "entityName": "systemusers",
                                                        "$filter": f"systemuserroles_association/any(r: r/roleid eq {TEAM_LEAD_ROLE_GUID}) and statecode eq 0 and isdisabled eq false",
                                                        "$select": "systemuserid,fullname,internalemailaddress",
                                                        "$top": 5,
                                                    },
                                                    "authentication": "@parameters('$authentication')",
                                                },
                                                "runAfter": {
                                                    "Create_Escalation_Log": ["Succeeded"]
                                                },
                                            },
                                            # 4e. Send escalation alert to team lead + admin
                                            "Send_Escalation_Email": {
                                                "type": "OpenApiConnection",
                                                "inputs": {
                                                    "host": {
                                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_office365",
                                                        "connectionName": "shared_office365",
                                                        "operationId": "SendEmailV2",
                                                    },
                                                    "parameters": {
                                                        "emailMessage/To": (
                                                            "@{if(empty(outputs('Get_Team_Lead_Users')?['body/value']),"
                                                            " '" + ALERT_EMAIL + "',"
                                                            " concat(outputs('Get_Team_Lead_Users')?['body/value'][0]['internalemailaddress'], ';" + ALERT_EMAIL + "'))}"
                                                        ),
                                                        "emailMessage/Subject": (
                                                            "[ESCALATION] SLA Breached — Case "
                                                            "@{outputs('Get_Parent_Case')?['body/ticketnumber']}: "
                                                            "@{outputs('Get_Parent_Case')?['body/title']}"
                                                        ),
                                                        "emailMessage/Body": (
                                                            "<p><strong style='color:#c00'>&#x26A0; ImmConnect — SLA Breach Escalation</strong></p>"
                                                            "<table border='1' cellpadding='6' cellspacing='0' style='border-collapse:collapse;font-family:Segoe UI,sans-serif;font-size:13px'>"
                                                            "<tr><th style='background:#c00;color:#fff'>Field</th><th style='background:#c00;color:#fff'>Value</th></tr>"
                                                            "<tr><td><b>Case Number</b></td><td>@{outputs('Get_Parent_Case')?['body/ticketnumber']}</td></tr>"
                                                            "<tr><td><b>Title</b></td><td>@{outputs('Get_Parent_Case')?['body/title']}</td></tr>"
                                                            "<tr><td><b>Case Type</b></td><td>@{outputs('Get_Parent_Case')?['body/imi_casetype']}</td></tr>"
                                                            "<tr><td><b>Region</b></td><td>@{outputs('Get_Parent_Case')?['body/imi_region']}</td></tr>"
                                                            "<tr><td><b>Created (UTC)</b></td><td>@{outputs('Get_Parent_Case')?['body/createdon']}</td></tr>"
                                                            "<tr><td><b>SLA Status</b></td><td style='color:#c00'><strong>BREACHED</strong></td></tr>"
                                                            "<tr><td><b>Priority</b></td><td>High (auto-elevated)</td></tr>"
                                                            "<tr><td><b>Escalation Time</b></td><td>@{utcNow()}</td></tr>"
                                                            "</table>"
                                                            "<p>The case has been automatically added to the <b>IMI - Escalated Cases</b> queue and marked as escalated.</p>"
                                                            "<p>Per <b>BRule-06</b>: This escalation cannot be de-escalated without supervisor acknowledgement and a recorded resolution note.</p>"
                                                            "<p style='color:#666;font-size:11px'>Generated by ImmConnect · BRule-06 enforcement · SLA timer started at case creation (BRule-03)</p>"
                                                        ),
                                                        "emailMessage/IsHtml": True,
                                                    },
                                                    "authentication": "@parameters('$authentication')",
                                                },
                                                "runAfter": {
                                                    "Get_Team_Lead_Users": ["Succeeded"]
                                                },
                                            },
                                            # 4f. SMS placeholder — Phase 2
                                            "SMS_Placeholder_Phase2": {
                                                "type": "Compose",
                                                "inputs": (
                                                    "TODO Phase 2: Send SMS notification for urgent breach. "
                                                    "Case: @{outputs('Get_Parent_Case')?['body/ticketnumber']} — "
                                                    "integrate SMS provider (e.g. Azure Communication Services / Twilio) "
                                                    "to dispatch an urgent alert to the officer on-call and team lead."
                                                ),
                                                "runAfter": {
                                                    "Send_Escalation_Email": ["Succeeded"]
                                                },
                                            },
                                        },
                                        # ---- FALSE: SLA Warning (status=3) ----
                                        "else": {
                                            "actions": {
                                                "Send_Warning_Email": {
                                                    "type": "OpenApiConnection",
                                                    "inputs": {
                                                        "host": {
                                                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_office365",
                                                            "connectionName": "shared_office365",
                                                            "operationId": "SendEmailV2",
                                                        },
                                                        "parameters": {
                                                            "emailMessage/To": ALERT_EMAIL,
                                                            "emailMessage/Subject": (
                                                                "[WARNING] SLA Approaching Breach — Case "
                                                                "@{outputs('Get_Parent_Case')?['body/ticketnumber']}: "
                                                                "@{outputs('Get_Parent_Case')?['body/title']}"
                                                            ),
                                                            "emailMessage/Body": (
                                                                "<p><strong style='color:#e6a000'>&#x26A0; ImmConnect — SLA Warning</strong></p>"
                                                                "<p>The following case is approaching its SLA deadline and requires prompt attention:</p>"
                                                                "<table border='1' cellpadding='6' cellspacing='0' style='border-collapse:collapse;font-family:Segoe UI,sans-serif;font-size:13px'>"
                                                                "<tr><th style='background:#e6a000;color:#fff'>Field</th><th style='background:#e6a000;color:#fff'>Value</th></tr>"
                                                                "<tr><td><b>Case Number</b></td><td>@{outputs('Get_Parent_Case')?['body/ticketnumber']}</td></tr>"
                                                                "<tr><td><b>Title</b></td><td>@{outputs('Get_Parent_Case')?['body/title']}</td></tr>"
                                                                "<tr><td><b>Case Type</b></td><td>@{outputs('Get_Parent_Case')?['body/imi_casetype']}</td></tr>"
                                                                "<tr><td><b>Region</b></td><td>@{outputs('Get_Parent_Case')?['body/imi_region']}</td></tr>"
                                                                "<tr><td><b>Created (UTC)</b></td><td>@{outputs('Get_Parent_Case')?['body/createdon']}</td></tr>"
                                                                "<tr><td><b>SLA Status</b></td><td style='color:#e6a000'><strong>WARNING — Nearing Breach</strong></td></tr>"
                                                                "</table>"
                                                                "<p>Please take action to resolve this case before the SLA deadline is reached.</p>"
                                                                "<p style='color:#666;font-size:11px'>Generated by ImmConnect · SLA timer started at case creation (BRule-03)</p>"
                                                            ),
                                                            "emailMessage/IsHtml": True,
                                                        },
                                                        "authentication": "@parameters('$authentication')",
                                                    },
                                                    "runAfter": {},
                                                }
                                            }
                                        },
                                        "runAfter": {},
                                    }
                                }
                            },
                            "runAfter": {"Get_Parent_Case": ["Succeeded"]},
                        },
                    },
                    "else": {"actions": {}},
                    "runAfter": {},
                }
            },
        },
        "runtimeConfiguration": {
            "concurrency": {"runs": 10}
        },
    }
}

flow_payload = {
    "name": FLOW_NAME,
    "description": (
        "Automated flow triggered when a SLA KPI instance is updated. "
        "Status=3 (Warning): sends a warning email to ops. "
        "Status=4 (Breached): escalates the case, sets priority to High, "
        "adds to the Escalated Cases queue, creates an immutable escalation log "
        "(BRule-06: imi_isacknowledged=false), and alerts the team lead and admin. "
        "SLA timer is tracked from case creation per BRule-03."
    ),
    "category": 5,   # Modern Flow
    "type": 1,
    "scope": 4,
    "primaryentity": "none",
    "statecode": 0,
    "statuscode": 1,
    "clientdata": json.dumps(flow_clientdata),
}


def check_solution_managed(headers):
    """Return True if ImmigrationScenario is managed in this environment."""
    r = requests.get(
        DATAVERSE_URL
        + "api/data/v9.2/solutions?"
        "%24filter=uniquename%20eq%20%27ImmigrationScenario%27"
        "&%24select=ismanaged",
        headers=headers,
    )
    if r.ok:
        values = r.json().get("value", [])
        if values:
            return values[0].get("ismanaged", False)
    return False


def find_existing_flow(headers):
    """Return GUID of an existing flow with the same name, or None."""
    encoded_name = FLOW_NAME.replace(" ", "%20").replace("-", "%2D")
    r = requests.get(
        DATAVERSE_URL
        + f"api/data/v9.2/workflows?"
        f"%24filter=name%20eq%20%27{FLOW_NAME.replace(' ', '%20')}%27"
        f"&%24select=workflowid,name,statecode",
        headers=headers,
    )
    if r.ok:
        values = r.json().get("value", [])
        if values:
            return values[0]["workflowid"]
    return None


def create_flow():
    token = get_token()
    headers = get_plugin_headers("dv-metadata", token)
    headers["Content-Type"] = "application/json"

    # -----------------------------------------------------------------------
    # 0. Pre-flight: check solution managed state
    # -----------------------------------------------------------------------
    sol_managed = check_solution_managed(headers)
    if sol_managed:
        print(
            f"  NOTE: '{SOLUTION_NAME}' is a MANAGED solution in this environment.\n"
            "  The flow will be created in the Default Solution. Manual export/import\n"
            "  via an unmanaged/dev environment is required to include it in the solution.\n"
        )
    else:
        headers["MSCRM.SolutionName"] = SOLUTION_NAME

    # -----------------------------------------------------------------------
    # 1. Idempotency check — avoid duplicates
    # -----------------------------------------------------------------------
    existing_id = find_existing_flow(headers)
    if existing_id:
        print(f"  Flow '{FLOW_NAME}' already exists — GUID: {existing_id}")
        print("  Skipping creation. Delete or rename the existing flow to re-create.")
        flow_id = existing_id
    else:
        # -------------------------------------------------------------------
        # 2. Create the workflow record
        # -------------------------------------------------------------------
        print(f"Creating flow: {FLOW_NAME} ...")
        resp = requests.post(
            f"{DATAVERSE_URL}api/data/v9.2/workflows",
            json=flow_payload,
            headers=headers,
        )
        if not resp.ok:
            print(f"  ERROR {resp.status_code}: {resp.text}")
            resp.raise_for_status()

        entity_id_header = resp.headers.get("OData-EntityId", "")
        flow_id = (
            entity_id_header.split("(")[1].rstrip(")")
            if "(" in entity_id_header
            else None
        )
        if not flow_id:
            body = resp.json()
            flow_id = body.get("workflowid")

        print(f"  Flow record created — GUID: {flow_id}")

    # -----------------------------------------------------------------------
    # 3. Activation
    # -----------------------------------------------------------------------
    activated = False
    if sol_managed:
        print(
            "  Skipping auto-activation: connections must be bound manually in the\n"
            "  Power Automate portal before the flow can be turned on."
        )
    else:
        print("Activating flow ...")
        act_resp = requests.patch(
            f"{DATAVERSE_URL}api/data/v9.2/workflows({flow_id})",
            json={"statecode": 1, "statuscode": 2},
            headers=headers,
        )
        if act_resp.ok or act_resp.status_code == 204:
            activated = True
            print("  Flow activated (statecode=1, statuscode=2).")
        else:
            print(
                f"  WARNING: Activation returned {act_resp.status_code}. "
                "Connections need to be bound manually first.\n"
                f"  Detail: {act_resp.text}"
            )

    # -----------------------------------------------------------------------
    # 4. Add to solution (only when unmanaged)
    # -----------------------------------------------------------------------
    in_solution = False
    if sol_managed:
        print(
            f"  Skipping AddSolutionComponent: '{SOLUTION_NAME}' is managed here.\n"
            "  Add the flow via the unmanaged/dev environment solution."
        )
    else:
        print(f"Adding flow to solution '{SOLUTION_NAME}' ...")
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

    # -----------------------------------------------------------------------
    # Summary
    # -----------------------------------------------------------------------
    print("\n" + "=" * 65)
    print(f"  SUMMARY — {FLOW_NAME}")
    print("=" * 65)
    print(f"  Flow GUID    : {flow_id}")
    print(f"  Category     : 5 (Modern Flow / Automated)")
    print(f"  Trigger      : slakpiinstance updated (status changed)")
    print(f"  Status       : {'Active' if activated else 'Draft'}")
    print(f"  In Solution  : {'Yes' if in_solution else 'No — see manual steps below'}")
    print(f"  Enforces     : BRule-03 (SLA from creation), BRule-06 (escalation log)")

    if not activated or not in_solution:
        print("\n  MANUAL STEPS REQUIRED:")
        print("  1. Open Power Automate -> go to: https://make.powerautomate.com/")
        print(f"  2. Find '{FLOW_NAME}' in My Flows (or Default Solution)")
        print("  3. Edit the flow and bind connections:")
        print("       - Microsoft Dataverse  (shared_commondataservice)")
        print("       - Office 365 Outlook   (shared_office365)")
        print("  4. Save and then click 'Turn On'")
        if sol_managed:
            print(f"  5. To include in the solution: open the unmanaged dev environment,")
            print(f"     recreate/import the flow there, and export '{SOLUTION_NAME}'.")
        print("\n  NOTE: The AddToQueue step (4b) uses PerformBoundAction on the Dataverse")
        print("  connector. If that operation is unavailable in the connector version,")
        print("  replace it with an HTTP action POST to:")
        print(f"    {DATAVERSE_URL}api/data/v9.2/queues({ESCALATED_QUEUE_GUID})/")
        print("    Microsoft.Dynamics.CRM.AddToQueue")
        print('    Body: {"Target": {"incidentid": "<id>", "@odata.type": "Microsoft.Dynamics.CRM.incident"}}')

    return flow_id


if __name__ == "__main__":
    create_flow()
