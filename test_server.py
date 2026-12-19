import unittest
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread

from server import Handler


class NavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.addClassCleanup(cls.server.server_close)
        Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)

    def request(self, path="/", method="GET", **headers):
        fields = {
            "Host": "127.0.0.1:8765",
            "Sec-Fetch-Site": "cross-site",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Dest": "document",
            **headers,
        }
        conn = HTTPConnection(*self.server.server_address, timeout=5)
        try:
            conn.request(method, path, headers=fields)
            response = conn.getresponse()
            response.read()
            return response.status
        finally:
            conn.close()

    def test_external_link_and_local_poll(self):
        self.assertEqual(self.request(), 200)
        self.assertEqual(self.request(Host="localhost:8765"), 200)
        self.assertEqual(self.request("/status", **{"Sec-Fetch-Site": "same-origin"}), 200)

    def test_local_forwarding(self):
        for host in ["localhost:50686", "127.0.0.1:49152"]:
            self.assertEqual(self.request(Host=host), 200)
            self.assertEqual(self.request("/status", Host=host), 403)
            self.assertEqual(
                self.request("/status", Host=host, **{"Sec-Fetch-Site": "same-origin"}),
                200,
            )

    def test_reject_other_hosts_and_embeds(self):
        for headers in [
            {"Host": "example.org:8765"},
            {"Host": "localhost.example.org:50686"},
            {"Host": "localhost:0"},
            {"Host": "localhost:65536"},
            {"Host": "127.0.0.1:123@other"},
            {"Sec-Fetch-Dest": "iframe"},
            {"Sec-Fetch-Mode": "cors"},
        ]:
            with self.subTest(headers=headers):
                self.assertEqual(self.request(**headers), 403)

    def test_cross_site_requests_cannot_read_or_rescan(self):
        for path in ["/data", "/status"]:
            self.assertEqual(self.request(path), 403)
        self.assertEqual(self.request("/refresh", "POST", **{"X-Scan": "1"}), 403)


if __name__ == "__main__":
    unittest.main()
