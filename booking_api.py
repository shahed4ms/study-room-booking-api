"""Local HTTP API for simulated study-room reservations."""
import argparse
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sqlite3

ROOMS = {"maple", "cedar"}


def reserve(database, room, day, start, end):
    with closing(sqlite3.connect(database)) as db, db:
        # Acquire the write lock before checking so two requests cannot both pass.
        db.execute("BEGIN IMMEDIATE")
        conflict = db.execute(
            """SELECT 1 FROM bookings
               WHERE room = ? AND day = ? AND start < ? AND end > ?""",
            (room, day, end, start),
        ).fetchone()
        if conflict:
            return None
        return db.execute(
            "INSERT INTO bookings(room, day, start, end) VALUES (?, ?, ?, ?)",
            (room, day, start, end),
        ).lastrowid


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/bookings":
            self.reply(404, {"error": "Unknown route"})
            return
        try:
            if self.headers.get_content_type() != "application/json":
                self.reply(415, {"error": "Use application/json"})
                return
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 4096:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            room, day, start, end = (payload[key] for key in ("room", "day", "start", "end"))
            if (
                not isinstance(room, str) or room not in ROOMS
                or date.fromisoformat(day).isoformat() != day
                or type(start) is not int or type(end) is not int
                or not 0 <= start < end <= 1440
            ):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            self.reply(400, {"error": "Expected a known room, YYYY-MM-DD and valid minute offsets"})
            return

        try:
            booking_id = reserve(self.server.database, room, day, start, end)
        except sqlite3.Error:
            self.reply(503, {"error": "Booking database unavailable"})
            return
        if booking_id is None:
            self.reply(409, {"error": "Room already booked in that interval"})
            return
        self.reply(201, {"id": booking_id, "room": room, "day": day, "start": start, "end": end})


def make_server(database, port):
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY,
            room TEXT NOT NULL,
            day TEXT NOT NULL,
            start INTEGER NOT NULL,
            end INTEGER NOT NULL,
            CHECK (0 <= start AND start < end AND end <= 1440)
        )""")
        db.execute("CREATE INDEX IF NOT EXISTS by_room_day ON bookings(room, day, start)")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.database = database
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="bookings.sqlite")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with make_server(args.db, args.port) as server:
        server.serve_forever()
