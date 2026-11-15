import os
from apify_client import ApifyClient
import json
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("APIFY_TOKEN")
if not token:
    print("No token found")
    exit(1)

client = ApifyClient(token)
actor_id = "davidbenittah/greenhouse-lever-ashby-job-scraper"

run_input = {
    "boards": [
        {"provider": "greenhouse", "company": "stripe"}
    ],
    "includeDescription": True,
    "fetchDescription": True,
    "includeJobDescription": True
}

print(f"RAW ACTOR INPUT:\n{json.dumps(run_input, indent=2)}\n")
print(f"Running actor {actor_id}...")

run = client.actor(actor_id).call(run_input=run_input)

dataset_id = run["defaultDatasetId"]
items = client.dataset(dataset_id).list_items().items

print(f"\nRAW ACTOR OUTPUT (First 2 items):")
for item in items[:2]:
    # We truncate description text to keep the output readable
    if "descriptionText" in item and len(item["descriptionText"]) > 200:
        item["descriptionText"] = item["descriptionText"][:200] + "..."
    if "descriptionHTML" in item and len(item["descriptionHTML"]) > 200:
        item["descriptionHTML"] = item["descriptionHTML"][:200] + "..."
        
    print(json.dumps(item, indent=2))

print(f"\nTotal items fetched: {len(items)}")
