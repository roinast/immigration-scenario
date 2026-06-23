"""
setup_schema_phase3.py — Phase 3 only: remaining lookups for ImmConnect.

Remaining work (imi_delegation.imi_caseid already exists):
  imi_delegation   → systemuser  (DelegatedFromUserId, DelegatedToUserId)
  imi_escalationlog → incident   (CaseId)
  imi_escalationlog → systemuser (EscalatedToUserId)
"""

import os, sys, time
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from auth import get_client, get_token, get_plugin_headers
import urllib.request, urllib.error, json

SOLUTION = "ImmigrationScenario"
PREFIX   = "imi"

client  = get_client("dv-metadata")
token   = get_token()
headers = get_plugin_headers("dv-metadata", token)
headers["OData-MaxVersion"] = "4.0"; headers["OData-Version"] = "4.0"
BASE_URL = os.environ["DATAVERSE_URL"].rstrip("/") + "/api/data/v9.2"


def column_exists(table_logical, column_logical):
    url = (f"{BASE_URL}/EntityDefinitions(LogicalName='{table_logical}')"
           f"/Attributes(LogicalName='{column_logical}')?$select=LogicalName")
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req):
            return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def label(text):
    return {"@odata.type": "Microsoft.Dynamics.CRM.Label",
            "LocalizedLabels": [{"@odata.type": "Microsoft.Dynamics.CRM.LocalizedLabel",
                                  "Label": text, "LanguageCode": 1033}]}


def web_api_post(path, body):
    h = dict(headers)
    h["Content-Type"] = "application/json"
    h["MSCRM.SolutionUniqueName"] = SOLUTION
    url  = f"{BASE_URL}/{path}"
    data = json.dumps(body).encode()
    req  = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        msg = e.read().decode()
        raise RuntimeError(f"HTTP {e.code} POST {path}: {msg}") from e


def ensure_lookup(referencing_table, lookup_schema_name, referenced_table,
                  display_name, relationship_schema_name):
    """Create a lookup via Web API with an explicit imi_-prefixed relationship name."""
    col_logical = lookup_schema_name.lower()

    if column_exists(referencing_table, col_logical):
        print(f"  [EXISTS] {referencing_table}.{col_logical}")
        return

    body = {
        "@odata.type": "Microsoft.Dynamics.CRM.OneToManyRelationshipMetadata",
        "SchemaName": relationship_schema_name,
        "ReferencedEntity": referenced_table,
        "ReferencingEntity": referencing_table,
        "Lookup": {
            "@odata.type": "Microsoft.Dynamics.CRM.LookupAttributeMetadata",
            "SchemaName": lookup_schema_name,
            "DisplayName": label(display_name),
            "RequiredLevel": {"Value": "None"},
        },
    }

    max_attempts = 5
    for attempt in range(max_attempts):
        try:
            web_api_post("RelationshipDefinitions", body)
            print(f"  [CREATED] {referencing_table}.{col_logical} -> {referenced_table}")
            return
        except RuntimeError as e:
            err = str(e)
            if "not unique" in err.lower() or "already exists" in err.lower() or "0x80040237" in err:
                time.sleep(12)
                if column_exists(referencing_table, col_logical):
                    print(f"  [EXISTS-AFTER-RETRY] {referencing_table}.{col_logical}")
                    return
            elif "another" in err.lower() and "running" in err.lower():
                wait = 15 * (attempt + 1)
                print(f"  Lock contention on {col_logical}, waiting {wait}s (attempt {attempt+1})...")
                time.sleep(wait)
                if column_exists(referencing_table, col_logical):
                    print(f"  [EXISTS-AFTER-LOCK] {referencing_table}.{col_logical}")
                    return
            else:
                raise
    raise RuntimeError(f"Failed after {max_attempts} attempts: {referencing_table}.{col_logical}")


print("\n=== PHASE 3 (continued): Lookups ===")

ensure_lookup(
    referencing_table       = f"{PREFIX}_delegation",
    lookup_schema_name      = f"{PREFIX}_DelegatedFromUserId",
    referenced_table        = "systemuser",
    display_name            = "Delegated From (Officer)",
    relationship_schema_name= f"{PREFIX}_systemuser_delegation_delegatedfrom",
)
time.sleep(8)

ensure_lookup(
    referencing_table       = f"{PREFIX}_delegation",
    lookup_schema_name      = f"{PREFIX}_DelegatedToUserId",
    referenced_table        = "systemuser",
    display_name            = "Delegated To (Officer)",
    relationship_schema_name= f"{PREFIX}_systemuser_delegation_delegatedto",
)
time.sleep(8)

ensure_lookup(
    referencing_table       = f"{PREFIX}_escalationlog",
    lookup_schema_name      = f"{PREFIX}_CaseId",
    referenced_table        = "incident",
    display_name            = "Case",
    relationship_schema_name= f"{PREFIX}_incident_escalationlog_case",
)
time.sleep(8)

ensure_lookup(
    referencing_table       = f"{PREFIX}_escalationlog",
    lookup_schema_name      = f"{PREFIX}_EscalatedToUserId",
    referenced_table        = "systemuser",
    display_name            = "Escalated To (Supervisor)",
    relationship_schema_name= f"{PREFIX}_systemuser_escalationlog_escalatedto",
)


print("\n=== Final schema check ===")
for t in [f"{PREFIX}_delegation", f"{PREFIX}_escalationlog"]:
    url = (f"{BASE_URL}/EntityDefinitions(LogicalName='{t}')/Attributes"
           f"?$select=LogicalName,AttributeType")
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as r:
        data = json.loads(r.read())
    cols = [(a["LogicalName"], a["AttributeType"])
            for a in data.get("value", []) if a["LogicalName"].startswith(PREFIX + "_")]
    print(f"\n{t}:")
    for name, typ in sorted(cols):
        print(f"  {name} ({typ})")

print("\n✅ Phase 3 complete. All lookups created.")
print("\nNext: run dv-security to create the three security roles.")
