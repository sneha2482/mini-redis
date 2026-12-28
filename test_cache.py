import threading
import time
import unittest
from cache import LRUTTLCache


class TestLRUTTLCache(unittest.TestCase):
    def test_basic_set_get_delete(self):
        cache = LRUTTLCache(capacity=3)
        self.assertIsNone(cache.get("missing"))

        cache.set("a", "1")
        self.assertEqual(cache.get("a"), "1")
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 1)

        self.assertTrue(cache.delete("a"))
        self.assertFalse(cache.delete("a"))
        self.assertIsNone(cache.get("a"))

    def test_lru_eviction_order(self):
        cache = LRUTTLCache(capacity=2)
        cache.set("k1", "v1")
        cache.set("k2", "v2")

        # Accessing k1 refreshes its recency; k2 becomes Least Recently Used
        self.assertEqual(cache.get("k1"), "v1")

        # Inserting k3 should evict k2, not k1
        cache.set("k3", "v3")
        self.assertIsNone(cache.get("k2"))
        self.assertEqual(cache.get("k1"), "v1")
        self.assertEqual(cache.get("k3"), "v3")

    def test_update_existing_key_refreshes_recency(self):
        cache = LRUTTLCache(capacity=2)
        cache.set("k1", "v1")
        cache.set("k2", "v2")

        # Overwriting k1 should move it to the front
        cache.set("k1", "v1_updated")
        cache.set("k3", "v3")

        self.assertIsNone(cache.get("k2"))
        self.assertEqual(cache.get("k1"), "v1_updated")

    def test_ttl_lazy_expiration(self):
        cache = LRUTTLCache(capacity=3)
        cache.set("temp", "123", ttl=1)
        self.assertEqual(cache.get("temp"), "123")

        time.sleep(1.1)
        self.assertIsNone(cache.get("temp"))
        self.assertNotIn("temp", cache.store)

    def test_stale_heap_entry_version_safety(self):
        cache = LRUTTLCache(capacity=3)
        # Set key with short TTL, then overwrite with longer TTL
        cache.set("session", "old_token", ttl=1)
        cache.set("session", "new_token", ttl=10)

        time.sleep(1.1)
        # Trigger _purge_expired() via another set
        cache.set("other", "val")

        # Old heap entry must not delete the newer version of 'session'
        self.assertEqual(cache.get("session"), "new_token")

    def test_purges_expired_before_evicting_valid_lru(self):
        cache = LRUTTLCache(capacity=2)
        cache.set("short_lived", "v1", ttl=1)
        cache.set("long_lived", "v2", ttl=30)

        time.sleep(1.1)
        # Should purge 'short_lived' instead of evicting 'long_lived'
        cache.set("fresh", "v3")

        self.assertIsNone(cache.get("short_lived"))
        self.assertEqual(cache.get("long_lived"), "v2")
        self.assertEqual(cache.get("fresh"), "v3")

    def test_thread_safety_under_concurrent_load(self):
        cache = LRUTTLCache(capacity=100)
        errors = []

        def worker(tid: int):
            try:
                for i in range(500):
                    key = f"key_{i % 150}"
                    cache.set(key, f"val_{tid}_{i}", ttl=5 if i % 4 == 0 else None)
                    _ = cache.get(key)
                    if i % 7 == 0:
                        cache.delete(key)
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(t,)) for t in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [])
        self.assertLessEqual(len(cache.store), 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
