# Open VTS Technical Labs

[Visit the site](https://princeagra21.github.io/open-vts-technical-labs/) · [Read A01](https://princeagra21.github.io/open-vts-technical-labs/gps-tracking-software-architecture-from-device-packet-to-live-map/) · [Download the packet lab](https://princeagra21.github.io/open-vts-technical-labs/packet-lab/packet-lab.zip)

## A01 · GPS Tracking Software Architecture: From Device Packet to Live Map

Follow a short GT06 location frame through a device connection, decoding, normalization, storage, a live API and a map. Replay six synthetic deliveries and compare the history with the latest valid position. The article also covers the [Open VTS free download](https://openvts.io/download), a one-vehicle test on a self-hosted server, and how to investigate a frozen marker.

### Reproduce the result

Run `python packet-lab/trace.py` and `python packet-lab/test_trace.py` using Python 3.10 or later. See the [fixture notes and limitations](packet-lab/README.md) and [expected console output](packet-lab/output.txt). The fixture came from the [public GPS Device Farm encoder](https://github.com/openvtsofficial/gps-device-virtual-farm/blob/b1d132387e666af0db60bdf9a88e689fd0c469b3/src/simulator/gt06.js#L96-L129). The model runs locally without network access or production data. It illustrates design choices for a GPS application.

### Website

GitHub Pages serves the root of `main`. To preview, run `python -m http.server 8000 --bind 127.0.0.1` in the site directory and open <http://127.0.0.1:8000/>. The six states in `feature/journey.js` mirror the lab output. The page includes a static result and a text transcript for readers without JavaScript.

The original Open VTS screenshots use demonstration data. The cover is an AI-generated editorial illustration. The architecture diagram, packet layout and interactive replay were built for this article. Inter is supplied under the [SIL Open Font License](feature/OFL.txt). Satoshi is served by Fontshare.

The earlier materials under `lab/` and `study/` remain available for previously shared download links. Their data and methods are independent of this walkthrough.
