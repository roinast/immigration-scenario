"""
deploy_plugins.py
Registers ImmConnect.Plugins assembly + plugin types + steps in Dataverse.
Enrolls assembly in ImmigrationScenario solution.
Safe to re-run: skips if assembly already registered (matches by name).
"""

import base64, json, sys, os
from auth import get_client, get_token, get_plugin_headers

DATAVERSE_URL = os.environ.get("DATAVERSE_URL", "https://org1b64fa35.crm.dynamics.com/")
SOLUTION_NAME = os.environ.get("SOLUTION_NAME", "ImmigrationScenario")
DLL_PATH = os.path.join(os.path.dirname(__file__), "..", "plugins", "ImmConnect.Plugins",
                        "bin", "Release", "net462", "ImmConnect.Plugins.dll")
ASSEMBLY_NAME = "ImmConnect.Plugins"
ASSEMBLY_VERSION = "1.0.0.0"

# Plugin step definitions
# (pluginTypeName, message, primaryEntity, stage, mode, filteringAttributes, description)
# stage: 20=Pre-validation, 40=Pre-operation, 10=PreValidation, PreOperation=20, PostOperation=40
# mode: 0=Synchronous, 1=Asynchronous
STEPS = [
    {
        "pluginType": "ImmConnect.Plugins.AutoAssignPlugin",
        "message": "Create",
        "primaryEntity": "incident",
        "stage": 40,          # PostOperation
        "mode": 1,            # Async
        "rank": 1,
        "name": "AutoAssignPlugin: incident Post-Create Async",
        "description": "Auto-assigns newly created cases to eligible officers",
        "filteringAttributes": "",
    },
    {
        "pluginType": "ImmConnect.Plugins.SlaBreachPlugin",
        "message": "Update",
        "primaryEntity": "slakpiinstance",
        "stage": 40,          # PostOperation
        "mode": 1,            # Async
        "rank": 1,
        "name": "SlaBreachPlugin: slakpiinstance Post-Update Async",
        "description": "Notifies team on SLA breach/warning",
        "filteringAttributes": "status",
    },
    {
        "pluginType": "ImmConnect.Plugins.DelegationValidationPlugin",
        "message": "Create",
        "primaryEntity": "imi_delegation",
        "stage": 20,          # PreOperation
        "mode": 0,            # Sync
        "rank": 1,
        "name": "DelegationValidationPlugin: imi_delegation Pre-Create Sync",
        "description": "Validates delegation eligibility before record creation",
        "filteringAttributes": "",
    },
    {
        "pluginType": "ImmConnect.Plugins.UnassignedAlertPlugin",
        "message": "imi_CheckUnassignedCases",
        "primaryEntity": "none",
        "stage": 40,          # PostOperation
        "mode": 1,            # Async
        "rank": 1,
        "name": "UnassignedAlertPlugin: imi_CheckUnassignedCases Post Async",
        "description": "Alerts team leads about cases unassigned past threshold",
        "filteringAttributes": "",
    },
]


def add_to_solution(headers, component_id, component_type):
    """Add a component to the ImmigrationScenario solution."""
    import requests
    url = f"{DATAVERSE_URL}api/data/v9.2/AddSolutionComponent"
    body = {
        "ComponentId": component_id,
        "ComponentType": component_type,
        "SolutionUniqueName": SOLUTION_NAME,
        "AddRequiredComponents": False,
    }
    r = requests.post(url, headers=headers, json=body)
    if r.status_code not in (200, 204):
        print(f"  ⚠ AddSolutionComponent({component_type}, {component_id}): {r.status_code} {r.text[:200]}")
    else:
        print(f"  ✅ Enrolled component {component_type} / {component_id}")


def main():
    import requests

    # Read DLL
    dll_abs = os.path.abspath(DLL_PATH)
    if not os.path.exists(dll_abs):
        print(f"❌ DLL not found: {dll_abs}")
        sys.exit(1)

    with open(dll_abs, "rb") as f:
        dll_b64 = base64.b64encode(f.read()).decode("utf-8")
    print(f"✅ DLL loaded ({len(dll_b64)//1024} KB base64)")

    token = get_token()
    headers = get_plugin_headers("dv-metadata", token)
    api = f"{DATAVERSE_URL}api/data/v9.2"

    # ─── 1. Register or reuse assembly ─────────────────────────────────────
    print("\n[1/4] Registering plugin assembly...")
    r = requests.get(
        f"{api}/pluginassemblies?$filter=name eq '{ASSEMBLY_NAME}'&$select=pluginassemblyid,name,version",
        headers=headers
    )
    r.raise_for_status()
    existing = r.json().get("value", [])

    if existing:
        assembly_id = existing[0]["pluginassemblyid"]
        print(f"  Assembly already exists: {assembly_id} — updating content...")
        patch = requests.patch(
            f"{api}/pluginassemblies({assembly_id})",
            headers=headers,
            json={"content": dll_b64, "version": ASSEMBLY_VERSION}
        )
        if patch.status_code not in (200, 204):
            print(f"  WARN patch failed: {patch.status_code} {patch.text[:300]}")
        else:
            print(f"  ✅ Assembly updated")
    else:
        body = {
            "name": ASSEMBLY_NAME,
            "version": ASSEMBLY_VERSION,
            "culture": "neutral",
            "publickeytoken": "null",
            "sourcetype": 0,          # Database
            "isolationmode": 2,        # Sandbox
            "content": dll_b64,
        }
        cr = requests.post(f"{api}/pluginassemblies", headers=headers, json=body)
        if cr.status_code not in (200, 201, 204):
            print(f"❌ Assembly registration failed: {cr.status_code} {cr.text[:500]}")
            sys.exit(1)
        assembly_id = cr.headers.get("OData-EntityId", "").split("(")[-1].rstrip(")")
        print(f"  ✅ Assembly registered: {assembly_id}")

    # Enroll assembly in solution (ComponentType 91 = PluginAssembly)
    add_to_solution(headers, assembly_id, 91)

    # ─── 2. Discover / register plugin types ───────────────────────────────
    print("\n[2/4] Registering plugin types...")
    r = requests.get(
        f"{api}/plugintypes?$filter=pluginassemblyid/pluginassemblyid eq {assembly_id}"
        f"&$select=plugintypeid,typename",
        headers=headers
    )
    r.raise_for_status()
    existing_types = {pt["typename"]: pt["plugintypeid"] for pt in r.json().get("value", [])}

    type_ids = {}
    for step in STEPS:
        tname = step["pluginType"]
        if tname in existing_types:
            type_ids[tname] = existing_types[tname]
            print(f"  ↩ {tname} already registered")
            continue
        body = {
            "typename": tname,
            "friendlyname": tname.split(".")[-1],
            "pluginassemblyid@odata.bind": f"/pluginassemblies({assembly_id})",
        }
        cr = requests.post(f"{api}/plugintypes", headers=headers, json=body)
        if cr.status_code not in (200, 201, 204):
            print(f"  ❌ {tname}: {cr.status_code} {cr.text[:300]}")
            continue
        tid = cr.headers.get("OData-EntityId", "").split("(")[-1].rstrip(")")
        type_ids[tname] = tid
        print(f"  ✅ {tname}: {tid}")
        # Enroll type in solution (ComponentType 90 = PluginType)
        add_to_solution(headers, tid, 90)

    # ─── 3. Resolve SDK message / filter IDs ───────────────────────────────
    print("\n[3/4] Resolving SDK messages...")

    def get_message_id(msg_name):
        r = requests.get(
            f"{api}/sdkmessages?$filter=name eq '{msg_name}'&$select=sdkmessageid",
            headers=headers
        )
        r.raise_for_status()
        vals = r.json().get("value", [])
        return vals[0]["sdkmessageid"] if vals else None

    def get_filter_id(msg_id, entity):
        if entity == "none":
            return None
        r = requests.get(
            f"{api}/sdkmessagefilters?$filter=sdkmessageid/sdkmessageid eq {msg_id}"
            f" and primaryobjecttypecode eq '{entity}'&$select=sdkmessagefilterid",
            headers=headers
        )
        r.raise_for_status()
        vals = r.json().get("value", [])
        return vals[0]["sdkmessagefilterid"] if vals else None

    # ─── 4. Register / update plugin steps ─────────────────────────────────
    print("\n[4/4] Registering plugin steps...")

    for step in STEPS:
        tname = step["pluginType"]
        tid = type_ids.get(tname)
        if not tid:
            print(f"  ⚠ Skipping step for {tname} — type not registered")
            continue

        msg_id = get_message_id(step["message"])
        if not msg_id:
            print(f"  ⚠ SDK message '{step['message']}' not found — skipping")
            continue
        filter_id = get_filter_id(msg_id, step["primaryEntity"])

        # Check if step already exists
        r = requests.get(
            f"{api}/sdkmessageprocessingsteps?$filter=eventhandler_plugintype/plugintypeid eq {tid}"
            f" and sdkmessageid/sdkmessageid eq {msg_id}&$select=sdkmessageprocessingstepid,name",
            headers=headers
        )
        r.raise_for_status()
        existing_steps = r.json().get("value", [])
        if existing_steps:
            step_id = existing_steps[0]["sdkmessageprocessingstepid"]
            print(f"  ↩ Step already exists for {tname}: {step_id}")
            continue

        body = {
            "name": step["name"],
            "description": step["description"],
            "rank": step["rank"],
            "stage": step["stage"],
            "mode": step["mode"],
            "supporteddeployment": 0,  # Server only
            "eventhandler_plugintype@odata.bind": f"/plugintypes({tid})",
            "sdkmessageid@odata.bind": f"/sdkmessages({msg_id})",
        }
        if step.get("filteringAttributes"):
            body["filteringattributes"] = step["filteringAttributes"]
        if filter_id:
            body["sdkmessagefilterid@odata.bind"] = f"/sdkmessagefilters({filter_id})"

        cr = requests.post(f"{api}/sdkmessageprocessingsteps", headers=headers, json=body)
        if cr.status_code not in (200, 201, 204):
            print(f"  ❌ Step for {tname}: {cr.status_code} {cr.text[:400]}")
            continue
        step_id = cr.headers.get("OData-EntityId", "").split("(")[-1].rstrip(")")
        print(f"  ✅ Step registered: {step['name']} → {step_id}")
        # Enroll step in solution (ComponentType 92 = SDKMessageProcessingStep)
        add_to_solution(headers, step_id, 92)

    print("\n🎉 Plugin deployment complete.")


if __name__ == "__main__":
    main()
