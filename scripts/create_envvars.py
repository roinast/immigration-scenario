"""
Idempotent script to create 4 environment variable definitions + values
and enroll them in the ImmigrationScenario solution.
"""
import sys
import json
sys.path.insert(0, 'scripts')
from auth import get_token
import requests

token = get_token()
BASE = "https://org1b64fa35.crm.dynamics.com/api/data/v9.2"
SOLUTION = "ImmigrationScenario"
# No Prefer header — avoids interference with GET responses
H = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json",
    "OData-MaxVersion": "4.0",
    "OData-Version": "4.0",
    "Accept": "application/json",
}

# Dataverse option-set values for environmentvariabledefinition.type
TYPE_STRING = 100000000
TYPE_NUMBER = 100000001

ENV_VARS = [
    {
        "schemaname": "imi_GlobalAssignmentThresholdHrs",
        "displayname": "IMI - Global Assignment Threshold (Hours)",
        "type": TYPE_NUMBER,
        "description": "Hours before unassigned case triggers team lead alert",
        "value": "2",
    },
    {
        "schemaname": "imi_ServiceAccountEmail",
        "displayname": "IMI - Service Account Email",
        "type": TYPE_STRING,
        "description": "Service account email used for system notifications",
        "value": "admin@M365x22055936.onmicrosoft.com",
    },
    {
        "schemaname": "imi_OpsAlertEmail",
        "displayname": "IMI - Ops Alert Email",
        "type": TYPE_STRING,
        "description": "Operations alert email for escalation and SLA breach notifications",
        "value": "admin@M365x22055936.onmicrosoft.com",
    },
    {
        "schemaname": "imi_SLAId",
        "displayname": "IMI - SLA Record ID",
        "type": TYPE_STRING,
        "description": "GUID of the default SLA record applied to immigration cases",
        "value": "9723124b-1170-f111-ab0d-6045bd0a8c1b",
    },
]


def get_existing_definition(schemaname: str) -> str | None:
    """Return definition GUID if it already exists, else None."""
    url = BASE + f"/environmentvariabledefinitions?$filter=schemaname eq '{schemaname}'&$select=environmentvariabledefinitionid"
    r = requests.get(url, headers=H)
    r.raise_for_status()
    items = r.json().get("value", [])
    return items[0]["environmentvariabledefinitionid"] if items else None


def create_definition(ev: dict) -> str:
    """Create a definition and return its GUID."""
    payload = {
        "schemaname": ev["schemaname"],
        "displayname": ev["displayname"],
        "type": ev["type"],
        "description": ev["description"],
    }
    r = requests.post(BASE + "/environmentvariabledefinitions", headers=H, json=payload)
    r.raise_for_status()
    # Try OData-EntityId header first (e.g. ".../environmentvariabledefinitions(guid)")
    entity_id_header = r.headers.get("OData-EntityId", "")
    if "(" in entity_id_header:
        return entity_id_header.split("(")[1].rstrip(")")
    # Fall back to response body (returned when Prefer: return=representation was set)
    return r.json()["environmentvariabledefinitionid"]


def value_exists(def_id: str) -> bool:
    """Check whether a current-value record already exists for this definition."""
    url = (
        BASE
        + f"/environmentvariablevalues?$filter=_environmentvariabledefinitionid_value eq '{def_id}'&$select=environmentvariablevalueid"
    )
    r = requests.get(url, headers=H)
    r.raise_for_status()
    return len(r.json().get("value", [])) > 0


def create_value(def_id: str, value: str) -> None:
    payload = {
        "value": value,
        "EnvironmentVariableDefinitionId@odata.bind": f"/environmentvariabledefinitions({def_id})",
    }
    r = requests.post(BASE + "/environmentvariablevalues", headers=H, json=payload)
    r.raise_for_status()


def enroll_in_solution(def_id: str) -> dict:
    payload = {
        "ComponentId": def_id,
        "ComponentType": 380,
        "SolutionUniqueName": SOLUTION,
        "AddRequiredComponents": False,
    }
    r = requests.post(BASE + "/AddSolutionComponent", headers=H, json=payload)
    r.raise_for_status()
    return r.json()


def main():
    results = []

    for ev in ENV_VARS:
        schema = ev["schemaname"]
        print(f"\n{'='*60}")
        print(f"Processing: {schema}")

        # 1. Check / create definition
        def_id = get_existing_definition(schema)
        if def_id:
            print(f"  Definition already exists: {def_id}")
            created_def = False
        else:
            def_id = create_definition(ev)
            print(f"  Definition created:        {def_id}")
            created_def = True

        # 2. Create value (if not present)
        if value_exists(def_id):
            print(f"  Value already exists — skipped")
            created_val = False
        else:
            create_value(def_id, ev["value"])
            print(f"  Value created:             {ev['value']!r}")
            created_val = True

        # 3. Enroll definition in solution
        enroll_result = enroll_in_solution(def_id)
        print(f"  Enrolled in solution:      {SOLUTION}")

        results.append({
            "schemaname": schema,
            "definition_id": def_id,
            "definition_created": created_def,
            "value_created": created_val,
            "enrollment": enroll_result,
        })

    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for r in results:
        print(f"  {r['schemaname']}")
        print(f"    GUID : {r['definition_id']}")
        print(f"    Def  : {'created' if r['definition_created'] else 'pre-existing'}")
        print(f"    Value: {'created' if r['value_created'] else 'pre-existing'}")
    print()


if __name__ == "__main__":
    main()
