#!/usr/bin/env python3
"""Offline tests for the card-bottom search in measure_runtime_pocket.py (B2-CP1B2B2B).

No browser is used: measure_card() is driven by a fake Probe whose frames are synthesised from a card-alpha map.
These tests do NOT validate the browser run; they validate the search / validity logic and reproduce the original
row-1299 failure signature.   Run:  python -m unittest -v test_measure_runtime_pocket   (from this directory)
"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_runtime_pocket as m  # noqa: E402

H, W = m.H, m.W
CARD_X0, CARD_X1 = 124, 800          # card present only here; the other COLS are outside the card ("missing")


def v_edges(low=1320.0, slope=0.4, apex=470):
    return {x: int(round(low + abs(x - apex) * slope)) for x in range(CARD_X0, CARD_X1 + 1)}


def alpha_map(edges, shift=0):
    """Hard-edged card alpha: O=1 from row 600 down to edge-1, 0 below (edge = continuous y of the lower boundary)."""
    O = np.zeros((H, W), np.float32)
    for x, e in edges.items():
        lo, hi = 600 + shift, min(e + shift, H)
        if hi > lo:
            O[lo:hi, x] = 1.0
    return O


class FakePr:
    """Stands in for Probe: backdrop white/black frames synthesised from the alpha map (card colour = black)."""
    def __init__(self, edges):
        self.edges, self.captures = edges, 0

    def cap(self, md, t, rec=False):
        O = alpha_map(self.edges, int(md.get("cardShiftY", 0)))
        fill = 255 if md["backdrop"] == "#ffffff" else 0
        img = np.repeat(np.round(fill * (1 - O))[..., None], 3, axis=2).astype(np.uint8)
        self.captures += 1
        return img, None


def legacy_bottoms(edges, shift=0):
    O = alpha_map(edges, shift)
    out = np.full(len(m.COLS), np.nan)
    for i, x in enumerate(m.COLS):
        y, _ = m.lowest_half_row(O, int(x))
        if y is not None:
            out[i] = y
    return out


class CardBottomEdge(unittest.TestCase):
    def test_edge_below_row_1299_is_found(self):
        O = alpha_map({100: 1450})
        y, row, st = m.card_bottom_edge(O, 100)
        self.assertEqual(st, "ok")
        self.assertAlmostEqual(y, 1450.0, places=6)
        # the original helper clamps at its window: documents the defect this change removes
        yl, rl = m.lowest_half_row(O, 100)
        self.assertEqual(rl, 1299)
        self.assertGreater(yl, 1299.9)
        self.assertLess(yl, 1300.6)

    def test_matches_legacy_inside_old_window(self):
        e = {x: 900 + (x % 37) * 5 for x in range(CARD_X0, CARD_X1 + 1)}     # all well inside rows 600..1299
        O = alpha_map(e)
        for x in (124, 300, 470, 800):
            y, _, st = m.card_bottom_edge(O, x)
            yl, _ = m.lowest_half_row(O, x)
            self.assertEqual(st, "ok")
            self.assertAlmostEqual(y, yl, places=9)

    def test_antialiased_edge_same_formula(self):
        O = np.zeros((H, W), np.float32)
        O[600:1450, 7] = 1.0
        O[1450, 7], O[1451, 7] = 0.8, 0.2
        y, _, st = m.card_bottom_edge(O, 7)
        self.assertEqual(st, "ok")
        self.assertAlmostEqual(y, 1450.5 + (0.8 - 0.5) / (0.8 - 0.2), places=5)

    def test_missing_edge_is_reported_missing(self):
        O = alpha_map({})
        self.assertEqual(m.card_bottom_edge(O, 50), (None, None, "missing"))

    def test_exhausted_search_is_clamped_not_an_edge(self):
        O = np.zeros((H, W), np.float32)
        O[600:, 9] = 1.0                                           # card runs off the bottom of the canvas
        y, row, st = m.card_bottom_edge(O, 9)
        self.assertEqual((y, st), (None, "clamped"))
        self.assertEqual(row, H - 1)

    def test_legacy_helper_and_vis_row_window_unchanged(self):
        import inspect
        d = inspect.signature(m.lowest_half_row).parameters
        self.assertEqual((d["y0"].default, d["y1"].default), (600, 1300))
        self.assertEqual((m.VIS_ROW_Y0, m.VIS_ROW_Y1), (600, 1300))
        self.assertEqual((m.CARD_SEARCH_Y0, m.CARD_SEARCH_Y1), (600, H))


class MeasureCard(unittest.TestCase):
    def test_original_failure_signature_is_reproduced_by_legacy_search(self):
        e = v_edges()                                              # edges 1320..1470: all beyond row 1299
        b, s = legacy_bottoms(e), legacy_bottoms(e, 5)
        ok = np.isfinite(b) & np.isfinite(s)
        d = (s - b)[ok]
        self.assertGreater(d.size, 300)
        self.assertAlmostEqual(float(np.percentile(np.abs(d - 5), 95)), 5.0, places=6)   # the CI failure (p95 5.0)
        self.assertAlmostEqual(float(np.max(np.abs(d - 5))), 5.0, places=6)

    def test_corrected_search_measures_5px_shift(self):
        e = v_edges()
        pr = FakePr(e)
        cb, cs = m.measure_card(pr, 4.40), m.measure_card(pr, 4.40, shift=5.0)
        for r in (cb, cs):
            self.assertEqual(m.card_edge_diag(r["status"])["clamped_columns"], 0)
        # true edges are recovered (beyond row 1299)
        self.assertAlmostEqual(float(cb["bottom"][470 - m.COLS[0]]), float(e[470]), places=6)
        self.assertGreater(float(np.nanmax(cb["bottom"])), 1300.0)
        passed, det = m.evaluate_card_shift(cb, cs, 5.0)
        self.assertTrue(passed)
        self.assertTrue(det["valid"])
        self.assertAlmostEqual(det["median_delta"], 5.0, places=6)
        self.assertAlmostEqual(det["p95_abs_error"], 0.0, places=6)
        self.assertAlmostEqual(det["max_abs_error"], 0.0, places=6)
        self.assertEqual(det["columns"], CARD_X1 - CARD_X0 + 1)
        self.assertEqual(det["columns_absent_in_both"], len(m.COLS) - det["columns"])

    def test_clamped_baseline_invalidates_control_without_displacement(self):
        e = {x: (H + 40 if abs(x - 470) < 30 else v) for x, v in v_edges(low=1500).items()}   # a block of columns runs off the canvas
        pr = FakePr(e)
        cb, cs = m.measure_card(pr, 4.40), m.measure_card(pr, 4.40, shift=5.0)
        diag = m.card_edge_diag(cb["status"])
        self.assertGreater(diag["clamped_columns"], 0)
        self.assertIn(470, diag["clamped_column_x"])
        self.assertTrue(np.isnan(cb["bottom"][470 - m.COLS[0]]))   # no limit value substituted
        passed, det = m.evaluate_card_shift(cb, cs, 5.0)
        self.assertFalse(passed)
        self.assertFalse(det["valid"])
        self.assertIn("reason", det)
        self.assertNotIn("median_delta", det)                      # displacement not reported
        self.assertNotIn("p95_abs_error", det)
        self.assertIn(470, det["invalid_column_x"])

    def test_shift_pushing_edge_past_canvas_invalidates(self):
        e = {x: H - 3 for x in range(CARD_X0, CARD_X1 + 1)}       # fine at baseline, clamped once shifted +5
        pr = FakePr(e)
        cb, cs = m.measure_card(pr, 4.40), m.measure_card(pr, 4.40, shift=5.0)
        self.assertEqual(m.card_edge_diag(cb["status"])["clamped_columns"], 0)
        self.assertGreater(m.card_edge_diag(cs["status"])["clamped_columns"], 0)
        passed, det = m.evaluate_card_shift(cb, cs, 5.0)
        self.assertFalse(passed)
        self.assertFalse(det["valid"])

    def test_missing_in_one_measurement_only_invalidates(self):
        e = v_edges()
        cb, cs = m.measure_card(FakePr(e), 7.15), m.measure_card(FakePr(e), 7.15, shift=5.0)
        cs["status"][300 - m.COLS[0]] = "missing"
        cs["bottom"][300 - m.COLS[0]] = np.nan
        passed, det = m.evaluate_card_shift(cb, cs, 5.0)
        self.assertFalse(passed)
        self.assertFalse(det["valid"])
        self.assertEqual(det["invalid_column_x"], [300])

    def test_no_card_at_all_is_invalid_not_a_pass(self):
        cb = cs = m.measure_card(FakePr({}), 7.15)
        passed, det = m.evaluate_card_shift(cb, cs, 5.0)
        self.assertFalse(passed)
        self.assertFalse(det["valid"])
        self.assertEqual(m.card_edge_diag(cb["status"])["missing_columns"], len(m.COLS))


class Thresholds(unittest.TestCase):
    """Acceptance thresholds are unchanged: >300 columns, |median-5|<0.3, p95 error<0.6."""
    def results(self, d_all, cols=None):
        xs = list(range(CARD_X0, CARD_X1 + 1))[: cols] if cols else list(range(CARD_X0, CARD_X1 + 1))
        b = np.full(len(m.COLS), np.nan)
        s = np.full(len(m.COLS), np.nan)
        st_b, st_s = ["missing"] * len(m.COLS), ["missing"] * len(m.COLS)
        for k, x in enumerate(xs):
            i = x - m.COLS[0]
            b[i], s[i] = 1400.0 + k * 0.1, 1400.0 + k * 0.1 + (d_all(k) if callable(d_all) else d_all)
            st_b[i] = st_s[i] = "ok"
        return {"bottom": b, "status": st_b}, {"bottom": s, "status": st_s}

    def test_exact_shift_passes(self):
        self.assertTrue(m.evaluate_card_shift(*self.results(5.0))[0])

    def test_median_error_within_and_beyond_tolerance(self):
        self.assertTrue(m.evaluate_card_shift(*self.results(5.2))[0])
        self.assertFalse(m.evaluate_card_shift(*self.results(5.4))[0])      # |0.4| >= 0.3 -> fail (valid but failing)
        passed, det = m.evaluate_card_shift(*self.results(5.4))
        self.assertTrue(det["valid"])

    def test_p95_threshold(self):
        bad10 = lambda k: 5.0 + (2.0 if k % 10 == 0 else 0.0)                # 10 % of columns off by 2 px -> p95 2.0
        self.assertFalse(m.evaluate_card_shift(*self.results(bad10))[0])
        ok3 = lambda k: 5.0 + (2.0 if k % 40 == 0 else 0.0)                  # 2.5 % off -> p95 0 -> pass
        self.assertTrue(m.evaluate_card_shift(*self.results(ok3))[0])

    def test_minimum_column_count(self):
        self.assertFalse(m.evaluate_card_shift(*self.results(5.0, cols=300))[0])   # 300 columns: not > 300
        self.assertTrue(m.evaluate_card_shift(*self.results(5.0, cols=301))[0])

    def test_wrong_shift_fails(self):
        self.assertFalse(m.evaluate_card_shift(*self.results(0.0))[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
