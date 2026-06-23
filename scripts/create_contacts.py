"""Create 20 applicant Contact records to use as customerid for cases."""
import os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
from auth import get_client

client = get_client("dv-data")

contacts = [
    {"firstname": "Wei",       "lastname": "Chen",       "emailaddress1": "wei.chen@example.com"},
    {"firstname": "Emeka",     "lastname": "Okafor",     "emailaddress1": "emeka.okafor@example.com"},
    {"firstname": "Ananya",    "lastname": "Patel",      "emailaddress1": "ananya.patel@example.com"},
    {"firstname": "Claire",    "lastname": "Moreau",     "emailaddress1": "claire.moreau@example.com"},
    {"firstname": "Thi Lan",   "lastname": "Nguyen",     "emailaddress1": "thilan.nguyen@example.com"},
    {"firstname": "Diego",     "lastname": "Garcia",     "emailaddress1": "diego.garcia@example.com"},
    {"firstname": "Min-jun",   "lastname": "Kim",        "emailaddress1": "minjun.kim@example.com"},
    {"firstname": "Kwame",     "lastname": "Osei",       "emailaddress1": "kwame.osei@example.com"},
    {"firstname": "Natasha",   "lastname": "Ivanova",    "emailaddress1": "natasha.ivanova@example.com"},
    {"firstname": "Omar",      "lastname": "Al-Rashid",  "emailaddress1": "omar.alrashid@example.com"},
    {"firstname": "Maria",     "lastname": "Santos",     "emailaddress1": "maria.santos@example.com"},
    {"firstname": "Dmitri",    "lastname": "Popov",      "emailaddress1": "dmitri.popov@example.com"},
    {"firstname": "Adaeze",    "lastname": "Okonkwo",    "emailaddress1": "adaeze.okonkwo@example.com"},
    {"firstname": "Lars",      "lastname": "Bergstrom",  "emailaddress1": "lars.bergstrom@example.com"},
    {"firstname": "Hiroshi",   "lastname": "Tanaka",     "emailaddress1": "hiroshi.tanaka@example.com"},
    {"firstname": "Abdullahi", "lastname": "Farah",      "emailaddress1": "abdullahi.farah@example.com"},
    {"firstname": "Carmen",    "lastname": "Reyes",      "emailaddress1": "carmen.reyes@example.com"},
    {"firstname": "Chukwudi",  "lastname": "Eze",        "emailaddress1": "chukwudi.eze@example.com"},
    {"firstname": "Zsolt",     "lastname": "Kovacs",     "emailaddress1": "zsolt.kovacs@example.com"},
    {"firstname": "Fang",      "lastname": "Zhao",       "emailaddress1": "fang.zhao@example.com"},
]

print(f"Creating {len(contacts)} applicant contacts...")
guids = client.records.create("contact", contacts)

print("\n=== Contact GUIDs (copy into create_sample_data.py) ===")
names = [f"{c['firstname']} {c['lastname']}" for c in contacts]
for name, guid in zip(names, guids):
    print(f"  {name}: {guid}")
