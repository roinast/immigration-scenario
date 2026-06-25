"""verify_plugins.py — check plugin deployment state"""
import requests, os
from auth import get_token, get_plugin_headers

token = get_token()
headers = get_plugin_headers('dv-metadata', token)
api = 'https://org1b64fa35.crm.dynamics.com/api/data/v9.2'

# Assembly
r = requests.get(f"{api}/pluginassemblies?$filter=name eq 'ImmConnect.Plugins'&$select=pluginassemblyid,name,version,isolationmode", headers=headers)
asm = r.json().get('value', [])
if asm:
    a = asm[0]
    print(f"ASSEMBLY: {a['name']} v{a['version']} isolation={a['isolationmode']} id={a['pluginassemblyid']}")
else:
    print("ASSEMBLY: NOT FOUND")

# Plugin types
r2 = requests.get(f"{api}/plugintypes?$select=plugintypeid,typename&$filter=contains(typename,'ImmConnect')", headers=headers)
print("TYPES:")
for t in r2.json().get('value', []):
    print(f"  - {t['typename']} id={t['plugintypeid']}")

# Steps
r3 = requests.get(
    f"{api}/sdkmessageprocessingsteps?$select=sdkmessageprocessingstepid,name,stage,mode,statecode"
    f"&$filter=contains(name,'Plugin')",
    headers=headers
)
print("STEPS:")
for s in r3.json().get('value', []):
    stage_label = {20:'Pre-Op', 40:'Post-Op'}.get(s['stage'], str(s['stage']))
    mode_label = {0:'Sync', 1:'Async'}.get(s['mode'], str(s['mode']))
    state_label = {0:'Active', 1:'Inactive'}.get(s['statecode'], str(s['statecode']))
    print(f"  - [{state_label}] {s['name']} stage={stage_label} mode={mode_label}")

# Custom API
r4 = requests.get(f"{api}/customapis?$filter=uniquename eq 'imi_CheckUnassignedCases'&$select=customapiid,uniquename,name", headers=headers)
apis = r4.json().get('value', [])
print("CUSTOM API:", apis[0]['uniquename'] if apis else "NOT FOUND")
