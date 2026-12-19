"""Parser + pipeline tests. Run:  python -m pytest -q"""
import json
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from csi.parser import (ESP_COLUMNS, ParseStats, iq_to_complex, iter_file, link_stats,  # noqa: E402
                        load, parse_line)

HEADER = ",".join(ESP_COLUMNS)


def esp_line(seq=1, t_us=1000, rssi=-40, values=None, declared=None):
    values = values if values is not None else [1, 2] * 52
    declared = len(values) if declared is None else declared
    data = "[" + ", ".join(str(v) for v in values) + "]"
    fields = ["CSI_DATA", str(seq), "2026-12-14 20:00:00.000", "1", "test", "00:00:00:00:00:00", str(rssi),
              "11", "0", "0", "0", "0", "0", "0", "0", "0", "0", "-99", "0", "6", "0", str(t_us), "0", "37", "0",
              str(declared), "0", f'"{data}"']
    return ",".join(fields)


def test_good_line_104_values():
    st = ParseStats()
    r = parse_line(esp_line(values=[3, 4] * 52), stats=st)
    assert r is not None and st.ok == 1
    assert r.csi.shape == (52,)
    assert np.allclose(np.abs(r.csi), 5.0)           # |3 + 4j| = 5


def test_128_values_drop_null_subcarriers():
    vals = []
    for k in range(64):
        vals += [k, 0]                                # real part = subcarrier index
    r = parse_line(esp_line(values=vals))
    assert r is not None and r.csi.shape == (52,)
    kept = r.csi.real.astype(int).tolist()
    assert all(k not in kept for k in (0, *range(27, 38)))   # DC + guard subcarriers removed
    assert kept[:2] == [38, 39] and kept[-1] == 26           # ordered -26 ... -1, +1 ... +26


def test_pair_order_is_a_plus_jb():
    c = iq_to_complex([1, 2, 3, 4])
    assert c is None                                  # 2 subcarriers is not a valid CSI size
    c = iq_to_complex([1, 2] * 52)
    assert c[0] == 1 + 2j


@pytest.mark.parametrize("line,reason", [
    (esp_line()[:120], "broken_list"),                                 # truncated serial line (list cut off)
    ("CSI_DATA,1,2,3", "wrong_column_count"),                          # too few fields
    (esp_line(values=[1, 2] * 52, declared=128), "len_mismatch"),     # len field != list length
    (esp_line(values=[1, 2, 3] * 35), "bad_csi_len"),                 # 105 values: not a valid CSI size
    ('CSI_DATA' + esp_line()[8:].replace('"[', '"('), "broken_list"),
    ("I (1234) wifi: some log text", "not_csi_data"),
])
def test_malformed_lines_are_skipped_and_counted(line, reason):
    st = ParseStats()
    assert parse_line(line, stats=st) is None
    assert st.malformed == 1 and reason in st.reasons


def test_blank_lines_ignored_not_counted():
    st = ParseStats()
    assert parse_line("   \r\n", stats=st) is None
    assert st.lines == 0 and st.malformed == 0


def test_json_frame_from_synth_tool():
    msg = {"seq": 7, "ts_us": 123, "rssi": -50, "csi": [1, 1] * 64}
    r = parse_line(json.dumps(msg))
    assert r is not None and r.seq == 7 and r.csi.shape == (52,)


def test_file_with_header_and_loss_stats(tmp_path):
    p = tmp_path / "cap.csv"
    lines = [HEADER] + [esp_line(seq=s, t_us=s * 10_000) for s in (1, 2, 3, 5, 6)] + ["", esp_line()[:50]]
    p.write_text("\n".join(lines) + "\n")
    seq, t, rssi, csi, st = load(str(p))
    s = link_stats(seq, t, st)
    assert s["packets"] == 5 and s["lost_by_seq"] == 1 and s["malformed_lines"] == 1
    assert abs(s["dt_median_ms"] - 10.0) < 1e-6


def test_presence_detector_on_synthetic_signal():
    from csi.dsp import window_features, lowpass
    from csi.presence import Calibration, PresenceDetector
    rng = np.random.default_rng(0)
    fs, n = 100, 100 * 40
    t = np.arange(n) / fs
    base = 20 + rng.normal(0, 0.3, (n, 52))
    moving = base.copy()
    moving[n // 2:] += 3.0 * np.sin(2 * np.pi * 1.0 * t[n // 2:, None] + rng.uniform(0, 6, 52))
    F = window_features(lowpass(moving, 10.0, fs))
    cal = Calibration.from_empty(F[:15, 0])
    det = PresenceDetector(cal)
    states = [det.update(e) for e in F[:, 0]]
    assert not any(states[:15]) and all(states[-10:])
