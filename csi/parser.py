"""
csi/parser.py - Parse ESP32 CSI logs (esp-csi / ESP32-CSI-Tool "CSI_DATA" CSV lines).

Supported input
  * CSV files with a header line (type,seq,...,local_timestamp,...,len,...,data) - e.g. WiCount, esp-csi
  * raw serial lines without header (same column order as ESP-IDF csi_recv example)
  * our own MQTT JSON frames (fmt = iq_int8_interleaved) from tools/synth_csi.py

How it works (5 lines)
  1. Every line is split as CSV; the last column is the CSI list "[i0, q0, i1, q1, ...]" in quotes.
  2. Lines that are not CSI_DATA, have the wrong number of columns, a broken list or an odd number of
     values are counted as "malformed" and skipped - real serial logs always contain some of these.
  3. Pairs (a[2k], a[2k+1]) become complex numbers a[2k] + j*a[2k+1]. v0.1 uses only the amplitude |a+jb|,
     which is the same whichever of the two is real or imaginary, so this order cannot change results.
  4. 128-value buffers (64 subcarriers incl. guard/DC) are reduced to the 52 data subcarriers;
     104-value buffers (52 subcarriers) are used as they are.
  5. The result is a CSIRecord per packet (seq, local timestamp in us, rssi, complex CSI) + ParseStats.
"""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from typing import Iterable, Iterator, List, Optional

import numpy as np

# ESP32 LLTF buffer, 20 MHz, no secondary channel: buffer index order is subcarrier 0..31, then -32..-1
# (ESP-IDF Wi-Fi guide, CSI table). Index i holds subcarrier i (i < 32) or i - 64 (i >= 32).
# Null subcarriers carry no data: DC (0) and guards |sc| >= 27  ->  indices 0, 27..31, 32..37.
NULL_SC_64 = (0,) + tuple(range(27, 38))
# 52 data subcarriers re-ordered by frequency: -26..-1 (indices 38..63), then +1..+26 (indices 1..26)
DATA_SC_64 = tuple(range(38, 64)) + tuple(range(1, 27))

ESP_COLUMNS = ["type", "seq", "timestamp", "taget_seq", "taget", "mac", "rssi", "rate", "sig_mode", "mcs",
               "cwb", "smoothing", "not_sounding", "aggregation", "stbc", "fec_coding", "sgi", "noise_floor",
               "ampdu_cnt", "channel_primary", "channel_secondary", "local_timestamp", "ant", "sig_len",
               "rx_state", "len", "first_word_invalid", "data"]


@dataclass
class CSIRecord:
    seq: int
    t_us: int                 # device (local) timestamp in microseconds
    rssi: int
    csi: np.ndarray           # complex64, shape (52,)


@dataclass
class ParseStats:
    lines: int = 0
    ok: int = 0
    malformed: int = 0
    reasons: dict = field(default_factory=dict)

    def bad(self, why: str):
        self.malformed += 1
        self.reasons[why] = self.reasons.get(why, 0) + 1


def iq_to_complex(values: List[int]) -> Optional[np.ndarray]:
    """[a0, b0, a1, b1, ...] -> complex array (a + jb) with 52 data subcarriers, or None if unusable."""
    if len(values) % 2:
        return None
    arr = np.asarray(values, dtype=np.float32)
    c = (arr[0::2] + 1j * arr[1::2]).astype(np.complex64)
    if c.size == 64:
        c = c[list(DATA_SC_64)]
    elif c.size != 52:
        return None
    return c


def _parse_list(text: str) -> Optional[List[int]]:
    text = text.strip()
    if not (text.startswith("[") and text.endswith("]")):
        return None
    body = text[1:-1].strip()
    if not body:
        return None
    try:
        return [int(v) for v in body.replace(" ", "").split(",")]
    except ValueError:
        return None


def parse_line(line: str, header: Optional[List[str]] = None, stats: Optional[ParseStats] = None) -> Optional[CSIRecord]:
    """Parse one text line. Returns None (and counts the reason) if the line is not a usable CSI packet."""
    stats = stats if stats is not None else ParseStats()
    line = line.strip()
    if not line:                     # blank lines (CRLF logs) are not packets and not errors
        return None
    stats.lines += 1
    if line.startswith("{"):                          # our MQTT JSON frame
        try:
            m = json.loads(line)
            c = iq_to_complex(m["csi"])
            if c is None:
                stats.bad("bad_csi_len")
                return None
            stats.ok += 1
            return CSIRecord(int(m["seq"]), int(m["ts_us"]), int(m.get("rssi", 0)), c)
        except (ValueError, KeyError, TypeError):
            stats.bad("bad_json")
            return None
    hdr = header or ESP_COLUMNS
    try:
        row = next(csv.reader(io.StringIO(line)))
    except (csv.Error, StopIteration):
        stats.bad("csv_error")
        return None
    if not row or row[0] != "CSI_DATA":
        stats.bad("not_csi_data")
        return None
    if len(row) != len(hdr):
        stats.bad("wrong_column_count")
        return None
    rec = dict(zip(hdr, row))
    values = _parse_list(rec["data"])
    if values is None:
        stats.bad("broken_list")
        return None
    try:
        declared = int(rec["len"])
    except ValueError:
        stats.bad("bad_len")
        return None
    if declared != len(values):
        stats.bad("len_mismatch")
        return None
    c = iq_to_complex(values)
    if c is None:
        stats.bad("bad_csi_len")
        return None
    try:
        out = CSIRecord(int(rec["seq"]), int(rec["local_timestamp"]), int(rec["rssi"]), c)
    except ValueError:
        stats.bad("bad_number")
        return None
    stats.ok += 1
    return out


def iter_file(path: str, stats: Optional[ParseStats] = None) -> Iterator[CSIRecord]:
    """Yield CSIRecords from a CSV/log/jsonl file. A first line starting with 'type,' is used as header."""
    stats = stats if stats is not None else ParseStats()
    header = None
    with open(path, encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f):
            if i == 0 and line.startswith("type,"):
                header = next(csv.reader(io.StringIO(line.strip())))
                continue
            r = parse_line(line, header, stats)
            if r is not None:
                yield r


def load(path: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, ParseStats]:
    """Read a whole file -> (seq[int64], t_s[float64, starts at 0], rssi[int], csi[complex64, N x 52], stats)."""
    st = ParseStats()
    recs = list(iter_file(path, st))
    if not recs:
        raise ValueError(f"no CSI packets in {path}")
    seq = np.array([r.seq for r in recs], dtype=np.int64)
    t = np.array([r.t_us for r in recs], dtype=np.int64)
    t = (t - t[0]) / 1e6
    rssi = np.array([r.rssi for r in recs], dtype=np.int32)
    csi = np.stack([r.csi for r in recs])
    return seq, t, rssi, csi, st


def link_stats(seq: np.ndarray, t_s: np.ndarray, st: ParseStats) -> dict:
    """Packet rate, sequence-number loss and timing jitter for one capture."""
    span = float(t_s[-1] - t_s[0]) if len(t_s) > 1 else 0.0
    d = np.diff(seq)
    lost = int(np.sum(d[d > 1] - 1))
    dt = np.diff(t_s)
    return {
        "packets": int(len(seq)),
        "duration_s": round(span, 2),
        "rate_hz": round(len(seq) / span, 1) if span else 0.0,
        "lost_by_seq": lost,
        "loss_pct": round(100.0 * lost / (len(seq) + lost), 2) if len(seq) else 0.0,
        "malformed_lines": st.malformed,
        "malformed_pct": round(100.0 * st.malformed / max(st.lines, 1), 1),
        "dt_median_ms": round(float(np.median(dt)) * 1000, 2) if len(dt) else 0.0,
        "dt_p99_ms": round(float(np.percentile(dt, 99)) * 1000, 2) if len(dt) else 0.0,
        "gaps_over_100ms": int(np.sum(dt > 0.1)) if len(dt) else 0,
    }
