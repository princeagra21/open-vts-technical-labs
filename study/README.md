# Between two GPS pings | Open VTS Technical Labs, A01

## Reproduce the analysis

Extract the entire archive. From this directory run `python3 measure.py` (Windows: `py -3 measure.py`). Python 3.10+ and the standard library are sufficient. The script reads the bundled compressed CSV, checks track continuity, and regenerates results.csv, track-501.csv and batch.json. It makes no network requests. A successful run ends with PASS.

## Source and license

U.S. Department of Transportation, Federal Highway Administration (2016). *Next Generation Simulation (NGSIM) Vehicle Trajectories and Supporting Data*. Provided by ITS DataHub through Data.transportation.gov. Accessed 2026-12-27. [DOI 10.21949/1504477](https://doi.org/10.21949/1504477) · [Portal and field definitions](https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Vehicle-Trajector/8ect-6jqj) · [Metadata including license](https://data.transportation.gov/api/views/8ect-6jqj).

[Exact six-column CSV query](https://data.transportation.gov/resource/8ect-6jqj.csv?$select=vehicle_id,frame_id,total_frames,global_time,local_y,v_class&$where=location=%27us-101%27%20AND%20v_class=3&$limit=500000). Retrieved 99,607 rows. The snapshot preserves all returned rows, including duplicates. SHA-256 of uncompressed CSV: `7da25f86704c388af67f5040e416be8e915751562285fc76ae6f974257518baf`. Row order on the live service may change.

The source and the derivative data, tables and data graphics by Open VTS Technical Labs are shared under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Changes include filtering to US-101 trucks, selecting fields, compressing, removing repeated rows in analysis, calculating relative time, resampling, grouping, and producing the example and derived measures. No agency endorsement is implied. The article, trademarks, illustrative cover and product screenshots are separate from this data license.

## How to read the numbers

- The FHWA recordings are video-derived tracks, not live GPS observations. The reference is the vehicle's front center along the direction of travel, in feet. Class 3 means truck. Each frame represents 0.1 seconds.
- Exact repeated rows were removed in the six-column projection. Tracks are keyed by vehicle ID, global time minus 100 milliseconds per frame number, and declared frame count. The second term distinguishes recording periods. The code checks complete, conflict-free frames. Treat tracks as passages, not verified distinct physical trucks.
- A zone covers the full road width from the lower bound (inclusive) to the upper bound (exclusive). All tracks have a position before and after each zone. The primary bounds are 800 and 1,100 ft. Other zones test width and location. All 48 combinations are reported.
- For each interval T, test all 10T offsets from zero through T minus 0.1 s relative to the first frame. Keep every 10T-th frame from that offset. Score a hit if any retained frame lies inside. A miss means zero retained frames inside, even if an interpolated line crosses the strip. A prior outside sample is not required. A track with no retained frames counts as a miss. The article also reports a check for the latter at 30 s.
- For an independent counting check, each in-zone frame contributes a remainder modulo 10T. The number of distinct remainders equals the number of timer offsets with hits. The script also directly slices the tracks, comparing the two answers for every setup.
- The median example is the lowest-numbered of four tracks with 84 inside frames. batch.json simulates delivery at 36 s of all six observations since the previous transmission at 6 s. No physical tracker produced that JSON.
- Results describe these historical passages and evenly weighted timer starts. They are not a probability forecast, proof of service, a GPS accuracy test or a benchmark of any product. The model assumes valid data, no loss, no additional motion triggers, no clock drift, no filtering and no interpolation.

[Read the full article](https://princeagra21.github.io/open-vts-technical-labs/gps-tracking-software-architecture-from-device-packet-to-live-map/)
