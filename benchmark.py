

import random
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from cache import LRUTTLCache


def percentile(sorted_data: list[float], pct: float) -> float:
    if not sorted_data:
        return 0.0
    idx = min(int(len(sorted_data) * pct), len(sorted_data) - 1)
    return sorted_data[idx]


def print_metrics(label: str, total_ops: int, elapsed_sec: float, latencies_ms: list[float]) -> None:
    latencies_ms.sort()
    ops_per_sec = total_ops / elapsed_sec
    avg_ms = sum(latencies_ms) / len(latencies_ms)
    p50_ms = percentile(latencies_ms, 0.50)
    p95_ms = percentile(latencies_ms, 0.95)
    p99_ms = percentile(latencies_ms, 0.99)

    print(f"\n=== {label} ===")
    print(f"Total Operations : {total_ops:,}")
    print(f"Total Time       : {elapsed_sec:.3f} s")
    print(f"Throughput       : {ops_per_sec:,.0f} ops/sec")
    print(f"Latency (avg)    : {avg_ms:.4f} ms")
    print(f"Latency (p50)    : {p50_ms:.4f} ms")
    print(f"Latency (p95)    : {p95_ms:.4f} ms")
    print(f"Latency (p99)    : {p99_ms:.4f} ms")


def benchmark_in_memory(num_ops: int = 100_000, capacity: int = 5_000) -> None:
    cache = LRUTTLCache(capacity=capacity)
    latencies_ms: list[float] = []
    key_space = capacity * 2  # Forces continuous LRU evictions

    start_total = time.perf_counter()
    for i in range(num_ops):
        key = f"key:{random.randint(1, key_space)}"
        t0 = time.perf_counter()
        if i % 3 == 0:
            ttl = 30 if i % 6 == 0 else None
            cache.set(key, f"val_{i}", ttl=ttl)
        else:
            cache.get(key)
        latencies_ms.append((time.perf_counter() - t0) * 1000)

    elapsed = time.perf_counter() - start_total
    print_metrics("In-Memory DSA Engine (Hash Map + DLL + Min-Heap)", num_ops, elapsed, latencies_ms)
    print(f"Cache Stats      : {cache.stats()}")


def _tcp_worker(host: str, port: int, ops_per_client: int, client_id: int) -> list[float]:
    latencies_ms: list[float] = []
    with socket.create_connection((host, port), timeout=5) as sock:
        reader = sock.makefile("r", encoding="utf-8")
        for i in range(ops_per_client):
            key = f"user:{random.randint(1, 5000)}"
            if i % 3 == 0:
                cmd = f"SET {key} payload_{client_id}_{i} EX 60\n"
            else:
                cmd = f"GET {key}\n"

            t0 = time.perf_counter()
            sock.sendall(cmd.encode("utf-8"))
            _ = reader.readline()
            latencies_ms.append((time.perf_counter() - t0) * 1000)
    return latencies_ms


def benchmark_tcp_server(
    host: str = "127.0.0.1",
    port: int = 6379,
    clients: int = 10,
    ops_per_client: int = 5_000,
) -> None:
    total_ops = clients * ops_per_client
    all_latencies: list[float] = []

    try:
        start_total = time.perf_counter()
        with ThreadPoolExecutor(max_workers=clients) as pool:
            futures = [
                pool.submit(_tcp_worker, host, port, ops_per_client, cid)
                for cid in range(clients)
            ]
            for fut in futures:
                all_latencies.extend(fut.result())
        elapsed = time.perf_counter() - start_total
        print_metrics(f"TCP Server ({clients} Concurrent Clients)", total_ops, elapsed, all_latencies)
    except ConnectionRefusedError:
        print("\n[Skipped TCP Benchmark] Start 'python server.py' in another terminal first.")


if __name__ == "__main__":
    benchmark_in_memory(num_ops=100_000, capacity=5_000)
    benchmark_tcp_server(clients=10, ops_per_client=5_000)
