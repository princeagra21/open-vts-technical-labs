# Open VTS Technical Labs

[Visit the site](https://princeagra21.github.io/open-vts-technical-labs/) · [Read the study](https://princeagra21.github.io/open-vts-technical-labs/gps-tracking-software-architecture-from-device-packet-to-live-map/) · [Download the research kit](https://princeagra21.github.io/open-vts-technical-labs/study/us101-study.zip)

## A01 · GPS Tracking Software Architecture: From Device Packet to Live Map

This study resamples 137 video-derived truck trajectories from US‑101. Change the time of the first fix or the length of the geofence in the article. Compare the result with the source observations, then trace a six-record batch through a tracking system.

The [study directory](study/) contains the measurement script, input snapshot, derived tables, instructions and data attribution. Run `python3 study/measure.py` with Python 3.10+ and the standard library. The results describe a sampling model. They do not measure Open VTS production behavior.

## Website

GitHub Pages serves static files from the root of `main`. The study and chart use local files, without analytics or a backend. For local preview run `python3 -m http.server 8000 --bind 127.0.0.1` and open <http://127.0.0.1:8000/>.

The official Open VTS screenshots use demonstration data. The cover is an AI-generated editorial illustration. Data and derived graphics are attributed and licensed in [the research notes](study/README.md). Inter is supplied under the [SIL Open Font License](feature/OFL.txt). Satoshi is served by Fontshare.

Earlier A01 download links remain available in `lab/` for readers who saved the original Python exercise. The current study has its own data and method.
