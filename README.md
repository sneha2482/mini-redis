# Mini Redis — Multi-Threaded LRU & TTL Key-Value Cache

A lightweight, thread-safe in-memory key-value store built from scratch in Python using custom data structures and TCP sockets.

## Architecture & Data Structures

| Component | Data Structure | Time Complexity | Purpose |
| :--- | :--- | :--- | :--- |
| **Key Lookup** | Hash Map (`dict`) | `O(1)` avg | Maps keys directly to doubly linked list nodes |
| **Eviction Policy** | Doubly Linked List | `O(1)` | Tracks access recency; evicts least recently used tail node |
| **TTL Expiration** | Min-Heap (`heapq`) | `O(log N)` | Orders expiring keys by earliest timestamp with version checks |
| **Concurrency** | Reentrant Lock (`RLock`) | `O(1)` overhead | Ensures thread safety across concurrent client connections |

## Supported Commands

* `PING` — Health check (`PONG`)
* `SET <key> <value> [EX <seconds>]` — Store a key with optional TTL expiration
* `GET <key>` — Retrieve a value (`(nil)` if missing or expired)
* `DEL <key>` — Delete a key (`1` if removed, `0` if missing)
* `STATS` — View active key count, capacity, cache hits, and misses

## Benchmark Results (10 Concurrent TCP Clients, 50,000 Ops)

| Metric | Measured Result |
| :--- | :--- |
| **Throughput** | `[Paste ops/sec here]` ops/sec |
| **Average Latency** | `0.3213 ms` |
| **p50 Latency** | `0.2799 ms` |
| **p95 Latency** | `0.6633 ms` |
| **p99 Latency** | `0.9291 ms` |

## Quick Start

```bash
# 1. Run unit and TCP integration tests
python test_cache.py
python testcase_cache.py

# 2. Start the TCP server (Terminal 1)
python server.py

# 3. Run the concurrency benchmark (Terminal 2)
python benchmark.py
```
