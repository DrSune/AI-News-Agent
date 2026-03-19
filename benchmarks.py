"""
benchmarks.py – Benchmark data scrapers.
  1. LMSYS Chatbot Arena leaderboard (HTML scraping)
  2. Artificial Analysis API (free tier – detailed per-model data)
"""

import json
import logging
import re
from typing import Optional

import requests
from bs4 import BeautifulSoup

from config import (
    ARENA_LEADERBOARD_URL, AA_API_BASE, AA_API_KEY,
    REQUEST_TIMEOUT, ARENA_TOP_N,
)

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


# ═══════════════════════════════════════════════════════════════════════════
#  LMSYS Chatbot Arena
# ═══════════════════════════════════════════════════════════════════════════

def fetch_arena_leaderboard() -> list[dict]:
    """
    Scrape the LMSYS Chatbot Arena leaderboard.
    Returns list of dicts with: model_name, elo, rank, ci_lower, ci_upper, votes.
    """
    models = []

    # Strategy 1: lmarena.ai leaderboard page (most reliable – static HTML)
    try:
        models = _fetch_arena_from_lmarena()
        if models:
            return models
    except Exception as e:
        log.warning("Arena lmarena.ai scrape failed: %s", e)

    # Strategy 2: Try the HF Spaces API (Gradio)
    try:
        models = _fetch_arena_from_hf_page()
        if models:
            return models
    except Exception as e:
        log.warning("Arena HF page scrape failed: %s", e)

    # Strategy 3: Try lmsys.org directly
    try:
        models = _fetch_arena_from_lmsys()
        if models:
            return models
    except Exception as e:
        log.warning("Arena lmsys.org scrape failed: %s", e)

    log.error("All Arena leaderboard strategies failed")
    return []


def _fetch_arena_from_lmarena() -> list[dict]:
    """Parse leaderboard data from lmarena.ai/leaderboard (text arena).
    
    The page embeds data in a compact format like:
    RankModelScoreVotes1Anthropicclaude-opus-4-6-thinking15562553...
    We parse this with regex to extract rank, model name, score, votes.
    """
    resp = requests.get(
        "https://lmarena.ai/leaderboard",
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    html = resp.text

    # The leaderboard data appears in a compact inline format
    # Pattern: rank(1-3 digits) + company + model_name + score(4 digits) + votes
    # e.g., "1Anthropicclaude-opus-4-615562553"
    pattern = re.compile(
        r'(\d{1,3})'                    # rank
        r'(?:[A-Z][a-z]+(?:[A-Z][a-z]*)*|)'  # optional company name (CamelCase)
        r'([\w\.\-]+(?:\s*\([^)]*\))?)'  # model name (with optional parenthetical)
        r'(\d{4})'                       # score (Elo, 4 digits like 1556)
        r'(?:,?)(\d{1,6}(?:,\d{3})*)'   # votes
    )

    # Look for the Text leaderboard section specifically
    soup = BeautifulSoup(html, "html.parser")
    text_content = soup.get_text()
    
    # Find blocks that look like leaderboard data
    # The text arena section contains rows like:
    # "1" + "Anthropic" + "claude-opus-4-6" + "1555" + "3,273"
    models = []
    
def _fetch_arena_from_lmarena() -> list[dict]:
    """Parse leaderboard data from lmarena.ai/leaderboard (text arena)."""
    # Use curl_cffi to bypass strict Cloudflare TLS fingerprinting
    try:
        from curl_cffi import requests as cffi_requests
    except ImportError:
        log.warning("curl_cffi not installed, falling back to standard requests (may be blocked by Cloudflare)")
        cffi_requests = requests
        
    resp = cffi_requests.get(
        "https://lmarena.ai/leaderboard",
        impersonate="chrome110" if hasattr(cffi_requests, "AsyncSession") else None,
        timeout=REQUEST_TIMEOUT,
    )
    if not hasattr(cffi_requests, "AsyncSession"):
        # standard requests fallback
        resp.raise_for_status()

    # CRITICAL: separator=" " prevents text mashing inside tables (e.g. <td>name</td><td>score</td>)
    text = BeautifulSoup(resp.text, "html.parser").get_text(separator=" ")
    
    # We know the top models. Let's look for them specifically and grab
    # the Elo score (4 digits) that appears right after them.
    # The format in text is typically: "...claude-opus-4-615553,273..."
    # or "...claude-opus-4-6-thinking15562,553..."
    models = []
    seen = set()
    
    # The most robust way: find known leading model prefixes
    # and extract them and the 4-digit number following them
    # Example format: RankAnthropicclaude-opus-4-615553,273
    
    models = []
    seen = set()
    
    # We look for common model prefixes to anchor our search
    prefixes = ['gpt-', 'claude-', 'gemini-', 'grok-', 'llama-', 'deepseek-', 
                'mistral-', 'qwen-', 'glm-', 'yi-', 'command-', 'wizardlm-', 
                'mixtral-', 'nemotron-']
                
    text = text.lower() # easier matching
    
    # We'll use a regex that looks for these prefixes, grabs the rest of the name
    # until it hits exactly 4 digits (the Elo), then grabs those digits
    pattern_str = r'((?:' + '|'.join(prefixes) + r')[a-z0-9\.\-]+(?:-preview|-latest|-thinking|-pro|-instruct)?)\s*(\d{4})'
    pattern = re.compile(pattern_str)
    
    matches = pattern.findall(text)
    
    for name, score_str in matches:
        score = int(score_str)
        
        # Validation checks
        if (len(name) > 4 and 1000 < score < 2000 
            and name not in seen
            and "image" not in name 
            and "vision" not in name
            and "search" not in name
            and "grounding" not in name):
            
            seen.add(name)
            # Re-capitalize properly if needed, but lower is fine for IDs
            models.append({
                "model_name": name,
                "elo": score,
                "votes": 0, # Don't care about votes anymore, too hard to parse
                "ci_lower": None,
                "ci_upper": None,
            })
            
    if models:
        # Sort by Elo descending and assign ranks
        models.sort(key=lambda m: m.get("elo", 0), reverse=True)
        for i, m in enumerate(models[:ARENA_TOP_N], 1):
            m["rank"] = i
        log.info("lmarena.ai: parsed %d models", len(models))
        return models[:ARENA_TOP_N]
        
    return []


def _fetch_arena_from_hf_page() -> list[dict]:
    """Parse leaderboard data from the HF Spaces page."""
    resp = requests.get(ARENA_LEADERBOARD_URL, headers=HEADERS,
                        timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    html = resp.text

    # Gradio apps often embed initial data as JSON in the HTML
    # Look for data patterns with model names and Elo scores
    models = []

    # Try to find embedded JSON data
    json_matches = re.findall(r'(\[[\s\S]*?"elo"[\s\S]*?\])', html)
    for match in json_matches:
        try:
            data = json.loads(match)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and "elo" in item:
                        models.append(item)
        except (json.JSONDecodeError, TypeError):
            continue

    if models:
        return _normalise_arena_models(models)

    # Fallback: parse HTML table
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    if not table:
        return []

    rows = table.find_all("tr")
    for i, row in enumerate(rows[1:], start=1):  # skip header
        cells = row.find_all(["td", "th"])
        if len(cells) < 3:
            continue
        texts = [c.get_text(strip=True) for c in cells]
        model = _parse_arena_row(texts, rank=i)
        if model:
            models.append(model)
        if i >= ARENA_TOP_N:
            break

    return models


def _fetch_arena_from_lmsys() -> list[dict]:
    """Fallback: try lmsys.org for leaderboard data."""
    resp = requests.get("https://lmsys.org/", headers=HEADERS,
                        timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    table = soup.find("table")
    if not table:
        return []

    models = []
    rows = table.find_all("tr")
    for i, row in enumerate(rows[1:], start=1):
        cells = row.find_all(["td", "th"])
        if len(cells) < 2:
            continue
        texts = [c.get_text(strip=True) for c in cells]
        model = _parse_arena_row(texts, rank=i)
        if model:
            models.append(model)
        if i >= ARENA_TOP_N:
            break

    return models


def _parse_arena_row(texts: list[str], rank: int) -> Optional[dict]:
    """Convert a table row's cell texts into a model dict."""
    if not texts:
        return None

    model = {"rank": rank, "model_name": "", "elo": None,
             "ci_lower": None, "ci_upper": None, "votes": None}

    for t in texts:
        # Check if it looks like a model name (contains letters, possibly
        # with version numbers)
        if re.match(r"^[A-Za-z]", t) and len(t) > 2 and not model["model_name"]:
            model["model_name"] = t

    # Look for Elo-like numbers (typically 1000-2000 range)
    for t in texts:
        try:
            val = float(t.replace(",", ""))
            if 800 < val < 2500 and model["elo"] is None:
                model["elo"] = val
            elif model["elo"] is not None and model["votes"] is None:
                model["votes"] = int(val)
        except ValueError:
            # Check for confidence intervals like "1200 (+5/-3)"
            ci_match = re.search(r"(\d+\.?\d*)\s*\(\+?(\d+\.?\d*)\s*/\s*-?(\d+\.?\d*)\)", t)
            if ci_match:
                model["elo"] = float(ci_match.group(1))
                model["ci_upper"] = float(ci_match.group(2))
                model["ci_lower"] = float(ci_match.group(3))

    if model["model_name"]:
        return model
    return None


def _normalise_arena_models(raw: list[dict]) -> list[dict]:
    """Normalise raw JSON arena data into our standard format."""
    models = []
    for i, item in enumerate(raw, start=1):
        models.append({
            "model_name": item.get("model_name", item.get("name", item.get("Model", ""))),
            "elo": item.get("elo", item.get("rating", item.get("Arena Elo", None))),
            "rank": item.get("rank", i),
            "ci_lower": item.get("ci_lower", item.get("lower", None)),
            "ci_upper": item.get("ci_upper", item.get("upper", None)),
            "votes": item.get("votes", item.get("num_battles", None)),
        })
    # Sort by Elo descending and re-rank
    models.sort(key=lambda m: m.get("elo") or 0, reverse=True)
    for i, m in enumerate(models[:ARENA_TOP_N], start=1):
        m["rank"] = i
    return models[:ARENA_TOP_N]


# ═══════════════════════════════════════════════════════════════════════════
#  Artificial Analysis API (free tier)
# ═══════════════════════════════════════════════════════════════════════════

def _aa_headers() -> dict:
    """Headers for AA API requests."""
    h = {"Accept": "application/json"}
    if AA_API_KEY:
        h["x-api-key"] = AA_API_KEY
    return h


def fetch_aa_models() -> list[dict]:
    """
    Fetch model data from the Artificial Analysis API (v2).
    Falls back to web scraping if the API is unavailable.
    Returns normalised list with speed, pricing, intelligence index, etc.
    """
    # Try API first
    raw_models = _fetch_aa_models_api()

    # Fallback to scraping if API fails
    if not raw_models:
        log.info("AA API unavailable, falling back to web scraping")
        raw_models = _fetch_aa_models_scrape()

    models = []
    for m in raw_models:
        model = _normalise_aa_model(m)
        if model and model.get("model_name"):
            models.append(model)

    # Sort by intelligence index descending
    models.sort(key=lambda x: x.get("intelligence_index") or 0, reverse=True)
    log.info("AA API: fetched %d models", len(models))
    return models


def _fetch_aa_models_api() -> list[dict]:
    """Fetch models via the AA v2 API."""
    try:
        resp = requests.get(
            f"{AA_API_BASE}/llms/models",
            headers=_aa_headers(),
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        raw = data if isinstance(data, list) else data.get("data", data.get("models", []))
        log.info("AA API returned %d models", len(raw) if isinstance(raw, list) else 0)
        return raw if isinstance(raw, list) else []
    except Exception as e:
        log.warning("AA API v2 /llms/models failed: %s", e)
        return []


def _fetch_aa_models_scrape() -> list[dict]:
    """Fallback: scrape model data from the AA website."""
    try:
        resp = requests.get(
            "https://artificialanalysis.ai/models",
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        models = []
        # Look for JSON data embedded in Next.js __NEXT_DATA__ or similar
        import re as _re
        for script in soup.find_all("script"):
            text = script.string or ""
            if "models" in text and "price" in text.lower():
                # Try to extract JSON arrays/objects
                for match in _re.findall(r'(\{[^{}]{50,}\})', text):
                    try:
                        obj = json.loads(match)
                        if any(k in obj for k in ["name", "model_name", "price"]):
                            models.append(obj)
                    except (json.JSONDecodeError, TypeError):
                        continue

        log.info("AA scrape fallback found %d models", len(models))
        return models
    except Exception as e:
        log.warning("AA scrape fallback failed: %s", e)
        return []


def fetch_aa_model_detail(model_id: str) -> Optional[dict]:
    """
    Fetch detailed per-model data from Artificial Analysis (v2 API).
    Includes granular benchmark breakdowns, provider-specific performance,
    latency metrics, and category scores.
    """
    if not model_id:
        return None
    try:
        resp = requests.get(
            f"{AA_API_BASE}/llms/models/{model_id}",
            headers=_aa_headers(),
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        log.warning("AA API detail for %s failed: %s", model_id, e)
        return None

    detail = _normalise_aa_model(data)

    # Enrich with extra detail fields if present
    detail["benchmarks"] = {}
    for key in ["coding_index", "math_index", "reasoning_index",
                 "knowledge_index", "instruction_following_index",
                 "creative_writing_index"]:
        if key in data:
            detail["benchmarks"][key] = data[key]

    # Provider-specific performance
    providers = data.get("providers", data.get("provider_performance", []))
    if isinstance(providers, list):
        detail["providers"] = []
        for prov in providers:
            detail["providers"].append({
                "provider": prov.get("provider", prov.get("name", "")),
                "tokens_per_sec": prov.get("tokens_per_second", prov.get("output_speed")),
                "ttft_ms": prov.get("time_to_first_token", prov.get("ttft")),
                "price_input": prov.get("price_per_1m_input_tokens",
                                        prov.get("input_price")),
                "price_output": prov.get("price_per_1m_output_tokens",
                                         prov.get("output_price")),
            })

    # Latency / speed detail
    for key in ["median_output_speed", "p5_output_speed", "p95_output_speed",
                 "median_ttft", "p5_ttft", "p95_ttft"]:
        if key in data:
            detail[key] = data[key]

    return detail


def fetch_aa_leaderboard() -> list[dict]:
    """
    Fetch the Artificial Analysis leaderboard / ranking.
    Falls back to fetch_aa_models() sorted by intelligence_index.
    """
    # Try dedicated leaderboard endpoint first
    try:
        resp = requests.get(
            f"{AA_API_BASE}/llms/leaderboard",
            headers=_aa_headers(),
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 200:
            data = resp.json()
            raw = data if isinstance(data, list) else data.get("data", [])
            if raw:
                return [_normalise_aa_model(m) for m in raw if m]
    except Exception:
        pass

    # Fallback to /models
    return fetch_aa_models()


def _normalise_aa_model(m: dict) -> dict:
    """Normalise an AA model response into our standard schema.
    
    Actual AA API v2 structure:
        name, slug, release_date
        model_creator: { name, slug }
        evaluations: { artificial_analysis_intelligence_index, coding_index, ... }
        pricing: { price_1m_input_tokens, price_1m_output_tokens, price_1m_blended_3_to_1 }
        median_output_tokens_per_second
        median_time_to_first_token_seconds
    """
    if not m:
        return {}

    evals = m.get("evaluations") or {}
    pricing = m.get("pricing") or {}
    creator = m.get("model_creator") or {}

    # Intelligence and benchmark indices
    iq = (
        evals.get("artificial_analysis_intelligence_index")
        or m.get("intelligence_index")
        or m.get("quality_index")
    )
    coding = evals.get("artificial_analysis_coding_index")
    math = evals.get("artificial_analysis_math_index")

    # Pricing
    price_input = (
        pricing.get("price_1m_input_tokens")
        or m.get("price_per_1m_input_tokens")
        or m.get("input_price")
    )
    price_output = (
        pricing.get("price_1m_output_tokens")
        or m.get("price_per_1m_output_tokens")
        or m.get("output_price")
    )

    # Speed
    speed = (
        m.get("median_output_tokens_per_second")
        or m.get("tokens_per_second")
        or m.get("output_speed")
    )

    # Provider / creator
    provider = (
        creator.get("name")
        or m.get("provider")
        or m.get("creator", "")
    )

    result = {
        "model_name": m.get("name", m.get("model_name", "")),
        "model_id": m.get("id", m.get("model_id", m.get("slug", ""))),
        "intelligence_index": iq,
        "coding_index": coding,
        "math_index": math,
        "tokens_per_sec": speed,
        "price_input": price_input,
        "price_output": price_output,
        "context_window": m.get("context_window", m.get("max_context")),
        "api_available": 1 if speed and speed > 0 else 0,
        "provider": provider,
        "release_date": m.get("release_date"),
        "slug": m.get("slug", ""),
        # Extra benchmark details from evaluations
        "benchmarks": {
            "gpqa": evals.get("gpqa"),
            "hle": evals.get("hle"),
            "livecodebench": evals.get("livecodebench"),
            "scicode": evals.get("scicode"),
            "aime_25": evals.get("aime_25"),
            "mmlu_pro": evals.get("mmlu_pro"),
            "ifbench": evals.get("ifbench"),
            "terminalbench_hard": evals.get("terminalbench_hard"),
            "tau2": evals.get("tau2"),
            "coding_index": coding,
            "math_index": math,
        },
        # Speed details
        "ttft": m.get("median_time_to_first_token_seconds"),
        "time_to_first_answer": m.get("median_time_to_first_answer_token"),
    }

    return result
