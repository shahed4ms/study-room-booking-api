# Study Room Booking API

Reserve a study room for a time slot and prevent overlapping reservations.
This local simulation uses two fictional rooms, Maple and Cedar, and a SQLite
file for persistence. It makes no real reservations.

## Skills demonstrated

Python HTTP API design and SQLite transactions for safe concurrent writes.

## Setup and example

Use Python 3.11 or later. No third-party packages are required. Start the API:

```sh
python3 booking_api.py --db demo.sqlite --port 8000
```

In another terminal, send a synthetic request. Times are integer minutes
after midnight, so 600–660 means 10:00–11:00 local room time.

```sh
curl -i http://127.0.0.1:8000/bookings \
  -H 'Content-Type: application/json' \
  -d '{"room":"maple","day":"2027-01-15","start":600,"end":660}'
```

A fresh database returns HTTP 201:

```json
{"id": 1, "room": "maple", "day": "2027-01-15", "start": 600, "end": 660}
```

Repeating that request returns 409. A booking starting exactly at 660 is
allowed. Invalid input returns 400. Run the HTTP integration tests with
`python3 -m unittest -v`.

## Limitations

The API listens only on localhost and has no authentication, cancellation,
or cross-midnight bookings. SQLite serializes writes, which is suitable
for a small local demo.

## Resume bullet

Built a Python HTTP API for simulated room reservations with SQLite
transactions and integration tests for booking creation, adjacent slots,
and concurrent overlap rejection.
