"""Offline teaching model for one known demo session, not a device listener."""
import csv
import json
import sqlite3
import struct
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VEHICLE = "Van 07"  # Known from registration and login before the first row.


def checksum(data):
    """GT06 FCS, covering the length byte through the serial number."""
    remainder = 0xffff
    for value in data:
        remainder ^= value
        for _ in range(8):
            remainder = (remainder >> 1) ^ (0x8408 if remainder & 1 else 0)
    return remainder ^ 0xffff


def split_stream(chunks):
    """Accept only the 28-byte short location format in arrivals.csv."""
    pending = bytearray()
    for chunk in chunks:
        pending.extend(chunk)
        while len(pending) >= 3:
            if pending[:2] != b"xx" or pending[2] != 23:
                raise ValueError("Unexpected frame prefix or length")
            size = 5 + pending[2]
            if len(pending) < size:
                break
            yield bytes(pending[:size])
            del pending[:size]
    if pending:
        raise ValueError("Incomplete final frame")


def decode(frame):
    if len(frame) != 28 or frame[:4] != bytes.fromhex("78 78 17 12") or frame[-2:] != b"\r\n":
        raise ValueError("Outside the example format")
    if checksum(frame[2:24]) != int.from_bytes(frame[24:26], "big"):
        raise ValueError("Bad checksum")
    fix = datetime(2000 + frame[4], *frame[5:10], tzinfo=timezone.utc)
    lat, lon, speed, flags, serial = struct.unpack_from(">IIBHH", frame, 11)
    lat = lat / 1_800_000 * (1 if flags & 0x0400 else -1)
    lon = lon / 1_800_000 * (-1 if flags & 0x0800 else 1)
    heading = flags & 0x03ff
    if abs(lat) > 90 or abs(lon) > 180 or heading >= 360:
        raise ValueError("Invalid position or heading")
    return dict(vehicle=VEHICLE, serial=serial, fixUtc=fix.strftime("%Y-%m-%dT%H:%M:%SZ"),
                lat=lat, lng=lon, speedKph=speed, headingDeg=heading,
                satellites=frame[10] & 15, valid=bool(flags & 0x1000))


def apply(db, point):
    # A single simulated trip. Serials can wrap, so a serial alone is insufficient.
    if not point["valid"]:
        return "no fix"
    with db:
        row = db.execute("""INSERT OR IGNORE INTO history VALUES
                         (:vehicle, :fixUtc, :serial, :lat, :lng, :receivedUtc)""", point)
        if row.rowcount == 0:
            return "duplicate"
        row = db.execute("""INSERT INTO current VALUES (:vehicle, :fixUtc, :lat, :lng)
                         ON CONFLICT(vehicle) DO UPDATE SET
                         fix=excluded.fix, lat=excluded.lat, lng=excluded.lng
                         WHERE excluded.fix > current.fix""", point)
        return "advance" if row.rowcount else "history only"


def replay():
    with (ROOT / "arrivals.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    stream = b"".join(bytes.fromhex(r["hex"]) for r in rows)
    # The first read ends inside frame A. The second completes A and contains
    # both copies of C plus part of B. Receive times come from the fixture.
    frames = list(split_stream([stream[:9], stream[9:90], stream[90:]]))
    db = sqlite3.connect(":memory:")
    db.executescript("""
      CREATE TABLE history(vehicle TEXT, fix TEXT, serial INTEGER, lat REAL, lng REAL,
                           received TEXT, PRIMARY KEY(vehicle, fix, serial));
      CREATE TABLE current(vehicle TEXT PRIMARY KEY, fix TEXT, lat REAL, lng REAL);
    """)
    result = []
    for row, frame in zip(rows, frames, strict=True):
        if frame.hex().upper() != row["hex"]:
            raise ValueError("Unexpected stream boundary")
        point = decode(frame)
        point["receivedUtc"] = row["received_utc"]
        decision = apply(db, point)
        fix, lng = db.execute("SELECT fix, lng FROM current WHERE vehicle=?", (VEHICLE,)).fetchone()
        history = [r[0] for r in db.execute("SELECT fix FROM history ORDER BY fix")]
        result.append(dict(label=row["label"], point=point, decision=decision,
                           history=history, mapFix=fix, mapLng=lng))
    db.close()
    return result


if __name__ == "__main__":
    steps = replay()
    print(json.dumps(steps[1]["point"], indent=2))
    print("Received   ID  Decision       History rows   Live fix   Longitude")
    for step in steps:
        print(f'{step["point"]["receivedUtc"][11:19]}   {step["label"]}   '
              f'{step["decision"]:<14} {len(step["history"]):>5}          '
              f'{step["mapFix"][11:19]}   {step["mapLng"]:.4f}')
