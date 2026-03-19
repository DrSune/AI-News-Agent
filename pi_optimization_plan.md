# Raspberry Pi Optimization Plan for AI News Monitor

## Executive Summary

This document identifies resource-heavy operations and SD card wear points in the current codebase, then proposes an optimized architecture using in-memory caching and batch database writes to maximize hardware lifespan on a Raspberry Pi.

---

## 1. Resource Heavyweighting Analysis

### Current Issues

#### scrapers.py
| Issue | Impact | Location |
|-------|--------|----------|
| `BeautifulSoup` HTML parsing | High CPU/RAM per page | `_get_body_text()`, all scrape functions |
| Sequential HTTP requests | Network latency accumulation | All `_fetch()` calls |
| No connection pooling | Repeated TCP handshake overhead | Each `requests.get()` |
| `feedparser` RSS parsing | Memory intensive for large feeds | `scrape_google_blog()` |
| Body text fetched per post individually | Extra HTTP round-trips | Loop in each scraper |

#### database.py
| Issue | Impact | Location |
|-------|--------|----------|
| Individual INSERT with commit per row | High I/O latency | All insert methods |
| No transaction batching | SD card wear multiplier | Every method call |
| Multiple cursor allocations | Memory fragmentation | `_create_tables()` |

---

## 2. SD Card Wear Points (Current)

Every `conn.commit()` writes to disk. Current write points:

### database.py Write Operations
1. `_create_tables()` - Initial schema creation (one-time, acceptable)
2. `insert_blog_post()` - Commit after each post
3. `insert_arena_snapshot()` - Commit after EACH model row
4. `insert_aa_snapshot()` - Commit after EACH model row
5. `insert_reddit_post()` - Commit after each post
6. `mark_alert_sent()` - Commit after each alert
7. `insert_benchmark_snapshot()` - Commit after EACH model row

**Estimated writes per scrape cycle:** 50-200 individual commits = excessive wear

---

## 3. Proposed Optimizations

### Strategy Overview

1. **In-Memory Cache Layer** - Buffer all data before writing to disk
2. **Batch Database Writes** - Single transaction per scrape cycle
3. **Connection Pooling** - Reuse HTTP connections
4. **Lazy Body Text Fetching** - Only fetch when needed (not on every scrape)

---

## 4. Implementation Plan

### A. Create Cache Manager Module (`cache.py`)

