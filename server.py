
import socketserver
from cache import LRUTTLCache

cache = LRUTTLCache(capacity=5000)


def execute_command(line: str) -> str:
    parts = line.strip().split()
    if not parts:
        return "ERR empty command"

    cmd = parts[0].upper()
    if cmd == "PING":
        return "PONG"
    if cmd == "GET" and len(parts) == 2:
        val = cache.get(parts[1])
        return val if val is not None else "(nil)"
    if cmd == "SET" and len(parts) in (3, 5):
        ttl = None
        if len(parts) == 5 and parts[3].upper() == "EX":
            ttl = int(parts[4])
        cache.set(parts[1], parts[2], ttl=ttl)
        return "OK"
    if cmd == "DEL" and len(parts) == 2:
        return "1" if cache.delete(parts[1]) else "0"
    if cmd == "STATS":
        return cache.stats()
    return "ERR syntax: SET key val [EX sec] | GET key | DEL key | STATS"


class ThreadedTCPHandler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            for raw_line in self.rfile:
                response = execute_command(raw_line.decode("utf-8", errors="ignore"))
                self.wfile.write((response + "\n").encode("utf-8"))
        except (ConnectionResetError, BrokenPipeError):
            # Client closed the connection after finishing requests
            pass


if __name__ == "__main__":
    with socketserver.ThreadingTCPServer(("127.0.0.1", 6379), ThreadedTCPHandler) as server:
        print("Mini Redis listening on 127.0.0.1:6379")
        server.serve_forever()
