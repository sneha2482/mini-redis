import socket
import socketserver
import threading
import time
import unittest
import server as server_module
from cache import LRUTTLCache


class TestMiniRedisTCPAndEdgeCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Bind to port 0 so the OS assigns an available free port automatically
        cls.tcp_server = socketserver.ThreadingTCPServer(
            ("127.0.0.1", 0), server_module.ThreadedTCPHandler
        )
        cls.port = cls.tcp_server.server_address[1]
        cls.server_thread = threading.Thread(
            target=cls.tcp_server.serve_forever, daemon=True
        )
        cls.server_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.tcp_server.shutdown()
        cls.tcp_server.server_close()

    def setUp(self):
        # Reset server cache state before every test case
        server_module.cache = LRUTTLCache(capacity=5)

    def send_cmd(self, command: str) -> str:
        with socket.create_connection(("127.0.0.1", self.port), timeout=2) as sock:
            sock.sendall((command + "\n").encode("utf-8"))
            return sock.recv(1024).decode("utf-8").strip()

    def test_tcp_ping_and_basic_crud(self):
        self.assertEqual(self.send_cmd("PING"), "PONG")
        self.assertEqual(self.send_cmd("GET missing_key"), "(nil)")
        self.assertEqual(self.send_cmd("SET lang Python"), "OK")
        self.assertEqual(self.send_cmd("GET lang"), "Python")
        self.assertEqual(self.send_cmd("DEL lang"), "1")
        self.assertEqual(self.send_cmd("DEL lang"), "0")

    def test_tcp_ttl_expiration_over_socket(self):
        self.assertEqual(self.send_cmd("SET otp 9842 EX 1"), "OK")
        self.assertEqual(self.send_cmd("GET otp"), "9842")

        time.sleep(1.1)
        self.assertEqual(self.send_cmd("GET otp"), "(nil)")

    def test_tcp_invalid_command_syntax(self):
        self.assertTrue(self.send_cmd("").startswith("ERR"))
        self.assertTrue(self.send_cmd("UNKNOWN foo").startswith("ERR"))
        self.assertTrue(self.send_cmd("SET only_one_arg").startswith("ERR"))

    def test_tcp_stats_reporting(self):
        self.send_cmd("SET k1 v1")
        self.send_cmd("GET k1")       # 1 hit
        self.send_cmd("GET unknown")  # 1 miss
        stats = self.send_cmd("STATS")
        self.assertIn("keys=1/5", stats)
        self.assertIn("hits=1", stats)
        self.assertIn("misses=1", stats)

    def test_single_capacity_boundary(self):
        tiny_cache = LRUTTLCache(capacity=1)
        tiny_cache.set("first", "1")
        tiny_cache.set("second", "2")

        self.assertIsNone(tiny_cache.get("first"))
        self.assertEqual(tiny_cache.get("second"), "2")
        self.assertEqual(len(tiny_cache.store), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
