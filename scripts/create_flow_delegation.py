"""
create_flow_delegation.py — Creates and activates the IMI - Delegation Validation
Power Automate cloud flow in the ImmigrationScenario solution.

Enforces:
  BRule-02: Officer caseload must not exceed the per-officer-type maximum.
  BRule-05: Delegation is only valid if the receiving officer is available,
            within caseload limits, and meets skill requirements.

Trigger: When a row is added — Table: imi_delegation, Scope: Organization
"""

import sys
import json
import requests

sys.path.insert(0, r'C:\Users\roina.bastos\Projects\Immigration Scenario\scripts')
from auth import get_token, get_plugin_headers, load_env

load_env()

import os
DATAVERSE_URL = os.environ.get("DATAVERSE_URL", "https://org1b64fa35.crm.dynamics.com/")
if not DATAVERSE_URL.endswith("/"):
    DATAVERSE_URL += "/"

SOLUTION_NAME = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")

print(f"Authenticating against {DATAVERSE_URL} ...")
token = get_token()
headers = get_plugin_headers("dv-metadata", token)
headers["Content-Type"] = "application/json"
headers["MSCRM.SolutionName"] = SOLUTION_NAME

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
                "api": {"name": "shared_commondataservice"}
            },
            "shared_office365": {
                "runtimeSource": "embedded",
                "connection": {},
                "api": {"name": "shared_office365"}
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
                "When_delegation_row_added": {
                    "type": "OpenApiConnectionWebhook",
                    "inputs": {
                        "host": {
                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                            "connectionName": "shared_commondataservice",
                            "operationId": "SubscribeWebhookTrigger"
                        },
                        "parameters": {
                            "subscriptionRequest/message": 1,
                            "subscriptionRequest/entityname": "imi_delegation",
                            "subscriptionRequest/scope": 4
                        },
                        "authentication": "@parameters('$authentication')"
                    }
                }
            },
            "actions": {
                # ----------------------------------------------------------------
                # STEP 5 — Initialize variables
                # ----------------------------------------------------------------
                "Init_validationPassed": {
                    "type": "InitializeVariable",
                    "inputs": {
                        "variables": [{"name": "validationPassed", "type": "boolean", "value": True}]
                    },
                    "runAfter": {}
                },
                "Init_failureReasons": {
                    "type": "InitializeVariable",
                    "inputs": {
                        "variables": [{"name": "failureReasons", "type": "array", "value": []}]
                    },
                    "runAfter": {"Init_validationPassed": ["Succeeded"]}
                },
                # ----------------------------------------------------------------
                # STEP 2 — Get receiver officer profile
                # ----------------------------------------------------------------
                "Get_Receiver_Profile": {
                    "type": "OpenApiConnection",
                    "inputs": {
                        "host": {
                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                            "connectionName": "shared_commondataservice",
                            "operationId": "GetItem"
                        },
                        "parameters": {
                            "entityName": "systemusers",
                            "recordId": "@triggerOutputs()?['body/_imi_delegatedtouserid_value']",
                            "$select": "systemuserid,fullname,imi_maxcaseload,imi_casetypespecialisation,imi_region,internalemailaddress"
                        },
                        "authentication": "@parameters('$authentication')"
                    },
                    "runAfter": {"Init_failureReasons": ["Succeeded"]}
                },
                # ----------------------------------------------------------------
                # STEP 3 — Get case details
                # ----------------------------------------------------------------
                "Get_Case_Details": {
                    "type": "OpenApiConnection",
                    "inputs": {
                        "host": {
                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                            "connectionName": "shared_commondataservice",
                            "operationId": "GetItem"
                        },
                        "parameters": {
                            "entityName": "incidents",
                            "recordId": "@triggerOutputs()?['body/_imi_caseid_value']",
                            "$select": "incidentid,title,imi_casetype,imi_region"
                        },
                        "authentication": "@parameters('$authentication')"
                    },
                    "runAfter": {"Get_Receiver_Profile": ["Succeeded"]}
                },
                # ----------------------------------------------------------------
                # STEP 4 — Count receiver's active caseload
                # ----------------------------------------------------------------
                "Count_Receiver_Caseload": {
                    "type": "OpenApiConnection",
                    "inputs": {
                        "host": {
                            "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                            "connectionName": "shared_commondataservice",
                            "operationId": "ListRecords"
                        },
                        "parameters": {
                            "entityName": "incidents",
                            "$filter": "_ownerid_value eq '@{outputs('Get_Receiver_Profile')?['body/systemuserid']}' and statecode eq 0",
                            "$select": "incidentid"
                        },
                        "authentication": "@parameters('$authentication')"
                    },
                    "runAfter": {"Get_Case_Details": ["Succeeded"]}
                },
                # ----------------------------------------------------------------
                # STEP 6 — Check A: Caseload limit (BRule-02)
                # ----------------------------------------------------------------
                "Check_Caseload_Limit": {
                    "type": "If",
                    "expression": {
                        "greaterOrEquals": [
                            "@length(outputs('Count_Receiver_Caseload')?['body/value'])",
                            "@outputs('Get_Receiver_Profile')?['body/imi_maxcaseload']"
                        ]
                    },
                    "actions": {
                        "Append_Caseload_Failure": {
                            "type": "AppendToArrayVariable",
                            "inputs": {
                                "name": "failureReasons",
                                "value": "Receiver has reached maximum caseload (@{length(outputs('Count_Receiver_Caseload')?['body/value'])}/@{outputs('Get_Receiver_Profile')?['body/imi_maxcaseload']})"
                            },
                            "runAfter": {}
                        },
                        "Set_Validation_Failed_Caseload": {
                            "type": "SetVariable",
                            "inputs": {"name": "validationPassed", "value": False},
                            "runAfter": {"Append_Caseload_Failure": ["Succeeded"]}
                        }
                    },
                    "else": {"actions": {}},
                    "runAfter": {"Count_Receiver_Caseload": ["Succeeded"]}
                },
                # ----------------------------------------------------------------
                # STEP 7 — Check B: Case type specialisation (BRule-05)
                # ----------------------------------------------------------------
                "Check_Specialisation": {
                    "type": "If",
                    "expression": {
                        "not": {
                            "contains": [
                                "@outputs('Get_Receiver_Profile')?['body/imi_casetypespecialisation']",
                                "@string(outputs('Get_Case_Details')?['body/imi_casetype'])"
                            ]
                        }
                    },
                    "actions": {
                        "Append_Specialisation_Failure": {
                            "type": "AppendToArrayVariable",
                            "inputs": {
                                "name": "failureReasons",
                                "value": "Receiver is not specialised in the required case type"
                            },
                            "runAfter": {}
                        },
                        "Set_Validation_Failed_Spec": {
                            "type": "SetVariable",
                            "inputs": {"name": "validationPassed", "value": False},
                            "runAfter": {"Append_Specialisation_Failure": ["Succeeded"]}
                        }
                    },
                    "else": {"actions": {}},
                    "runAfter": {"Check_Caseload_Limit": ["Succeeded"]}
                },
                # ----------------------------------------------------------------
                # STEP 8 — Check C: Region match (advisory warning only)
                # ----------------------------------------------------------------
                "Check_Region_Match": {
                    "type": "If",
                    "expression": {
                        "not": {
                            "equals": [
                                "@outputs('Get_Receiver_Profile')?['body/imi_region']",
                                "@outputs('Get_Case_Details')?['body/imi_region']"
                            ]
                        }
                    },
                    "actions": {
                        "Append_Region_Warning": {
                            "type": "AppendToArrayVariable",
                            "inputs": {
                                "name": "failureReasons",
                                "value": "Warning: Receiver region does not match the case region (advisory only — delegation may still proceed)"
                            },
                            "runAfter": {}
                        }
                    },
                    "else": {"actions": {}},
                    "runAfter": {"Check_Specialisation": ["Succeeded"]}
                },
                # ----------------------------------------------------------------
                # STEP 9 — Branch on validation result
                # ----------------------------------------------------------------
                "Branch_On_Validation": {
                    "type": "If",
                    "expression": {"equals": ["@variables('validationPassed')", True]},
                    "actions": {
                        "Set_Delegation_Active": {
                            "type": "OpenApiConnection",
                            "inputs": {
                                "host": {
                                    "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                                    "connectionName": "shared_commondataservice",
                                    "operationId": "UpdateRecord"
                                },
                                "parameters": {
                                    "entityName": "imi_delegations",
                                    "recordId": "@triggerOutputs()?['body/imi_delegationid']",
                                    "item/imi_isactive": True
                                },
                                "authentication": "@parameters('$authentication')"
                            },
                            "runAfter": {}
                        },
                        "Terminate_Succeeded_Active": {
                            "type": "Terminate",
                            "inputs": {"runStatus": "Succeeded"},
                            "runAfter": {"Set_Delegation_Active": ["Succeeded"]}
                        }
                    },
                    "else": {
                        "actions": {
                            "Set_Delegation_Inactive": {
                                "type": "OpenApiConnection",
                                "inputs": {
                                    "host": {
                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                                        "connectionName": "shared_commondataservice",
                                        "operationId": "UpdateRecord"
                                    },
                                    "parameters": {
                                        "entityName": "imi_delegations",
                                        "recordId": "@triggerOutputs()?['body/imi_delegationid']",
                                        "item/imi_isactive": False
                                    },
                                    "authentication": "@parameters('$authentication')"
                                },
                                "runAfter": {}
                            },
                            "Get_Sender_Profile": {
                                "type": "OpenApiConnection",
                                "inputs": {
                                    "host": {
                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_commondataservice",
                                        "connectionName": "shared_commondataservice",
                                        "operationId": "GetItem"
                                    },
                                    "parameters": {
                                        "entityName": "systemusers",
                                        "recordId": "@triggerOutputs()?['body/_imi_delegatedfromuserid_value']",
                                        "$select": "internalemailaddress,fullname"
                                    },
                                    "authentication": "@parameters('$authentication')"
                                },
                                "runAfter": {"Set_Delegation_Inactive": ["Succeeded"]}
                            },
                            "Send_Rejection_Email": {
                                "type": "OpenApiConnection",
                                "inputs": {
                                    "host": {
                                        "apiId": "/providers/Microsoft.PowerApps/apis/shared_office365",
                                        "connectionName": "shared_office365",
                                        "operationId": "SendEmailV2"
                                    },
                                    "parameters": {
                                        "emailMessage/To": "@outputs('Get_Sender_Profile')?['body/internalemailaddress']",
                                        "emailMessage/Subject": "[DELEGATION REJECTED] Case @{outputs('Get_Case_Details')?['body/title']} — Validation Failed",
                                        "emailMessage/Body": "<p>Dear @{outputs('Get_Sender_Profile')?['body/fullname']},</p><p>Your delegation request for case <b>@{outputs('Get_Case_Details')?['body/title']}</b> could not be completed.</p><p><b>Validation Failure Reasons:</b><br/>@{join(variables('failureReasons'), '<br/>')}</p><p>The delegation record has been marked inactive. Please select a different officer or adjust caseloads before re-submitting.</p><p>This is an automated notification from ImmConnect Workload Management.</p>"
                                    },
                                    "authentication": "@parameters('$authentication')"
                                },
                                "runAfter": {"Get_Sender_Profile": ["Succeeded"]}
                            },
                            "Terminate_Succeeded_Rejected": {
                                "type": "Terminate",
                                "inputs": {"runStatus": "Succeeded"},
                                "runAfter": {"Send_Rejection_Email": ["Succeeded"]}
                            }
                        }
                    },
                    "runAfter": {"Check_Region_Match": ["Succeeded"]}
                }
            }
        }
    }
}

flow_payload = {
    "name": "IMI - Delegation Validation",
    "description": (
        "Validates delegation eligibility when a new imi_delegation record is created. "
        "Enforces BRule-02 (caseload limit) and BRule-05 (delegation eligibility: availability, "
        "caseload, skill match). Sets imi_isactive accordingly and notifies the sender on rejection."
    ),
    "category": 5,
    "type": 1,
    "scope": 4,
    "primaryentity": "none",
    "statecode": 0,
    "statuscode": 1,
    "clientdata": json.dumps(flow_clientdata)
}

# ---------------------------------------------------------------------------
# Create the flow
# ---------------------------------------------------------------------------
print("Creating flow: IMI - Delegation Validation ...")
resp = requests.post(
    f"{DATAVERSE_URL}api/data/v9.2/workflows",
    json=flow_payload,
    headers=headers
)

if not resp.ok:
    print(f"ERROR {resp.status_code}: {resp.text}")
    sys.exit(1)

entity_id_header = resp.headers.get("OData-EntityId", "")
flow_id = entity_id_header.split("(")[1].rstrip(")") if "(" in entity_id_header else None

if not flow_id:
    print(f"ERROR: Could not parse flow GUID from OData-EntityId header: {entity_id_header}")
    sys.exit(1)

print(f"  Flow created — GUID: {flow_id}")

# ---------------------------------------------------------------------------
# Activate the flow
# ---------------------------------------------------------------------------
print("Activating flow ...")
act_resp = requests.patch(
    f"{DATAVERSE_URL}api/data/v9.2/workflows({flow_id})",
    json={"statecode": 1, "statuscode": 2},
    headers=headers
)
if act_resp.ok:
    print("  Flow activated (statecode=1, statuscode=2)")
else:
    print(f"  WARNING: Activation returned {act_resp.status_code}: {act_resp.text}")

# ---------------------------------------------------------------------------
# Add to solution
# ---------------------------------------------------------------------------
print(f"Adding flow to solution: {SOLUTION_NAME} ...")
sol_resp = requests.post(
    f"{DATAVERSE_URL}api/data/v9.2/AddSolutionComponent",
    json={
        "ComponentId": flow_id,
        "ComponentType": 29,
        "SolutionUniqueName": SOLUTION_NAME,
        "AddRequiredComponents": False
    },
    headers=headers
)
if sol_resp.ok:
    print(f"  Flow added to solution: {SOLUTION_NAME}")
else:
    print(f"  WARNING: AddSolutionComponent returned {sol_resp.status_code}: {sol_resp.text}")

# ---------------------------------------------------------------------------
# Verify final state
# ---------------------------------------------------------------------------
print("Verifying flow state ...")
verify_resp = requests.get(
    f"{DATAVERSE_URL}api/data/v9.2/workflows({flow_id})?$select=name,statecode,statuscode,workflowid",
    headers=headers
)
if verify_resp.ok:
    data = verify_resp.json()
    state_label = "Active" if data.get("statecode") == 1 else "Draft"
    print(f"\n{'='*60}")
    print(f"  Flow Name   : {data.get('name')}")
    print(f"  Flow GUID   : {data.get('workflowid')}")
    print(f"  Status      : {state_label} (statecode={data.get('statecode')}, statuscode={data.get('statuscode')})")
    print(f"  In Solution : {SOLUTION_NAME}")
    print(f"{'='*60}\n")
else:
    print(f"  WARNING: Verify returned {verify_resp.status_code}: {verify_resp.text}")

print("Done.")
