# From a GT06 packet to a map position

[Read the illustrated walkthrough](https://princeagra21.github.io/open-vts-technical-labs/gps-tracking-software-architecture-from-device-packet-to-live-map/)

Unzip the files together. From this directory run `python trace.py` and `python test_trace.py` with Python 3.10 or newer. On systems where the command is `python3`, use that name instead. The lab runs offline with the standard library and an in-memory SQLite database. Compare the console with [output.txt](output.txt).

## What the six rows mean

[The public Open VTS GPS Device Farm sender](https://github.com/openvtsofficial/gps-device-virtual-farm/blob/b1d132387e666af0db60bdf9a88e689fd0c469b3/src/simulator/gt06.js#L96-L129) produced the synthetic 28-byte frames in [arrivals.csv](arrivals.csv). The simulation assumes an already registered session for Van 07. The row labels, arrival times and constructed delivery order are editorial inputs. The sender encodes a short location frame without cell-tower fields. Other devices and GT06 variants require their own parsers.

To recreate each frame with that sender, call `buildLocation(40 + t/10, point)` for seconds t in the order 0, 20, 20, 10, 30, 40. Set point.deviceTimeISO to 2026-12-26T09:00:ssZ with a two-digit second, latitude to 27, longitude to 78 + t/10000, speedKph to 36 and course to 90. Set satellites to 10 and valid to true except at second 30, where satellites is 0 and valid is false. The route is schematic. It represents no actual driver or journey.

## How to interpret the output

The program feeds a continuous byte stream in uneven pieces, checks the frame and decodes one fix at a time. Receive times come from the CSV, independent of the simulated read boundaries. A duplicate shares the same vehicle, fix time and serial in this single trip. Distinct valid observations go into history. Only a newer valid fix replaces the current position. The resulting four history rows and three map writes include the initial pin. The interactive diagram on the page uses this output.

Try moving B before C and adjusting the simulated receive times so they remain chronological. There should be four current-position writes and the same four final history rows. Restore the original CSV before running tests.

This small reference implementation stops on malformed input. It omits network access, login processing, device clock validation, recovery from corrupt streams and user authorization. The examples describe an educational policy. They make no assertions about private Open VTS server code, production latency or database design.
