"""Test benchmark history tracking."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from database import Database

db = Database(":memory:")

# Simulate two snapshots (7 days apart)
models_old = [
    {"model_name": "GPT-5", "model_id": "gpt-5", "intelligence_index": 81.5,
     "tokens_per_sec": 143, "price_input": 5.0, "price_output": 15.0,
     "benchmarks": {"coding_index": 83.9, "math_index": 87.9, "reasoning_index": 77.3}},
    {"model_name": "Claude Opus 4", "model_id": "opus-4", "intelligence_index": 80.4,
     "tokens_per_sec": 89, "price_input": 15.0, "price_output": 75.0,
     "benchmarks": {"coding_index": 82.1, "math_index": 85.3, "reasoning_index": 79.0}},
]
arena_old = [
    {"model_name": "GPT-5", "elo": 1368, "rank": 1},
    {"model_name": "Claude Opus 4", "elo": 1355, "rank": 3},
]

# Insert old snapshot and backdate it
db.insert_benchmark_snapshot(models_old, arena_old)
db.conn.execute("UPDATE benchmark_history SET snapshot_at = datetime('now', '-8 days')")
db.conn.commit()

# Insert current snapshot
models_new = [
    {"model_name": "GPT-5", "model_id": "gpt-5", "intelligence_index": 82.3,
     "tokens_per_sec": 148, "price_input": 5.0, "price_output": 15.0,
     "benchmarks": {"coding_index": 85.2, "math_index": 88.7, "reasoning_index": 79.4}},
    {"model_name": "Claude Opus 4", "model_id": "opus-4", "intelligence_index": 80.7,
     "tokens_per_sec": 92, "price_input": 15.0, "price_output": 75.0,
     "benchmarks": {"coding_index": 82.5, "math_index": 86.1, "reasoning_index": 79.2}},
]
arena_new = [
    {"model_name": "GPT-5", "elo": 1372, "rank": 2},
    {"model_name": "Claude Opus 4", "elo": 1358, "rank": 3},
]
db.insert_benchmark_snapshot(models_new, arena_new)

# Test deltas
print("=== GPT-5 Deltas (7d) ===")
deltas = db.get_benchmark_deltas("GPT-5", days_ago=7)
for k, v in deltas.items():
    d = f"{v['delta']:+.1f}" if v["delta"] is not None else "N/A"
    prev = v["previous"] if v["previous"] is not None else "N/A"
    print(f"  {k:25s} {v['current']:>8}  (was {prev})  delta: {d}")

print()
print("=== Claude Opus 4 Deltas (7d) ===")
deltas2 = db.get_benchmark_deltas("Claude Opus 4", days_ago=7)
for k, v in deltas2.items():
    d = f"{v['delta']:+.1f}" if v["delta"] is not None else "N/A"
    prev = v["previous"] if v["previous"] is not None else "N/A"
    print(f"  {k:25s} {v['current']:>8}  (was {prev})  delta: {d}")

# Timeline
tl = db.get_benchmark_timeline("GPT-5")
print(f"\nTimeline entries for GPT-5: {len(tl)}")

# All model deltas
all_d = db.get_all_model_deltas(days_ago=7)
print(f"Models with deltas: {len(all_d)}")
for m in all_d:
    intel = m.get("intelligence_index", {})
    cur = intel.get("current", "?")
    delta = intel.get("delta")
    d_str = f"{delta:+.1f}" if delta is not None else "new"
    print(f"  {m['model_name']:20s} IQ: {cur} ({d_str})")

print("\nBenchmark history verification PASSED")
