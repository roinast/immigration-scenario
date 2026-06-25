"""query_routing_config.py — retrieve all case routing config from Dataverse"""
import requests, json
from auth import get_token, get_plugin_headers

api = "https://org1b64fa35.crm.dynamics.com/api/data/v9.2"
token = get_token()
headers = get_plugin_headers("dv-query", token)

def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)

# ── 1. Queues ──────────────────────────────────────────────────
section("QUEUES")
r = requests.get(
    f"{api}/queues?$select=queueid,name,queuetypecode,incomingemailfilteringmethod,description"
    f"&$filter=contains(name,'IMI') or contains(name,'imi')&$orderby=name",
    headers=headers
)
for q in r.json().get("value", []):
    qtype = {1:"Public", 2:"Private"}.get(q.get("queuetypecode"), str(q.get("queuetypecode")))
    print(f"  [{qtype}] {q['name']}  id={q['queueid']}")

# ── 2. Routing Rule Sets ────────────────────────────────────────
section("ROUTING RULE SETS (routingrules)")
r = requests.get(
    f"{api}/routingrules?$select=routingruleid,name,statecode,workflowid"
    f"&$orderby=name",
    headers=headers
)
rules = r.json().get("value", [])
for rule in rules:
    state = {0:"Draft", 1:"Active"}.get(rule.get("statecode"), str(rule.get("statecode")))
    print(f"  [{state}] {rule['name']}  id={rule['routingruleid']}")

# ── 3. Routing Rule Items ───────────────────────────────────────
section("ROUTING RULE ITEMS (routingruleitem)")
for rule in rules:
    rid = rule["routingruleid"]
    r2 = requests.get(
        f"{api}/routingruleitems?$select=routingruleitemid,name,sequencenumber,conditionxml,routedqueueid,assignobjectid"
        f"&$filter=routingruleid/routingruleid eq {rid}&$orderby=sequencenumber",
        headers=headers
    )
    items = r2.json().get("value", [])
    print(f"\n  Rule: {rule['name']}")
    for item in items:
        queue_info = ""
        if item.get("_routedqueueid_value"):
            qr = requests.get(f"{api}/queues({item['_routedqueueid_value']})?$select=name", headers=headers)
            queue_info = f"→ Queue: {qr.json().get('name','?')}"
        assign_info = ""
        if item.get("_assignobjectid_value"):
            assign_info = f"→ Assign to: {item['_assignobjectid_value']}"
        cond = item.get("conditionxml", "")[:120].replace("\n"," ") if item.get("conditionxml") else "(no condition)"
        print(f"    [{item['sequencenumber']}] {item.get('name','(unnamed)')}  {queue_info} {assign_info}")
        print(f"        Condition: {cond}")

# ── 4. Workstreams ─────────────────────────────────────────────
section("WORKSTREAMS / INTAKE CHANNELS (msdyn_liveworkstream)")
r = requests.get(
    f"{api}/msdyn_liveworkstreams?$select=msdyn_liveworkstreamid,msdyn_name,msdyn_mode,msdyn_streamsource,statecode"
    f"&$orderby=msdyn_name",
    headers=headers
)
ws_list = r.json().get("value", [])
if ws_list:
    for ws in ws_list:
        mode = {0:"Push", 1:"Pick"}.get(ws.get("msdyn_mode"), str(ws.get("msdyn_mode")))
        src  = {1:"Entity", 2:"Chat", 3:"SMS", 4:"Facebook", 192350000:"Record"}.get(ws.get("msdyn_streamsource"), str(ws.get("msdyn_streamsource")))
        state = {0:"Active", 1:"Inactive"}.get(ws.get("statecode"), str(ws.get("statecode")))
        print(f"  [{state}] {ws['msdyn_name']}  mode={mode} source={src}")
else:
    print("  (none found)")

# ── 5. Assignment Rules ─────────────────────────────────────────
section("ASSIGNMENT RULES (msdyn_assignmentrule)")
r = requests.get(
    f"{api}/msdyn_assignmentrules?$select=msdyn_assignmentruleid,msdyn_name,statecode&$orderby=msdyn_name",
    headers=headers
)
ar_list = r.json().get("value", [])
if ar_list:
    for ar in ar_list:
        state = {0:"Active", 1:"Inactive"}.get(ar.get("statecode"), str(ar.get("statecode")))
        print(f"  [{state}] {ar['msdyn_name']}")
else:
    print("  (none found)")

# ── 6. SLA ─────────────────────────────────────────────────────
section("SLAs")
r = requests.get(
    f"{api}/slas?$select=slaid,name,slatype,statecode,isdefault"
    f"&$filter=contains(name,'IMI') or contains(name,'imi')&$orderby=name",
    headers=headers
)
for sla in r.json().get("value", []):
    stype = {0:"Standard (Legacy)", 1:"Enhanced (UCI)"}.get(sla.get("slatype"), str(sla.get("slatype")))
    state = {0:"Draft", 1:"Active", 2:"Cancelled"}.get(sla.get("statecode"), str(sla.get("statecode")))
    default = " [DEFAULT]" if sla.get("isdefault") else ""
    print(f"  [{state}] {sla['name']}  type={stype}{default}")

# ── 7. Queue Membership (case types / auto-route) ─────────────
section("QUEUE ITEMS — SAMPLE (active case queue distribution)")
r = requests.get(
    f"{api}/queueitems?$select=queueitemid,title&$top=5"
    f"&$expand=queueid($select=name),objectid_incident($select=title,prioritycode)",
    headers=headers
)
qi = r.json().get("value", [])
if qi:
    for item in qi:
        qname = item.get("queueid", {}).get("name", "?") if item.get("queueid") else "?"
        inc   = item.get("objectid_incident", {})
        print(f"  Queue: {qname} | Case: {inc.get('title','?')} | Priority: {inc.get('prioritycode','?')}")
else:
    print("  (no queue items found)")

# ── 8. Plugin Steps (routing-related) ─────────────────────────
section("ACTIVE PLUGIN STEPS (ImmConnect routing)")
r = requests.get(
    f"{api}/sdkmessageprocessingsteps?$select=name,stage,mode,statecode"
    f"&$filter=contains(name,'AutoAssign') or contains(name,'Assign') or contains(name,'Unassigned')",
    headers=headers
)
for s in r.json().get("value", []):
    state = {0:"Active", 1:"Inactive"}.get(s.get("statecode"), str(s.get("statecode")))
    stage = {20:"Pre-Op", 40:"Post-Op"}.get(s.get("stage"), str(s.get("stage")))
    mode  = {0:"Sync", 1:"Async"}.get(s.get("mode"), str(s.get("mode")))
    print(f"  [{state}] {s['name']}  stage={stage} mode={mode}")

print("\n")
