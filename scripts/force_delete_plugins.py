"""force_delete_plugins.py — force delete all steps/types/assembly by IDs"""
import requests, sys
from auth import get_token, get_plugin_headers

api = "https://org1b64fa35.crm.dynamics.com/api/data/v9.2"
ASSEMBLY_ID = "d0b36e56-3970-f111-ab0d-6045bd0a8c1b"
TYPE_IDS = [
    "be105f5d-3970-f111-ab0d-6045bd0a8c1b",  # AutoAssignPlugin
    "bf105f5d-3970-f111-ab0d-6045bd0a8c1b",  # SlaBreachPlugin
    "c0105f5d-3970-f111-ab0d-6045bd0a8c1b",  # DelegationValidationPlugin
    "c1105f5d-3970-f111-ab0d-6045bd0a8c1b",  # UnassignedAlertPlugin
]

token = get_token()
headers = get_plugin_headers('dv-metadata', token)

# Find all steps for any of these types
print("Finding all steps for ImmConnect plugin types...")
step_ids = []
for tid in TYPE_IDS:
    r = requests.get(
        f"{api}/sdkmessageprocessingsteps"
        f"?$filter=eventhandler_plugintype/plugintypeid eq {tid}"
        f"&$select=sdkmessageprocessingstepid,name",
        headers=headers
    )
    for s in r.json().get("value", []):
        step_ids.append((s["sdkmessageprocessingstepid"], s["name"]))

print(f"Found {len(step_ids)} steps:")
for sid, sname in step_ids:
    # Deactivate first if needed
    requests.patch(f"{api}/sdkmessageprocessingsteps({sid})", headers=headers,
                   json={"statecode": 1, "statuscode": 2})
    dr = requests.delete(f"{api}/sdkmessageprocessingsteps({sid})", headers=headers)
    print(f"  Deleted '{sname}': {dr.status_code}")

# Delete types
print("Deleting types...")
for tid in TYPE_IDS:
    dr = requests.delete(f"{api}/plugintypes({tid})", headers=headers)
    print(f"  Type {tid}: {dr.status_code}", "" if dr.status_code in (200,204) else dr.text[:100])

# Delete assembly
print("Deleting assembly...")
dr = requests.delete(f"{api}/pluginassemblies({ASSEMBLY_ID})", headers=headers)
print(f"  Assembly: {dr.status_code}", "" if dr.status_code in (200,204) else dr.text[:200])
if dr.status_code not in (200, 204):
    sys.exit(1)
print("All deleted. Run deploy_plugins.py to re-register at v1.0.0.0")
