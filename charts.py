"""
charts.py – Matplotlib chart generation for Discord embeds.
Creates bar charts, comparison tables, and trend lines saved as PNG images.
"""

import io
import logging
from pathlib import Path
from datetime import datetime

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend (headless Pi)
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from config import CHARTS_DIR

log = logging.getLogger(__name__)

# ── Style ──────────────────────────────────────────────────────────────────

DARK_BG = "#1a1a2e"
CARD_BG = "#16213e"
ACCENT = "#0f3460"
TEXT_COL = "#e0e0e0"
COLORS = ["#e94560", "#0f3460", "#533483", "#00b4d8",
           "#06d6a0", "#ffd166", "#ef476f", "#118ab2",
           "#073b4c", "#8338ec"]

plt.rcParams.update({
    "figure.facecolor": DARK_BG,
    "axes.facecolor": CARD_BG,
    "axes.edgecolor": ACCENT,
    "axes.labelcolor": TEXT_COL,
    "text.color": TEXT_COL,
    "xtick.color": TEXT_COL,
    "ytick.color": TEXT_COL,
    "font.size": 11,
    "font.family": "sans-serif",
    "grid.color": ACCENT,
    "grid.alpha": 0.3,
})


def _save(fig, name: str) -> Path:
    """Save figure to a PNG file and return the path."""
    path = CHARTS_DIR / f"{name}.png"
    fig.savefig(path, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    log.info("Saved chart: %s", path)
    return path


def _to_bytes(fig) -> io.BytesIO:
    """Save figure to an in-memory buffer."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor(), edgecolor="none")
    buf.seek(0)
    plt.close(fig)
    return buf


# ═══════════════════════════════════════════════════════════════════════════
#  Arena Charts
# ═══════════════════════════════════════════════════════════════════════════

def chart_arena_top_n(models: list[dict], n: int = 10) -> Path:
    """Horizontal bar chart of Top N Arena models by Elo."""
    models = [m for m in models if m.get("elo")][:n]
    if not models:
        return _empty_chart("arena_top")

    models.reverse()  # low-to-high for horizontal bar
    names = [m["model_name"][:25] for m in models]
    elos = [m["elo"] for m in models]

    fig, ax = plt.subplots(figsize=(10, max(4, len(names) * 0.5)))
    bars = ax.barh(names, elos, color=COLORS[:len(names)], height=0.6)

    # Value labels
    for bar, elo in zip(bars, elos):
        ax.text(bar.get_width() + 3, bar.get_y() + bar.get_height() / 2,
                f"{elo:.0f}", va="center", fontsize=9, color=TEXT_COL)

    ax.set_xlabel("Arena Elo Rating")
    ax.set_title("🏆 Chatbot Arena — Top Models", fontsize=14, fontweight="bold")
    ax.set_xlim(min(elos) * 0.97, max(elos) * 1.03)
    ax.grid(axis="x", linestyle="--")

    return _save(fig, "arena_top")


def chart_arena_elo_changes(current: list[dict], previous: list[dict]) -> Path:
    """Bar chart showing Elo changes between two snapshots."""
    prev_map = {m["model_name"]: m.get("elo", 0) for m in previous}

    changes = []
    for m in current:
        name = m["model_name"]
        cur_elo = m.get("elo", 0)
        prev_elo = prev_map.get(name)
        if prev_elo is not None and cur_elo:
            delta = cur_elo - prev_elo
            if abs(delta) > 0.5:
                changes.append({"name": name[:25], "delta": delta})

    if not changes:
        return _empty_chart("arena_changes")

    changes.sort(key=lambda c: c["delta"])
    names = [c["name"] for c in changes]
    deltas = [c["delta"] for c in changes]
    colors = ["#06d6a0" if d >= 0 else "#e94560" for d in deltas]

    fig, ax = plt.subplots(figsize=(10, max(4, len(names) * 0.45)))
    ax.barh(names, deltas, color=colors, height=0.6)

    for i, (d, n) in enumerate(zip(deltas, names)):
        ax.text(d + (2 if d >= 0 else -2), i,
                f"{d:+.0f}", va="center", fontsize=9,
                ha="left" if d >= 0 else "right", color=TEXT_COL)

    ax.axvline(0, color=TEXT_COL, linewidth=0.8)
    ax.set_xlabel("Elo Change")
    ax.set_title("📈 Arena Elo Changes Since Last Check", fontsize=13, fontweight="bold")
    ax.grid(axis="x", linestyle="--")

    return _save(fig, "arena_changes")


# ═══════════════════════════════════════════════════════════════════════════
#  Artificial Analysis Charts
# ═══════════════════════════════════════════════════════════════════════════

def chart_price_comparison(models: list[dict], n: int = 10) -> Path:
    """Grouped bar chart comparing input/output pricing across models."""
    models = [m for m in models if m.get("price_input") or m.get("price_output")][:n]
    if not models:
        return _empty_chart("price_comparison")

    names = [m["model_name"][:20] for m in models]
    input_p = [m.get("price_input", 0) or 0 for m in models]
    output_p = [m.get("price_output", 0) or 0 for m in models]

    x = range(len(names))
    width = 0.35

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar([i - width/2 for i in x], input_p, width, label="Input $/1M tokens",
           color="#0f3460")
    ax.bar([i + width/2 for i in x], output_p, width, label="Output $/1M tokens",
           color="#e94560")

    ax.set_ylabel("Price ($ / 1M tokens)")
    ax.set_title("💰 API Pricing Comparison", fontsize=14, fontweight="bold")
    ax.set_xticks(list(x))
    ax.set_xticklabels(names, rotation=45, ha="right", fontsize=9)
    ax.legend(loc="upper right")
    ax.grid(axis="y", linestyle="--")

    return _save(fig, "price_comparison")


def chart_speed_comparison(models: list[dict], n: int = 10) -> Path:
    """Horizontal bar chart of tokens/sec across models."""
    models = [m for m in models if m.get("tokens_per_sec")][:n]
    if not models:
        return _empty_chart("speed_comparison")

    models.sort(key=lambda m: m.get("tokens_per_sec", 0))
    names = [m["model_name"][:25] for m in models]
    speeds = [m["tokens_per_sec"] for m in models]

    fig, ax = plt.subplots(figsize=(10, max(4, len(names) * 0.5)))
    bars = ax.barh(names, speeds, color=COLORS[:len(names)], height=0.6)

    for bar, speed in zip(bars, speeds):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
                f"{speed:.0f} t/s", va="center", fontsize=9, color=TEXT_COL)

    ax.set_xlabel("Output Tokens / Second")
    ax.set_title("⚡ Model Speed Comparison", fontsize=14, fontweight="bold")
    ax.grid(axis="x", linestyle="--")

    return _save(fig, "speed_comparison")


def chart_intelligence_vs_price(models: list[dict], n: int = 15) -> Path:
    """Scatter plot: intelligence index vs price (value-for-money view)."""
    models = [m for m in models
              if m.get("intelligence_index") and m.get("price_output")][:n]
    if not models:
        return _empty_chart("intel_vs_price")

    fig, ax = plt.subplots(figsize=(10, 7))

    for i, m in enumerate(models):
        x = m["price_output"]
        y = m["intelligence_index"]
        ax.scatter(x, y, s=120, color=COLORS[i % len(COLORS)], zorder=5,
                   edgecolors="white", linewidth=0.5)
        ax.annotate(m["model_name"][:18], (x, y),
                    textcoords="offset points", xytext=(8, 4),
                    fontsize=8, color=TEXT_COL)

    ax.set_xlabel("Output Price ($ / 1M tokens)")
    ax.set_ylabel("Intelligence Index")
    ax.set_title("🧠 Intelligence vs Price (Value Map)",
                 fontsize=14, fontweight="bold")
    ax.grid(True, linestyle="--")

    return _save(fig, "intel_vs_price")


def chart_model_radar(model: dict) -> Path:
    """Radar chart showing benchmark sub-scores for a single model."""
    benchmarks = model.get("benchmarks", {})
    if not benchmarks:
        return _empty_chart("model_radar")

    labels = []
    values = []
    for key, val in benchmarks.items():
        if val is not None:
            label = key.replace("_index", "").replace("_", " ").title()
            labels.append(label)
            values.append(val)

    if len(labels) < 3:
        return _empty_chart("model_radar")

    import numpy as np
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    values_plot = values + [values[0]]
    angles += [angles[0]]

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"polar": True})
    ax.set_facecolor(CARD_BG)
    ax.plot(angles, values_plot, "o-", linewidth=2, color="#e94560")
    ax.fill(angles, values_plot, alpha=0.2, color="#e94560")
    ax.set_thetagrids([a * 180 / np.pi for a in angles[:-1]], labels,
                      fontsize=10)
    ax.set_title(f"📊 {model.get('model_name', 'Model')} — Benchmark Radar",
                 fontsize=13, fontweight="bold", pad=20)
    ax.grid(color=ACCENT)

    return _save(fig, "model_radar")


def chart_reddit_sentiment(posts: list[dict]) -> Path:
    """Bar chart of Reddit post scores grouped by keyword."""
    if not posts:
        return _empty_chart("reddit_sentiment")

    # Aggregate by keyword
    keyword_scores: dict[str, list[int]] = {}
    for p in posts:
        kw = p.get("keyword", "other")
        keyword_scores.setdefault(kw, []).append(p.get("score", 0))

    labels = list(keyword_scores.keys())
    avg_scores = [sum(s) / len(s) for s in keyword_scores.values()]
    counts = [len(s) for s in keyword_scores.values()]

    fig, ax1 = plt.subplots(figsize=(10, 5))
    x = range(len(labels))

    bars = ax1.bar(x, avg_scores, color=COLORS[:len(labels)], alpha=0.85)
    ax1.set_ylabel("Avg Upvotes")
    ax1.set_title("💬 Reddit Sentiment by Model", fontsize=14, fontweight="bold")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(labels, fontsize=11)

    # Add post count labels
    for bar, count in zip(bars, counts):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 5,
                 f"{count} posts", ha="center", fontsize=9, color=TEXT_COL)

    ax1.grid(axis="y", linestyle="--")
    return _save(fig, "reddit_sentiment")


# ── Helper ─────────────────────────────────────────────────────────────────

def _empty_chart(name: str) -> Path:
    """Generate a small placeholder chart when there's no data."""
    fig, ax = plt.subplots(figsize=(6, 2))
    ax.text(0.5, 0.5, "No data available yet", ha="center", va="center",
            fontsize=14, color="#888888", transform=ax.transAxes)
    ax.set_axis_off()
    return _save(fig, name)
