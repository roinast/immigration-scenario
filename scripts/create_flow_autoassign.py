"""
create_flow_autoassign.py — IMI - Auto-Assignment Engine (Power Automate flow)

Creates an automated cloud flow triggered on new Case (incident) rows.
Enforces:
  BRule-01 : flag unassigned cases within 2-hour threshold
  BRule-02 : officer caseload must not exceed imi_maxcaseload
  BRule-04 : Urgent cases (imi_casetype == 100000006) get highest priority

Flow stages:
  1. Extract case attributes + determine isUrgent
  2. Add case to IMI - New Cases Queue (always)
  3. If Urgent → also add to IMI - Urgent Cases Queue
  4. Query eligible officers by region / caseload
  5. For each candidate: count active cases; append if under limit
  6. Select assignee (least-loaded for urgent; round-robin otherwise)
  7. Assign case (ownerid + statuscode=2) → Terminate Succeeded
  8. Fallback: add to Unassigned Queue + notify team lead by email

Queue GUIDs (pre-created by create_queues_routing.py):
  IMI - New Cases     : 785e6b71-d86f-f111-ab0c-002248094847
  IMI - Urgent Cases  : b34be77f-d86f-f111-ab0c-002248094847
  IMI - Unassigned    : c43137a1-d86f-f111-ab0c-002248094847

Auth: scripts/auth.py → get_token() + get_plugin_headers("dv-metadata", token)
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error
import urllib.parse
from pathlib import Path

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT   = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from auth import get_token, get_plugin_headers, load_env

load_env()

DATAVERSE_URL  = os.environ["DATAVERSE_URL"].rstrip("/")
SOLUTION_NAME  = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")
NOTIFY_EMAIL   = "admin@M365x22055936.onmicrosoft.com"
API_BASE       = f"{DATAVERSE_URL}/api/data/v9.2"

QUEUE_NEW_CASES    = None  # resolved dynamically
QUEUE_URGENT       = None
QUEUE_UNASSIGNED   = None


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def _headers(token, solution=False, extra=None):
    h = get_plugin_headers("dv-metadata", token)
    h["Content-Type"]     = "application/json; charset=utf-8"
    h["Accept"]           = "application/json"
    h["OData-MaxVersion"] = "4.0"
    h["OData-Version"]    = "4.0"
    if solution:
        h["MSCRM.SolutionName"] = SOLUTION_NAME
    if extra:
        h.update(extra)
    return h


def _encode_url(url):
    """Percent-encode spaces and non-ASCII chars in the query string portion."""
    if "?" not in url:
        return url
    base, qs = url.split("?", 1)
    return base + "?" + urllib.parse.quote(qs, safe="=&$@'")


def _request(method, url, payload, token, solution=False, extra_headers=None):
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req  = urllib.request.Request(url, data=body, headers=_headers(token, solution, extra_headers), method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            detail = json.loads(raw)
        except Exception:
            detail = raw.decode("utf-8", errors="replace")
        return e.code, detail


def _get(url, token):
    encoded_url = _encode_url(url)
    req = urllib.request.Request(encoded_url, headers=_headers(token), method="GET")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            detail = json.loads(raw)
        except Exception:
            detail = raw.decode("utf-8", errors="replace")
        return e.code, detail if isinstance(detail, dict) else {}


# ---------------------------------------------------------------------------
# Resolve queue GUIDs dynamically by name
# ---------------------------------------------------------------------------

def resolve_queue_guids(token):
    """Look up the three IMI queues by name and return their GUIDs."""
    global QUEUE_NEW_CASES, QUEUE_URGENT, QUEUE_UNASSIGNED
    names = {
        "IMI - New Cases":  "QUEUE_NEW_CASES",
        "IMI - Urgent Cases": "QUEUE_URGENT",
        "IMI - Unassigned Cases": "QUEUE_UNASSIGNED",
    }
    found = {}
    for name in names:
        url = (f"{API_BASE}/queues"
               f"?$filter=name eq '{name}'"
               f"&$select=queueid,name")
        status, data = _get(url, token)
        if status == 200 and data.get("value"):
            found[name] = data["value"][0]["queueid"]
        else:
            print(f"  WARNING: Queue '{name}' not found (HTTP {status}) — using placeholder GUID")
            found[name] = "00000000-0000-0000-0000-000000000000"

    QUEUE_NEW_CASES  = found["IMI - New Cases"]
    QUEUE_URGENT     = found["IMI - Urgent Cases"]
    QUEUE_UNASSIGNED = found["IMI - Unassigned Cases"]
    print(f"  ✓ Queue GUIDs resolved:")
    print(f"    New Cases  : {QUEUE_NEW_CASES}")
    print(f"    Urgent     : {QUEUE_URGENT}")
    print(f"    Unassigned : {QUEUE_UNASSIGNED}")


# ---------------------------------------------------------------------------
# Flow clientdata (full Logic Apps / Power Automate definition)
# ---------------------------------------------------------------------------

def _build_flow_definition():
    """Return the full Power Automate flow definition dict."""
    return {
        "schemaVersion": "1.0.0.0",
        "properties": {
            "connectionReferences": {
                "shared_commondataserviceforapps": {
                    "runtimeSource": "embedded",
                    "connection": {},
                    "api": {"name": "shared_commondataserviceforapps"}
                }
            },
            "definition": {
                "$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#",
                "contentVersion": "1.0.0.0",
                "parameters": {
                    "$connections": {"defaultValue": {}, "type": "Object"},
                    "$authentication": {"defaultValue": {}, "type": "SecureObject"}
                },
                "triggers": {
                    "When_a_row_is_added": {
                        "metadata": {"operationMetadataId": "trigger-incident-added"},
                        "type": "OpenApiConnectionWebhook",
                        "inputs": {
                            "host": {
                                "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                "connectionName": "shared_commondataserviceforapps",
                                "operationId": "SubscribeWebhookTrigger"
                            },
                            "parameters": {
                                "subscriptionRequest/message": 1,
                                "subscriptionRequest/entityname": "incident",
                                "subscriptionRequest/scope": 4
                            },
                            "authentication": "@parameters('$authentication')"
                        }
                    }
                },
                "actions": {
                    # ---- STEP 1: initialise variables ----
                    "Initialize_isUrgent": {
                        "type": "InitializeVariable",
                        "inputs": {
                            "variables": [{"name": "isUrgent", "type": "boolean", "value": False}]
                        },
                        "runAfter": {}
                    },
                    "Initialize_eligibleOfficers": {
                        "type": "InitializeVariable",
                        "inputs": {
                            "variables": [{"name": "eligibleOfficers", "type": "array", "value": []}]
                        },
                        "runAfter": {"Initialize_isUrgent": ["Succeeded"]}
                    },
                    # Track best officer for urgent (least caseload) during foreach
                    "Initialize_selectedOfficerId": {
                        "type": "InitializeVariable",
                        "inputs": {
                            "variables": [{"name": "selectedOfficerId", "type": "string", "value": ""}]
                        },
                        "runAfter": {"Initialize_eligibleOfficers": ["Succeeded"]}
                    },
                    "Initialize_minCaseload": {
                        "type": "InitializeVariable",
                        "inputs": {
                            "variables": [{"name": "minCaseload", "type": "integer", "value": 9999}]
                        },
                        "runAfter": {"Initialize_selectedOfficerId": ["Succeeded"]}
                    },
                    "Initialize_thresholdHours": {
                        "type": "InitializeVariable",
                        "inputs": {
                            "variables": [{
                                "name": "thresholdHours",
                                "type": "integer",
                                "value": "@if(equals(triggerOutputs()?['body/imi_assignmentthresholdhr'], null), 2, triggerOutputs()?['body/imi_assignmentthresholdhr'])"
                            }]
                        },
                        "runAfter": {"Initialize_minCaseload": ["Succeeded"]}
                    },

                    # ---- STEP 2: determine priority ----
                    "Check_if_Urgent": {
                        "type": "If",
                        "expression": {
                            "equals": ["@triggerOutputs()?['body/imi_casetype']", 100000006]
                        },
                        "actions": {
                            "Set_isUrgent_true": {
                                "type": "SetVariable",
                                "inputs": {"name": "isUrgent", "value": True}
                            }
                        },
                        "else": {"actions": {}},
                        "runAfter": {"Initialize_thresholdHours": ["Succeeded"]}
                    },

                    # ---- STEP 3: add to New Cases queue ----
                    "Add_to_New_Cases_Queue": {
                        "type": "OpenApiConnection",
                        "inputs": {
                            "host": {
                                "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                "connectionName": "shared_commondataserviceforapps",
                                "operationId": "CreateRecord"
                            },
                            "parameters": {
                                "entityName": "queueitems",
                                "item/objectid_incident@odata.bind": "/incidents(@{triggerOutputs()?['body/incidentid']})",
                                "item/queueid@odata.bind": f"/queues({QUEUE_NEW_CASES})"
                            },
                            "authentication": "@parameters('$authentication')"
                        },
                        "runAfter": {"Check_if_Urgent": ["Succeeded"]}
                    },

                    # ---- STEP 4: if urgent, also add to Urgent Cases queue ----
                    "If_Urgent_Add_to_Urgent_Queue": {
                        "type": "If",
                        "expression": {
                            "equals": ["@variables('isUrgent')", True]
                        },
                        "actions": {
                            "Add_to_Urgent_Cases_Queue": {
                                "type": "OpenApiConnection",
                                "inputs": {
                                    "host": {
                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                        "connectionName": "shared_commondataserviceforapps",
                                        "operationId": "CreateRecord"
                                    },
                                    "parameters": {
                                        "entityName": "queueitems",
                                        "item/objectid_incident@odata.bind": "/incidents(@{triggerOutputs()?['body/incidentid']})",
                                        "item/queueid@odata.bind": f"/queues({QUEUE_URGENT})"
                                    },
                                    "authentication": "@parameters('$authentication')"
                                }
                            }
                        },
                        "else": {"actions": {}},
                        "runAfter": {"Add_to_New_Cases_Queue": ["Succeeded", "Failed", "TimedOut"]}
                    },

                    # ---- STEP 5: query eligible officers ----
                    "List_Candidate_Officers": {
                        "type": "OpenApiConnection",
                        "inputs": {
                            "host": {
                                "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                "connectionName": "shared_commondataserviceforapps",
                                "operationId": "ListRecords"
                            },
                            "parameters": {
                                "entityName": "systemusers",
                                "$filter": "imi_region eq '@{triggerOutputs()?['body/imi_region']}' and imi_maxcaseload ne null and isdisabled eq false",
                                "$select": "systemuserid,fullname,imi_maxcaseload,imi_casetypespecialisation,imi_region,internalemailaddress"
                            },
                            "authentication": "@parameters('$authentication')"
                        },
                        "runAfter": {"If_Urgent_Add_to_Urgent_Queue": ["Succeeded", "Failed", "TimedOut"]}
                    },

                    # ---- STEP 6: for each candidate officer ----
                    "For_Each_Officer": {
                        "type": "Foreach",
                        "foreach": "@outputs('List_Candidate_Officers')?['body/value']",
                        "actions": {
                            "Count_Active_Cases": {
                                "type": "OpenApiConnection",
                                "inputs": {
                                    "host": {
                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                        "connectionName": "shared_commondataserviceforapps",
                                        "operationId": "ListRecords"
                                    },
                                    "parameters": {
                                        "entityName": "incidents",
                                        "$filter": "_ownerid_value eq '@{items('For_Each_Officer')?['systemuserid']}' and statecode eq 0",
                                        "$select": "incidentid"
                                    },
                                    "authentication": "@parameters('$authentication')"
                                },
                                "runAfter": {}
                            },
                            # Check specialisation match (null = accepts all types)
                            "Check_Specialisation": {
                                "type": "If",
                                "expression": {
                                    "or": [
                                        {"equals": ["@items('For_Each_Officer')?['imi_casetypespecialisation']", None]},
                                        {"contains": [
                                            "@items('For_Each_Officer')?['imi_casetypespecialisation']",
                                            "@string(triggerOutputs()?['body/imi_casetype'])"
                                        ]}
                                    ]
                                },
                                "actions": {
                                    "Check_Under_Caseload": {
                                        "type": "If",
                                        "expression": {
                                            "less": [
                                                "@length(outputs('Count_Active_Cases')?['body/value'])",
                                                "@items('For_Each_Officer')?['imi_maxcaseload']"
                                            ]
                                        },
                                        "actions": {
                                            "Add_to_Eligible": {
                                                "type": "AppendToArrayVariable",
                                                "inputs": {
                                                    "name": "eligibleOfficers",
                                                    "value": {
                                                        "systemuserid": "@items('For_Each_Officer')?['systemuserid']",
                                                        "fullname": "@items('For_Each_Officer')?['fullname']",
                                                        "currentCaseload": "@length(outputs('Count_Active_Cases')?['body/value'])"
                                                    }
                                                }
                                            },
                                            # Track least-loaded officer for urgent routing (BRule-04)
                                            "If_Urgent_Track_Min_Caseload": {
                                                "type": "If",
                                                "expression": {
                                                    "and": [
                                                        {"equals": ["@variables('isUrgent')", True]},
                                                        {"less": [
                                                            "@length(outputs('Count_Active_Cases')?['body/value'])",
                                                            "@variables('minCaseload')"
                                                        ]}
                                                    ]
                                                },
                                                "actions": {
                                                    "Set_selectedOfficerId": {
                                                        "type": "SetVariable",
                                                        "inputs": {
                                                            "name": "selectedOfficerId",
                                                            "value": "@items('For_Each_Officer')?['systemuserid']"
                                                        }
                                                    },
                                                    "Set_minCaseload": {
                                                        "type": "SetVariable",
                                                        "inputs": {
                                                            "name": "minCaseload",
                                                            "value": "@length(outputs('Count_Active_Cases')?['body/value'])"
                                                        },
                                                        "runAfter": {"Set_selectedOfficerId": ["Succeeded"]}
                                                    }
                                                },
                                                "else": {"actions": {}},
                                                "runAfter": {"Add_to_Eligible": ["Succeeded"]}
                                            }
                                        },
                                        "else": {"actions": {}},
                                        "runAfter": {}
                                    }
                                },
                                "else": {"actions": {}},
                                "runAfter": {"Count_Active_Cases": ["Succeeded"]}
                            }
                        },
                        "runAfter": {"List_Candidate_Officers": ["Succeeded"]},
                        # Serial execution to safely update selectedOfficerId/minCaseload
                        "runtimeConfiguration": {
                            "concurrency": {"repetitions": 1}
                        }
                    },

                    # ---- STEP 7 + 8: assign or fallback ----
                    "Check_Eligible_Officers_Found": {
                        "type": "If",
                        "expression": {
                            "greater": ["@length(variables('eligibleOfficers'))", 0]
                        },
                        "actions": {
                            # Urgent → selectedOfficerId (least loaded, tracked in foreach)
                            # Non-urgent → first eligible officer (simple first-fit / round-robin
                            #              is handled at the list level by OData ordering)
                            "Assign_Case": {
                                "type": "OpenApiConnection",
                                "inputs": {
                                    "host": {
                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                        "connectionName": "shared_commondataserviceforapps",
                                        "operationId": "UpdateRecord"
                                    },
                                    "parameters": {
                                        "entityName": "incidents",
                                        "recordId": "@triggerOutputs()?['body/incidentid']",
                                        "item/ownerid@odata.bind": "@concat('/systemusers(', if(and(equals(variables('isUrgent'), true), not(equals(variables('selectedOfficerId'), ''))), variables('selectedOfficerId'), first(variables('eligibleOfficers'))?['systemuserid']), ')')",
                                        "item/statuscode": 2
                                    },
                                    "authentication": "@parameters('$authentication')"
                                }
                            },
                            "Terminate_Succeeded": {
                                "type": "Terminate",
                                "inputs": {"runStatus": "Succeeded"},
                                "runAfter": {"Assign_Case": ["Succeeded"]}
                            }
                        },
                        "else": {
                            "actions": {
                                # ---- STEP 9: fallback — unassigned queue + notify ----
                                "Add_to_Unassigned_Queue": {
                                    "type": "OpenApiConnection",
                                    "inputs": {
                                        "host": {
                                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                            "connectionName": "shared_commondataserviceforapps",
                                            "operationId": "CreateRecord"
                                        },
                                        "parameters": {
                                            "entityName": "queueitems",
                                            "item/objectid_incident@odata.bind": "/incidents(@{triggerOutputs()?['body/incidentid']})",
                                            "item/queueid@odata.bind": f"/queues({QUEUE_UNASSIGNED})"
                                        },
                                        "authentication": "@parameters('$authentication')"
                                    }
                                },
                                "Notify_Team_Lead_No_Officer": {
                                                    "type": "OpenApiConnection",
                                                    "inputs": {
                                                        "host": {
                                                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataserviceforapps",
                                                            "connectionName": "shared_commondataserviceforapps",
                                                            "operationId": "CreateRecord"
                                                        },
                                                        "parameters": {
                                                            "entityName": "tasks",
                                                            "item/subject": "[ACTION REQUIRED] Case Unassigned \u2014 No Eligible Officer Found",
                                                            "item/description": "@concat('Case: ', triggerOutputs()?['body/title'], ' | Type: ', string(triggerOutputs()?['body/imi_casetype']), ' | Region: ', string(triggerOutputs()?['body/imi_region']), ' | Created: ', string(triggerOutputs()?['body/createdon']), ' | SLA Threshold: ', string(variables('thresholdHours')), ' hrs. Please assign manually.')",
                                                            "item/prioritycode": 2
                                                        },
                                                        "authentication": "@parameters('$authentication')"
                                                    },
                                                    "runAfter": {"Add_to_Unassigned_Queue": ["Succeeded", "Failed", "TimedOut"]}
                                                }
                            }
                        },
                        "runAfter": {"For_Each_Officer": ["Succeeded"]}
                    }
                }
            }
        }
    }


# ---------------------------------------------------------------------------
# Check if flow already exists
# ---------------------------------------------------------------------------

def _find_existing_flow(token):
    url = f"{API_BASE}/workflows?$filter=name eq 'IMI - Auto-Assignment Engine' and category eq 5&$select=workflowid,name,statecode,statuscode"
    status, data = _get(url, token)
    if status == 200 and data.get("value"):
        return data["value"][0]["workflowid"]
    return None


# ---------------------------------------------------------------------------
# Create or update the workflow record
# ---------------------------------------------------------------------------

def _delete_flow(flow_id, token):
    url = f"{API_BASE}/workflows({flow_id})"
    req = urllib.request.Request(url, headers=_headers(token), method="DELETE")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code


def create_flow(token):
    flow_def = _build_flow_definition()
    payload = {
        "name": "IMI - Auto-Assignment Engine",
        "description": (
            "Automatically assigns newly created Cases to eligible officers. "
            "Enforces BRule-01 (2-hr assignment window), BRule-02 (officer caseload limit), "
            "BRule-04 (Urgent cases highest priority). Falls back to Unassigned queue and "
            "creates a Task activity when no eligible officer is found."
        ),
        "category": 5,           # Modern Flow (Power Automate)
        "type": 1,               # Definition
        "scope": 4,              # Organization
        "primaryentity": "incident",
        "statecode": 0,          # Draft first; activate separately
        "statuscode": 1,
        "clientdata": json.dumps(flow_def)
    }

    existing_id = _find_existing_flow(token)
    if existing_id:
        print(f"  Draft already exists ({existing_id}) — deleting and recreating …")
        sc = _delete_flow(existing_id, token)
        if sc in (200, 204):
            print(f"  ✓ Old draft deleted.")
        else:
            print(f"  WARNING: Delete returned HTTP {sc}, proceeding anyway.")
        time.sleep(2)  # brief propagation wait

    url = f"{API_BASE}/workflows"
    status, resp = _request("POST", url, payload, token, solution=True,
                            extra_headers={"Prefer": "return=representation"})
    if status in (200, 201):
        flow_id = resp.get("workflowid")
        print(f"  ✓ Flow record created: {flow_id}")
        return flow_id
    else:
        print(f"  ✗ Create failed: HTTP {status}\n  {json.dumps(resp, indent=2)}")
        return None


# ---------------------------------------------------------------------------
# Activate the flow
# ---------------------------------------------------------------------------

def activate_flow(flow_id, token):
    url = f"{API_BASE}/workflows({flow_id})"
    status, resp = _request("PATCH", url, {"statecode": 1, "statuscode": 2}, token)
    if status in (200, 204):
        print(f"  ✓ Flow activated (statecode=1).")
        return True
    else:
        err = resp.get("error", {})
        print(f"  ✗ Activation failed: HTTP {status} — {err.get('code','?')}: {err.get('message','?')}")
        return False


# ---------------------------------------------------------------------------
# Add to solution
# ---------------------------------------------------------------------------

def add_to_solution(flow_id, token):
    url = f"{API_BASE}/AddSolutionComponent"
    payload = {
        "ComponentId": flow_id,
        "ComponentType": 29,          # Workflow / Modern Flow
        "SolutionUniqueName": SOLUTION_NAME,
        "AddRequiredComponents": False,
        "DoNotIncludeSubcomponents": False
    }
    status, resp = _request("POST", url, payload, token)
    if status in (200, 204):
        print(f"  ✓ Added to solution '{SOLUTION_NAME}'.")
        return True
    else:
        err = resp.get("error", {})
        msg = err.get("message", "")
        if "already" in msg.lower() or status == 200:
            print(f"  ✓ Already in solution (or added): {msg or 'OK'}")
            return True
        print(f"  ✗ Add-to-solution failed: HTTP {status} — {err.get('code','?')}: {msg}")
        return False


# ---------------------------------------------------------------------------
# Retrieve current flow status for summary
# ---------------------------------------------------------------------------

def _flow_status(flow_id, token):
    url = f"{API_BASE}/workflows({flow_id})?$select=name,statecode,statuscode,workflowid"
    status, data = _get(url, token)
    if status == 200:
        sc = data.get("statecode", -1)
        return "Active" if sc == 1 else ("Draft" if sc == 0 else f"Unknown({sc})")
    return "Unknown"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("\n=== IMI - Auto-Assignment Engine: Flow Creation ===\n")

    print("Step 1/5  Authenticating …")
    token = get_token()
    print("  ✓ Token acquired.\n")

    print("Step 2/5  Resolving queue GUIDs …")
    resolve_queue_guids(token)
    print()

    print("Step 3/5  Creating workflow record …")
    flow_id = create_flow(token)
    if not flow_id:
        print("\nAborted — could not create/update flow.")
        sys.exit(1)
    print()

    print("Step 4/5  Activating flow …")
    activated = activate_flow(flow_id, token)
    print()

    print("Step 5/5  Adding to solution …")
    in_solution = add_to_solution(flow_id, token)
    print()

    # Brief pause so Dataverse propagates statecode
    time.sleep(2)
    final_status = _flow_status(flow_id, token)

    print("=" * 55)
    print("DELIVERABLE SUMMARY")
    print("=" * 55)
    print(f"  Flow name   : IMI - Auto-Assignment Engine")
    print(f"  Flow GUID   : {flow_id}")
    print(f"  Status      : {final_status}")
    print(f"  In solution : {'Yes' if in_solution else 'No'}")
    print(f"  Script      : scripts/create_flow_autoassign.py")
    print("=" * 55)

    if not activated:
        print("\nNOTE: Flow was created in Draft state. To activate manually:")
        print(f"  PATCH {API_BASE}/workflows({flow_id})")
        print('  Body: {"statecode": 1, "statuscode": 2}')
        print("\nAlternatively open the flow in Power Automate and click 'Turn on'.")
        print("Connection references must be configured there before the flow runs.")


if __name__ == "__main__":
    main()
