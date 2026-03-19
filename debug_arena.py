"""Test fetching Arena data from web.arena.ai."""
import requests, json

# Try the web.arena.ai leaderboard endpoints
for path in ["/api/leaderboard", "/api/v1/leaderboard", "/leaderboard", "/api/results"]:
    try:
        r = requests.get(f"https://web.arena.ai{path}", timeout=10)
        print(f"web.arena.ai{path}: {r.status_code}")
        if r.status_code == 200 and r.headers.get("content-type","").startswith("application/json"):
            data = r.json()
            print(json.dumps(data, indent=2, default=str)[:400])
            break
    except Exception as e:
        print(f"  Failed: {e}")

# Try lmarena.ai
print()
for path in ["/api/leaderboard", "/api/v1/leaderboard", "/api/results"]:
    try:
        r = requests.get(f"https://lmarena.ai{path}", timeout=10)
        print(f"lmarena.ai{path}: {r.status_code}")
        if r.status_code == 200 and "json" in r.headers.get("content-type",""):
            data = r.json()
            print(json.dumps(data, indent=2, default=str)[:400])
            break
    except Exception as e:
        print(f"  Failed: {e}")

# Direct HF Space Gradio call
print("\n=== Gradio client_predict ===")
try:
    r = requests.post(
        "https://lmarena-ai-chatbot-arena-leaderboard.hf.space/run/predict",
        json={"data": []},
        timeout=30,
    )
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(json.dumps(data, indent=2, default=str)[:500])
except Exception as e:
    print(f"Failed: {e}")

# Try fetching the leaderboard CSV from HF
print("\n=== HF raw file ===")
try:
    r = requests.get(
        "https://huggingface.co/spaces/lmarena-ai/chatbot-arena-leaderboard/resolve/main/elo_results.json",
        timeout=15,
    )
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        print(r.text[:500])
except Exception as e:
    print(f"Failed: {e}")
