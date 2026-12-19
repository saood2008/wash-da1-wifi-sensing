#!/usr/bin/env python3
"""
make_sample.py - Build samples/sample_2min.csv from two public WiCount captures (60 s empty room + 60 s one person).

Privacy / anonymisation
  * the `mac` column (transmitter MAC address) is replaced by 00:00:00:00:00:00
  * the wall-clock `timestamp` is replaced by a fake date (2000-01-01) + time since start of the sample
  * `seq` and `local_timestamp` are renumbered so the two parts join without a jump
  * blank separator lines are removed; nothing else (no names, no images, no location) exists in the files

How it works (5 lines)
  1. Reads each source CSV with the csv module, keeps only CSI_DATA rows inside the first 60 s.
  2. Rewrites the identifying / time columns listed above, keeps the CSI list untouched.
  3. Writes part 1 (label empty, 0 people) and part 2 (label presence, 1 person) one after the other.
  4. Writes samples/sample_2min_labels.csv: start/end second of each part (ground truth for the demo).
  5. Usage: python tools/make_sample.py <empty.csv> <presence.csv> samples/sample_2min.csv
"""
import csv
import datetime as dt
import sys


def rows_60s(path):
    with open(path, newline="") as f:
        r = csv.reader(f)
        header = next(r)
        i_ts = header.index("local_timestamp")
        t0 = None
        for row in r:
            if not row or row[0] != "CSI_DATA" or len(row) != len(header):
                continue
            t = int(row[i_ts])
            t0 = t if t0 is None else t0
            if t - t0 >= 60_000_000:
                break
            yield header, t - t0, row


def main(empty, presence, out):
    base = dt.datetime(2000, 1, 1)
    seq, offset_us, last_us = 0, 0, 0
    labels = []
    with open(out, "w", newline="") as fo:
        w = csv.writer(fo)
        header_written = False
        for label, src in (("empty", empty), ("presence", presence)):
            start_s = offset_us / 1e6
            for header, rel_us, row in rows_60s(src):
                if not header_written:
                    w.writerow(header)
                    header_written = True
                    H = {k: i for i, k in enumerate(header)}
                t_us = offset_us + rel_us
                seq += 1
                row[H["seq"]] = str(seq)
                row[H["mac"]] = "00:00:00:00:00:00"
                row[H["timestamp"]] = (base + dt.timedelta(microseconds=t_us)).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
                row[H["local_timestamp"]] = str(t_us)
                w.writerow(row)
                last_us = t_us
            offset_us = last_us + 10_000
            labels.append((label, round(start_s, 2), round(last_us / 1e6, 2)))
    with open(out.replace(".csv", "_labels.csv"), "w") as fl:
        fl.write("label,start_s,end_s,people\n")
        for (lab, a, b), n in zip(labels, (0, 1)):
            fl.write(f"{lab},{a},{b},{n}\n")
    print("wrote", out, "packets:", seq, "parts:", labels)


if __name__ == "__main__":
    main(*sys.argv[1:4])
