"""
setup_security_roles.py — Create ImmConnect security roles in Dataverse.

Creates:
  - Immigration Officer      (user-scoped on own cases; region-restricted)
  - Team Lead / Supervisor   (BU-scoped; can reassign, escalate, de-escalate)

System Administrator role is OOB and needs no creation.

Privileges applied:
  Immigration Officer:
    Incident              - Read(User), Write(User), Create(User), Append(User), AppendTo(User)
    imi_delegation        - Create(User), Read(User), Write(User), Append(User), AppendTo(User)
    imi_escalationlog     - Read(User)
    Queue                 - Read(Global)
    QueueItem             - Read(Global), Write(Global)  [self-assign from queue]
    SystemUser            - Read(Global)                 [find colleagues for delegation]

  Team Lead / Supervisor:
    Incident              - Read(BU), Write(BU), Create(BU), Delete(BU), Assign(BU)
    imi_delegation        - Read(BU), Write(BU), Create(BU)
    imi_escalationlog     - Read(BU), Write(BU), Create(BU)
    Queue                 - Read(Global), Write(BU)
    QueueItem             - Read(Global), Write(Global)
    SystemUser            - Read(Global)
"""

import os, sys, time, json
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from auth import get_token, get_plugin_headers
import urllib.request, urllib.error, urllib.parse

SOLUTION = "ImmigrationScenario"

token   = get_token()
headers = get_plugin_headers("dv-security", token)
headers["Content-Type"] = "application/json"
headers["OData-MaxVersion"] = "4.0"
headers["OData-Version"] = "4.0"
headers["MSCRM.SolutionUniqueName"] = SOLUTION
BASE = os.environ["DATAVERSE_URL"].rstrip("/") + "/api/data/v9.2"


def web(method, path, body=None, extra_headers=None):
    safe_chars = "?=&$(),'\""
    url  = f"{BASE}/{urllib.parse.quote(path, safe=safe_chars)}"
    data = json.dumps(body).encode() if body else None
    h    = dict(headers)
    if extra_headers:
        h.update(extra_headers)
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        msg = e.read().decode()
        raise RuntimeError(f"HTTP {e.code} {method} {path}: {msg}") from e


def get_root_businessunit_id():
    result = web("GET", "businessunits?$filter=parentbusinessunitid eq null&$select=businessunitid")
    return result["value"][0]["businessunitid"]


def get_privilege_id(priv_name):
    result = web("GET",
        f"privileges?$filter=name eq '{priv_name}'&$select=privilegeid,name")
    items = result.get("value", [])
    if not items:
        print(f"  WARNING: privilege not found: {priv_name}")
        return None
    return items[0]["privilegeid"]


def get_existing_role(name, bu_id):
    result = web("GET",
        f"roles?$filter=name eq '{name}' and _businessunitid_value eq {bu_id}"
        "&$select=roleid,name")
    items = result.get("value", [])
    return items[0]["roleid"] if items else None


def create_role(name, bu_id):
    existing = get_existing_role(name, bu_id)
    if existing:
        print(f"  [EXISTS] Role: {name} ({existing})")
        return existing
    result = web("POST", "roles", {
        "name": name,
        "businessunitid@odata.bind": f"/businessunits({bu_id})",
    }, extra_headers={"Prefer": "return=representation"})
    role_id = result["roleid"]
    print(f"  [CREATED] Role: {name} ({role_id})")
    return role_id


def add_privileges(role_id, privilege_map):
    """
    privilege_map: list of (priv_name, depth)
    depth: "Basic" (User), "Local" (BU), "Deep" (Parent BU), "Global" (Org)
    """
    privileges = []
    for priv_name, depth in privilege_map:
        pid = get_privilege_id(priv_name)
        if pid:
            privileges.append({"PrivilegeId": pid, "Depth": depth})

    if not privileges:
        print("  WARNING: No valid privileges found to add")
        return

    # AddPrivilegesRole is a bound action on the role record
    web("POST",
        f"roles({role_id})/Microsoft.Dynamics.CRM.AddPrivilegesRole",
        {"Privileges": privileges})
    print(f"  Applied {len(privileges)} privilege(s) to role")


# ---------------------------------------------------------------------------
# Privilege sets
# ---------------------------------------------------------------------------
OFFICER_PRIVS = [
    # Incident (Case) — own records only
    ("prvCreateIncident",           "Basic"),
    ("prvReadIncident",             "Basic"),
    ("prvWriteIncident",            "Basic"),
    ("prvAppendIncident",           "Basic"),
    ("prvAppendToIncident",         "Basic"),
    # imi_delegation — own records
    ("prvCreateimi_delegation",     "Basic"),
    ("prvReadimi_delegation",       "Basic"),
    ("prvWriteimi_delegation",      "Basic"),
    ("prvAppendimi_delegation",     "Basic"),
    ("prvAppendToimi_delegation",   "Basic"),
    # imi_escalationlog — read own only
    ("prvReadimi_escalationlog",    "Basic"),
    # Queue — read globally (to see shared queues)
    ("prvReadQueue",                "Global"),
    # User — read globally (to find colleagues for delegation)
    ("prvReadUser",                 "Global"),
]

SUPERVISOR_PRIVS = [
    # Incident — BU scope
    ("prvCreateIncident",           "Local"),
    ("prvReadIncident",             "Local"),
    ("prvWriteIncident",            "Local"),
    ("prvDeleteIncident",           "Local"),
    ("prvAssignIncident",           "Local"),
    ("prvAppendIncident",           "Local"),
    ("prvAppendToIncident",         "Local"),
    # imi_delegation — BU scope
    ("prvCreateimi_delegation",     "Local"),
    ("prvReadimi_delegation",       "Local"),
    ("prvWriteimi_delegation",      "Local"),
    # imi_escalationlog — BU scope (supervisors create and acknowledge)
    ("prvCreateimi_escalationlog",  "Local"),
    ("prvReadimi_escalationlog",    "Local"),
    ("prvWriteimi_escalationlog",   "Local"),
    # Queue — read/write BU
    ("prvReadQueue",                "Global"),
    ("prvWriteQueue",               "Local"),
    ("prvAssignQueue",              "Local"),
    # User — read globally
    ("prvReadUser",                 "Global"),
]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
print("\n=== Creating ImmConnect Security Roles ===")

bu_id = get_root_businessunit_id()
print(f"Root Business Unit: {bu_id}\n")

print("--- Immigration Officer ---")
officer_role_id = create_role("Immigration Officer", bu_id)
add_privileges(officer_role_id, OFFICER_PRIVS)

time.sleep(5)

print("\n--- Team Lead / Supervisor ---")
supervisor_role_id = create_role("Team Lead / Supervisor", bu_id)
add_privileges(supervisor_role_id, SUPERVISOR_PRIVS)

print("\n--- System Administrator ---")
print("  [OOB] System Administrator role already exists in every Dataverse environment.")

print("\n=== Security roles complete ===")
print(f"  Immigration Officer    : {officer_role_id}")
print(f"  Team Lead / Supervisor : {supervisor_role_id}")
print("\nNext: add roles to solution, then run dv-data to create sample records.")
