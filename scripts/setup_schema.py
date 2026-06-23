"""
setup_schema.py — ImmConnect Workload Management Module schema setup.

Creates/verifies all Dataverse metadata for the ImmigrationScenario solution:
  Phase 1 : Custom tables (imi_delegation, imi_escalationlog)
  Phase 2 : Custom columns on Incident and SystemUser
  Phase 3 : Lookup relationships

Safe to re-run — all operations use check-first (idempotent) patterns.
"""

import os, sys, time
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from auth import get_client, get_token, get_plugin_headers
import urllib.request, urllib.error, json
from enum import IntEnum

SOLUTION = "ImmigrationScenario"
PREFIX   = "imi"

client  = get_client("dv-metadata")
token   = get_token()
headers = get_plugin_headers("dv-metadata", token)
headers["Content-Type"] = "application/json"
headers["OData-MaxVersion"] = "4.0"
headers["OData-Version"] = "4.0"
headers["Prefer"] = "return=representation"
headers["MSCRM.SolutionUniqueName"] = SOLUTION

BASE_URL = os.environ["DATAVERSE_URL"].rstrip("/") + "/api/data/v9.2"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def retry_metadata(fn, description, max_attempts=5):
    for attempt in range(max_attempts):
        try:
            return fn()
        except Exception as e:
            err = str(e)
            if "another" in err.lower() and "running" in err.lower():
                wait = 10 * (attempt + 1)
                print(f"  {description}: lock contention, waiting {wait}s (attempt {attempt+1}/{max_attempts})...")
                time.sleep(wait)
                continue
            raise
    print(f"  WARNING: {description} failed after {max_attempts} attempts")
    return None


def ensure_table(schema_name, columns, display_name, primary_column):
    existing = client.tables.get(schema_name)
    if existing:
        print(f"  [EXISTS] {schema_name}")
        return existing
    info = retry_metadata(
        lambda: client.tables.create(
            schema_name, columns,
            solution=SOLUTION,
            primary_column=primary_column,
            display_name=display_name,
        ),
        f"create {schema_name}",
    )
    print(f"  [CREATED] {schema_name}")
    return info


def web_api(method, path, body=None):
    url  = f"{BASE_URL}/{path}"
    data = json.dumps(body).encode() if body else None
    req  = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        msg = e.read().decode()
        raise RuntimeError(f"HTTP {e.code} {method} {path}: {msg}") from e


def column_exists(table_logical, column_logical):
    try:
        web_api("GET",
            f"EntityDefinitions(LogicalName='{table_logical}')"
            f"/Attributes(LogicalName='{column_logical}')"
            "?$select=LogicalName")
        return True
    except RuntimeError as e:
        if "404" in str(e) or "0x80040217" in str(e):
            return False
        raise


def ensure_columns(table_logical, columns_dict):
    """Add columns via SDK; skip ones that already exist."""
    to_add = {}
    for col, col_type in columns_dict.items():
        if column_exists(table_logical, col.lower()):
            print(f"    [EXISTS] {table_logical}.{col}")
        else:
            to_add[col] = col_type
    if to_add:
        retry_metadata(
            lambda: client.tables.add_columns(table_logical, to_add),
            f"add columns to {table_logical}",
        )
        for col in to_add:
            print(f"    [CREATED] {table_logical}.{col}")


def ensure_choice_column(table_logical, schema_name, display_name, options):
    """Add a picklist (choice) column via Web API."""
    col_logical = schema_name.lower()
    if column_exists(table_logical, col_logical):
        print(f"    [EXISTS] {table_logical}.{col_logical}")
        return

    def label(text):
        return {"@odata.type": "Microsoft.Dynamics.CRM.Label",
                "LocalizedLabels": [{"@odata.type": "Microsoft.Dynamics.CRM.LocalizedLabel",
                                      "Label": text, "LanguageCode": 1033}]}

    attribute = {
        "@odata.type": "Microsoft.Dynamics.CRM.PicklistAttributeMetadata",
        "SchemaName": schema_name,
        "DisplayName": label(display_name),
        "RequiredLevel": {"Value": "None"},
        "OptionSet": {
            "@odata.type": "Microsoft.Dynamics.CRM.OptionSetMetadata",
            "IsGlobal": False,
            "OptionSetType": "Picklist",
            "Options": [
                {"Value": v, "Label": label(lbl)}
                for lbl, v in options.items()
            ]
        }
    }
    retry_metadata(
        lambda: web_api(
            "POST",
            f"EntityDefinitions(LogicalName='{table_logical}')/Attributes",
            attribute,
        ),
        f"create choice {schema_name} on {table_logical}",
    )
    print(f"    [CREATED] {table_logical}.{col_logical} (choice)")


def ensure_lookup(referencing_table, lookup_schema_name, referenced_table, display_name):
    """Create a lookup column + 1:N relationship, skip if already exists."""
    col_logical = lookup_schema_name.lower()
    if column_exists(referencing_table, col_logical):
        print(f"    [EXISTS] lookup {referencing_table}.{col_logical}")
        return
    retry_metadata(
        lambda: client.tables.create_lookup_field(
            referencing_table=referencing_table,
            lookup_field_name=lookup_schema_name,
            referenced_table=referenced_table,
            display_name=display_name,
            solution=SOLUTION,
        ),
        f"create lookup {lookup_schema_name} on {referencing_table}",
    )
    print(f"    [CREATED] lookup {referencing_table}.{col_logical} → {referenced_table}")


# ---------------------------------------------------------------------------
# PHASE 1: Custom tables
# ---------------------------------------------------------------------------
print("\n=== PHASE 1: Custom tables ===")

ensure_table(
    schema_name    = f"{PREFIX}_delegation",
    display_name   = "Delegation",
    primary_column = f"{PREFIX}_name",
    columns        = {
        f"{PREFIX}_reason":      "string",
        f"{PREFIX}_delegatedat": "datetime",
        f"{PREFIX}_isactive":    "bool",
    },
)
time.sleep(8)

ensure_table(
    schema_name    = f"{PREFIX}_escalationlog",
    display_name   = "Escalation Log",
    primary_column = f"{PREFIX}_name",
    columns        = {
        f"{PREFIX}_escalatedat":              "datetime",
        f"{PREFIX}_resolutionnote":           "string",
        f"{PREFIX}_issupervisoracknowledged": "bool",
        f"{PREFIX}_acknowledgedat":           "datetime",
    },
)
time.sleep(8)

print("\nWaiting 30s for table metadata to propagate...")
time.sleep(30)


# ---------------------------------------------------------------------------
# PHASE 2: Columns on OOB tables (Incident + SystemUser)
# ---------------------------------------------------------------------------
print("\n=== PHASE 2: Columns on Incident (Case) ===")

# Choice column for case type
CASE_TYPES = {
    "Citizenship Application":    100000000,
    "Permanent Residency":        100000001,
    "Work Permit":                100000002,
    "Study Permit":               100000003,
    "Visitor Visa":               100000004,
    "Urgent":                     100000005,
    "Other":                      100000006,
}
ensure_choice_column("incident", f"{PREFIX}_casetype", "Case Type", CASE_TYPES)

ensure_columns("incident", {
    f"{PREFIX}_resolutionnote":       "string",
    f"{PREFIX}_isescalated":          "bool",
    f"{PREFIX}_region":               "string",
    f"{PREFIX}_assignmentthresholdhr": "int",   # hours before unassigned alert fires
})

print("\n=== PHASE 2: Columns on SystemUser (Officer/Manager) ===")
ensure_columns("systemuser", {
    f"{PREFIX}_region":                  "string",
    f"{PREFIX}_languageskills":          "string",
    f"{PREFIX}_casetypespecialisation":  "string",
    f"{PREFIX}_maxcaseload":             "int",
})

print("\nWaiting 20s for column metadata to propagate...")
time.sleep(20)


# ---------------------------------------------------------------------------
# PHASE 3: Lookups on custom tables
# ---------------------------------------------------------------------------
print("\n=== PHASE 3: Lookups on imi_delegation ===")

ensure_lookup(
    referencing_table  = f"{PREFIX}_delegation",
    lookup_schema_name = f"{PREFIX}_CaseId",
    referenced_table   = "incident",
    display_name       = "Case",
)
time.sleep(5)

ensure_lookup(
    referencing_table  = f"{PREFIX}_delegation",
    lookup_schema_name = f"{PREFIX}_DelegatedFromUserId",
    referenced_table   = "systemuser",
    display_name       = "Delegated From (Officer)",
)
time.sleep(5)

ensure_lookup(
    referencing_table  = f"{PREFIX}_delegation",
    lookup_schema_name = f"{PREFIX}_DelegatedToUserId",
    referenced_table   = "systemuser",
    display_name       = "Delegated To (Officer)",
)
time.sleep(5)

print("\n=== PHASE 3: Lookups on imi_escalationlog ===")

ensure_lookup(
    referencing_table  = f"{PREFIX}_escalationlog",
    lookup_schema_name = f"{PREFIX}_CaseId",
    referenced_table   = "incident",
    display_name       = "Case",
)
time.sleep(5)

ensure_lookup(
    referencing_table  = f"{PREFIX}_escalationlog",
    lookup_schema_name = f"{PREFIX}_EscalatedToUserId",
    referenced_table   = "systemuser",
    display_name       = "Escalated To (Supervisor)",
)
time.sleep(5)

print("\nWaiting 15s for lookups to finalise...")
time.sleep(15)


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print("\n=== Schema setup complete ===")
print(f"Solution : {SOLUTION}")
print("Tables   : imi_delegation, imi_escalationlog")
print("Incident : imi_casetype (choice), imi_resolutionnote, imi_isescalated,")
print("           imi_region, imi_assignmentthresholdhr")
print("User     : imi_region, imi_languageskills, imi_casetypespecialisation,")
print("           imi_maxcaseload")
print("Lookups  : delegation→incident, delegation→user(x2),")
print("           escalationlog→incident, escalationlog→user")
print("\nNext step: run dv-security to create the three security roles.")
