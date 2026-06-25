"""
create_custom_action.py
Creates the custom (unbound) action imi_CheckUnassignedCases in Dataverse,
then registers UnassignedAlertPlugin step on it, and creates a minimal
scheduled PA flow: Recurrence (30 min) → Perform unbound action.
"""
import os, sys, json
import requests
from auth import get_token, get_plugin_headers

DATAVERSE_URL = os.environ.get("DATAVERSE_URL", "https://org1b64fa35.crm.dynamics.com/")
SOLUTION_NAME = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")
ACTION_NAME   = "imi_CheckUnassignedCases"

# Plugin type GUID registered in previous step
UNASSIGNED_PLUGIN_TYPE_ID = "c1105f5d-3970-f111-ab0d-6045bd0a8c1b"

XAML_TEMPLATE = """<Activity x:Class="imi_CheckUnassignedCases" xmlns="http://schemas.microsoft.com/netfx/2009/xaml/activities" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml">
</Activity>"""


def add_to_solution(headers, component_id, component_type):
    url = f"{DATAVERSE_URL}api/data/v9.2/AddSolutionComponent"
    r = requests.post(url, headers=headers, json={
        "ComponentId": component_id,
        "ComponentType": component_type,
        "SolutionUniqueName": SOLUTION_NAME,
        "AddRequiredComponents": False,
    })
    if r.status_code not in (200, 204):
        print(f"  WARN AddSolutionComponent({component_type}): {r.status_code} {r.text[:200]}")
    else:
        print(f"  OK   Enrolled component type={component_type} id={component_id}")


def main():
    token = get_token()
    headers = get_plugin_headers("dv-metadata", token)
    api = f"{DATAVERSE_URL}api/data/v9.2"

    # ─── 1. Check if action already exists ────────────────────────────────
    print(f"[1/3] Looking for existing action '{ACTION_NAME}'...")
    r = requests.get(
        f"{api}/workflows?$filter=name eq '{ACTION_NAME}' and category eq 3"
        f"&$select=workflowid,name,statecode",
        headers=headers
    )
    r.raise_for_status()
    existing = r.json().get("value", [])
    if existing:
        action_id = existing[0]["workflowid"]
        print(f"  Action already exists: {action_id}")
    else:
        # Use Custom API (v9.1+) instead of legacy workflow approach
        print(f"  Creating custom API '{ACTION_NAME}' via customapis endpoint...")
        # First check customapis
        r2 = requests.get(
            f"{api}/customapis?$filter=uniquename eq '{ACTION_NAME}'&$select=customapiid,uniquename",
            headers=headers
        )
        r2.raise_for_status()
        existing_api = r2.json().get("value", [])
        if existing_api:
            action_id = existing_api[0]["customapiid"]
            print(f"  Custom API already exists: {action_id}")
            # For plugin step we need the SDK message - use action name as message name
        else:
            body = {
                "uniquename": ACTION_NAME,
                "name": ACTION_NAME,
                "displayname": "Check Unassigned Cases",
                "description": "Triggers check for cases unassigned past threshold",
                "isfunction": False,
                "isprivate": False,
                "bindingtype": 0,   # Global / unbound
                "allowedcustomprocessingsteptype": 2,  # SyncAndAsync
            }
            cr = requests.post(f"{api}/customapis", headers=headers, json=body)
            if cr.status_code not in (200, 201, 204):
                print(f"  ERROR customapi: {cr.status_code} {cr.text[:500]}")
                # Fall back: no action_id, skip enrollment
                action_id = None
            else:
                action_id = cr.headers.get("OData-EntityId", "").split("(")[-1].rstrip(")")
                print(f"  OK   Custom API created: {action_id}")

    # Enroll in solution (ComponentType 10455 = Custom API)
    if action_id:
        add_to_solution(headers, action_id, 10455)

    # ─── 2. Register SDK message step for UnassignedAlertPlugin ───────────
    print(f"\n[2/3] Registering UnassignedAlertPlugin step on '{ACTION_NAME}'...")

    # Get SDK message for the action
    r = requests.get(
        f"{api}/sdkmessages?$filter=name eq '{ACTION_NAME}'&$select=sdkmessageid",
        headers=headers
    )
    r.raise_for_status()
    msgs = r.json().get("value", [])

    if not msgs:
        print(f"  WARN: SDK message '{ACTION_NAME}' not yet visible (may need activation).")
        print("  The step will need to be registered manually after action activation.")
    else:
        msg_id = msgs[0]["sdkmessageid"]
        print(f"  SDK message found: {msg_id}")

        # Check existing steps
        r = requests.get(
            f"{api}/sdkmessageprocessingsteps?"
            f"$filter=eventhandler_plugintype/plugintypeid eq {UNASSIGNED_PLUGIN_TYPE_ID}"
            f" and sdkmessageid/sdkmessageid eq {msg_id}"
            f"&$select=sdkmessageprocessingstepid",
            headers=headers
        )
        r.raise_for_status()
        if r.json().get("value"):
            step_id = r.json()["value"][0]["sdkmessageprocessingstepid"]
            print(f"  Step already exists: {step_id}")
        else:
            body = {
                "name": f"UnassignedAlertPlugin: {ACTION_NAME} Post Async",
                "description": "Alerts team leads about cases unassigned past threshold",
                "rank": 1,
                "stage": 40,   # PostOperation
                "mode": 1,     # Async
                "supporteddeployment": 0,
                "eventhandler_plugintype@odata.bind": f"/plugintypes({UNASSIGNED_PLUGIN_TYPE_ID})",
                "sdkmessageid@odata.bind": f"/sdkmessages({msg_id})",
            }
            cr = requests.post(f"{api}/sdkmessageprocessingsteps", headers=headers, json=body)
            if cr.status_code not in (200, 201, 204):
                print(f"  ERROR: {cr.status_code} {cr.text[:400]}")
            else:
                step_id = cr.headers.get("OData-EntityId", "").split("(")[-1].rstrip(")")
                print(f"  OK   Step registered: {step_id}")
                add_to_solution(headers, step_id, 92)

    # ─── 3. Create minimal scheduled PA flow ──────────────────────────────
    print(f"\n[3/3] Creating minimal scheduled PA flow...")

    FLOW_DEFINITION = {
        "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
        "contentVersion": "1.0.0.0",
        "parameters": {
            "$connections": {"defaultValue": {}, "type": "Object"},
            "$authentication": {"defaultValue": {}, "type": "SecureObject"}
        },
        "triggers": {
            "Recurrence": {
                "recurrence": {
                    "frequency": "Minute",
                    "interval": 30
                },
                "type": "Recurrence"
            }
        },
        "actions": {
            "Perform_an_unbound_action": {
                "inputs": {
                    "host": {
                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                        "connectionName": "shared_commondataserviceforapps",
                        "operationId": "PerformUnboundAction"
                    },
                    "parameters": {
                        "actionName": ACTION_NAME
                    },
                    "authentication": "@parameters('$authentication')"
                },
                "runAfter": {},
                "type": "ApiConnection"
            }
        }
    }

    FLOW_BODY = {
        "properties": {
            "displayName": "IMI - Check Unassigned Cases (Scheduler)",
            "definition": FLOW_DEFINITION,
            "state": "Started"
        }
    }

    # Check existing flow
    r = requests.get(
        f"{api}/workflows?$filter=name eq 'IMI - Check Unassigned Cases (Scheduler)'"
        f" and category eq 5&$select=workflowid,name",
        headers=headers
    )
    r.raise_for_status()
    existing_flows = r.json().get("value", [])
    if existing_flows:
        flow_id = existing_flows[0]["workflowid"]
        print(f"  Scheduled flow already exists: {flow_id}")
    else:
        cr = requests.post(
            f"https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/environments/"
            f"Default-9089d08a-f319-481f-8ce1-37429985f834/flows?api-version=2016-11-01",
            headers={**headers, "Authorization": f"Bearer {token}"},
            json=FLOW_BODY
        )
        if cr.status_code in (200, 201):
            flow_id = cr.json().get("name", "created")
            print(f"  OK   Scheduled flow created: {flow_id}")
        else:
            print(f"  WARN: Could not create flow via Flow API: {cr.status_code} {cr.text[:300]}")
            print("  --> Create manually: Power Automate > New flow > Scheduled > Recurrence 30min")
            print(f"        Action: Dataverse 'Perform an unbound action' > {ACTION_NAME}")

    print("\nDone.")


if __name__ == "__main__":
    main()
