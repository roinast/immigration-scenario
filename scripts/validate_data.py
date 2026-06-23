"""
validate_data.py - ImmConnect: validate sample data with key BRD queries.

Queries:
  1. All cases - count by SLA state (escalated vs not)
  2. Escalated / breached cases
  3. Officer caseload distribution
  4. Cases by region
  5. Delegations summary
  6. Escalation log summary
"""

import os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from auth import get_client

client = get_client("dv-query")

CASE_TYPE_LABELS = {
    100000000: "Citizenship",
    100000001: "Perm. Residency",
    100000002: "Work Permit",
    100000003: "Study Permit",
    100000004: "Visitor Visa",
    100000005: "URGENT",
    100000006: "Other",
}

print("=" * 60)
print("ImmConnect - Data Validation Report")
print("=" * 60)


# 1. Case totals by escalation state
print("\n--- 1. Cases by SLA State ---")
escalated = not_escalated = 0
for page in client.records.get("incident",
    select=["incidentid", "imi_isescalated"],
    filter="imi_region ne null",
):
    for r in page:
        if r.get("imi_isescalated"):
            escalated += 1
        else:
            not_escalated += 1

total = escalated + not_escalated
print(f"  Total cases     : {total}")
print(f"  On-track/Warning: {not_escalated}")
print(f"  Escalated       : {escalated}")


# 2. Escalated cases detail (BRD query: "Which cases are overdue?")
print("\n--- 2. Escalated / Breached Cases ---")
for page in client.records.get("incident",
    select=["incidentid", "title", "imi_region", "imi_casetype"],
    filter="imi_isescalated eq true",
    orderby=["imi_region asc"],
    include_annotations="OData.Community.Display.V1.FormattedValue",
):
    for r in page:
        case_type = CASE_TYPE_LABELS.get(r.get("imi_casetype"), "Unknown")
        print(f"  [{r.get('imi_region','?')}] {case_type}: {r['title']}")


# 3. Officer caseload (BRD query: "Which officers have the highest caseload?")
print("\n--- 3. Officer Caseload Distribution ---")
caseload = {}
owner_names = {}
for page in client.records.get("incident",
    select=["incidentid", "_ownerid_value"],
    filter="imi_region ne null",
    include_annotations="OData.Community.Display.V1.FormattedValue",
):
    for r in page:
        owner_id   = r.get("_ownerid_value", "unknown")
        owner_name = r.get("_ownerid_value@OData.Community.Display.V1.FormattedValue", owner_id)
        owner_names[owner_id] = owner_name
        caseload[owner_id] = caseload.get(owner_id, 0) + 1

for owner_id, count in sorted(caseload.items(), key=lambda x: -x[1]):
    name = owner_names.get(owner_id, owner_id)
    bar  = "#" * count
    print(f"  {name:30s} {count:2d} cases  {bar}")


# 4. Cases by region
print("\n--- 4. Cases by Region ---")
regions = {}
for page in client.records.get("incident",
    select=["incidentid", "imi_region"],
    filter="imi_region ne null",
):
    for r in page:
        region = r.get("imi_region", "Unknown")
        regions[region] = regions.get(region, 0) + 1

for region, count in sorted(regions.items()):
    print(f"  {region:10s}: {count} cases")


# 5. Delegations
print("\n--- 5. Active Delegations ---")
for page in client.records.get("imi_delegation",
    select=["imi_name", "imi_isactive", "imi_reason", "imi_delegatedat"],
    orderby=["imi_delegatedat desc"],
):
    for r in page:
        status = "ACTIVE" if r.get("imi_isactive") else "closed"
        print(f"  [{status}] {r.get('imi_name','?')}")
        print(f"         Reason: {r.get('imi_reason','')[:70]}")


# 6. Escalation logs
print("\n--- 6. Escalation Logs ---")
for page in client.records.get("imi_escalationlog",
    select=["imi_name", "imi_issupervisoracknowledged", "imi_escalatedat", "imi_resolutionnote"],
    orderby=["imi_escalatedat desc"],
):
    for r in page:
        ack = "ACKNOWLEDGED" if r.get("imi_issupervisoracknowledged") else "PENDING"
        print(f"  [{ack}] {r.get('imi_name','?')}")
        note = r.get("imi_resolutionnote") or "No resolution note yet"
        print(f"         Note: {note[:70]}")


print("\n" + "=" * 60)
print("Validation complete.")
print("=" * 60)
