"""
create_sample_data.py - ImmConnect: 20 sample Incident records + delegations + escalations.

Distribution:
  - 20 Incident cases spread across 3 officers, 5 regions, 6 case types
  - SLA states: on-track (8), warning (7), breached (5)
  - 4 delegation records (some delegated from one officer to another)
  - 3 escalation log records (for the breached cases)
"""

import os, sys, time
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from auth import get_client

client = get_client("dv-data")

# ---------------------------------------------------------------------------
# Known system users
# ---------------------------------------------------------------------------
ADMIN_ID   = "cd6a4a81-6a55-f111-bec6-6045bd0a4d9d"  # MOD Administrator
SUPPORT_ID = "f41a1b22-2a56-f111-bec6-6045bd0a4d9d"  # Support User
DELEGATE_ID= "361b1b22-2a56-f111-bec6-6045bd0a4d9d"  # Delegated Admin

# ---------------------------------------------------------------------------
# Applicant contact GUIDs (created by create_contacts.py)
# ---------------------------------------------------------------------------
CONTACTS = {
    "Wei Chen":        "3d442355-246f-f111-ab0c-000d3a3827c9",
    "Emeka Okafor":    "3e442355-246f-f111-ab0c-000d3a3827c9",
    "Ananya Patel":    "3f442355-246f-f111-ab0c-000d3a3827c9",
    "Claire Moreau":   "40442355-246f-f111-ab0c-000d3a3827c9",
    "Thi Lan Nguyen":  "41442355-246f-f111-ab0c-000d3a3827c9",
    "Diego Garcia":    "42442355-246f-f111-ab0c-000d3a3827c9",
    "Min-jun Kim":     "43442355-246f-f111-ab0c-000d3a3827c9",
    "Kwame Osei":      "44442355-246f-f111-ab0c-000d3a3827c9",
    "Natasha Ivanova": "45442355-246f-f111-ab0c-000d3a3827c9",
    "Omar Al-Rashid":  "46442355-246f-f111-ab0c-000d3a3827c9",
    "Maria Santos":    "47442355-246f-f111-ab0c-000d3a3827c9",
    "Dmitri Popov":    "48442355-246f-f111-ab0c-000d3a3827c9",
    "Adaeze Okonkwo":  "49442355-246f-f111-ab0c-000d3a3827c9",
    "Lars Bergstrom":  "4a442355-246f-f111-ab0c-000d3a3827c9",
    "Hiroshi Tanaka":  "4b442355-246f-f111-ab0c-000d3a3827c9",
    "Abdullahi Farah": "4c442355-246f-f111-ab0c-000d3a3827c9",
    "Carmen Reyes":    "4d442355-246f-f111-ab0c-000d3a3827c9",
    "Chukwudi Eze":    "4e442355-246f-f111-ab0c-000d3a3827c9",
    "Zsolt Kovacs":    "4f442355-246f-f111-ab0c-000d3a3827c9",
    "Fang Zhao":       "50442355-246f-f111-ab0c-000d3a3827c9",
}

# ---------------------------------------------------------------------------
# Case type choice values (defined during schema setup)
# ---------------------------------------------------------------------------
CITIZENSHIP   = 100000000
PERM_RESIDENCY= 100000001
WORK_PERMIT   = 100000002
STUDY_PERMIT  = 100000003
VISITOR_VISA  = 100000004
URGENT        = 100000005

# ---------------------------------------------------------------------------
# Helper: ISO 8601 datetime string
# ---------------------------------------------------------------------------
def dt(days_ago, hours_ago=0):
    d = datetime.now(timezone.utc) - timedelta(days=days_ago, hours=hours_ago)
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------
# PHASE 1: 20 Incident (Case) records
# ---------------------------------------------------------------------------
# SLA state guide:
#   on-track  = created recently, imi_isescalated=False
#   warning   = created 3-6 days ago, imi_isescalated=False, threshold approaching
#   breached  = created 7+ days ago, imi_isescalated=True
# ---------------------------------------------------------------------------

cases = [
    # ---- ON-TRACK (8 cases, created < 3 days ago) ----
    {"title": "Citizenship Application - Chen, Wei",            "contact": "Wei Chen",        "imi_casetype": CITIZENSHIP,    "imi_region": "East",    "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 1,  "owner": ADMIN_ID},
    {"title": "Work Permit Renewal - Okafor, Emeka",            "contact": "Emeka Okafor",    "imi_casetype": WORK_PERMIT,    "imi_region": "West",    "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 1,  "owner": SUPPORT_ID},
    {"title": "Study Permit - Patel, Ananya",                   "contact": "Ananya Patel",    "imi_casetype": STUDY_PERMIT,   "imi_region": "North",   "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 2,  "owner": DELEGATE_ID},
    {"title": "Visitor Visa Extension - Moreau, Claire",        "contact": "Claire Moreau",   "imi_casetype": VISITOR_VISA,   "imi_region": "South",   "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 1,  "owner": ADMIN_ID},
    {"title": "Permanent Residency - Nguyen, Thi Lan",          "contact": "Thi Lan Nguyen",  "imi_casetype": PERM_RESIDENCY, "imi_region": "Central", "imi_isescalated": False, "imi_assignmentthresholdhr": 72, "created_days_ago": 2,  "owner": SUPPORT_ID},
    {"title": "Work Permit - Garcia, Diego",                    "contact": "Diego Garcia",    "imi_casetype": WORK_PERMIT,    "imi_region": "East",    "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 1,  "owner": DELEGATE_ID},
    {"title": "Study Permit - Kim, Min-jun",                    "contact": "Min-jun Kim",     "imi_casetype": STUDY_PERMIT,   "imi_region": "West",    "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 2,  "owner": ADMIN_ID},
    {"title": "Citizenship Application - Osei, Kwame",          "contact": "Kwame Osei",      "imi_casetype": CITIZENSHIP,    "imi_region": "North",   "imi_isescalated": False, "imi_assignmentthresholdhr": 72, "created_days_ago": 1,  "owner": SUPPORT_ID},
    # ---- WARNING (7 cases, created 3-6 days ago) ----
    {"title": "Permanent Residency - Ivanova, Natasha",         "contact": "Natasha Ivanova", "imi_casetype": PERM_RESIDENCY, "imi_region": "South",   "imi_isescalated": False, "imi_assignmentthresholdhr": 72, "created_days_ago": 4,  "owner": DELEGATE_ID},
    {"title": "Visitor Visa - Al-Rashid, Omar",                 "contact": "Omar Al-Rashid",  "imi_casetype": VISITOR_VISA,   "imi_region": "Central", "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 5,  "owner": ADMIN_ID},
    {"title": "Work Permit - Santos, Maria",                    "contact": "Maria Santos",    "imi_casetype": WORK_PERMIT,    "imi_region": "East",    "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 3,  "owner": SUPPORT_ID},
    {"title": "Study Permit - Popov, Dmitri",                   "contact": "Dmitri Popov",    "imi_casetype": STUDY_PERMIT,   "imi_region": "North",   "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 5,  "owner": DELEGATE_ID},
    {"title": "Citizenship Application - Okonkwo, Adaeze",      "contact": "Adaeze Okonkwo",  "imi_casetype": CITIZENSHIP,    "imi_region": "West",    "imi_isescalated": False, "imi_assignmentthresholdhr": 72, "created_days_ago": 4,  "owner": ADMIN_ID},
    {"title": "Permanent Residency - Bergstrom, Lars",          "contact": "Lars Bergstrom",  "imi_casetype": PERM_RESIDENCY, "imi_region": "South",   "imi_isescalated": False, "imi_assignmentthresholdhr": 72, "created_days_ago": 6,  "owner": SUPPORT_ID},
    {"title": "Work Permit - Tanaka, Hiroshi",                  "contact": "Hiroshi Tanaka",  "imi_casetype": WORK_PERMIT,    "imi_region": "Central", "imi_isescalated": False, "imi_assignmentthresholdhr": 48, "created_days_ago": 3,  "owner": DELEGATE_ID},
    # ---- BREACHED / ESCALATED (5 cases, created 7+ days ago) ----
    {"title": "URGENT - Asylum Review - Farah, Abdullahi",      "contact": "Abdullahi Farah", "imi_casetype": URGENT,         "imi_region": "East",    "imi_isescalated": True,  "imi_assignmentthresholdhr": 2,  "created_days_ago": 10, "owner": ADMIN_ID},
    {"title": "Citizenship Application - Reyes, Carmen",        "contact": "Carmen Reyes",    "imi_casetype": CITIZENSHIP,    "imi_region": "West",    "imi_isescalated": True,  "imi_assignmentthresholdhr": 72, "created_days_ago": 12, "owner": SUPPORT_ID},
    {"title": "Permanent Residency - Eze, Chukwudi",            "contact": "Chukwudi Eze",    "imi_casetype": PERM_RESIDENCY, "imi_region": "South",   "imi_isescalated": True,  "imi_assignmentthresholdhr": 72, "created_days_ago": 9,  "owner": DELEGATE_ID},
    {"title": "URGENT - Deportation Review - Kovacs, Zsolt",    "contact": "Zsolt Kovacs",    "imi_casetype": URGENT,         "imi_region": "North",   "imi_isescalated": True,  "imi_assignmentthresholdhr": 2,  "created_days_ago": 8,  "owner": ADMIN_ID},
    {"title": "Visitor Visa - Zhao, Fang",                      "contact": "Fang Zhao",       "imi_casetype": VISITOR_VISA,   "imi_region": "Central", "imi_isescalated": True,  "imi_assignmentthresholdhr": 48, "created_days_ago": 14, "owner": SUPPORT_ID},
]

print(f"Creating {len(cases)} Incident records...")

incident_records = []
for c in cases:
    record = {
        "title":                              c["title"],
        "imi_casetype":                       c["imi_casetype"],
        "imi_region":                         c["imi_region"],
        "imi_isescalated":                    c["imi_isescalated"],
        "imi_assignmentthresholdhr":          c["imi_assignmentthresholdhr"],
        "ownerid@odata.bind":                 f"/systemusers({c['owner']})",
        "customerid_contact@odata.bind":      f"/contacts({CONTACTS[c['contact']]})",
    }
    incident_records.append(record)

incident_guids = client.records.create("incident", incident_records)
print(f"  Created {len(incident_guids)} cases.")

# Map title -> guid for use in delegations/escalations
title_to_guid = {c["title"]: incident_guids[i] for i, c in enumerate(cases)}

time.sleep(5)


# ---------------------------------------------------------------------------
# PHASE 2: 4 Delegation records
# ---------------------------------------------------------------------------
print("\nCreating delegation records...")

delegations = [
    {
        "imi_name":                          "Delegation: Okafor to Garcia (Work Permit West)",
        "imi_reason":                        "Officer Okafor on sick leave. Delegating to Garcia for coverage.",
        "imi_delegatedat":                   dt(3),
        "imi_isactive":                      True,
        "imi_CaseId@odata.bind":             f"/incidents({title_to_guid['Work Permit Renewal - Okafor, Emeka']})",
        "imi_DelegatedFromUserId@odata.bind":f"/systemusers({SUPPORT_ID})",
        "imi_DelegatedToUserId@odata.bind":  f"/systemusers({DELEGATE_ID})",
    },
    {
        "imi_name":                          "Delegation: Admin to Support (Urgent Asylum)",
        "imi_reason":                        "MOD Administrator attending training. Urgent case requires immediate coverage.",
        "imi_delegatedat":                   dt(9),
        "imi_isactive":                      True,
        "imi_CaseId@odata.bind":             f"/incidents({title_to_guid['URGENT - Asylum Review - Farah, Abdullahi']})",
        "imi_DelegatedFromUserId@odata.bind":f"/systemusers({ADMIN_ID})",
        "imi_DelegatedToUserId@odata.bind":  f"/systemusers({SUPPORT_ID})",
    },
    {
        "imi_name":                          "Delegation: Delegate to Admin (Permanent Residency South)",
        "imi_reason":                        "Delegated Admin on annual leave. Case requires specialist review.",
        "imi_delegatedat":                   dt(7),
        "imi_isactive":                      False,
        "imi_CaseId@odata.bind":             f"/incidents({title_to_guid['Permanent Residency - Eze, Chukwudi']})",
        "imi_DelegatedFromUserId@odata.bind":f"/systemusers({DELEGATE_ID})",
        "imi_DelegatedToUserId@odata.bind":  f"/systemusers({ADMIN_ID})",
    },
    {
        "imi_name":                          "Delegation: Support to Delegate (Citizenship West)",
        "imi_reason":                        "Caseload limit reached. Distributing to available officer.",
        "imi_delegatedat":                   dt(10),
        "imi_isactive":                      True,
        "imi_CaseId@odata.bind":             f"/incidents({title_to_guid['Citizenship Application - Reyes, Carmen']})",
        "imi_DelegatedFromUserId@odata.bind":f"/systemusers({SUPPORT_ID})",
        "imi_DelegatedToUserId@odata.bind":  f"/systemusers({DELEGATE_ID})",
    },
]

delegation_guids = client.records.create("imi_delegation", delegations)
print(f"  Created {len(delegation_guids)} delegations.")

time.sleep(5)


# ---------------------------------------------------------------------------
# PHASE 3: 3 Escalation Log records (for breached cases)
# ---------------------------------------------------------------------------
print("\nCreating escalation log records...")

escalations = [
    {
        "imi_name":                            "Escalation: URGENT Asylum Review (Farah) - Day 8",
        "imi_escalatedat":                     dt(2),
        "imi_resolutionnote":                  None,
        "imi_issupervisoracknowledged":        False,
        "imi_acknowledgedat":                  None,
        "imi_CaseId@odata.bind":               f"/incidents({title_to_guid['URGENT - Asylum Review - Farah, Abdullahi']})",
        "imi_EscalatedToUserId@odata.bind":    f"/systemusers({ADMIN_ID})",
    },
    {
        "imi_name":                            "Escalation: Deportation Review (Kovacs) - SLA Breached",
        "imi_escalatedat":                     dt(1),
        "imi_resolutionnote":                  None,
        "imi_issupervisoracknowledged":        False,
        "imi_acknowledgedat":                  None,
        "imi_CaseId@odata.bind":               f"/incidents({title_to_guid['URGENT - Deportation Review - Kovacs, Zsolt']})",
        "imi_EscalatedToUserId@odata.bind":    f"/systemusers({ADMIN_ID})",
    },
    {
        "imi_name":                            "Escalation: Citizenship Reyes - 12 Days Unresolved (Acknowledged)",
        "imi_escalatedat":                     dt(5),
        "imi_resolutionnote":                  "Supervisor reviewed case. Assigned priority review slot for next week. Monitoring in progress.",
        "imi_issupervisoracknowledged":        True,
        "imi_acknowledgedat":                  dt(4),
        "imi_CaseId@odata.bind":               f"/incidents({title_to_guid['Citizenship Application - Reyes, Carmen']})",
        "imi_EscalatedToUserId@odata.bind":    f"/systemusers({DELEGATE_ID})",
    },
]

escalation_guids = client.records.create("imi_escalationlog", escalations)
print(f"  Created {len(escalation_guids)} escalation logs.")


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print("\n=== Sample data complete ===")
print(f"  Incidents created : {len(incident_guids)}")
print(f"  On-track          : 8")
print(f"  SLA warning       : 7")
print(f"  Breached/Escalated: 5")
print(f"  Delegations       : {len(delegation_guids)}")
print(f"  Escalation logs   : {len(escalation_guids)}")
print("\nNext: run dv-query to validate overdue cases and officer caseloads.")
