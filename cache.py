import heapq
import threading
import time


class Node:
    def __init__(self, key: str, value: str, expiry: float | None = None, version: int = 1):
        self.key = key
        self.value = value
        self.expiry = expiry
        self.version = version
        self.prev: Node | None = None
        self.next: Node | None = None


class LRUTTLCache:
    def __init__(self, capacity: int = 1000):
        self.capacity = capacity
        self.store: dict[str, Node] = {}
        self.ttl_heap: list[tuple[float, int, str]] = []
        self.lock = threading.RLock()
        self.hits = 0
        self.misses = 0

        # Dummy head (Most Recently Used) and tail (Least Recently Used)
        self.head = Node("", "")
        self.tail = Node("", "")
        self.head.next = self.tail
        self.tail.prev = self.head

    def _add_to_front(self, node: Node) -> None:
        node.prev = self.head
        node.next = self.head.next
        self.head.next.prev = node
        self.head.next = node

    def _remove_node(self, node: Node) -> None:
        if node.prev and node.next:
            node.prev.next = node.next
            node.next.prev = node.prev

    def _move_to_front(self, node: Node) -> None:
        self._remove_node(node)
        self._add_to_front(node)

    def _purge_expired(self) -> None:
        now = time.time()
        while self.ttl_heap and self.ttl_heap[0][0] <= now:
            expiry, version, key = heapq.heappop(self.ttl_heap)
            node = self.store.get(key)
            # Only delete if the key wasn't overwritten with a newer version
            if node and node.version == version and node.expiry == expiry:
                self._remove_node(node)
                del self.store[key]

    def get(self, key: str) -> str | None:
        with self.lock:
            node = self.store.get(key)
            if not node:
                self.misses += 1
                return None

            # Lazy expiration check on read
            if node.expiry is not None and time.time() >= node.expiry:
                self._remove_node(node)
                del self.store[key]
                self.misses += 1
                return None

            self.hits += 1
            self._move_to_front(node)
            return node.value

    def set(self, key: str, value: str, ttl: int | None = None) -> None:
        with self.lock:
            self._purge_expired()
            expiry = (time.time() + ttl) if ttl is not None else None

            if key in self.store:
                node = self.store[key]
                node.value = value
                node.expiry = expiry
                node.version += 1
                self._move_to_front(node)
            else:
                if len(self.store) >= self.capacity:
                    lru_node = self.tail.prev
                    if lru_node and lru_node != self.head:
                        self._remove_node(lru_node)
                        del self.store[lru_node.key]

                node = Node(key, value, expiry=expiry)
                self.store[key] = node
                self._add_to_front(node)

            if expiry is not None:
                heapq.heappush(self.ttl_heap, (expiry, node.version, key))

    def delete(self, key: str) -> bool:
        with self.lock:
            node = self.store.pop(key, None)
            if not node:
                return False
            self._remove_node(node)
            return True

    def stats(self) -> str:
        with self.lock:
            return f"keys={len(self.store)}/{self.capacity} hits={self.hits} misses={self.misses}"
