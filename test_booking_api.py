from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest

from booking_api import make_server


class BookingAPITests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.server = self.enterContext(make_server(Path(directory) / "test.sqlite", 0))
        thread = threading.Thread(target=self.server.serve_forever)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)

    def book(self, start, end):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        try:
            conn.request("POST", "/bookings", json.dumps({
                "room": "maple", "day": "2027-01-15", "start": start, "end": end,
            }), {"Content-Type": "application/json"})
            response = conn.getresponse()
            return response.status, json.load(response)
        finally:
            conn.close()

    def test_creates_booking_and_allows_adjacent_slot(self):
        self.assertEqual(self.book(600, 660), (201, {
            "id": 1, "room": "maple", "day": "2027-01-15", "start": 600, "end": 660,
        }))
        self.assertEqual(self.book(660, 720)[0], 201)

    def test_concurrent_overlapping_requests_create_only_one_booking(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self.book, 600, 660)
            second = pool.submit(self.book, 630, 690)
            self.assertEqual(sorted([first.result()[0], second.result()[0]]), [201, 409])

    def test_rejects_reversed_interval(self):
        self.assertEqual(self.book(660, 600)[0], 400)
