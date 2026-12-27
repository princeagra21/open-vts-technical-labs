# Open VTS Technical Labs

[Visit the labs](https://princeagra21.github.io/open-vts-technical-labs/) · [Read A01](https://princeagra21.github.io/open-vts-technical-labs/gps-tracking-software-architecture-from-device-packet-to-live-map/) · [Download the replay kit](https://princeagra21.github.io/open-vts-technical-labs/lab/a01.zip)

## GPS Tracking Software Architecture: From Device Packet to Live Map

Why can a recent message leave the map showing an old location? Replay eight synthetic deliveries, including a retry, a late fix, a no-fix record and a conflicting identity. Inspect the history, position and event decisions at each step.

Run `python3 lab/replay.py` from the repository root with Python 3.10 or later and SQLite. On Windows use `py -3 lab/replay.py`. No device, credentials, network connection or third-party packages are required.

Compare the result with [the recorded output](lab/observed.txt). Expect five history rows, two queued changes, a 95-second-old fix and a passing rollback check. These results describe the educational model only. The commercial Open VTS platform is closed source.

## Preview and publish

Run `python3 -m http.server 8000 --bind 127.0.0.1` here and open <http://127.0.0.1:8000/>. GitHub Pages serves the root of `main` directly. Keep the site index, canonical URLs and [sitemap](sitemap.xml) in sync when adding articles. Crawlers consult robots.txt at the site origin, so the project copy is informational.
