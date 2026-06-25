"""
setup_solution.py — Create the Immigration publisher and ImmigrationScenario solution.

Run from repo root:
    python scripts/setup_solution.py
"""

import os
import sys
import requests

sys.path.insert(0, os.path.dirname(__file__))
from auth import get_token, get_plugin_headers, load_env

load_env()
DATAVERSE_URL = os.environ["DATAVERSE_URL"].rstrip("/") + "/"

token = get_token()
headers = get_plugin_headers("dv-metadata", token)
headers["Content-Type"] = "application/json"

# ── Step 1: Publisher ──────────────────────────────────────────────────────────
resp = requests.get(
    f"{DATAVERSE_URL}api/data/v9.2/publishers"
    "?$filter=uniquename eq 'immigration'"
    "&$select=publisherid,uniquename,customizationprefix",
    headers=headers,
)
resp.raise_for_status()
publishers = resp.json().get("value", [])

if publishers:
    publisher_id = publishers[0]["publisherid"]
    print(f"[OK] Publisher already exists:  {publisher_id}")
else:
    payload = {
        "friendlyname": "Immigration Bureau",
        "uniquename": "immigration",
        "customizationprefix": "imi",
        "customizationoptionvalueprefix": 82613,
        "description": "ImmConnect Immigration Bureau publisher",
    }
    resp = requests.post(
        f"{DATAVERSE_URL}api/data/v9.2/publishers", json=payload, headers=headers
    )
    resp.raise_for_status()
    publisher_id = resp.headers["OData-EntityId"].split("(")[1].rstrip(")")
    print(f"[OK] Publisher created:          {publisher_id}")

print(f"  uniquename:  immigration")
print(f"  prefix:      imi")
print(f"  optionprefix: 82613")

# ── Step 2: Solution ───────────────────────────────────────────────────────────
resp = requests.get(
    f"{DATAVERSE_URL}api/data/v9.2/solutions"
    "?$filter=uniquename eq 'ImmigrationScenario'"
    "&$select=solutionid,uniquename,version",
    headers=headers,
)
resp.raise_for_status()
solutions = resp.json().get("value", [])

if solutions:
    solution_id = solutions[0]["solutionid"]
    print(f"\n[OK] Solution already exists:   {solution_id}")
else:
    payload = {
        "friendlyname": "Immigration Scenario",
        "uniquename": "ImmigrationScenario",
        "version": "1.0.0.0",
        "description": "ImmConnect Workload Management Module — Immigration Bureau",
        "publisherid@odata.bind": f"/publishers({publisher_id})",
    }
    resp = requests.post(
        f"{DATAVERSE_URL}api/data/v9.2/solutions", json=payload, headers=headers
    )
    resp.raise_for_status()
    solution_id = resp.headers["OData-EntityId"].split("(")[1].rstrip(")")
    print(f"\n[OK] Solution created:          {solution_id}")

print(f"  uniquename:  ImmigrationScenario")
print(f"  version:     1.0.0.0")
print()
print(f"PUBLISHER_ID={publisher_id}")
print(f"SOLUTION_ID={solution_id}")
