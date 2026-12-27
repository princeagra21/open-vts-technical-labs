"""Run python3 replay.py alongside packets.ndjson. Synthetic single-device exercise."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

def second(s):
    dt = datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    return int(dt.replace(tzinfo=timezone.utc).timestamp())

def decode(line):
    p = json.loads(line)
    if not isinstance(p, dict) or p.get("device") != "demo":
        raise ValueError("device")
    for field in ("boot", "seq", "lat_e7", "lon_e7"):
        if type(p[field]) is not int:
            raise ValueError(field)
    if not (0 <= p["seq"] < 2**31 and 0 <= p["boot"] < 2**31):
        raise ValueError("identity")
    if type(p["fix"]) is not bool or not isinstance(p["utc"], str):
        raise ValueError("quality/time")
    lat, lon = p["lat_e7"]/1e7, p["lon_e7"]/1e7
    if abs(lat)>90 or abs(lon)>180:
        raise ValueError("range")
    key = f'{p["device"]}/{p["boot"]}/{p["seq"]}'
    return key, second(p["utc"]), p["fix"], lat, lon, json.dumps(p, sort_keys=True)

def ingest(db, line, received):
    try:
        key, t, fix, lat, lon, payload = decode(line)
    except (KeyError, ValueError):
        return "reject"
    with db:
        old = db.execute("SELECT payload FROM history WHERE id=?", (key,)).fetchone()
        if old:
            return "retry" if old[0] == payload else "collision"
        db.execute("INSERT INTO history VALUES(?,?,?,?,?,?,?)",
                   (key,t,received,fix,lat,lon,payload))
        if not fix:
            return "no-fix"
        current = db.execute("SELECT t FROM live").fetchone()
        if current and t <= current[0]:
            return "late" if t < current[0] else "tie"
        db.execute("DELETE FROM live")
        db.execute("INSERT INTO live VALUES(?,?,?,?)", (key,t,lat,lon))
        db.execute("INSERT INTO outbox VALUES(?)", (key,))
        return "advance"

def check(condition):
    if not condition:
        raise AssertionError("Unexpected replay result")

def main():
    db = sqlite3.connect(":memory:")
    db.executescript("""
    CREATE TABLE history(id TEXT PRIMARY KEY,t INTEGER,received INTEGER,
                         fix INTEGER,lat REAL,lon REAL,payload TEXT);
    CREATE TABLE live(id TEXT PRIMARY KEY,t INTEGER,lat REAL,lon REAL);
    CREATE TABLE outbox(id TEXT PRIMARY KEY);
    """)
    lines = Path(__file__).with_name("packets.ndjson").read_text().splitlines()
    base = second("2026-01-15T10:00:00Z")
    expected = ["advance","retry","advance","late","no-fix","reject","tie","collision"]
    check(len(lines) == len(expected))
    print("row  decision   history  pin  events")
    for i, line in enumerate(lines):
        result = ingest(db, line, base+[2,5,32,42,62,63,64,65][i])
        n = db.execute("SELECT count(*) FROM history").fetchone()[0]
        pin = db.execute("SELECT id,t,lat,lon FROM live").fetchone()
        events = db.execute("SELECT count(*) FROM outbox").fetchone()[0]
        print(f"{i+1:3}  {result:10} {n:7}  {pin[0][-2:]}  {events:6}")
        check(result == expected[i] and n == [1,1,2,3,4,4,5,5][i])
        check(events == (1 if i<2 else 2))
        check(pin == (("demo/7/41",base,28.6135,77.209) if i<2 else
                      ("demo/7/42",base+30,28.6139,77.209)))
    now = base+125
    age = now-pin[1]
    contact = now-db.execute("SELECT max(received) FROM history").fetchone()[0]
    check((age,contact)==(95,61))
    print(f"fix age {age}s | last new record {contact}s ago | stale {age>90}")
    check(ingest(db, "{", now) == "reject")
    db.execute("""CREATE TRIGGER fail BEFORE INSERT ON outbox
                  BEGIN SELECT RAISE(ABORT,'test failure'); END""")
    try:
        ingest(db, lines[2].replace('"seq":42','"seq":46').replace('10:00:30','10:02:00'),now)
    except sqlite3.IntegrityError as exc:
        check(str(exc) == "test failure")
    else:
        raise AssertionError("Expected rollback")
    check(db.execute("SELECT * FROM live").fetchone()==pin)
    check(db.execute("SELECT count(*) FROM history").fetchone()==(5,))
    check(db.execute("SELECT count(*) FROM outbox").fetchone()==(2,))
    print("PASS | malformed JSON rejected | outbox failure rolled back")
    db.close()

if __name__ == "__main__":
    main()
