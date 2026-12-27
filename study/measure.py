"""Reproduce the Open VTS US-101 geofence study with Python 3.10+ (standard library)."""
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
SOURCE = "us101-trucks.csv.gz"
INTERVALS = (1, 2, 5, 10, 15, 20, 30, 60)
ZONES = ((800, 1100), (900, 1000), (650, 1250), (650, 950), (950, 1250), (1100, 1400))
EXPECTED = (99607, 86471, 137)
FIELDS = ["vehicle_id", "frame_id", "total_frames", "global_time", "local_y", "v_class"]


def check(condition, note):
    if not condition:
        raise ValueError(note)


def read_tracks():
    """Discard only exact repeats in the six-column extract. Fail on ambiguous frames."""
    with gzip.open(ROOT / SOURCE, "rt", encoding="utf8", newline="") as stream:
        csv_rows = csv.reader(stream)
        check(next(csv_rows) == FIELDS, "Unexpected input header")
        rows = list(csv_rows)
    unique = set(map(tuple, rows))
    tracks = defaultdict(dict)
    for ident, frame, total, clock, y, category in unique:
        check(category == "3", "Only class 3 belongs in this extract")
        frame = int(frame)
        # Each video period has a different base time. Never join on an ID alone.
        key = (int(ident), int(clock) - 100 * frame, int(total))
        check(frame not in tracks[key], "Conflicting samples at the same frame")
        tracks[key][frame] = float(y)
    check((len(rows), len(unique), len(tracks)) == EXPECTED, "Source release has changed")
    check(len({(i, base) for i, base, _ in tracks}) == len(tracks), "Inconsistent total")
    result = {}
    for key, frames in sorted(tracks.items()):
        first = min(frames)
        check(len(frames) == key[2] == max(frames) - first + 1, "Missing frame")
        result[key] = (first, [frames[n] for n in range(first, first + key[2])])
    print(f"{len(rows):,} rows, {len(unique):,} unique rows, {len(result)} tracks")
    return result


def measure(tracks, lo, hi):
    """Count every timer phase separately. One success requires at least one in-zone point."""
    spans = []
    for first, ys in tracks.values():
        check(ys[0] < lo and ys[-1] >= hi, "Partial passage")
        inside = [t for t, y in enumerate(ys) if lo <= y < hi]
        check(inside and inside[-1] - inside[0] + 1 == len(inside), "Non-contiguous passage")
        spans.append(inside)
    durations = [len(s) / 10 for s in spans]
    output = []
    for seconds in INTERVALS:
        step = seconds * 10
        trials = len(spans) * step
        # Each retained tick maps to exactly one timer phase modulo the period.
        hits = sum(len({t % step for t in span}) for span in spans)
        # Independent check by actually subsampling every track at every phase.
        explicit = empty = bracket_misses = starts_outside_then_hits = 0
        for _, ys in tracks.values():
            for offset in range(step):
                samples = ys[offset::step]
                if not samples:
                    empty += 1
                    continue
                hit = any(lo <= y < hi for y in samples)
                explicit += hit
                starts_outside_then_hits += hit and samples[0] < lo
                bracket_misses += not hit and samples[0] < lo and samples[-1] >= hi
        check(explicit == hits, "Enumeration and modular count disagree")
        output.append((lo, hi, seconds, len(spans), trials, hits, trials - hits,
                       f"{100 * (trials - hits) / trials:.4f}",
                       min(durations), median(durations), max(durations),
                       empty, bracket_misses, starts_outside_then_hits))
    return output


def example(tracks):
    # Lowest ID among the four median-duration traces in the primary strip.
    candidates = [(key, first, ys) for key, (first, ys) in tracks.items()
                  if sum(800 <= y < 1100 for y in ys) == 84]
    check(len(candidates) == 4, "Median set changed")
    (ident, base, _), first, ys = min(candidates)
    check((ident, first) == (501, 2480), "Unexpected trace")
    def flags(values):
        return ["inside" if 800 <= y < 1100 else "outside" for y in values]
    check(flags(ys[50::300]) == ["outside", "inside"], "Offset 5")
    check(flags(ys[60::300]) == ["outside", "outside"], "Offset 6")
    points = [{"t_s": t / 10, "y_ft": ys[t]} for t in range(110, 361, 50)]
    check(flags([p["y_ft"] for p in points]).count("inside") == 1, "Batch")
    batch = {"exercise": "synthetic upload envelope, real video-derived positions",
             "track": ident, "received_s": 36, "points": points}
    (ROOT / "batch.json").write_text(json.dumps(batch, indent=2) + "\n", encoding="utf8", newline="\n")
    with (ROOT / "track-501.csv").open("w", encoding="utf8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["frame", "elapsed_s", "front_y_ft"])
        writer.writerows((first + i, i / 10, y) for i, y in enumerate(ys))
    print("Track 501: offset 5 s hits, offset 6 s misses. Batch preserves the 31 s point.")


def main():
    tracks = read_tracks()
    rows = [row for limits in ZONES for row in measure(tracks, *limits)]
    check(rows[6][4:7] == (41100, 13364, 27736), "Baseline changed")
    check(rows[6][-3:] == (15, 23128, 6142), "Window check changed")
    with (ROOT / "results.csv").open("w", encoding="utf8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["from_ft_inclusive", "to_ft_exclusive", "interval_s", "tracks",
                         "cases", "inside", "miss", "miss_pct", "min_s", "median_s", "max_s",
                         "no_point", "miss_with_points_on_both_sides", "starts_before_and_hits"])
        writer.writerows(rows)
    for row in rows[:len(INTERVALS)]:
        print(f"{row[2]:2} s: {row[6]:,} / {row[4]:,} misses ({row[7]}%)")
    example(tracks)
    print("PASS. Enumeration matched the independent check in all 48 configurations.")


if __name__ == "__main__":
    main()
