"""Check current state of ImmConnect components in the target environment."""
import sys
sys.path.insert(0, 'scripts')
from auth import get_token
import requests

token = get_token()
base = "https://org1b64fa35.crm.dynamics.com/api/data/v9.2"
h = {
    "Authorization": f"Bearer {token}",
    "OData-MaxVersion": "4.0",
    "OData-Version": "4.0",
    "Accept": "application/json"
}

def get(path):
    r = requests.get(base + path, headers=h)
    r.raise_for_status()
    return r.json().get("value", [])

# Flows
flows = get("/workflows?$filter=category eq 5&$select=name,statecode,statuscode")
imi_flows = [f for f in flows if "IMI" in f.get("name", "")]
print("=== FLOWS ===")
for f in imi_flows:
    status = "Active" if f["statecode"] == 1 else "Draft"
    print(f"  [{status}] {f['name']}")
if not imi_flows:
    print("  (none found)")

# SLA
slas = get("/slas?$select=name,statecode")
imi_slas = [s for s in slas if "IMI" in s.get("name", "")]
print("\n=== SLA ===")
for s in imi_slas:
    state = "Active" if s["statecode"] == 1 else "Draft"
    print(f"  [{state}] {s['name']}")
if not imi_slas:
    print("  (none found)")

# Queues
queues = get("/queues?$select=name,queueid")
imi_queues = [q for q in queues if "IMI" in q.get("name", "")]
print("\n=== QUEUES ===")
for q in imi_queues:
    print(f"  {q['name']} -> {q['queueid']}")
if not imi_queues:
    print("  (none found)")

# Routing rules
rrs = get("/routingrules?$select=name,statecode")
print("\n=== ROUTING RULES ===")
for rr in rrs:
    state = "Active" if rr["statecode"] == 1 else "Draft"
    print(f"  [{state}] {rr['name']}")
if not rrs:
    print("  (none found)")

# Env vars
evs = get("/environmentvariabledefinitions?$select=schemaname")
imi_evs = [e for e in evs if e.get("schemaname", "").startswith("imi_")]
print("\n=== ENV VARS ===")
for e in imi_evs:
    print(f"  {e['schemaname']}")
if not imi_evs:
    print("  (none found)")

# Security roles
roles = get("/roles?$select=name,roleid")
imi_roles = [r for r in roles if any(k in r.get("name", "") for k in ["Immigration", "Team Lead", "Supervisor"])]
print("\n=== SECURITY ROLES ===")
for r in imi_roles:
    print(f"  {r['name']} -> {r['roleid']}")
if not imi_roles:
    print("  (none found)")

# Sample data
cases = get("/incidents?$select=ticketnumber,title&$top=10")
print(f"\n=== CASES (sample data) ===")
print(f"  Records found (top 10): {len(cases)}")
for c in cases:
    print(f"  {c.get('ticketnumber','?')} - {c.get('title','?')[:60]}")
