"""delete_and_redeploy_plugins.py — delete old assembly, re-register at 1.0.0.0"""
import requests, base64, os, sys
from auth import get_token, get_plugin_headers

DATAVERSE_URL = "https://org1b64fa35.crm.dynamics.com/"
api = f"{DATAVERSE_URL}api/data/v9.2"
ASSEMBLY_ID = "d0b36e56-3970-f111-ab0d-6045bd0a8c1b"

token = get_token()
headers = get_plugin_headers('dv-metadata', token)

# 1. Delete steps
print("Deleting plugin steps...")
r = requests.get(
    f"{api}/sdkmessageprocessingsteps?$select=sdkmessageprocessingstepid,name",
    headers=headers
)
for s in r.json().get("value", []):
    if any(x in s["name"] for x in ["AutoAssign", "SlaBreach", "Delegation", "Unassigned"]):
        dr = requests.delete(
            f"{api}/sdkmessageprocessingsteps({s['sdkmessageprocessingstepid']})",
            headers=headers
        )
        print(f"  Deleted step '{s['name']}': {dr.status_code}")

# 2. Delete plugin types
print("Deleting plugin types...")
r = requests.get(
    f"{api}/plugintypes?$filter=pluginassemblyid/pluginassemblyid eq {ASSEMBLY_ID}"
    f"&$select=plugintypeid,typename",
    headers=headers
)
for t in r.json().get("value", []):
    dr = requests.delete(f"{api}/plugintypes({t['plugintypeid']})", headers=headers)
    print(f"  Deleted type '{t['typename']}': {dr.status_code}")

# 3. Delete assembly
print("Deleting assembly...")
dr = requests.delete(f"{api}/pluginassemblies({ASSEMBLY_ID})", headers=headers)
print(f"  Delete assembly: {dr.status_code}")
if dr.status_code not in (200, 204):
    print(f"  Response: {dr.text[:300]}")
    print("Assembly delete failed — may still have dependencies")
    sys.exit(1)

print("Done — run deploy_plugins.py to re-register at 1.0.0.0")
