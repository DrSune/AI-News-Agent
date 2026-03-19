"""Debug AA API - save full response to file."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from dotenv import load_dotenv
load_dotenv()
import requests

API_KEY = os.getenv("AA_API_KEY", "")
BASE = "https://artificialanalysis.ai/api/v2/data"

r = requests.get(f"{BASE}/llms/models", headers={"x-api-key": API_KEY}, timeout=30)
print(f"Status: {r.status_code}")

if r.status_code == 200:
    data = r.json()
    with open("aa_response.json", "w") as f:
        json.dump(data, f, indent=2, default=str)
    print(f"Saved to aa_response.json")
    if isinstance(data, list):
        print(f"Got {len(data)} models")
        if data:
            print(f"Keys: {list(data[0].keys())}")
    elif isinstance(data, dict):
        print(f"Dict keys: {list(data.keys())}")
else:
    print(f"Error {r.status_code}: {r.text[:300]}")

# Also try leaderboard
r2 = requests.get(f"{BASE}/llms/leaderboard", headers={"x-api-key": API_KEY}, timeout=30)
print(f"\nLeaderboard status: {r2.status_code}")
if r2.status_code == 200:
    d2 = r2.json()
    with open("aa_leaderboard.json", "w") as f:
        json.dump(d2, f, indent=2, default=str)
    print("Saved to aa_leaderboard.json")
else:
    print(f"Leaderboard error: {r2.text[:300]}")
