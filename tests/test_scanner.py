#!/usr/bin/env python3
"""Deterministic unit tests for Quant Science v5.0 (unittest, stdlib only)."""

from __future__ import annotations

import math
import sys
import tempfile
import unittest
import unittest.mock
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import discover_candidates as dc
import market_scanner as ms


class TestTechnicalIndicators(unittest.TestCase):
    def test_rsi_monotonic_bounds(self) -> None:
        up = [float(10 + i) for i in range(40)]
        down = [float(100 - i) for i in range(40)]
        rsi_up = ms.calc_rsi_series(up, 14)
        rsi_down = ms.calc_rsi_series(down, 14)

        self.assertIsNone(rsi_up[13])
        self.assertAlmostEqual(rsi_up[-1], 100.0, places=4)
        self.assertAlmostEqual(rsi_down[-1], 0.0, places=4)
        for val in rsi_up[14:] + rsi_down[14:]:
            self.assertGreaterEqual(val, 0.0)
            self.assertLessEqual(val, 100.0)

    def test_sma_ema_macd(self) -> None:
        closes = [100.0] * 50 + [102.0 + (i * 2.0) for i in range(15)]
        sma50 = ms.calc_sma(closes, 50)
        ema50 = ms.calc_ema(closes, 50)
        macd = ms.calc_macd(closes)

        self.assertIsNotNone(sma50)
        self.assertIsNotNone(ema50)
        self.assertGreater(ema50, sma50)
        self.assertGreater(macd["line"], 0.0)
        self.assertGreater(macd["signal"], 0.0)

    def test_atr_and_volatility_sizing(self) -> None:
        highs = [105.0] * 30
        lows = [95.0] * 30
        closes = [100.0] * 30
        atr = ms.calc_atr(highs, lows, closes, 14)
        self.assertIsNotNone(atr)
        self.assertAlmostEqual(atr, 10.0, places=4)

        live_price = 100.0
        s2 = 90.0
        atr_macro_sl = max(0.0001, s2 - 0.5 * atr)
        stop_dist_pct = max(2.0, (live_price - atr_macro_sl) / live_price * 100.0)
        max_pos_pct = round(min(25.0, max(3.0, (1.5 / stop_dist_pct) * 100.0)), 1)
        self.assertEqual(atr_macro_sl, 85.0)
        self.assertEqual(max_pos_pct, 10.0)

    def test_relative_strength_outperform_vs_underperform(self) -> None:
        btc = [100.0 * (1.0 + 0.001 * i) for i in range(60)]
        alt_strong = [10.0 * (1.0 + 0.005 * i) for i in range(60)]
        alt_weak = [10.0 * (1.0 - 0.004 * i) for i in range(60)]

        rs_strong = ms.calc_relative_strength(alt_strong, btc)
        rs_weak = ms.calc_relative_strength(alt_weak, btc)

        self.assertGreater(rs_strong["rs_7d_pct"], 0.0)
        self.assertGreater(rs_strong["rs_30d_pct"], 0.0)
        self.assertTrue(rs_strong["rs_above_ema50"])
        self.assertLess(rs_weak["rs_7d_pct"], 0.0)
        self.assertLess(rs_weak["rs_30d_pct"], 0.0)
        self.assertFalse(rs_weak["rs_above_ema50"])

    def test_bullish_divergence_detection(self) -> None:
        closes = [
            100.0, 99.0, 98.0, 97.0, 96.0, 95.0, 94.0, 92.0, 90.0, 88.0,
            86.0, 84.0, 82.0, 80.0, 79.0, 77.0, 75.0, 73.0, 70.0, 74.0,
            78.0, 81.0, 83.0, 85.0, 86.0, 84.0, 81.0, 78.0, 75.0, 72.0,
            70.5, 69.5, 71.0, 73.0, 74.0,
        ]
        lows = [c - 0.5 for c in closes]
        rsi_series = ms.calc_rsi_series(closes, 14)
        self.assertIsNotNone(rsi_series[18])
        self.assertIsNotNone(rsi_series[31])
        self.assertTrue(ms.detect_bullish_divergence(closes, lows, rsi_series))


class TestQuantAlphaV4Engines(unittest.TestCase):
    def test_spot_cvd_and_taker_buy_ratio(self) -> None:
        candles = []
        for i in range(30):
            price = 100.0 - (i * 0.5) if i < 15 else (92.5 + (i - 15) * 0.3 if i < 22 else 94.5 - (i - 22) * 0.5)
            qv = 1_000_000.0
            tbq = 420_000.0 if i < 18 else 600_000.0
            candles.append(
                {"high": price + 1.0, "low": price - 1.0, "close": price, "quote_volume": qv, "taker_buy_quote": tbq}
            )
        cvd = ms.calc_spot_cvd_metrics(candles)
        self.assertAlmostEqual(cvd["taker_buy_pct_7d"], 60.0, places=1)
        self.assertGreater(cvd["cvd_net_7d_usd"], 0.0)
        self.assertTrue(cvd["cvd_absorption"])

    def test_anchored_vwap_calculation(self) -> None:
        highs = [100.0, 120.0, 110.0, 105.0, 102.0]
        lows = [90.0, 100.0, 95.0, 92.0, 94.0]
        closes = [95.0, 115.0, 100.0, 98.0, 100.0]
        qvols = [100.0, 200.0, 100.0, 100.0, 100.0]
        avwap = ms.calc_anchored_vwap(highs, lows, closes, qvols)
        self.assertIsNotNone(avwap["avwap_90d_high"])
        self.assertIsNotNone(avwap["avwap_52w_low"])
        self.assertGreater(avwap["avwap_90d_high"], avwap["avwap_52w_low"])

    def test_adx_and_bbw_squeeze(self) -> None:
        closes = (
            [200.0 - i * 3.0 for i in range(40)]
            + [90.0 + (3.0 if i % 2 == 0 else -3.0) for i in range(65)]
            + [90.0 + (0.15 if i % 2 == 0 else -0.15) for i in range(25)]
        )
        highs = [c + (4.0 if idx < 105 else 0.3) for idx, c in enumerate(closes)]
        lows = [c - (4.0 if idx < 105 else 0.3) for idx, c in enumerate(closes)]
        res = ms.calc_adx_and_bbw(highs, lows, closes)
        self.assertIsNotNone(res["adx_14"])
        self.assertIsNotNone(res["bbw_current"])
        self.assertTrue(res["bbw_squeeze"])
        self.assertFalse(res["falling_knife_risk"])

    def test_zscore_and_hurst_exponent(self) -> None:
        mr_series = []
        x = 0.0
        for i in range(99):
            eps = 2.0 * math.sin(i * 1.7 + 0.3) + 1.5 * math.cos(i * 2.9)
            x = -0.55 * x + eps
            mr_series.append(100.0 + x)
        mr_series.append(88.0)

        trend_series = [100.0 * math.exp(0.015 * i + 0.002 * math.sin(i)) for i in range(100)]

        zh_mr = ms.calc_zscore_and_hurst(mr_series)
        zh_tr = ms.calc_zscore_and_hurst(trend_series)

        self.assertLess(zh_mr["zscore_50d"], -2.0)
        self.assertLess(zh_mr["hurst_100d"], 0.46)
        self.assertEqual(zh_mr["hurst_regime"], "MEAN_REVERTING")
        self.assertGreater(zh_tr["hurst_100d"], zh_mr["hurst_100d"])

    def test_idiosyncratic_alpha_and_asymmetric_beta(self) -> None:
        btc = [100.0]
        alt = [10.0]
        for i in range(1, 65):
            jitter = 0.002 * (i % 5)
            if i % 2 == 1:
                r_b = -(0.015 + jitter)
                r_a = -(0.004 + 0.3 * jitter)
            else:
                r_b = 0.006 + jitter
                r_a = 0.016 + 1.5 * jitter
            btc.append(btc[-1] * (1.0 + r_b))
            alt.append(alt[-1] * (1.0 + r_a))
        rs = ms.calc_relative_strength(alt, btc)
        self.assertGreater(rs["idiosyncratic_alpha_30d_pct"], 0.0)
        self.assertIsNotNone(rs["downside_beta_60d"])
        self.assertIsNotNone(rs["upside_beta_60d"])
        self.assertGreater(rs["asymmetric_beta_ratio"], 1.0)

    def test_walk_forward_backtest_engine(self) -> None:
        closes = [100.0] * 52
        closes.extend([97.0, 93.0, 89.0, 86.0, 84.0])
        for step in range(1, 16):
            closes.append(84.0 + step * 1.4)
        closes.extend([101.0, 96.0, 92.0, 88.5, 86.0])
        for step in range(1, 22):
            closes.append(86.0 + step * 1.2)
        highs = [c + 1.5 for c in closes]
        lows = [c - 1.5 for c in closes]

        bt = ms.run_walk_forward_backtest(highs, lows, closes)
        self.assertGreaterEqual(bt["bt_signals"], 2)
        self.assertGreaterEqual(bt["bt_win_rate_pct"], 50.0)
        self.assertGreater(bt["bt_expectancy_pct"], 0.0)
        self.assertTrue(bt["bt_positive_edge"])

    def test_pearson_correlation_and_consensus_gate(self) -> None:
        x = [0.01 * ((i % 5) - 2) for i in range(60)]
        y_identical = [v * 1.1 for v in x]
        corr = ms.calc_pearson_corr(x, y_identical)
        self.assertIsNotNone(corr)
        self.assertGreater(corr, 0.99)

        high_conv_asset = {
            "rsi_1d_closed": 31.0,
            "zscore_50d": -1.8,
            "cvd_absorption": True,
            "bullish_divergence": False,
            "bear_trend_exhausting": True,
            "falling_knife_risk": False,
            "taker_buy_pct_7d": 51.5,
            "idiosyncratic_alpha_30d_pct": 4.2,
            "rs_higher_low": True,
            "asymmetric_beta_ratio": 1.3,
            "hurst_100d": 0.41,
            "bt_positive_edge": True,
            "bt_stat_significant": True,
            "high_corr_penalty": False,
            "posterior_win_prob_pct": 64.0,
        }
        gate = ms.evaluate_consensus_gate(high_conv_asset)
        self.assertEqual(gate["consensus_count"], 4)
        self.assertEqual(gate["confidence_tier"], "HIGH_CONVICTION (4/4)")


class TestQuantScienceV5Engines(unittest.TestCase):
    def test_purged_backtest_bootstrap_pvalue_and_epochs(self) -> None:
        # 4 isolated 1-bar flushes followed by smooth 19-bar rebounds
        closes = [100.0] * 55
        for _cycle in range(4):
            base = closes[-1]
            closes.append(base - 12.0)
            for step in range(1, 20):
                closes.append((base - 12.0) + step * 0.9)
            closes.extend([closes[-1]] * 10)
        highs = [c + 1.2 for c in closes]
        lows = [c - 1.2 for c in closes]

        bt = ms.run_walk_forward_backtest(highs, lows, closes)
        self.assertGreaterEqual(bt["bt_signals"], 4)
        self.assertIsNotNone(bt["bt_pvalue"])
        self.assertIsNotNone(bt["bt_ci95_low_pct"])
        self.assertIsNotNone(bt["bt_ci95_high_pct"])
        self.assertLessEqual(bt["bt_ci95_low_pct"], bt["bt_ci95_high_pct"])
        self.assertGreater(bt["bt_epoch1_ev_pct"], 0.0)
        self.assertGreater(bt["bt_epoch2_ev_pct"], 0.0)
        self.assertTrue(bt["bt_regime_stable"])

    def test_bayesian_posterior_win_probability(self) -> None:
        strong_bull = {
            "bt_signals": 10,
            "bt_win_rate_pct": 70.0,
            "zscore_50d": -2.1,
            "rsi_1d_closed": 30.0,
            "cvd_absorption": True,
            "bullish_divergence": True,
            "taker_buy_pct_7d": 52.0,
            "falling_knife_risk": False,
            "bear_trend_exhausting": True,
            "bbw_squeeze": True,
            "idiosyncratic_alpha_30d_pct": 5.0,
            "hurst_100d": 0.42,
            "peer_spread_zscore": -1.8,
            "ou_half_life_days": 12.0,
            "bt_stat_significant": True,
            "bt_expectancy_pct": 4.5,
        }
        weak_knife = {
            "bt_signals": 10,
            "bt_win_rate_pct": 30.0,
            "zscore_50d": 0.2,
            "rsi_1d_closed": 45.0,
            "cvd_absorption": False,
            "bullish_divergence": False,
            "taker_buy_pct_7d": 46.0,
            "falling_knife_risk": True,
            "bear_trend_exhausting": False,
            "bbw_squeeze": False,
            "idiosyncratic_alpha_30d_pct": -6.0,
            "hurst_100d": 0.62,
            "peer_spread_zscore": 0.5,
            "ou_half_life_days": None,
            "bt_stat_significant": False,
            "bt_expectancy_pct": -5.0,
        }
        res_strong = ms.calc_bayesian_win_probability(strong_bull, fng_val=10, btc_adx=39.0)
        res_weak = ms.calc_bayesian_win_probability(weak_knife, fng_val=10, btc_adx=39.0)
        self.assertGreater(res_strong["posterior_win_prob_pct"], 70.0)
        self.assertLess(res_weak["posterior_win_prob_pct"], 30.0)

    def test_monte_carlo_cvar_and_quarter_kelly(self) -> None:
        rets = [0.02 if i % 2 == 0 else -0.028 for i in range(80)]
        asset = {
            "_log_returns_180d": rets,
            "posterior_win_prob_pct": 66.0,
            "max_position_size_pct": 18.0,
            "falling_knife_risk": False,
        }
        mc = ms.calc_monte_carlo_cvar_and_kelly(asset)
        self.assertIsNotNone(mc["mc_var_95_pct"])
        self.assertIsNotNone(mc["mc_cvar_95_pct"])
        self.assertLessEqual(mc["mc_cvar_95_pct"], mc["mc_var_95_pct"])
        self.assertGreater(mc["kelly_quarter_pct"], 0.0)
        self.assertGreaterEqual(mc["max_position_size_pct"], 2.5)
        self.assertLessEqual(mc["max_position_size_pct"], 18.0)

    def test_sector_peer_spread_zscore_and_ou_half_life(self) -> None:
        # Low-frequency mean-reverting spread (~18d cycle) with sharp final undervaluation
        base = [0.005 * i for i in range(90)]
        spread = [0.04 * math.sin(i * 0.35) for i in range(89)] + [-0.08]
        arb_series = [base[i] + spread[i] for i in range(90)]
        assets = [
            {"symbol": "ARB", "benchmark": False, "_log_closes_90d": arb_series},
            {"symbol": "OP", "benchmark": False, "_log_closes_90d": base},
            {"symbol": "TIA", "benchmark": False, "_log_closes_90d": base},
        ]
        ms.apply_sector_peer_cointegration(assets)
        arb = assets[0]
        self.assertEqual(arb["sector_group"], "L2_MODULAR")
        self.assertLess(arb["peer_spread_zscore"], -1.5)
        self.assertIsNotNone(arb["ou_half_life_days"])
        self.assertGreater(arb["ou_half_life_days"], 1.0)
        self.assertLess(arb["ou_half_life_days"], 20.0)

    def test_ewma_vol_clustering_and_systemic_r2(self) -> None:
        # Low vol for 53 days, sharp volatility spike in last 7 days
        closes = [100.0 + (0.2 if i % 2 == 0 else -0.2) for i in range(54)]
        for i in range(7):
            closes.append(closes[-1] * (1.05 if i % 2 == 0 else 0.94))
        ewma = ms.calc_ewma_vol_clustering(closes)
        self.assertGreater(ewma["vol_clustering_ratio"], 1.3)
        self.assertGreater(ewma["dca_spacing_multiplier"], 1.3)

        assets = [
            {"symbol": "AVAX", "benchmark": False, "btc_r2_30d": 0.82, "scores": {"total": 75.0}, "max_position_size_pct": 10.0, "_log_returns_60d": []},
            {"symbol": "SOL", "benchmark": False, "btc_r2_30d": 0.78, "scores": {"total": 72.0}, "max_position_size_pct": 10.0, "_log_returns_60d": []},
        ]
        heat = ms.apply_portfolio_correlation_and_heat(assets, {"positions": []})
        self.assertAlmostEqual(heat["systemic_absorption_r2"], 0.80, places=3)
        self.assertTrue(heat["high_systemic_coupling"])

    def test_triple_barrier_time_stop_and_brier_score(self) -> None:
        wl = {
            "cooldown_days": 14,
            "positions": [
                {
                    "id": "2026-10-20-ALGO",
                    "date_added": "2026-10-20",
                    "symbol": "ALGO",
                    "name": "Algorand",
                    "status": "ACTIVE_DCA",
                    "reference_spot_price": 0.08,
                    "blended_dca_target": 0.075,
                    "cut_loss": 0.06,
                    "tp1": 0.11,
                    "tp2": 0.14,
                    "max_hold_days": 25,
                    "predicted_win_prob": 0.70,
                },
                {
                    "id": "2026-10-01-LINK",
                    "date_added": "2026-10-01",
                    "symbol": "LINK",
                    "name": "Chainlink",
                    "status": "TP1_HIT",
                    "reference_spot_price": 9.0,
                    "blended_dca_target": 8.5,
                    "cut_loss": 7.0,
                    "tp1": 11.0,
                    "tp2": 13.0,
                    "predicted_win_prob": 0.80,
                },
                {
                    "id": "2026-10-05-NEAR",
                    "date_added": "2026-10-05",
                    "symbol": "NEAR",
                    "name": "NEAR",
                    "status": "STOPPED_OUT",
                    "reference_spot_price": 3.5,
                    "blended_dca_target": 3.2,
                    "cut_loss": 2.7,
                    "tp1": 4.2,
                    "tp2": 5.0,
                    "predicted_win_prob": 0.30,
                },
            ],
        }
        assets = {
            "ALGO": {"price": 0.081, "closed_1d_close": 0.081, "bullish_divergence": False},
            "LINK": {"price": 11.2, "closed_1d_close": 11.1, "bullish_divergence": False},
            "NEAR": {"price": 2.6, "closed_1d_close": 2.6, "bullish_divergence": False},
        }
        audited, alerts, _, _ = ms.evaluate_portfolio(date(2026, 11, 19), wl, assets)
        self.assertTrue(any("[TIME-STOP ALERT - ALGO]" in a for a in alerts))

        tel = ms.compute_portfolio_telemetry(audited)
        # Brier = ((0.8 - 1.0)^2 + (0.3 - 0.0)^2) / 2 = (0.04 + 0.09) / 2 = 0.065
        self.assertAlmostEqual(tel["brier_score"], 0.065, places=4)

    def test_virtual_real_life_heat_and_cooldown(self) -> None:
        wl = {
            "cooldown_days": 5,
            "positions": [
                {
                    "id": "2026-11-12-RENDER",
                    "date_added": "2026-11-12",
                    "symbol": "RENDER",
                    "name": "Render",
                    "status": "PAPER_TRACKED",
                    "reference_spot_price": 1.40,
                    "cut_loss": 1.15,
                    "tp1": 1.70,
                    "tp2": 2.20,
                },
                {
                    "id": "2026-11-16-LINK",
                    "date_added": "2026-11-16",
                    "symbol": "LINK",
                    "name": "Chainlink",
                    "status": "ACTIVE_DCA",
                    "reference_spot_price": 9.20,
                    "cut_loss": 6.85,
                    "tp1": 10.85,
                    "tp2": 12.40,
                },
            ],
        }
        assets_list = [
            {"symbol": "RENDER", "benchmark": False, "btc_r2_30d": 0.5, "scores": {"total": 75.0}, "max_position_size_pct": 10.0, "_log_returns_60d": [0.01 * ((i % 3) - 1) for i in range(30)]},
            {"symbol": "LINK", "benchmark": False, "btc_r2_30d": 0.5, "scores": {"total": 72.0}, "max_position_size_pct": 10.0, "_log_returns_60d": [0.01 * ((i % 3) - 1) for i in range(30)]},
        ]
        heat = ms.apply_portfolio_correlation_and_heat(assets_list, wl)
        # Every open virtual position enforces real-life 1.5% Portfolio Heat (total = 3.0%) & correlation guard
        self.assertEqual(heat["current_heat_pct"], 3.0)
        self.assertEqual(set(heat["active_symbols"]), {"RENDER", "LINK"})

        # After 7 days for RENDER (expired >5d) vs 3 days for LINK (still inside 5d cooldown)
        assets_map = {
            "RENDER": {"price": 1.42, "closed_1d_close": 1.42, "bullish_divergence": False},
            "LINK": {"price": 9.10, "closed_1d_close": 9.10, "bullish_divergence": False},
        }
        audited, _, cooldowns, _ = ms.evaluate_portfolio(date(2026, 11, 19), wl, assets_map)
        self.assertNotIn("RENDER", cooldowns)
        self.assertIn("LINK", cooldowns)
        tel = ms.compute_portfolio_telemetry(audited)
        self.assertEqual(tel["active_count"], 2)

    def test_bayesian_anti_overconfidence_negative_ev_penalty(self) -> None:
        avax_like = {
            "bt_signals": 8,
            "bt_win_rate_pct": 37.5,
            "bt_expectancy_pct": -4.67,
            "bt_pvalue": 0.545,
            "bt_stat_significant": False,
            "zscore_50d": -2.01,
            "rsi_1d_closed": 33.05,
            "cvd_absorption": True,
            "bullish_divergence": False,
            "taker_buy_pct_7d": 49.8,
            "falling_knife_risk": False,
            "bear_trend_exhausting": True,
            "bbw_squeeze": False,
            "idiosyncratic_alpha_30d_pct": 5.76,
            "hurst_100d": 0.528,
            "peer_spread_zscore": 0.91,
            "ou_half_life_days": 3.0,
        }
        res = ms.calc_bayesian_win_probability(avax_like, fng_val=10, btc_adx=39.2)
        self.assertLess(res["posterior_win_prob_pct"], 55.0)

    def test_macro_calendar_stale_detection(self) -> None:
        near_cal = {"blackout_days_before": 2, "warning_days_before": 7, "events": [{"date": "2026-12-01", "name": "FOMC"}]}
        far_cal = {"blackout_days_before": 2, "warning_days_before": 7, "events": [{"date": "2027-01-27", "name": "FOMC"}]}
        st_near = ms.evaluate_macro_regime(date(2026, 11, 19), near_cal, None, {"value": 30})
        st_far = ms.evaluate_macro_regime(date(2026, 11, 19), far_cal, None, {"value": 30})
        self.assertTrue(st_near["calendar_stale"])
        self.assertFalse(st_far["calendar_stale"])

    def test_algorithmic_dynamic_tp_and_partial_exit_pct(self) -> None:
        mean_rev_risky = {
            "price": 10.0,
            "atr_14": 0.65,
            "atr_macro_sl": 8.4,
            "r1_resistance": 11.4,
            "hvn_price": 11.8,
            "r2_major_resistance": 13.8,
            "avwap_90d_high": 14.2,
            "hurst_100d": 0.43,
            "vol_clustering_ratio": 1.1,
            "dca_spacing_multiplier": 1.1,
            "posterior_win_prob_pct": 45.0,
            "mc_cvar_95_pct": -36.5,
            "bt_positive_edge": False,
            "falling_knife_risk": True,
        }
        trending_strong = {
            "price": 10.0,
            "atr_14": 0.65,
            "atr_macro_sl": 8.6,
            "r1_resistance": 11.6,
            "hvn_price": 12.0,
            "r2_major_resistance": 14.5,
            "avwap_90d_high": 15.0,
            "hurst_100d": 0.59,
            "vol_clustering_ratio": 1.0,
            "dca_spacing_multiplier": 1.0,
            "posterior_win_prob_pct": 62.0,
            "mc_cvar_95_pct": -22.0,
            "bt_positive_edge": True,
            "falling_knife_risk": False,
        }
        plan_mr = ms.calc_algorithmic_execution_plan(mean_rev_risky)
        plan_tr = ms.calc_algorithmic_execution_plan(trending_strong)

        self.assertGreater(plan_mr["alg_tp1_price"], 10.0)
        self.assertGreater(plan_mr["alg_tp2_price"], plan_mr["alg_tp1_price"])
        self.assertGreater(plan_tr["alg_tp2_price"], plan_tr["alg_tp1_price"])
        self.assertEqual(round(plan_mr["alg_tp1_exit_pct"] + plan_mr["alg_tp2_exit_pct"], 1), 100.0)
        self.assertEqual(round(plan_tr["alg_tp1_exit_pct"] + plan_tr["alg_tp2_exit_pct"], 1), 100.0)
        # Mean-reverting high tail risk secures larger TP1 harvest (70%) than trending high conviction (35%)
        self.assertGreater(plan_mr["alg_tp1_exit_pct"], plan_tr["alg_tp1_exit_pct"])
        self.assertEqual(plan_mr["alg_tp1_exit_pct"], 70.0)
        self.assertEqual(plan_tr["alg_tp1_exit_pct"], 35.0)

    def test_benjamini_hochberg_fdr_and_beta_adjusted_cointegration(self) -> None:
        pool = [
            {"symbol": "A", "benchmark": False, "bt_pvalue": 0.02, "bt_signals": 12, "bt_expectancy_pct": 3.0, "bt_regime_stable": True},
            {"symbol": "B", "benchmark": False, "bt_pvalue": 0.15, "bt_signals": 10, "bt_expectancy_pct": 2.0, "bt_regime_stable": True},
            {"symbol": "C", "benchmark": False, "bt_pvalue": 0.60, "bt_signals": 8, "bt_expectancy_pct": 1.0, "bt_regime_stable": True},
            {"symbol": "D", "benchmark": False, "bt_pvalue": 0.80, "bt_signals": 8, "bt_expectancy_pct": -1.0, "bt_regime_stable": False},
        ]
        ms.apply_benjamini_hochberg_fdr(pool)
        # Rank 1: 0.02 * 4 / 1 = 0.08 -> significant
        # Rank 2: 0.15 * 4 / 2 = 0.30 -> suppressed above 0.20 FDR threshold
        self.assertAlmostEqual(pool[0]["bt_fdr_pvalue"], 0.08, places=3)
        self.assertTrue(pool[0]["bt_stat_significant"])
        self.assertAlmostEqual(pool[1]["bt_fdr_pvalue"], 0.30, places=3)
        self.assertFalse(pool[1]["bt_stat_significant"])

        # Beta-adjusted spread with beta_sec = 1.5 and true stationary AR(1) OU process
        base = [0.004 * i for i in range(90)]
        spread: list[float] = []
        x = 0.0
        for i in range(89):
            eps = 0.02 * math.sin(i * 0.65) + 0.01 * math.cos(i * 1.1)
            x = 0.72 * x + eps
            spread.append(x)
        spread.append(-0.09)
        arb_series = [1.5 * base[i] + spread[i] for i in range(90)]
        coint_assets = [
            {"symbol": "ARB", "benchmark": False, "_log_closes_90d": arb_series},
            {"symbol": "OP", "benchmark": False, "_log_closes_90d": base},
            {"symbol": "TIA", "benchmark": False, "_log_closes_90d": base},
        ]
        ms.apply_sector_peer_cointegration(coint_assets)
        self.assertLess(coint_assets[0]["peer_spread_zscore"], -1.5)
        self.assertIsNotNone(coint_assets[0]["coint_tstat"])
        self.assertLess(coint_assets[0]["coint_tstat"], -2.2)
        self.assertTrue(coint_assets[0]["coint_stationary"])

    def test_vol_scaled_monte_carlo_and_dynamic_payoff_kelly(self) -> None:
        rets = [0.02 if i % 2 == 0 else -0.026 for i in range(80)]
        calm = {
            "_log_returns_180d": rets,
            "vol_clustering_ratio": 1.0,
            "posterior_win_prob_pct": 62.0,
            "price": 10.0,
            "alg_cut_loss": 9.0,
            "alg_tp1_price": 12.0,
            "alg_tp2_price": 14.0,
            "alg_tp1_exit_pct": 50.0,
            "max_position_size_pct": 18.0,
            "falling_knife_risk": False,
        }
        stressed = {**calm, "vol_clustering_ratio": 1.8}
        mc_calm = ms.calc_monte_carlo_cvar_and_kelly(calm)
        mc_stress = ms.calc_monte_carlo_cvar_and_kelly(stressed)
        self.assertEqual(mc_calm["kelly_payoff_b"], 3.0)  # (13 - 10) / (10 - 9) = 3.0
        self.assertGreater(mc_stress["mc_vol_scale"], mc_calm["mc_vol_scale"])
        self.assertLess(mc_stress["mc_cvar_95_pct"], mc_calm["mc_cvar_95_pct"])

        no_edge = {**calm, "posterior_win_prob_pct": 20.0}
        mc_zero = ms.calc_monte_carlo_cvar_and_kelly(no_edge)
        self.assertEqual(mc_zero["kelly_quarter_pct"], 0.0)
        self.assertEqual(mc_zero["max_position_size_pct"], 0.0)

    def test_overheated_bull_peak_and_bayesian_overbought_penalty(self) -> None:
        euphoria_macro = ms.evaluate_macro_regime(
            date(2026, 11, 20),
            {"blackout_days_before": 2, "warning_days_before": 7, "events": [{"date": "2026-12-09", "name": "FOMC"}]},
            {"price": 120000.0, "s1_support": 110000.0, "change_24h_pct": 4.2, "rsi_1d_closed": 74.0, "zscore_50d": 2.3},
            {"value": 82, "delta_1d": 5},
        )
        self.assertTrue(euphoria_macro["market_overheated"])
        self.assertEqual(euphoria_macro["regime"], "OVERHEATED_BULL_PEAK")

        overbought_coin = {
            "bt_signals": 12,
            "bt_win_rate_pct": 55.0,
            "zscore_50d": 1.8,
            "rsi_1d_closed": 71.0,
            "cvd_absorption": False,
            "bullish_divergence": False,
            "taker_buy_pct_7d": 53.0,
            "falling_knife_risk": False,
            "bear_trend_exhausting": False,
            "bbw_squeeze": False,
            "idiosyncratic_alpha_30d_pct": 8.0,
            "hurst_100d": 0.60,
            "consensus_count": 2,
            "max_position_size_pct": 3.5,
            "structure": "Distribution / Overextended",
        }
        bayes_ob = ms.calc_bayesian_win_probability(overbought_coin, fng_val=82, btc_adx=30.0)
        self.assertLess(bayes_ob["posterior_win_prob_pct"], 45.0)
        overbought_coin.update(bayes_ob)
        elig_ob = ms.evaluate_trade_eligibility(overbought_coin, euphoria_macro)
        self.assertFalse(elig_ob["trade_eligible"])

        # Contrast: Healthy Bull-Market Pullback (F&G 58, RSI 44, Z -0.5) remains eligible
        normal_macro = ms.evaluate_macro_regime(
            date(2026, 11, 20),
            {"blackout_days_before": 2, "warning_days_before": 7, "events": [{"date": "2026-12-09", "name": "FOMC"}]},
            {"price": 95000.0, "s1_support": 91000.0, "change_24h_pct": 0.5, "rsi_1d_closed": 52.0, "zscore_50d": 0.2},
            {"value": 58, "delta_1d": -3},
        )
        self.assertFalse(normal_macro["market_overheated"])
        bull_pullback = {
            "rsi_1d_closed": 44.0,
            "zscore_50d": -0.5,
            "structure": "Consolidation / Range-Bound",
            "falling_knife_risk": False,
            "consensus_count": 3,
            "posterior_win_prob_pct": 61.0,
            "max_position_size_pct": 5.0,
        }
        elig_pb = ms.evaluate_trade_eligibility(bull_pullback, normal_macro)
        self.assertTrue(elig_pb["trade_eligible"])


class TestPortfolioStateMachineAndIO(unittest.TestCase):
    def _base_watchlist(self) -> dict:
        return {
            "cooldown_days": 14,
            "positions": [
                {
                    "id": "2026-11-19-LINK",
                    "date_added": "2026-11-19",
                    "symbol": "LINK",
                    "name": "Chainlink",
                    "status": "ACTIVE_DCA",
                    "reference_spot_price": 9.21,
                    "blended_dca_target": 8.15,
                    "dca_tranche_1": [8.80, 9.25],
                    "dca_tranche_2": [7.85, 8.55],
                    "dca_tranche_3": [7.15, 7.60],
                    "cut_loss": 6.85,
                    "tp1": 10.85,
                    "tp2": 12.40,
                }
            ],
        }

    def test_wick_warning_protects_from_intraday_stopout(self) -> None:
        wl = self._base_watchlist()
        assets = {"LINK": {"price": 6.75, "closed_1d_close": 7.10, "bullish_divergence": False}}
        audited, alerts, _, changed = ms.evaluate_portfolio(date(2026, 11, 20), wl, assets)

        self.assertFalse(changed)
        self.assertEqual(audited[0]["status"], "ACTIVE_DCA")
        self.assertTrue(any("[WICK WARNING - LINK]" in a for a in alerts))

    def test_confirmed_1d_close_triggers_stopped_out(self) -> None:
        wl = self._base_watchlist()
        assets = {"LINK": {"price": 6.70, "closed_1d_close": 6.80, "bullish_divergence": False}}
        audited, alerts, _, changed = ms.evaluate_portfolio(date(2026, 11, 20), wl, assets)

        self.assertTrue(changed)
        self.assertEqual(audited[0]["status"], "STOPPED_OUT")
        self.assertEqual(wl["positions"][0]["status"], "STOPPED_OUT")
        self.assertTrue(any("STOPPED_OUT" in a for a in alerts))

    def test_tp1_hit_state_transition_and_telemetry(self) -> None:
        wl = self._base_watchlist()
        assets = {"LINK": {"price": 10.95, "closed_1d_close": 10.60, "bullish_divergence": False}}
        audited, alerts, cooldowns, changed = ms.evaluate_portfolio(date(2026, 11, 20), wl, assets)

        self.assertTrue(changed)
        self.assertEqual(audited[0]["status"], "TP1_HIT")
        self.assertIn("LINK", cooldowns)
        self.assertTrue(any("TARGET TP1" in a for a in alerts))

        tel = ms.compute_portfolio_telemetry(audited)
        self.assertEqual(tel["total_count"], 1)
        self.assertEqual(tel["tp_hit_count"], 1)
        self.assertEqual(tel["win_rate_pct"], 100.0)

    def test_atomic_write_and_json_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sub" / "state.json"
            payload = {"status": "ok", "items": [1, 2, 3]}
            ms.save_json(p, payload)
            self.assertTrue(p.exists())
            self.assertFalse(p.with_suffix(".json.tmp").exists())
            self.assertEqual(ms.load_json(p, {}), payload)

    def test_virtual_10k_paper_wallet_partial_tp1_breakeven_and_dca(self) -> None:
        wallet = ms.default_paper_wallet()
        wl = {
            "cooldown_days": 14,
            "paper_cooldown_days": 5,
            "positions": [
                {
                    "id": "2026-11-19-AVAX",
                    "date_added": "2026-11-19",
                    "symbol": "AVAX",
                    "name": "Avalanche",
                    "ownership": "PAPER_TRACKED",
                    "status": "PAPER_TRACKED",
                    "reference_spot_price": 10.0,
                    "blended_dca_target": 9.3,
                    "dca_tranche_1": [9.7, 10.1],
                    "dca_tranche_2": [8.6, 8.9],
                    "dca_tranche_3": [7.8, 8.2],
                    "cut_loss": 7.4,
                    "tp1": 12.0,
                    "tp2": 15.0,
                    "tp1_exit_pct": 50.0,
                    "sim_alloc_pct": 5.0,
                    "predicted_win_prob": 0.65,
                }
            ],
        }

        # Day 1: Initializes T1 ($500 * 40% = $200 @ $10 = 20 AVAX), cash = $9,800
        audited, alerts, _, changed = ms.evaluate_portfolio(
            date(2026, 11, 19), wl, {"AVAX": {"price": 10.0, "closed_1d_close": 10.0, "bullish_divergence": False}}, paper_wallet=wallet
        )
        self.assertTrue(changed)
        self.assertAlmostEqual(wallet["cash_balance_usd"], 9800.0, places=2)
        self.assertEqual(wl["positions"][0]["tranches_filled"], [1])

        # Day 2: Dips into DCA T2 ($8.75 <= $8.9) -> buys $175 @ $8.75 = 20 AVAX -> total 40 AVAX, invested $375, avg $9.375
        audited, alerts, _, changed = ms.evaluate_portfolio(
            date(2026, 11, 20), wl, {"AVAX": {"price": 8.75, "closed_1d_close": 8.80, "bullish_divergence": False}}, paper_wallet=wallet
        )
        self.assertTrue(changed)
        self.assertAlmostEqual(wallet["cash_balance_usd"], 9625.0, places=2)
        self.assertEqual(wl["positions"][0]["tranches_filled"], [1, 2])
        self.assertAlmostEqual(wl["positions"][0]["avg_entry_price"], 9.375, places=4)

        # Day 3: Hits TP1 ($12.00) -> liquidates 50% (20 AVAX @ $12 = $240 proceeds vs $187.50 cost = +$52.50), shifts SL to breakeven $9.375
        audited, alerts, _, changed = ms.evaluate_portfolio(
            date(2026, 11, 21), wl, {"AVAX": {"price": 12.00, "closed_1d_close": 11.90, "bullish_divergence": False}}, paper_wallet=wallet
        )
        self.assertTrue(changed)
        self.assertEqual(wl["positions"][0]["status"], "TP1_HIT")
        self.assertAlmostEqual(wl["positions"][0]["cut_loss"], 9.375, places=4)
        self.assertAlmostEqual(wallet["cash_balance_usd"], 9865.0, places=2)
        self.assertAlmostEqual(wallet["realized_profit_usd"], 52.50, places=2)

        # Day 4: 1D Close drops below breakeven SL ($9.20 < $9.375) -> closes remaining 50% runner at breakeven ($9.375) with $0 loss
        audited, alerts, _, changed = ms.evaluate_portfolio(
            date(2026, 11, 22), wl, {"AVAX": {"price": 9.15, "closed_1d_close": 9.20, "bullish_divergence": False}}, paper_wallet=wallet
        )
        self.assertTrue(changed)
        self.assertEqual(wl["positions"][0]["runner_status"], "CLOSED_BREAKEVEN")
        self.assertEqual(wl["positions"][0]["status"], "TP1_HIT")
        self.assertAlmostEqual(wallet["cash_balance_usd"], 10052.50, places=2)
        summary = ms.summarize_paper_wallet(date(2026, 11, 22), wallet, audited)
        self.assertAlmostEqual(summary["total_equity_usd"], 10052.50, places=2)
        self.assertAlmostEqual(summary["net_realized_pnl_usd"], 52.50, places=2)
        tel = ms.compute_portfolio_telemetry(audited)
        self.assertEqual(tel["win_rate_pct"], 100.0)
        self.assertEqual(tel["active_count"], 0)

    def test_stand_aside_blocks_watchlist_only_from_paper_wallet(self) -> None:
        wallet = ms.default_paper_wallet()
        wl = {
            "cooldown_days": 14,
            "paper_cooldown_days": 5,
            "positions": [
                {
                    "id": "2026-11-20-AVAX",
                    "date_added": "2026-11-20",
                    "symbol": "AVAX",
                    "name": "Avalanche",
                    "ownership": "PAPER_TRACKED",
                    "status": "WATCHLIST_ONLY",
                    "reference_spot_price": 7.0,
                    "cut_loss": 5.4,
                    "tp1": 9.1,
                    "tp2": 10.8,
                }
            ],
        }
        audited, _, _, _ = ms.evaluate_portfolio(
            date(2026, 11, 20),
            wl,
            {"AVAX": {"price": 7.0, "closed_1d_close": 7.0, "bullish_divergence": False}},
            paper_wallet=wallet,
        )
        self.assertAlmostEqual(wallet["cash_balance_usd"], 10000.0, places=2)
        self.assertEqual(len(wallet["trade_history"]), 0)
        tel = ms.compute_portfolio_telemetry(audited)
        self.assertEqual(tel["active_count"], 0)

    def test_monthly_discovery_pre_screen_filters(self) -> None:
        rejects = [
            {"symbol": "usdt", "id": "tether", "name": "Tether", "current_price": 1.0, "price_change_percentage_24h": 0.01},
            {"symbol": "steth", "id": "staked-ether", "name": "Lido Staked ETH", "current_price": 1800.0},
            {"symbol": "pepe", "id": "pepe", "name": "Pepe", "current_price": 0.00001},
            {"symbol": "aave", "id": "aave", "name": "Aave", "current_price": 180.0},
            {"symbol": "ondo", "id": "ondo-finance", "name": "Ondo", "current_price": 0.9},
            {"symbol": "hype", "id": "hyperliquid", "name": "Hyperliquid", "current_price": 25.0},
        ]
        for c in rejects:
            ok, _ = dc.classify_external_pre_screen(c)
            self.assertFalse(ok, f"Expected reject for {c['symbol']}")

        allows = [
            {"symbol": "ada", "id": "cardano", "name": "Cardano", "current_price": 0.55},
            {"symbol": "kas", "id": "kaspa", "name": "Kaspa", "current_price": 0.11},
            {"symbol": "qnt", "id": "quant-network", "name": "Quant", "current_price": 145.0},
        ]
        for c in allows:
            ok, _ = dc.classify_external_pre_screen(c)
            self.assertTrue(ok, f"Expected allow for {c['symbol']}")


class TestQuantScienceV6Robustness(unittest.TestCase):
    def test_trailing_stop_profit_lock_and_exit_after_tp1(self) -> None:
        wallet = ms.default_paper_wallet()
        wl = {
            "cooldown_days": 14,
            "paper_cooldown_days": 5,
            "positions": [
                {
                    "id": "2026-11-18-AVAX",
                    "date_added": "2026-11-18",
                    "symbol": "AVAX",
                    "name": "Avalanche",
                    "ownership": "PAPER_TRACKED",
                    "status": "PAPER_TRACKED",
                    "reference_spot_price": 10.0,
                    "blended_dca_target": 9.3,
                    "dca_tranche_1": [9.7, 10.1],
                    "dca_tranche_2": [8.6, 8.9],
                    "dca_tranche_3": [7.8, 8.2],
                    "cut_loss": 7.4,
                    "tp1": 12.0,
                    "tp2": 15.0,
                    "tp1_exit_pct": 50.0,
                    "sim_alloc_pct": 5.0,
                    "predicted_win_prob": 0.65,
                }
            ],
        }
        # Day 1: Init T1 ($200 @ $10 = 20 AVAX)
        ms.evaluate_portfolio(
            date(2026, 11, 18),
            wl,
            {"AVAX": {"price": 10.0, "closed_1d_close": 10.0, "atr_14": 0.8, "bullish_divergence": False}},
            paper_wallet=wallet,
        )
        # Day 2: Hit TP1 at $12.0 -> 50% sold for +$20 profit, SL -> $10.0 breakeven
        ms.evaluate_portfolio(
            date(2026, 11, 19),
            wl,
            {"AVAX": {"price": 12.0, "closed_1d_close": 11.9, "atr_14": 0.8, "bullish_divergence": False}},
            paper_wallet=wallet,
        )
        self.assertEqual(wl["positions"][0]["status"], "TP1_HIT")
        self.assertAlmostEqual(wl["positions"][0]["cut_loss"], 10.0, places=4)

        # Day 3: Rally to $14.0 (>=50% between TP1=12 and TP2=15, trigger=13.5) -> ratchets cut_loss > TP1 ($12.0)
        _, alerts3, _, changed3 = ms.evaluate_portfolio(
            date(2026, 11, 20),
            wl,
            {"AVAX": {"price": 14.0, "closed_1d_close": 13.8, "atr_14": 0.8, "bullish_divergence": False}},
            paper_wallet=wallet,
        )
        self.assertTrue(changed3)
        self.assertTrue(wl["positions"][0]["trailing_stop_active"])
        self.assertGreater(wl["positions"][0]["cut_loss"], 12.0)
        self.assertEqual(wl["positions"][0]["runner_status"], "RUNNER_TRAILING_PROFIT_LOCKED")
        self.assertTrue(any("[TRAILING STOP LOCK - AVAX]" in a for a in alerts3))

        # Day 4: Closed 1D pulls back below trailing stop ($12.80) -> closes runner at profit (> TP1)
        trail_px = wl["positions"][0]["cut_loss"]
        _, alerts4, _, changed4 = ms.evaluate_portfolio(
            date(2026, 11, 21),
            wl,
            {"AVAX": {"price": 12.4, "closed_1d_close": 12.5, "atr_14": 0.8, "bullish_divergence": False}},
            paper_wallet=wallet,
        )
        self.assertTrue(changed4)
        self.assertEqual(wl["positions"][0]["runner_status"], "CLOSED_TRAILING_PROFIT")
        self.assertEqual(wallet["trailing_profit_exits_count"], 1)
        self.assertGreater(wallet["net_realized_pnl_usd"], 40.0)
        self.assertEqual(wl["positions"][0]["post_mortem"]["exit_action"], "SELL_TRAILING_PROFIT_RUNNER")
        self.assertGreaterEqual(wl["positions"][0]["post_mortem"]["exit_price"], trail_px)
        self.assertTrue(any("RUNNER TRAILING PROFIT EXIT" in a for a in alerts4))

    def test_sector_exposure_cap_and_drawdown_circuit_breaker(self) -> None:
        wl = {
            "cooldown_days": 5,
            "positions": [
                {"id": "1-SOL", "symbol": "SOL", "status": "ACTIVE_DCA", "strategy_sleeve": "TREND_BREAKOUT"},
                {"id": "2-NEAR", "symbol": "NEAR", "status": "ACTIVE_DCA", "strategy_sleeve": "TREND_BREAKOUT"},
            ],
        }
        wallet_dd = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [
                {"date": "2026-11-19", "equity_usd": 10000.0, "roi_pct": 0.0},
                {"date": "2026-11-20", "equity_usd": 8950.0, "roi_pct": -10.5},
            ],
        }
        assets = [
            {
                "symbol": "AVAX",
                "benchmark": False,
                "btc_r2_30d": 0.5,
                "mc_cvar_95_pct": -30.0,
                "scores": {"total": 78.0},
                "max_position_size_pct": 10.0,
                "rsi_1d_closed": 35.0,
                "zscore_50d": -1.6,
                "consensus_count": 3,
                "posterior_win_prob_pct": 62.0,
                "falling_knife_risk": False,
                "structure": "Accumulation",
                "_log_returns_60d": [0.01 * ((i % 3) - 1) for i in range(40)],
            },
            {
                "symbol": "QNT",
                "benchmark": False,
                "btc_r2_30d": 0.4,
                "mc_cvar_95_pct": -24.0,
                "scores": {"total": 76.0},
                "max_position_size_pct": 8.0,
                "rsi_1d_closed": 36.0,
                "zscore_50d": -1.4,
                "consensus_count": 3,
                "posterior_win_prob_pct": 65.0,
                "falling_knife_risk": False,
                "structure": "Accumulation",
                "_log_returns_60d": [0.01 * ((i % 3) - 1) for i in range(40)],
            },
        ]
        heat = ms.apply_portfolio_correlation_and_heat(
            assets, wl, paper_wallet=wallet_dd, config={**ms.DEFAULT_CONFIG, "equity_curve_ema_days": 0}
        )
        self.assertTrue(heat["circuit_breaker_active"])
        self.assertAlmostEqual(heat["circuit_breaker_drawdown_pct"], -10.5, places=2)
        self.assertEqual(heat["circuit_breaker_window_days"], 90)
        self.assertEqual(heat["sector_counts"].get("L1_HIGH_PERF"), 2)

        avax, qnt = assets[0], assets[1]
        self.assertTrue(avax["sector_cap_exceeded"])
        self.assertFalse(qnt["sector_cap_exceeded"])
        # Drawdown circuit breaker halves QNT max_position_size_pct (8.0 -> 4.0)
        self.assertAlmostEqual(qnt["max_position_size_pct"], 4.0, places=1)

        macro_ok = {"macro_blackout": False, "btc_risk_off": False, "market_overheated": False}
        elig_avax = ms.evaluate_trade_eligibility(avax, macro_ok)
        elig_qnt = ms.evaluate_trade_eligibility(qnt, macro_ok)
        self.assertFalse(elig_avax["trade_eligible"])
        self.assertTrue(any("Sector Cap" in r for r in elig_avax["eligibility_reject_reasons"]))
        self.assertTrue(elig_qnt["trade_eligible"])

    def test_bayesian_self_calibration_shrinkage(self) -> None:
        wl_overconfident = {
            "positions": [
                {"status": "STOPPED_OUT", "predicted_win_prob": 0.72},
                {"status": "STOPPED_OUT", "predicted_win_prob": 0.70},
                {"status": "STOPPED_OUT", "predicted_win_prob": 0.68},
                {"status": "STOPPED_OUT", "predicted_win_prob": 0.74},
                {"status": "TP1_HIT", "predicted_win_prob": 0.66},
            ]
        }
        cal = ms.calc_bayesian_calibration_adjustment(wl_overconfident)
        self.assertEqual(cal["resolved_count"], 5)
        self.assertEqual(cal["actual_win_rate_pct"], 20.0)
        self.assertEqual(cal["mean_pred_pct"], 70.0)
        self.assertEqual(cal["status"], "OVERCONFIDENT_SHRUNK")
        self.assertLess(cal["calibration_shift_pct"], -5.0)

        asset = {"bt_signals": 6, "bt_win_rate_pct": 60.0, "zscore_50d": -1.6, "rsi_1d_closed": 34.0}
        uncal = ms.calc_bayesian_win_probability(asset, fng_val=30, btc_adx=25.0)
        shrunk = ms.calc_bayesian_win_probability(
            asset, fng_val=30, btc_adx=25.0, calibration_shift_pct=cal["calibration_shift_pct"]
        )
        self.assertLess(shrunk["posterior_win_prob_pct"], uncal["posterior_win_prob_pct"])

    def test_derivatives_long_crowding_and_microstructure_hard_gate(self) -> None:
        crowded_macro = ms.evaluate_macro_regime(
            date(2026, 11, 20),
            {"blackout_days_before": 2, "warning_days_before": 7, "events": [{"date": "2027-01-27", "name": "FOMC"}]},
            {"price": 105000.0, "s1_support": 98000.0, "change_24h_pct": 2.0, "rsi_1d_closed": 67.5, "zscore_50d": 1.4},
            {"value": 69, "delta_1d": 4},
            external_macro={"btc_dominance_pct": 58.2, "stable_dominance_pct": 7.1, "btc_funding_rate_pct": 0.06, "derivatives_crowding": "LONG_CROWDED_EUPHORIA"},
        )
        self.assertTrue(crowded_macro["market_overheated"])
        self.assertEqual(crowded_macro["regime"], "OVERHEATED_BULL_PEAK")

        bad_micro = {
            "symbol": "TEST",
            "trade_eligible": True,
            "eligibility_reject_reasons": [],
            "orderbook": {"spread_bps": 48.0, "bid_depth_2pct_usd": 12000.0},
            "entry_4h": {"intraday_4h_waterfall": True, "ret_12h_pct": -7.2, "rsi_4h": 18.0},
            "tvl_trend": {"organic_tvl_delta_30d_pct": -20.0},
        }
        ms.apply_microstructure_hard_gate(bad_micro)
        self.assertTrue(bad_micro["microstructure_gate_reject"])
        self.assertFalse(bad_micro["trade_eligible"])
        self.assertEqual(len(bad_micro["eligibility_reject_reasons"]), 4)

    def test_auto_paper_daily_registration_and_fee_accounting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            orig_base = ms.BASE_DIR
            ms.BASE_DIR = Path(tmp)
            (Path(tmp) / "reports").mkdir(parents=True, exist_ok=True)
            try:
                wallet = ms.default_paper_wallet()
                wl = {"cooldown_days": 14, "paper_cooldown_days": 5, "positions": []}
                cand = {
                    "coingecko_id": "quant-network",
                    "symbol": "QNT",
                    "binance_symbol": "QNTUSDT",
                    "name": "Quant",
                    "sector_group": "L1_ENTERPRISE_PAY",
                    "price": 100.0,
                    "circ_ratio_pct": 80.5,
                    "posterior_win_prob_pct": 70.0,
                    "max_position_size_pct": 4.0,
                    "confidence_tier": "HIGH_CONVICTION (4/4)",
                    "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
                    "shariah_note": "Pure interoperability utility",
                    "scores": {"total": 76.0},
                    "alg_blended_dca": 93.0,
                    "alg_dca1": [97.5, 100.5],
                    "alg_dca2": [92.5, 96.0],
                    "alg_dca3": [87.0, 91.0],
                    "alg_cut_loss": 82.0,
                    "alg_tp1_price": 115.0,
                    "alg_tp2_price": 135.0,
                    "alg_tp1_exit_pct": 50.0,
                    "entry_4h": {"entry_4h_status": "STABILIZING"},
                    "orderbook": {"spread_bps": 4.5, "bid_depth_2pct_usd": 150000.0},
                }
                alerts: list[str] = []
                cfg = {**ms.DEFAULT_CONFIG, "max_active_paper_positions": 1}
                second_cand = {**cand, "symbol": "NEAR", "coingecko_id": "near", "binance_symbol": "NEARUSDT", "name": "NEAR"}

                added = ms.auto_register_daily_paper_picks(
                    date(2026, 11, 20),
                    [cand, second_cand],
                    wl,
                    wallet,
                    {"QNT": cand, "NEAR": second_cand},
                    {**cfg, "dip_sleeve_max_slots": 2},
                    alerts,
                )
                self.assertEqual(added, 1)
                self.assertEqual(len(wl["positions"]), 1)
                self.assertEqual(wl["positions"][0]["symbol"], "QNT")
                self.assertTrue(wl["positions"][0]["auto_registered"])
                # Budget = 4% of $10k = $400; T1 = 40% = $160; Fee at 12.5 bps = $0.20
                self.assertAlmostEqual(wallet["cash_balance_usd"], 9840.0, places=2)
                self.assertAlmostEqual(wallet["total_fees_paid_usd"], 0.20, places=2)
                summary = ms.summarize_paper_wallet(
                    date(2026, 11, 20),
                    wallet,
                    [{"cost_basis_remaining_usd": 160.0, "unrealized_value_usd": 160.0}],
                )
                self.assertAlmostEqual(summary["total_equity_usd"], 10000.0, places=2)
                self.assertAlmostEqual(summary["net_after_fees_equity_usd"], 9999.80, places=2)
            finally:
                ms.BASE_DIR = orig_base


class TestQuantScienceV7AdvancedEngines(unittest.TestCase):
    def test_wyckoff_sfp_and_poc_capitulation_avwap(self) -> None:
        bars = [
            {
                "open": 101.0,
                "high": 103.0,
                "low": 100.0 + (i % 3) * 0.4,
                "close": 101.5,
                "quote_volume": 1000.0,
            }
            for i in range(35)
        ]
        bars_sfp = bars + [
            {
                "open": 100.4,
                "high": 102.0,
                "low": 95.0,
                "close": 101.2,
                "quote_volume": 2200.0,
            }
        ]
        res = ms.calc_wyckoff_sfp(bars_sfp)
        self.assertTrue(res["wyckoff_sfp_bullish"])
        self.assertEqual(res["sfp_sweep_level"], 100.0)
        self.assertGreaterEqual(res["sfp_wick_ratio"], 1.5)
        self.assertGreaterEqual(res["sfp_vol_ratio"], 1.5)

        bars_no_sfp = bars + [
            {
                "open": 100.8,
                "high": 102.0,
                "low": 100.2,
                "close": 101.2,
                "quote_volume": 2200.0,
            }
        ]
        self.assertFalse(ms.calc_wyckoff_sfp(bars_no_sfp)["wyckoff_sfp_bullish"])

        # Weak/low-volume sweep (wick 1.6x, vol 0.9x) should be filtered out under stricter SFP criteria
        bars_weak_sfp = bars + [
            {
                "open": 100.2,
                "high": 102.0,
                "low": 98.5,
                "close": 101.2,
                "quote_volume": 900.0,
            }
        ]
        self.assertFalse(ms.calc_wyckoff_sfp(bars_weak_sfp)["wyckoff_sfp_bullish"])

        # POC Migration (60D prior ~90 -> recent 30D ~102) + Capitulation AVWAP reclaim
        highs, lows, closes, qvols = [], [], [], []
        for i in range(90):
            if i < 60:
                highs.append(91.0)
                lows.append(89.0)
                closes.append(90.0)
                qvols.append(5000.0)
            elif i == 70:
                highs.append(86.0)
                lows.append(84.0)
                closes.append(85.0)
                qvols.append(50000.0)
            elif i < 89:
                highs.append(103.0)
                lows.append(101.0)
                closes.append(102.0)
                qvols.append(8000.0)
            else:
                highs.append(106.0)
                lows.append(104.0)
                closes.append(105.0)
                qvols.append(9000.0)

        poc = ms.calc_poc_migration_and_avwap_band(highs, lows, closes, qvols)
        self.assertIsNotNone(poc["poc_migration_pct"])
        self.assertGreater(poc["poc_migration_pct"], 2.0)
        self.assertTrue(poc["poc_accumulation_shift"])
        self.assertTrue(poc["avwap_cap_reclaimed"])

    def test_ttm_squeeze_and_kaufman_er(self) -> None:
        up_c = [100.0 + float(i) for i in range(20)]
        up_res = ms.calc_ttm_squeeze_and_kaufman_er(up_c, up_c, up_c)
        self.assertEqual(up_res["kaufman_er_14"], 1.0)

        chop_c = [100.0 + (2.0 if i % 2 else 0.0) for i in range(20)]
        chop_res = ms.calc_ttm_squeeze_and_kaufman_er(chop_c, chop_c, chop_c)
        self.assertLessEqual(chop_res["kaufman_er_14"], 0.15)

        # Squeeze-to-fire: tight BB (< KC) across recent bars, then breakout expansion on final bar
        highs = [100.2] * 44 + [140.5]
        lows = [99.8] * 44 + [139.5]
        closes = [100.0] * 44 + [140.0]
        sqz = ms.calc_ttm_squeeze_and_kaufman_er(highs, lows, closes)
        self.assertFalse(sqz["ttm_squeeze_on"])
        self.assertTrue(sqz["ttm_squeeze_fired_bull"])
        self.assertEqual(sqz["ttm_squeeze_state"], "BULL_FIRE")
        self.assertGreater(sqz["ttm_momentum_slope"], 0.0)

    def test_deflated_sharpe_ratio_and_fdr_multi_trial(self) -> None:
        rets = [0.04, -0.02, 0.03, -0.01, 0.05, -0.02, 0.04, 0.02, 0.03, -0.01]
        dsr_1 = ms.calc_deflated_sharpe_ratio(rets, n_trials=1)
        dsr_28 = ms.calc_deflated_sharpe_ratio(rets, n_trials=28)
        self.assertGreater(dsr_1["bt_trade_sharpe"], 0.0)
        self.assertGreater(dsr_1["bt_trade_sortino"], 0.0)
        self.assertGreater(dsr_1["bt_dsr_prob"], dsr_28["bt_dsr_prob"])

        strong = {
            "symbol": "STRONG",
            "bt_pvalue": 0.005,
            "bt_signals": 8,
            "bt_expectancy_pct": 3.5,
            "bt_regime_stable": True,
            "bt_trade_sharpe": 1.8,
            "bt_skew": 0.1,
            "bt_kurtosis": 3.0,
            "bt_dsr_prob": 0.99,
        }
        weak_dsr = {
            "symbol": "WEAKDSR",
            "bt_pvalue": 0.18,
            "bt_signals": 8,
            "bt_expectancy_pct": 0.6,
            "bt_regime_stable": True,
            "bt_trade_sharpe": 0.12,
            "bt_skew": 0.0,
            "bt_kurtosis": 3.0,
            "bt_dsr_prob": 0.63,
        }
        tail = {
            "symbol": "TAIL",
            "bt_pvalue": 0.70,
            "bt_signals": 6,
            "bt_expectancy_pct": 0.1,
            "bt_regime_stable": True,
            "bt_trade_sharpe": 0.05,
            "bt_skew": 0.0,
            "bt_kurtosis": 3.0,
            "bt_dsr_prob": 0.55,
        }
        prior_weak_dsr = weak_dsr["bt_dsr_prob"]
        ms.apply_benjamini_hochberg_fdr([strong, weak_dsr, tail])
        self.assertTrue(strong["bt_stat_significant"])
        self.assertLess(weak_dsr["bt_dsr_prob"], prior_weak_dsr)
        self.assertFalse(weak_dsr["bt_stat_significant"])

    def test_crypto_3factor_alpha_ols(self) -> None:
        t_len = 50
        btc_r = [0.025 * math.sin(t * 0.41) + 0.008 * math.cos(t * 0.23) for t in range(t_len)]
        l1_wave = [0.018 * math.sin(t * 0.87) for t in range(t_len)]
        defi_wave = [-0.016 * math.cos(t * 0.63) for t in range(t_len)]

        def _mk(sym: str, sec: str, alpha_d: float, b_mkt: float, b_sec: float, phase: float, bench: bool = False) -> dict[str, Any]:
            sec_sig = l1_wave if sec == "L1_SMART_CONTRACTS" else defi_wave
            rets = (
                btc_r
                if bench
                else [
                    alpha_d
                    + b_mkt * btc_r[t]
                    + b_sec * sec_sig[t]
                    + 0.002 * math.sin(t * 1.7 + phase)
                    for t in range(t_len)
                ]
            )
            return {
                "symbol": sym,
                "sector_group": sec,
                "benchmark": bench,
                "_log_returns_60d": rets,
            }

        assets = [
            _mk("BTC", "CORE_L1_BENCHMARK", 0.0, 1.0, 0.0, 0.0, bench=True),
            _mk("ALT_POS", "L1_SMART_CONTRACTS", 0.008, 1.05, 0.8, 0.2),
            _mk("ALT_NEG", "L1_SMART_CONTRACTS", -0.008, 0.95, 0.6, 1.1),
            _mk("L1_PEER1", "L1_SMART_CONTRACTS", 0.001, 1.0, 1.0, 2.3),
            _mk("L1_PEER2", "L1_SMART_CONTRACTS", -0.001, 1.0, 1.0, 3.4),
            _mk("DEFI_A", "DEFI_DEX_ORACLE", 0.0, 0.9, 1.0, 4.1),
            _mk("DEFI_B", "DEFI_DEX_ORACLE", 0.0, 1.1, 1.0, 5.2),
        ]
        ms.apply_crypto_3factor_alpha(assets)
        pos = next(a for a in assets if a["symbol"] == "ALT_POS")
        neg = next(a for a in assets if a["symbol"] == "ALT_NEG")
        self.assertGreater(pos["ff3_alpha_annual_pct"], 50.0)
        self.assertTrue(pos["ff3_pure_alpha_positive"])
        self.assertLess(neg["ff3_alpha_annual_pct"], -50.0)
        self.assertGreaterEqual(pos["ff3_r2"], 0.0)
        self.assertLessEqual(pos["ff3_r2"], 1.0)

    def test_left_tail_corr_and_mahalanobis_turbulence(self) -> None:
        btc_r, active_r, cand_r, eth_r = [], [], [], []
        for t in range(60):
            if t % 5 == 0:
                crash = -0.06 - 0.002 * (t // 5)
                btc_r.append(crash)
                active_r.append(crash * 1.3)
                cand_r.append(crash * 1.4)
                eth_r.append(crash * 1.1)
            else:
                btc_r.append(0.006 * math.sin(t * 0.7))
                osc = 0.025 if (t % 2 == 0) else -0.025
                active_r.append(osc + 0.002 * math.cos(t * 0.5))
                cand_r.append(-osc + 0.002 * math.sin(t * 0.3))
                eth_r.append(0.005 * math.cos(t * 0.9))

        pearson_full = ms.calc_pearson_corr(cand_r, active_r)
        tail_c = ms.calc_left_tail_corr(cand_r, active_r, btc_rets=btc_r)
        self.assertIsNotNone(pearson_full)
        self.assertLess(pearson_full, 0.85)
        self.assertIsNotNone(tail_c)
        self.assertGreaterEqual(tail_c, 0.85)

        def _base_asset(sym: str, rets: list[float], cap: float) -> dict[str, Any]:
            return {
                "symbol": sym,
                "market_cap": cap,
                "sector_group": "L1_SMART_CONTRACTS",
                "scores": {"total": 70.0, "technical": 25.0, "tokenomics": 20.0, "onchain": 15.0, "liquidity": 10.0},
                "max_position_size_pct": 10.0,
                "_log_returns_60d": list(rets),
                "mc_cvar_95_pct": -15.0,
            }

        wl = {
            "positions": [
                {
                    "symbol": "SOL",
                    "status": "PAPER_TRACKED",
                    "sim_alloc_pct": 5.0,
                }
            ]
        }
        assets_tail = [
            _base_asset("BTC", btc_r, 1e12),
            _base_asset("SOL", active_r, 8e10),
            _base_asset("AVAX", cand_r, 2e10),
        ]
        cfg_no_turb = {**ms.DEFAULT_CONFIG, "turbulence_percentile_threshold": 101.0}
        ms.apply_portfolio_correlation_and_heat(assets_tail, wl, config=cfg_no_turb)
        cand_obj = next(a for a in assets_tail if a["symbol"] == "AVAX")
        self.assertFalse(cand_obj["high_corr_penalty"])
        self.assertTrue(cand_obj["high_tail_corr_penalty"])
        self.assertEqual(cand_obj["scores"]["total"], 68.5)
        self.assertEqual(cand_obj["max_position_size_pct"], 8.0)

        # Multivariate Mahalanobis Turbulence shock test on calm baseline + severe dispersion spike on day 49
        r_btc = [0.004 * math.sin(t * 0.5) for t in range(49)] + [-0.18]
        r_eth = [0.004 * math.cos(t * 0.7) for t in range(49)] + [0.16]
        r_sol = [0.005 * math.sin(t * 1.1) for t in range(49)] + [-0.22]
        r_avax = [0.005 * math.cos(t * 1.3) for t in range(49)] + [0.20]
        assets_turb = [
            _base_asset("BTC", r_btc, 1e12),
            _base_asset("ETH", r_eth, 4e11),
            _base_asset("SOL", r_sol, 8e10),
            _base_asset("AVAX", r_avax, 2e10),
        ]
        turb = ms.calc_mahalanobis_turbulence(assets_turb, threshold_pct=92.0)
        self.assertGreater(turb["turbulence_index"], 2.2)
        self.assertGreaterEqual(turb["turbulence_percentile"], 92.0)
        self.assertTrue(turb["turbulence_shock"])

        heat_turb = ms.apply_portfolio_correlation_and_heat(
            assets_turb, {"positions": []}, config={**ms.DEFAULT_CONFIG, "turbulence_alloc_multiplier": 0.70}
        )
        self.assertTrue(heat_turb["turbulence_shock"])
        cand_turb = next(a for a in assets_turb if a["symbol"] == "ETH")
        self.assertTrue(cand_turb["turbulence_haircut_applied"])
        self.assertEqual(cand_turb["max_position_size_pct"], 7.0)

    def test_dynamic_ou_hold_days_and_spearman_rank_ic_adaptive_weights(self) -> None:
        base_asset = {
            "price": 100.0,
            "dca_spacing_multiplier": 1.0,
            "atr_macro_sl": 82.0,
            "atr_14": 4.0,
            "hurst_100d": 0.45,
            "vol_clustering_ratio": 1.0,
            "posterior_win_prob_pct": 58.0,
            "bt_positive_edge": True,
        }
        p_mid = ms.calc_algorithmic_execution_plan({**base_asset, "coint_stationary": True, "ou_half_life_days": 4.5})
        p_min = ms.calc_algorithmic_execution_plan({**base_asset, "coint_stationary": True, "ou_half_life_days": 2.0})
        p_def = ms.calc_algorithmic_execution_plan({**base_asset, "ou_half_life_days": None})
        self.assertEqual(p_mid["alg_max_hold_days"], 14)
        self.assertEqual(p_min["alg_max_hold_days"], 10)
        self.assertEqual(p_def["alg_max_hold_days"], 25)

        today = date(2026, 11, 20)
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "scans_history.jsonl"
            syms = [f"COIN{i}" for i in range(8)]
            lines_clean = []
            for idx in range(19):
                snap_dt = today - ms.timedelta(days=38 - idx)
                snap_scores = {}
                for rank_i, sym in enumerate(syms):
                    base_p = 100.0 * ((1.0 + 0.005 * (rank_i + 1)) ** idx)
                    snap_scores[sym] = {
                        "price": round(base_p, 4),
                        "total": float(20 + rank_i * 7),
                        "technical": float(6 + rank_i * 3.5),
                        "tokenomics": 15.0 + float(rank_i % 3),
                        "onchain": 12.0 + float((rank_i + 1) % 3),
                        "liquidity": float(14.0 - rank_i),
                    }
                lines_clean.append(ms.json.dumps({"date": snap_dt.isoformat(), "asset_scores": snap_scores}))
            hist_path.write_text("\n".join(lines_clean) + "\n", encoding="utf-8")

            live_assets = {
                sym: {"price": 100.0 * ((1.0 + 0.005 * (i + 1)) ** 25)}
                for i, sym in enumerate(syms)
            }
            ic_res = ms.calc_spearman_rank_ic_and_weights(today, live_assets, history_path=hist_path)
            self.assertGreaterEqual(ic_res["snapshots_evaluated"], 10)
            self.assertGreater(ic_res["pillar_rank_ics"]["technical"], 0.0)
            self.assertLess(ic_res["pillar_rank_ics"]["liquidity"], 0.0)
            self.assertGreater(ic_res["pillar_weights"]["technical"], ic_res["pillar_weights"]["liquidity"])

            mock_score_asset = {
                "price": 100.0,
                "rsi_1d_closed": 34.0,
                "rsi_1w": 42.0,
                "s1_support": 98.0,
                "high_52w": 150.0,
                "circ_ratio_pct": 80.0,
                "max_supply": 1_000_000,
                "market_cap": 1_000_000_000,
                "fdv": 1_100_000_000,
                "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
                "defillama_tvl": 50_000_000,
                "fees_30d": 1_000_000,
                "fees_7d": 300_000,
                "volume_24h": 40_000_000,
                "hvn_price": 99.0,
            }
            sc_base = ms.compute_scores(mock_score_asset)
            sc_ic = ms.compute_scores(mock_score_asset, pillar_weights=ic_res["pillar_weights"])
            self.assertNotEqual(sc_base["total"], sc_ic["total"])

    def test_bootstrap_discovery_triggers_on_empty_universe_and_zero_reset(self) -> None:
        today_normal = date(2026, 11, 20)
        today_first = date(2026, 12, 1)
        cfg = {**ms.DEFAULT_CONFIG, "run_monthly_discovery_on_day": 1}

        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            h_path = tpath / "scans_history.jsonl"
            j_path = tpath / "trade_journal.jsonl"
            d_path = tpath / "discovery_latest.json"

            # 1. Empty universe & benchmark-only universe always trigger
            ok1, r1 = ms.needs_bootstrap_discovery(
                today_normal, {"positions": [{"symbol": "TRX"}]}, cfg, universe=[], history_path=h_path, journal_path=j_path, discovery_path=d_path
            )
            self.assertTrue(ok1)
            self.assertIn("UNIVERSE kosong", r1)

            ok2, _ = ms.needs_bootstrap_discovery(
                today_normal,
                {"positions": [{"symbol": "TRX"}]},
                cfg,
                universe=[{"symbol": "BTC", "benchmark": True}],
                history_path=h_path,
                journal_path=j_path,
                discovery_path=d_path,
            )
            self.assertTrue(ok2)

            # 2. Full 0-reset (watchlist, scans_history, trade_journal all empty) triggers even if discovery_latest & UNIVERSE exist
            d_path.write_text(ms.json.dumps({"generated_at": "2026-11-19T08:00:00+03:00"}), encoding="utf-8")
            ok3, r3 = ms.needs_bootstrap_discovery(
                today_normal, {"positions": []}, cfg, history_path=h_path, journal_path=j_path, discovery_path=d_path
            )
            self.assertTrue(ok3)
            self.assertIn("Reset total dari 0", r3)

            # 3. Normal day with existing history & discovery snapshot does NOT trigger
            h_path.write_text(ms.json.dumps({"date": "2026-11-19"}) + "\n", encoding="utf-8")
            ok4, _ = ms.needs_bootstrap_discovery(
                today_normal, {"positions": []}, cfg, history_path=h_path, journal_path=j_path, discovery_path=d_path
            )
            self.assertFalse(ok4)

            # 4. Day 1 monthly schedule triggers when not yet run on Day 1
            ok5, r5 = ms.needs_bootstrap_discovery(
                today_first, {"positions": []}, cfg, history_path=h_path, journal_path=j_path, discovery_path=d_path
            )
            self.assertTrue(ok5)
            self.assertIn("bulanan", r5.lower())

    def test_telegram_html_formatter_virtual_allocation_and_floating_pnl(self) -> None:
        audited_pos = [
            {
                "symbol": "TRX",
                "name": "TRON",
                "ownership": "PAPER_TRACKED",
                "status": "PAPER_TRACKED",
                "tranches_filled": [1],
                "days_since_added": 2,
                "max_hold_days": 16,
                "sim_alloc_pct": 25.0,
                "invested_usd": 1000.0,
                "cost_basis_remaining_usd": 1000.0,
                "unrealized_value_usd": 1125.0,
                "unrealized_pnl_usd": 125.0,
                "floating_pnl_pct": 12.5,
                "avg_entry_price": 0.30,
                "live_price": 0.3375,
                "cut_loss": 0.26,
                "tp1": 0.36,
                "tp2": 0.42,
            },
            {
                "symbol": "NEAR",
                "name": "NEAR Protocol",
                "ownership": "PAPER_TRACKED",
                "status": "PAPER_TRACKED",
                "tranches_filled": [1],
                "days_since_added": 1,
                "max_hold_days": 20,
                "sim_alloc_pct": 15.0,
                "invested_usd": 600.0,
                "cost_basis_remaining_usd": 600.0,
                "unrealized_value_usd": 540.0,
                "unrealized_pnl_usd": -60.0,
                "floating_pnl_pct": -10.0,
                "avg_entry_price": 4.00,
                "live_price": 3.60,
                "cut_loss": 3.20,
                "tp1": 4.80,
                "tp2": 5.50,
            },
        ]
        paper_sum = {
            "initial_balance_usd": 10000.0,
            "cash_balance_usd": 8400.0,
            "invested_cost_basis_usd": 1600.0,
            "unrealized_value_usd": 1665.0,
            "unrealized_pnl_usd": 65.0,
            "total_equity_usd": 10065.0,
            "total_roi_pct": 0.65,
            "net_after_fees_equity_usd": 10063.0,
            "net_after_fees_roi_pct": 0.63,
            "total_fees_paid_usd": 2.0,
            "net_realized_pnl_usd": 0.0,
            "daily_pnl_delta_usd": 18.45,
            "daily_pnl_delta_pct": 0.18,
            "cycle_pnl_delta_usd": -4.20,
            "cycle_pnl_delta_pct": -0.04,
        }
        stand_aside = {"active": True, "reason": "BTC < S1 & spread < 35 bps"}
        tg_html, plain = ms._format_telegram_html(
            "2026-11-20T19:30:00+03:00",
            {"regime": "EXTREME_RISK_OFF", "btc_above_ema50": False},
            stand_aside,
            [],
            ["[STATE TRANSITION - TRX] TP1 tercapai <html & escape>"],
            paper_sum,
            audited_positions=audited_pos,
            portfolio_heat={"current_heat_pct": 1.85, "max_heat_pct": 10.0, "isolated_sleeve_heat": True, "dip_heat_pct": 1.85, "dip_max_heat_pct": 3.0},
            fng={"value": 12, "classification": "Extreme Fear"},
            btc={"price": 59630.0, "change_24h_pct": -5.4, "rsi_1d_closed": 20.4, "zscore_50d": -2.6},
            ic_audit={"snapshots_evaluated": 3, "min_required_snapshots": 10},
            ranked_pool=[{"symbol": "RENDER", "price": 5.0, "scores": {"total": 82.2}, "posterior_win_prob_pct": 66.9, "ff3_alpha_annual_pct": 42.1, "eligibility_reject_reasons": ["Extreme Risk-Off BTC aktif"]}],
            discovery_status={"triggered": True, "reason": "Reset dari 0", "top_candidates": [{"symbol": "KAS"}]},
        )
        self.assertIn("BRIEF HARIAN", tg_html)
        self.assertIn("<b>Ekuitas Net Live:</b> <b>$10,063.00</b>", tg_html)
        self.assertIn("+$18.45", tg_html)
        self.assertIn("-$4.20", tg_html)
        self.assertIn("<b>Cash:</b> $8,400.00", tg_html)
        self.assertIn("Modal $1,600.00 → Kini <b>$1,665.00</b> (🟢 <b>+$65.00</b> / <code>+4.06%</code>)", tg_html)
        self.assertIn("KEPUTUSAN TRADE HARIAN: TAHAN KAS (STAND ASIDE)", tg_html)
        self.assertIn("BTC &lt; S1 &amp; spread &lt; 35 bps", tg_html)
        self.assertIn("Pantauan Terdekat:", tg_html)
        self.assertIn("<b>RENDER</b>", tg_html)
        self.assertIn("Modal $1,000.00 → <b>$1,125.00</b> (<b>+$125.00</b> / <b>+12.50%</b>)", tg_html)
        self.assertIn("Modal $600.00 → <b>$540.00</b> (<b>-$60.00</b> / <b>-10.00%</b>)", tg_html)
        self.assertLessEqual(len(tg_html), 3800)

        # Actionable Dual-Engine BUY decision + Intraday 3H Monitor mode + Wallet Delta PnL calculation
        buy_html, _ = ms._format_telegram_html(
            "2026-11-21T07:05:00+03:00",
            {"regime": "NORMAL_SPOT_SCAN", "btc_above_ema50": True},
            {"active": False},
            [{"symbol": "LINK", "price": 14.5, "max_position_size_pct": 6.0, "alg_cut_loss": 12.8, "alg_tp1_price": 17.2, "alg_tp2_price": 19.8, "conviction_index": 71.2, "scores": {"total": 77.5}, "posterior_win_prob_pct": 64.0}],
            [],
            paper_sum,
            audited_positions=[],
            trend_top3=[{"symbol": "SOL", "price": 148.0, "chandelier_stop_price": 131.5, "donchian_breakout_pct": 2.85, "cmf_20d": 0.19}],
        )
        self.assertIn("KEPUTUSAN TRADE HARIAN: SINYAL ENTRY LOLOS GATE", buy_html)
        self.assertIn("[TREND BREAKOUT]", buy_html)
        self.assertIn("<b>SOL</b>", buy_html)
        self.assertIn("[DIP REVERSION]", buy_html)
        self.assertIn("<b>LINK</b>", buy_html)

        mon_html, _ = ms._format_telegram_html(
            "2026-11-21T10:05:00+03:00",
            {"regime": "INTRADAY_POSITION_MONITOR"},
            {"active": False},
            [],
            [],
            paper_sum,
            audited_positions=audited_pos,
        )
        self.assertIn("MONITOR POSISI SPOT (3H)", mon_html)
        self.assertNotIn("KEPUTUSAN TRADE HARIAN", mon_html)

        w_delta = {
            "initial_balance_usd": 10000.0,
            "cash_balance_usd": 9000.0,
            "total_fees_paid_usd": 1.25,
            "last_notified_net_equity_usd": 10010.0,
            "equity_curve": [{"date": "2026-11-20", "equity_usd": 9980.0, "roi_pct": -0.2}],
        }
        s_delta = ms.summarize_paper_wallet(
            date(2026, 11, 21),
            w_delta,
            [{"cost_basis_remaining_usd": 1000.0, "unrealized_value_usd": 1035.50}],
        )
        # Net equity = 9000 + 1035.50 - 1.25 = 10034.25; prev_day_net = 9980 - 1.25 = 9978.75 -> daily delta = +55.50; cycle delta = +24.25
        self.assertAlmostEqual(s_delta["net_after_fees_equity_usd"], 10034.25, places=2)
        self.assertAlmostEqual(s_delta["daily_pnl_delta_usd"], 55.50, places=2)
        self.assertAlmostEqual(s_delta["cycle_pnl_delta_usd"], 24.25, places=2)

        # Empty portfolio renders cleanly without active positions
        empty_html, _ = ms._format_telegram_html(
            "2026-11-20T19:30:00+03:00",
            {"regime": "NORMAL_SPOT_SCAN"},
            {"active": False},
            [],
            [],
            {"initial_balance_usd": 10000.0, "cash_balance_usd": 10000.0, "invested_cost_basis_usd": 0.0},
            audited_positions=[],
        )
        self.assertIn("<b>Cash:</b> $10,000.00", empty_html)
        self.assertIn("Modal $0.00 → Kini <b>$0.00</b>", empty_html)
        self.assertIn("Belum ada aset aktif", empty_html)

        # HTML escaping works for symbol strings
        esc_html, _ = ms._format_telegram_html(
            "2026-11-20T19:30:00+03:00",
            {"regime": "NORMAL_SPOT_SCAN"},
            {"active": False},
            [],
            [],
            paper_sum,
            audited_positions=[{"symbol": "A<B>", "status": "PAPER_TRACKED", "cost_basis_remaining_usd": 100.0, "unrealized_pnl_usd": -5.0}],
        )
        self.assertIn("A&lt;B&gt;", esc_html)

        captured_payloads: list[dict[str, Any]] = []
        orig_urlopen = ms.urllib.request.urlopen

        class _DummyResp:
            def __enter__(self) -> "_DummyResp":
                return self

            def __exit__(self, *args: Any) -> None:
                return None

        def _fake_urlopen(req: Any, timeout: int = 8) -> _DummyResp:
            captured_payloads.append(ms.json.loads(req.data.decode("utf-8")))
            return _DummyResp()

        ms.urllib.request.urlopen = _fake_urlopen
        try:
            ms.dispatch_notifications(
                {"notifications": {"enabled": True, "telegram_bot_token": "tok", "telegram_chat_id": "123"}},
                "2026-11-20T19:30:00+03:00",
                {"regime": "EXTREME_RISK_OFF"},
                stand_aside,
                [],
                ["[BOOTSTRAP DISCOVERY TRIGGERED] test"],
                paper_sum,
                [],
                audited_positions=audited_pos,
            )
            self.assertEqual(len(captured_payloads), 1)
            self.assertEqual(captured_payloads[0]["parse_mode"], "HTML")
            self.assertIn("+0.63%", captured_payloads[0]["text"])
            self.assertIn("+12.50%", captured_payloads[0]["text"])
        finally:
            ms.urllib.request.urlopen = orig_urlopen

    def test_decision_audit_and_empty_universe_resilience(self) -> None:
        self.assertEqual(ms.fetch_coingecko_markets([], {}, []), {})

        mock_cand = {
            "symbol": "QNT",
            "name": "Quant",
            "price": 100.0,
            "scores": {"total": 79.5, "technical": 26.0, "tokenomics": 22.0, "onchain": 19.0, "liquidity": 12.5},
            "confidence_tier": "HIGH_CONVICTION (4/4)",
            "posterior_win_prob_pct": 76.3,
            "rsi_1d_closed": 36.1,
            "zscore_50d": -1.8,
            "hurst_100d": 0.44,
            "wyckoff_sfp_bullish": True,
            "ttm_squeeze_state": "BULL_FIRE",
            "ttm_squeeze_fired_bull": True,
            "kaufman_er_14": 0.45,
            "poc_migration_pct": 3.5,
            "poc_accumulation_shift": True,
            "avwap_cap_reclaimed": True,
            "bt_signals": 12,
            "bt_expectancy_pct": 6.2,
            "bt_bull_ev_pct": 7.1,
            "bt_bear_ev_pct": 4.2,
            "bt_trade_sharpe": 1.1,
            "bt_dsr_prob": 0.88,
            "bt_avg_hold_days": 9.5,
            "bt_pvalue": 0.01,
            "bt_fdr_pvalue": 0.03,
            "bt_regime_stable": True,
            "bt_stat_significant": True,
            "ff3_alpha_annual_pct": 55.0,
            "ff3_r2": 0.42,
            "ff3_pure_alpha_positive": True,
            "peer_spread_zscore": -1.6,
            "ou_half_life_days": 5.0,
            "alg_max_hold_days": 15,
            "mc_cvar_95_pct": -22.0,
            "kelly_quarter_pct": 4.0,
            "max_tail_corr_with_active": 0.42,
            "coint_stationary": True,
            "consensus_count": 4,
            "bullish_divergence": True,
            "cvd_absorption": True,
            "trade_eligible": False,
            "eligibility_reject_reasons": ["Extreme Risk-Off BTC aktif"],
        }
        macro = {
            "regime": "EXTREME_RISK_OFF",
            "verdict_rule": "WATCHLIST ONLY",
            "btc_risk_off": True,
            "market_overheated": False,
            "macro_blackout": False,
            "btc_notes": ["BTC < S1"],
            "upcoming_events": [],
        }
        heat = {
            "current_heat_pct": 0.0,
            "max_heat_pct": 6.0,
            "remaining_heat_pct": 6.0,
            "turbulence_index": 0.25,
            "turbulence_percentile": 20.0,
            "turbulence_shock": False,
            "circuit_breaker_active": False,
            "systemic_absorption_r2": 0.55,
            "portfolio_cvar_95_pct": -12.0,
        }
        ic = {"status": "COLLECTING_HISTORY (<10 matured)", "snapshots_evaluated": 1, "min_required_snapshots": 10, "mean_total_rank_ic": None, "pillar_weights": {"technical": 1.0, "tokenomics": 1.0, "onchain": 1.0, "liquidity": 1.0}}
        stand = {"active": True, "reason": "Extreme Risk-Off BTC", "non_cooldown_count": 1, "rejected_preview": [{"symbol": "QNT", "score": 79.5, "posterior_win_prob_pct": 76.3, "reasons": ["Extreme Risk-Off BTC aktif"]}]}
        disc = {"triggered": True, "status": "OK", "reason": "Reset total dari 0 terdeteksi", "evaluated_count": 12, "top_candidates": [{"symbol": "KAS", "name": "Kaspa", "rank": 40, "score": 81.0, "bt_expectancy_pct": 4.2, "bt_signals": 10, "bt_pvalue": 0.05}]}

        audit = ms.build_decision_audit([mock_cand], [mock_cand], [], [], set(), macro, heat, ic, stand, discovery_status=disc)
        self.assertEqual(audit["verdict"], "NO_TRADE / STAY_IN_CASH")
        self.assertEqual(audit["signal_counts"]["wyckoff_sfp"], 1)
        self.assertEqual(audit["signal_counts"]["dsr_ge_75"], 1)
        self.assertEqual(audit["eligibility_funnel"]["reject_reasons_breakdown"]["Extreme Risk-Off BTC aktif"], 1)

        with tempfile.TemporaryDirectory() as tmp:
            orig_dash = ms.DASHBOARD_PATH
            dash_file = Path(tmp) / "DASHBOARD.md"
            ms.DASHBOARD_PATH = dash_file
            try:
                ms.write_dashboard(
                    "2026-11-20T19:30:00+03:00",
                    {"value": 12, "classification": "Extreme Fear", "delta_1d": 2},
                    macro,
                    None,
                    None,
                    [],
                    {"total_count": 0, "win_rate_pct": None, "brier_score": None},
                    heat,
                    ["[BOOTSTRAP DISCOVERY TRIGGERED] test"],
                    [],
                    [],
                    paper_summary=None,
                    stand_aside_info=stand,
                    calibration_info=None,
                    ic_audit=ic,
                    decision_audit=audit,
                    ranked_pool=[mock_cand],
                    discovery_status=disc,
                )
                txt = dash_file.read_text(encoding="utf-8")
                self.assertIn("Alur Pengambilan Keputusan", txt)
                self.assertIn("Monthly Discovery Radar Terpicu Otomatis", txt)
                self.assertIn("KAS", txt)
                self.assertIn("QNT", txt)
                self.assertIn("FF3 `55.0%/yr`", txt)
            finally:
                ms.DASHBOARD_PATH = orig_dash

    def test_intraday_low_dca_limit_fill_and_day0_guard(self) -> None:
        today = date(2026, 11, 21)
        wallet = ms.default_paper_wallet()
        pos = {
            "id": "2026-11-21-SOL",
            "symbol": "SOL",
            "dca_tranche_2": [128.0, 132.0],
            "dca_tranche_3": [118.0, 122.0],
            "cut_loss": 110.0,
            "sim_budget_usd": 1000.0,
            "tranches_filled": [1],
            "invested_usd": 400.0,
            "cost_basis_remaining_usd": 400.0,
            "total_qty_bought": round(400.0 / 140.0, 6),
            "remaining_qty": round(400.0 / 140.0, 6),
            "avg_entry_price": 140.0,
        }
        alerts: list[str] = []

        # Day-0 must ignore pre-entry intraday low
        did_day0 = ms._maybe_fill_paper_dca(
            today, pos, 140.0, wallet, alerts, intraday_low=129.0, age_days=0
        )
        self.assertFalse(did_day0)
        self.assertEqual(pos["tranches_filled"], [1])

        # Day-1+ intraday wick into DCA2 zone (> cut_loss) must fill limit order cleanly
        did_day1 = ms._maybe_fill_paper_dca(
            today, pos, 136.0, wallet, alerts, intraday_low=129.5, age_days=1
        )
        self.assertTrue(did_day1)
        self.assertEqual(pos["tranches_filled"], [1, 2])
        self.assertLess(pos["avg_entry_price"], 140.0)
        self.assertTrue(any("intraday-limit" in a for a in alerts))

        # Orderbook slippage estimator and trade logging fields
        sbps = ms.calc_orderbook_slippage_bps(1000.0, {"spread_bps": 10.0, "ask_depth_2pct_usd": 25000.0}, True)
        self.assertGreater(sbps, 5.0)
        ms._log_paper_trade(
            wallet, "TEST:SLIP", today.isoformat(), "SOL", "BUY_TRANCHE_1", 140.0, 2.0, 280.0, slippage_bps=sbps
        )
        self.assertGreater(wallet["total_slippage_usd"], 0.0)
        self.assertIn("slippage_bps", wallet["trade_history"][-1])

    def test_macro_recovery_signal_and_universe_drift_audit(self) -> None:
        far_cal = {"blackout_days_before": 2, "warning_days_before": 7, "events": [{"date": "2027-01-15", "name": "CPI"}]}
        healthy_btc = {
            "price": 72000.0,
            "s1_support": 69000.0,
            "change_24h_pct": 2.4,
            "rsi_1d_closed": 52.0,
            "zscore_50d": 0.4,
        }
        st_rec = ms.evaluate_macro_regime(
            date(2026, 11, 21),
            far_cal,
            healthy_btc,
            {"value": 42, "delta_1d": 5},
            external_macro={"derivatives_crowding": "NEUTRAL_FUNDING"},
            prev_regime="EXTREME_RISK_OFF",
        )
        self.assertEqual(st_rec["regime"], "NORMAL_SPOT_SCAN")
        self.assertTrue(st_rec["macro_recovery_signal"])
        self.assertIn("EXTREME_RISK_OFF -> NORMAL_SPOT_SCAN", st_rec["macro_recovery_note"])

        st_same = ms.evaluate_macro_regime(
            date(2026, 11, 21),
            far_cal,
            healthy_btc,
            {"value": 42, "delta_1d": 5},
            prev_regime="NORMAL_SPOT_SCAN",
        )
        self.assertFalse(st_same["macro_recovery_signal"])

        sample_univ = [
            {"symbol": "BTC", "name": "Bitcoin", "coingecko_id": "bitcoin", "benchmark": True},
            {"symbol": "SOL", "name": "Solana", "coingecko_id": "solana", "benchmark": False},
            {"symbol": "ATOM", "name": "Cosmos", "coingecko_id": "cosmos", "benchmark": False},
            {"symbol": "FIL", "name": "Filecoin", "coingecko_id": "filecoin", "benchmark": False},
        ]
        top100 = [
            {"symbol": "SOL", "id": "solana", "market_cap_rank": 7},
            {"symbol": "ATOM", "id": "cosmos", "market_cap_rank": 88},
        ]
        drift = ms.audit_universe_drift(
            top100,
            universe=sample_univ,
            top_candidates=[{"symbol": "KAS", "name": "Kaspa", "market_cap_rank": 45, "discovery_score": 82.0}],
        )
        self.assertEqual([d["symbol"] for d in drift["dropped_from_top100"]], ["FIL"])
        self.assertEqual([w["symbol"] for w in drift["weak_rank_warning"]], ["ATOM"])
        self.assertEqual(drift["replacement_candidates"][0]["symbol"], "KAS")

    def test_smart_bootstrap_discovery_guard_and_telegram_chunking(self) -> None:
        today = date(2026, 11, 21)
        cfg = {**ms.DEFAULT_CONFIG, "run_monthly_discovery_on_day": 1}
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            h_path = tpath / "scans_history.jsonl"
            j_path = tpath / "trade_journal.jsonl"
            d_path = tpath / "discovery_latest.json"

            # Fresh same-day populated discovery file must protect UNIVERSE from being overwritten to 0
            d_path.write_text(
                ms.json.dumps({"generated_at": "2026-11-21T08:05:00+03:00", "evaluated_count": 27}),
                encoding="utf-8",
            )
            ok_guard, _ = ms.needs_bootstrap_discovery(
                today,
                {"positions": []},
                cfg,
                universe=[{"symbol": "BTC", "benchmark": True}, {"symbol": "SOL", "benchmark": False}],
                history_path=h_path,
                journal_path=j_path,
                discovery_path=d_path,
            )
            self.assertFalse(ok_guard)

        # Telegram HTML chunking splits cleanly without overflowing 3800 chars
        long_msg = "\n".join(f"• Row {i:03d}: <b>SOL</b> alokasi virtual $2,000.00 floating +$125.50" for i in range(130))
        chunks = ms._split_telegram_chunks(long_msg, max_len=1500)
        self.assertGreaterEqual(len(chunks), 3)
        self.assertTrue(all(len(ch) <= 1500 for ch in chunks))
        self.assertTrue(chunks[0].startswith("<b>[Part 1/"))

    def test_portfolio_walk_forward_backtest_and_position_monitor(self) -> None:
        # Build synthetic 140-bar dataset with a dip/bounce cycle to exercise portfolio backtest mechanics
        def _mk_bars(base_px: float, phase: float) -> list[dict[str, float]]:
            bars: list[dict[str, float]] = []
            for i in range(140):
                cyc = math.sin((i + phase) / 7.5) * 0.14
                drift = 1.0 + (i * 0.0012)
                c = base_px * drift * (1.0 + cyc)
                bars.append(
                    {
                        "open": round(c * 1.005, 4),
                        "high": round(c * 1.035, 4),
                        "low": round(c * 0.965, 4),
                        "close": round(c, 4),
                    }
                )
            return bars

        klines = {
            "BTC": _mk_bars(60000.0, 0.0),
            "SOL": _mk_bars(120.0, 1.0),
            "AVAX": _mk_bars(25.0, 2.5),
            "LINK": _mk_bars(15.0, 4.0),
        }
        bt = ms.run_portfolio_walk_forward_backtest(klines, config={**ms.DEFAULT_CONFIG, "dip_sleeve_max_slots": 2}, initial_capital=10000.0)
        self.assertGreaterEqual(bt["bars_simulated"], 70)
        self.assertGreater(bt["total_trades"], 0)
        self.assertGreater(bt["final_equity_usd"], 0.0)

        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            orig_wl, orig_pw = ms.WATCHLIST_PATH, ms.PAPER_WALLET_PATH
            try:
                ms.WATCHLIST_PATH = tpath / "watchlist_state.json"
                ms.PAPER_WALLET_PATH = tpath / "paper_wallet.json"
                ms.save_json(ms.WATCHLIST_PATH, {"positions": []})
                ms.save_json(ms.PAPER_WALLET_PATH, ms.default_paper_wallet())
                mon = ms.run_position_monitor(dry_run=True)
                self.assertEqual(mon["active_positions"], 0)
                self.assertFalse(mon["state_changed"])
            finally:
                ms.WATCHLIST_PATH, ms.PAPER_WALLET_PATH = orig_wl, orig_pw

    def test_tactical_swing_sl_floor_and_negative_ev_eligibility_gate(self) -> None:
        # 52W-low atr_macro_sl ($47) must be bounded to a realistic swing SL rather than -64%
        plan = ms.calc_algorithmic_execution_plan(
            {
                "price": 130.0,
                "atr_14": 10.0,
                "atr_macro_sl": 47.0,
                "dca_spacing_multiplier": 1.0,
                "hurst_100d": 0.50,
                "vol_clustering_ratio": 1.0,
                "posterior_win_prob_pct": 65.0,
            }
        )
        sl_dist_pct = (130.0 - plan["alg_cut_loss"]) / 130.0 * 100.0
        self.assertLessEqual(sl_dist_pct, 25.0)
        self.assertGreaterEqual(plan["alg_cut_loss"], 98.0)

        # Asset with negative historical EV (>=6 signals) must be blocked by eligibility gate
        neg_ev_asset = {
            "rsi_1d_closed": 35.0,
            "zscore_50d": -1.7,
            "structure": "Pullback into Support",
            "falling_knife_risk": False,
            "consensus_count": 3,
            "posterior_win_prob_pct": 56.0,
            "bt_signals": 12,
            "bt_expectancy_pct": -1.2,
            "max_position_size_pct": 8.0,
            "sector_cap_exceeded": False,
            "microstructure_gate_reject": False,
        }
        elig = ms.evaluate_trade_eligibility(
            neg_ev_asset, {"macro_blackout": False, "btc_risk_off": False, "market_overheated": False}
        )
        self.assertFalse(elig["trade_eligible"])
        self.assertTrue(any("Expectancy historis negatif" in r for r in elig["eligibility_reject_reasons"]))

    def test_true_quarter_kelly_real_dollar_heat_and_fair_onchain_floor(self) -> None:
        rets = [0.02 if i % 2 == 0 else -0.025 for i in range(80)]
        asset = {
            "_log_returns_180d": rets,
            "posterior_win_prob_pct": 68.0,
            "price": 100.0,
            "alg_cut_loss": 85.0,
            "alg_tp1_price": 125.0,
            "alg_tp2_price": 145.0,
            "alg_tp1_exit_pct": 50.0,
            "max_position_size_pct": 20.0,
            "falling_knife_risk": False,
        }
        mc = ms.calc_monte_carlo_cvar_and_kelly(asset)
        self.assertLessEqual(mc["max_position_size_pct"], mc["kelly_quarter_pct"])
        self.assertLessEqual(mc["max_position_size_pct"], 20.0)

        # Dollar-at-risk portfolio heat computes actual risk% rather than flat 1.5%
        wl = {
            "positions": [
                {
                    "symbol": "SOL",
                    "status": "PAPER_TRACKED",
                    "sim_alloc_pct": 10.0,
                    "avg_entry_price": 100.0,
                    "cut_loss": 80.0,  # 20% stop on 10% alloc = 2.0% portfolio heat
                },
                {
                    "symbol": "LINK",
                    "status": "TP1_HIT",
                    "sim_alloc_pct": 10.0,
                    "avg_entry_price": 10.0,
                    "cut_loss": 10.0,  # breakeven lock -> 0% heat
                },
            ]
        }
        heat = ms.apply_portfolio_correlation_and_heat(
            [
                {"symbol": "SOL", "benchmark": False, "btc_r2_30d": 0.5, "scores": {"total": 75.0}, "_log_returns_60d": []},
                {"symbol": "LINK", "benchmark": False, "btc_r2_30d": 0.5, "scores": {"total": 72.0}, "_log_returns_60d": []},
            ],
            wl,
        )
        self.assertAlmostEqual(heat["current_heat_pct"], 2.0, places=2)

        # Fair on-chain baseline floor for non-DeFi L1 chain (fees_30d=0, small DeFi TVL)
        sc = ms.compute_scores(
            {
                "price": 2.0,
                "s1_support": 1.9,
                "high_52w": 4.0,
                "rsi_1d_closed": 34.0,
                "market_cap": 1e9,
                "fdv": 1e9,
                "volume_24h": 5e7,
                "circ_ratio_pct": 90.0,
                "max_supply": 5e8,
                "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
                "llama_chain_names": ["CosmosHub"],
                "defillama_tvl": 99000.0,
                "fees_30d": 0.0,
                "fees_7d": 0.0,
            }
        )
        self.assertGreaterEqual(sc["onchain"], 10.0)

    def test_causal_mahalanobis_turbulence_and_ff3_alpha_tstat(self) -> None:
        # Construct 49 calm baseline days and 1 severe outlier shock day on day 50
        calm_assets = []
        for idx in range(4):
            rets = [0.008 * math.sin((t + 1) * (idx + 1) * 0.5) for t in range(49)]
            rets.append(-0.09 if idx % 2 == 0 else 0.08)  # severe covariance-breaking shock day
            calm_assets.append(
                {
                    "symbol": f"COIN{idx}",
                    "market_cap": 1e9 - idx * 1e7,
                    "scores": {"total": 70.0},
                    "_log_returns_60d": rets,
                }
            )
        turb = ms.calc_mahalanobis_turbulence(calm_assets, threshold_pct=90.0)
        self.assertTrue(turb["turbulence_shock"])
        self.assertGreater(turb["turbulence_index"], 10.0)

        # Verify leave-one-out FF3 OLS computes ff3_alpha_tstat and filters noisy insignificant drift
        t_len = 50
        btc_r = [0.02 * math.sin(t * 0.4) for t in range(t_len)]
        noisy = {
            "symbol": "NOISY",
            "sector_group": "L1_HIGH_PERF",
            "benchmark": False,
            "_log_returns_60d": [btc_r[t] + 0.03 * math.sin(t * 1.9) for t in range(t_len)],
        }
        p1 = {
            "symbol": "P1",
            "sector_group": "L1_HIGH_PERF",
            "benchmark": False,
            "_log_returns_60d": [btc_r[t] for t in range(t_len)],
        }
        p2 = {
            "symbol": "P2",
            "sector_group": "L2_MODULAR",
            "benchmark": False,
            "_log_returns_60d": [btc_r[t] * 1.1 for t in range(t_len)],
        }
        ms.apply_crypto_3factor_alpha([{"symbol": "BTC", "benchmark": True, "_log_returns_60d": btc_r}, noisy, p1, p2])
        self.assertIsNotNone(noisy["ff3_alpha_tstat"])
        self.assertFalse(noisy["ff3_pure_alpha_positive"])


class TestQuantScienceV8InstitutionalEngines(unittest.TestCase):
    """Unit tests covering all 4 phases of Quant Science v8.0 engines."""

    def test_vpin_toxicity_and_multi_exchange_dispersion_hard_gate(self) -> None:
        # 1. Heavy taker-sell bars trigger TOXIC_SELL (> 0.48), while taker-buy bars stay ACCUMULATION
        sell_bars = [[0, 100, 101, 99, 99.5, 1000, 0, 100000.0, 0, 0, 18000.0, 0] for _ in range(40)]
        vp_sell = ms.calc_vpin_toxicity(sell_bars, n_buckets=20, max_sell_toxicity=0.48)
        self.assertEqual(vp_sell["vpin_status"], "TOXIC_SELL")
        self.assertGreater(vp_sell["vpin_sell_toxicity"], 0.48)

        buy_bars = [[0, 100, 102, 99.5, 101.5, 1000, 0, 100000.0, 0, 0, 82000.0, 0] for _ in range(40)]
        vp_buy = ms.calc_vpin_toxicity(buy_bars, n_buckets=20, max_sell_toxicity=0.48)
        self.assertEqual(vp_buy["vpin_status"], "ACCUMULATION")
        self.assertEqual(vp_buy["vpin_sell_toxicity"], 0.0)

        # 2. Microstructure hard gate blocks VPIN toxic selling or wide cross-exchange dispersion
        clean_asset = {
            "symbol": "QNT",
            "trade_eligible": True,
            "eligibility_reject_reasons": [],
            "orderbook": {"spread_bps": 4.0, "bid_depth_2pct_usd": 120000.0},
            "entry_4h": {"intraday_4h_waterfall": False},
            "tvl_trend": {"organic_tvl_delta_30d_pct": 5.0},
            "vpin": {"vpin_score": 0.22, "vpin_sell_toxicity": 0.14, "vpin_status": "BALANCED"},
            "cross_exchange": {"dispersion_bps": 9.5, "dispersion_status": "TIGHT"},
        }
        ms.apply_microstructure_hard_gate(clean_asset)
        self.assertFalse(clean_asset["microstructure_gate_reject"])
        self.assertTrue(clean_asset["trade_eligible"])

        bad_vpin_asset = {
            **clean_asset,
            "eligibility_reject_reasons": [],
            "vpin": vp_sell,
        }
        ms.apply_microstructure_hard_gate(bad_vpin_asset)
        self.assertTrue(bad_vpin_asset["microstructure_gate_reject"])
        self.assertFalse(bad_vpin_asset["trade_eligible"])

        wide_disp_asset = {
            **clean_asset,
            "eligibility_reject_reasons": [],
            "cross_exchange": {"dispersion_bps": 112.0, "dispersion_status": "WIDE_DISLOCATION"},
        }
        ms.apply_microstructure_hard_gate(wide_disp_asset)
        self.assertTrue(wide_disp_asset["microstructure_gate_reject"])
        self.assertFalse(wide_disp_asset["trade_eligible"])

    def test_btc_hmm_regime_and_realized_vol_cone(self) -> None:
        # Build 90 calm days followed by 40 high-volatility down days so HMM detects stress regime
        btc_closes = [50000.0]
        for i in range(90):
            btc_closes.append(btc_closes[-1] * (1.0 + 0.002 + 0.004 * math.sin(i * 0.7)))
        for i in range(40):
            shock = -0.045 if i % 2 == 0 else 0.028
            btc_closes.append(btc_closes[-1] * (1.0 + shock))
        hmm = ms.calc_btc_hmm_regime(btc_closes)
        self.assertIn(hmm["hmm_regime_label"], {"HIGH_STRESS", "ELEVATED_STRESS"})
        self.assertGreater(hmm["hmm_stress_prob_pct"], 50.0)
        self.assertLess(hmm["hmm_alloc_multiplier"], 1.0)
        self.assertGreater(hmm["hmm_obs_used"], 100)

        # Build high-volatility history transitioning into very tight consolidation -> COMPRESSED_SPRING
        cone_closes = [100.0]
        for i in range(180):
            cone_closes.append(cone_closes[-1] * (1.0 + (0.04 if i % 2 == 0 else -0.036)))
        for i in range(25):
            cone_closes.append(cone_closes[-1] * (1.0 + (0.002 if i % 2 == 0 else -0.0018)))
        vc = ms.calc_realized_vol_cone(cone_closes)
        self.assertEqual(vc["vol_cone_regime"], "COMPRESSED_SPRING")
        self.assertLessEqual(vc["vol_14d_percentile"], 20.0)
        self.assertIsNotNone(vc["rv_5d_pct"])
        self.assertIsNotNone(vc["rv_30d_pct"])
        self.assertIsNotNone(vc["rv_90d_pct"])

    def test_conformal_intervals_and_hrp_portfolio_weights(self) -> None:
        closes = [100.0 + 8.0 * math.sin(i * 0.28) + 0.05 * i for i in range(160)]
        highs = [c * 1.028 for c in closes]
        lows = [c * 0.972 for c in closes]
        conf = ms.calc_conformal_price_intervals(highs, lows, closes, hold_days=14, alpha=0.20)
        self.assertGreaterEqual(conf["conformal_samples"], 20)
        self.assertGreater(conf["conformal_tp1_price"], closes[-1])
        self.assertLess(conf["conformal_sl_price"], closes[-1])
        self.assertGreaterEqual(conf["conformal_mfe_75_pct"], conf["conformal_mfe_50_pct"])
        self.assertLess(conf["conformal_mae_80_pct"], 0.0)

        # Two correlated higher-vol assets (AAA, BBB) vs one low-vol diversified asset (CCC)
        t_n = 55
        r_a = [0.04 * math.sin(i * 0.5) for i in range(t_n)]
        r_b = [0.038 * math.sin(i * 0.5 + 0.05) for i in range(t_n)]
        r_c = [0.01 * math.cos(i * 0.9) for i in range(t_n)]
        weights = ms.calc_hrp_portfolio_weights([
            {"symbol": "AAA", "_log_returns_60d": r_a},
            {"symbol": "BBB", "_log_returns_60d": r_b},
            {"symbol": "CCC", "_log_returns_60d": r_c},
        ])
        self.assertAlmostEqual(sum(weights.values()), 100.0, places=0)
        self.assertGreater(weights["CCC"], weights["AAA"])
        self.assertGreater(weights["CCC"], weights["BBB"])

    def test_cpcv_pbo_anti_overfitting_audit(self) -> None:
        n_bars = 320
        base_ts = 1700000000000
        klines: dict[str, list[dict[str, Any]]] = {}
        for idx, sym in enumerate(("BTC", "SOL", "QNT", "AVAX", "LINK")):
            rows: list[dict[str, Any]] = []
            for t in range(n_bars):
                wave = math.sin(t * 0.25 + idx * 0.6)
                close_p = 100.0 + 18.0 * wave + 0.03 * t
                rows.append({
                    "open_time": base_ts + t * 86400000,
                    "open": close_p * 0.995,
                    "high": close_p * 1.03,
                    "low": close_p * 0.97,
                    "close": close_p,
                    "volume": 1000000.0,
                    "quote_volume": 100000000.0,
                    "taker_buy_quote": 52000000.0,
                })
            klines[sym] = rows

        audit = ms.run_cpcv_pbo_audit(klines, n_groups=6, k_test=2, embargo_bars=5)
        self.assertEqual(audit["status"], "OK")
        self.assertEqual(audit["n_combinations"], 15)
        self.assertGreaterEqual(audit["pbo_pct"], 0.0)
        self.assertLessEqual(audit["pbo_pct"], 100.0)
        self.assertIn(audit["overfit_verdict"], {"LOW_OVERFIT_RISK", "MODERATE_OVERFIT_RISK", "HIGH_OVERFIT_WARNING"})
        self.assertIsNotNone(audit["mean_is_sharpe"])
        self.assertIsNotNone(audit["mean_oos_sharpe"])

    def test_pure_spot_no_auto_sell_time_stop_and_stagnation_info(self) -> None:
        wl = {
            "cooldown_days": 5,
            "positions": [
                {
                    "id": "2026-10-01-TRX",
                    "date_added": "2026-10-01",
                    "symbol": "TRX",
                    "name": "TRON",
                    "status": "PAPER_TRACKED",
                    "reference_spot_price": 0.30,
                    "avg_entry_price": 0.30,
                    "cut_loss": 0.24,
                    "tp1": 0.37,
                    "tp2": 0.42,
                    "max_hold_days": 16,
                    "sim_initialized": True,
                    "sim_budget_usd": 800.0,
                    "tranches_filled": [1],
                    "invested_usd": 320.0,
                    "cost_basis_remaining_usd": 320.0,
                    "total_qty_bought": 1000.0,
                    "remaining_qty": 1000.0,
                    "tp1_partial_executed": False,
                    "runner_status": "OPEN",
                }
            ],
        }
        pw = ms.default_paper_wallet()
        assets = {"TRX": {"price": 0.305, "closed_1d_close": 0.305, "bullish_divergence": False}}

        # 1. At day 25 (> max_hold_days=16, < stagnation_alert_days=45): NO auto-sell, NO premature alert
        audited_25, alerts_25, _, changed_25 = ms.evaluate_portfolio(
            date(2026, 10, 26), wl, assets, paper_wallet=pw, config={**ms.DEFAULT_CONFIG, "auto_sell_time_stop_enabled": False, "stagnation_alert_days": 45}
        )
        self.assertFalse(changed_25)
        self.assertEqual(audited_25[0]["status"], "PAPER_TRACKED")
        self.assertEqual(wl["positions"][0]["remaining_qty"], 1000.0)
        self.assertEqual(pw["time_stop_exits_count"], 0)
        self.assertFalse(any("TIME-STAGNATION" in a or "TIME-STOP EXIT" in a for a in alerts_25))

        # 2. At day 50 (>= stagnation_alert_days=45): STILL NOT sold, emits informational alert only
        audited_50, alerts_50, _, changed_50 = ms.evaluate_portfolio(
            date(2026, 11, 20), wl, assets, paper_wallet=pw, config={**ms.DEFAULT_CONFIG, "auto_sell_time_stop_enabled": False, "stagnation_alert_days": 45}
        )
        self.assertFalse(changed_50)
        self.assertEqual(audited_50[0]["status"], "PAPER_TRACKED")
        self.assertEqual(wl["positions"][0]["remaining_qty"], 1000.0)
        self.assertEqual(pw["time_stop_exits_count"], 0)
        self.assertTrue(any("[TIME-STAGNATION INFO - TRX]" in a for a in alerts_50))


class TestQuantScienceV9OrthogonalEngines(unittest.TestCase):
    def test_fundamental_parent_aggregation_and_pf_valuation(self) -> None:
        # 1. Parent-protocol fee aggregation in fetch_defillama_data (no double counting)
        fake_chains = [{"gecko_id": "uniswap", "name": "Ethereum", "tvl": 5_000_000_000.0}]
        fake_fees = {
            "protocols": [
                {
                    "slug": "uniswap-v3",
                    "name": "Uniswap V3",
                    "parentProtocol": "parent#uniswap",
                    "total24h": 1_000_000.0,
                    "total7d": 7_000_000.0,
                    "total30d": 30_000_000.0,
                },
                {
                    "slug": "uniswap-v4",
                    "name": "Uniswap V4",
                    "parentProtocol": "parent#uniswap",
                    "total24h": 500_000.0,
                    "total7d": 3_500_000.0,
                    "total30d": 15_000_000.0,
                },
            ]
        }
        cache_store: dict = {}
        warnings: list[str] = []
        orig_http = ms.http_get_json_resilient
        try:
            def _mock_http(url: str, **kwargs):  # type: ignore[no-untyped-def]
                if "chains" in url:
                    return fake_chains
                if "overview/fees" in url:
                    return fake_fees
                return None

            ms.http_get_json_resilient = _mock_http  # type: ignore[assignment]
            _, fees_by_slug = ms.fetch_defillama_data(cache_store, warnings)
        finally:
            ms.http_get_json_resilient = orig_http  # type: ignore[assignment]

        self.assertIn("uniswap", fees_by_slug)
        self.assertAlmostEqual(fees_by_slug["uniswap"]["total30d"], 45_000_000.0, places=1)
        self.assertAlmostEqual(fees_by_slug["uniswap"]["total7d"], 10_500_000.0, places=1)

        # 2. P/F, FDV/PF & compute_scores Valuation Tier reward vs hype penalty
        val_good = ms.calc_fundamental_valuation(4_000_000_000.0, 5_000_000_000.0, 2e9, 45_000_000.0)
        self.assertEqual(val_good["fundamental_value_tier"], "HIGH_CASHFLOW_VALUE")
        self.assertLess(val_good["pf_ratio"], 10.0)
        self.assertGreater(val_good["fee_yield_pct"], 10.0)

        val_hype = ms.calc_fundamental_valuation(3_000_000_000.0, 12_000_000_000.0, 200e6, 200_000.0)
        self.assertEqual(val_hype["fundamental_value_tier"], "OVERVALUED_HYPE_MULTIPLE")

        base_asset = {
            "rsi_1d_closed": 45.0,
            "s1_support": 9.0,
            "closed_1d_close": 10.0,
            "high_52w": 15.0,
            "circ_ratio_pct": 80.0,
            "max_supply": 1e9,
            "market_cap": 1e9,
            "fdv": 1.1e9,
            "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
            "llama_chain_names": ["Ethereum"],
            "defillama_tvl": 100_000_000.0,
            "fees_30d": 1_000_000.0,
            "fees_7d": 250_000.0,
            "volume_24h": 50_000_000.0,
            "vol_ratio_30d": 1.0,
            "hvn_price": 10.0,
        }
        sc_high = ms.compute_scores({**base_asset, "fundamental_value_tier": "HIGH_CASHFLOW_VALUE"})
        sc_hype = ms.compute_scores({**base_asset, "fundamental_value_tier": "OVERVALUED_HYPE_MULTIPLE"})
        self.assertGreater(sc_high["onchain"], sc_hype["onchain"])

    def test_cmf_amihud_kalman_and_weekly_rr(self) -> None:
        # 1. CMF passive absorption vs Amihud illiquidity
        k_abs = []
        for i in range(35):
            # High volume, consistently closing near top of daily range while holding stable low base
            k_abs.append({
                "open": 10.0,
                "high": 10.6,
                "low": 9.8,
                "close": 10.55 if i >= 15 else 10.0,
                "quote_volume": 25_000_000.0,
            })
        cmf_good = ms.calc_cmf_and_amihud(k_abs)
        self.assertGreater(cmf_good["cmf_20d"], 0.4)
        self.assertTrue(cmf_good["cmf_passive_absorption"])
        self.assertLess(cmf_good["amihud_illiq_30d"], 0.5)

        # Thin illiquid swings produce markedly higher Amihud Illiquidity
        k_thin = [
            {
                "open": 10.0,
                "high": 11.0,
                "low": 9.0,
                "close": 10.5 if i % 2 == 0 else 9.5,
                "quote_volume": 100_000.0,
            }
            for i in range(35)
        ]
        cmf_thin = ms.calc_cmf_and_amihud(k_thin)
        self.assertGreater(cmf_thin["amihud_illiq_30d"], 2.0)

        # 2. Kalman 2-state trend slope & knife detection
        up_closes = [100.0 * (1.012 ** i) for i in range(60)]
        k_up = ms.calc_kalman_trend_filter(up_closes)
        self.assertGreater(k_up["kalman_slope_pct"], 0.5)
        self.assertEqual(k_up["kalman_regime"], "STRUCTURAL_UPTREND")

        crash_closes = [100.0 * (0.985 ** i) for i in range(55)] + [38.0, 34.0, 29.0, 24.0, 19.0]
        k_dn = ms.calc_kalman_trend_filter(crash_closes)
        self.assertLess(k_dn["kalman_slope_pct"], -0.15)
        self.assertLess(k_dn["kalman_innovation_z"], -1.5)
        self.assertEqual(k_dn["kalman_regime"], "FALLING_KNIFE_BREAKDOWN")

        # 3. 1W structure & structural R:R
        k1w_bull = [{"close": 50.0 + i * 1.5} for i in range(30)]
        sr = {"r1_resistance": 112.0, "r2_major_resistance": 130.0, "vah_price": 115.0}
        wk = ms.calc_weekly_structure_and_rr(k1w_bull, live_price=98.0, sr=sr, eff_sl=90.0)
        self.assertEqual(wk["weekly_trend_state"], "WEEKLY_UPTREND_HH_HL")
        self.assertTrue(wk["weekly_higher_low"])
        self.assertAlmostEqual(wk["struct_rr_ratio"], 1.75, places=2)

    def test_cross_sectional_residual_alpha_and_portfolio_cmf_ranking(self) -> None:
        # Build 6 assets: BTC benchmark + 5 peers with distinct 60D trends & 5D pullbacks
        def _mk_asset(sym: str, rets55: float, rets5: float, bench: bool = False) -> dict:
            return {
                "symbol": sym,
                "benchmark": bench,
                "_log_returns_60d": [rets55] * 55 + [rets5] * 5,
            }

        assets = [
            _mk_asset("BTC", 0.001, -0.005, bench=True),
            _mk_asset("LEADER_DIP", 0.012, -0.025),     # Strong 60D leader pulling back cleanly over 5D
            _mk_asset("STRUCT_LOSER", -0.015, 0.020),   # Structural downtrend dead-cat bouncing over 5D
            _mk_asset("NEUTRAL_A", 0.002, 0.001),
            _mk_asset("NEUTRAL_B", 0.001, -0.002),
            _mk_asset("OVEREXTENDED", 0.005, 0.035),
        ]
        ms.apply_cross_sectional_residual_factors(assets)
        by_s = {a["symbol"]: a for a in assets}
        self.assertIsNone(by_s["BTC"]["cs_orthogonal_alpha"])
        self.assertGreater(by_s["LEADER_DIP"]["cs_orthogonal_alpha"], by_s["STRUCT_LOSER"]["cs_orthogonal_alpha"])
        self.assertTrue(by_s["LEADER_DIP"]["cs_alpha_bullish"])
        self.assertFalse(by_s["STRUCT_LOSER"]["cs_alpha_bullish"])

        # Precompute series handles missing quote_volume gracefully and emits CMF20/Amihud30 arrays
        synth_candles = [{"high": 102.0, "low": 98.0, "close": 100.0 + (i % 5)} for i in range(70)]
        pre = ms._precompute_backtest_series(synth_candles)
        self.assertIn("cmf20", pre)
        self.assertIn("amihud30", pre)
        self.assertEqual(len(pre["cmf20"]), 70)
        self.assertIsNotNone(pre["cmf20"][-1])

    def test_bayesian_4_bucket_orthogonality_and_block_bootstrap(self) -> None:
        # 1. Echo-chamber single bucket vs 4 orthogonal buckets with same sum weight
        echo_single = {
            "bt_signals": 0,
            "rsi_1d_closed": 30.0,
            "zscore_50d": -2.0,
            "bear_trend_exhausting": True,
            "ttm_squeeze_fired_bull": True,
            "fundamental_value_tier": "HIGH_CASHFLOW_VALUE",
            "kalman_regime": "DECELERATING_DOWNTREND",
            "weekly_trend_state": "WEEKLY_BASE_HIGHER_LOW",
        }
        multi_ortho = {
            "bt_signals": 8,
            "bt_win_rate_pct": 62.5,
            "rsi_1d_closed": 31.0,
            "zscore_50d": -1.9,
            "cvd_absorption": True,
            "cmf_passive_absorption": True,
            "idiosyncratic_alpha_30d_pct": 4.0,
            "cs_alpha_bullish": True,
            "bt_stat_significant": True,
            "bt_expectancy_pct": 3.5,
        }
        res_echo = ms.calc_bayesian_win_probability(echo_single, fng_val=45, btc_adx=25.0)
        res_ortho = ms.calc_bayesian_win_probability(multi_ortho, fng_val=45, btc_adx=25.0)
        self.assertEqual(res_echo["bayes_independent_buckets"], 1)
        self.assertEqual(res_ortho["bayes_independent_buckets"], 4)
        self.assertGreater(res_ortho["posterior_win_prob_pct"], res_echo["posterior_win_prob_pct"])

        # Low structural R:R & falling knife penalties must not be attenuated by cross_mult
        trapped_knife = {**multi_ortho, "falling_knife_risk": True, "struct_rr_ratio": 0.5}
        res_trap = ms.calc_bayesian_win_probability(trapped_knife, fng_val=45, btc_adx=25.0)
        self.assertLess(res_trap["posterior_win_prob_pct"], res_ortho["posterior_win_prob_pct"] - 10.0)

        # 2. 45D horizon + Circular Block Bootstrap backtest on n >= 400 series
        closes_450 = [100.0] * 60
        for _ in range(7):
            base = closes_450[-1]
            closes_450.extend([base * 0.87])
            for s in range(1, 46):
                closes_450.append((base * 0.87) * (1.0 + 0.0055 * s))
            closes_450.extend([closes_450[-1]] * 10)
        highs_450 = [c * 1.015 for c in closes_450]
        lows_450 = [c * 0.985 for c in closes_450]
        bt_450 = ms.run_walk_forward_backtest(highs_450, lows_450, closes_450)
        self.assertGreaterEqual(bt_450["bt_signals"], 4)
        self.assertIsNotNone(bt_450["bt_pvalue"])
        self.assertGreaterEqual(bt_450["bt_pvalue"], 0.0)
        self.assertLessEqual(bt_450["bt_pvalue"], 1.0)


class TestQuantScienceV10ConvictionEngines(unittest.TestCase):
    def test_active_regime_conditional_ev_and_eligibility_gate(self):
        # 1. Walk-forward backtest outputs active-regime conditional EV metrics
        closes = [100.0] * 60
        for _ in range(7):
            base = closes[-1]
            closes.extend([base * 0.87])
            for s in range(1, 46):
                closes.append((base * 0.87) * (1.0 + 0.0055 * s))
            closes.extend([closes[-1]] * 10)
        highs = [c * 1.015 for c in closes]
        lows = [c * 0.985 for c in closes]
        bt = ms.run_walk_forward_backtest(highs, lows, closes)
        self.assertIn("bt_regime_signals", bt)
        self.assertIn("bt_regime_ev_pct", bt)
        self.assertIn("bt_regime_edge_positive", bt)
        self.assertGreaterEqual(bt["bt_regime_signals"], 1)
        self.assertTrue(bt["bt_regime_edge_positive"])

        # 2. Bayesian Bucket 4 rewards positive active-regime EV and penalizes negative active-regime EV
        base_asset = {
            "bt_signals": 8,
            "bt_win_rate_pct": 60.0,
            "bt_stat_significant": True,
            "bt_expectancy_pct": 2.5,
            "rsi_1d_closed": 31.0,
            "zscore_50d": -1.9,
            "cvd_absorption": True,
            "idiosyncratic_alpha_30d_pct": 3.5,
        }
        pos_reg = ms.calc_bayesian_win_probability(
            {**base_asset, "bt_regime_signals": 6, "bt_regime_ev_pct": 4.2},
            fng_val=45,
            btc_adx=25.0,
        )
        neg_reg = ms.calc_bayesian_win_probability(
            {**base_asset, "bt_regime_signals": 6, "bt_regime_ev_pct": -3.5},
            fng_val=45,
            btc_adx=25.0,
        )
        self.assertGreater(pos_reg["posterior_win_prob_pct"], neg_reg["posterior_win_prob_pct"] + 4.0)

        # 3. evaluate_trade_eligibility rejects negative active-regime EV even when overall EV > 0
        eligible_base = {
            "symbol": "TEST",
            "scores": {"total": 75.0},
            "consensus_count": 3,
            "falling_knife_risk": False,
            "bear_trend_exhausting": True,
            "posterior_win_prob_pct": 62.0,
            "max_position_size_pct": 4.0,
            "bt_signals": 10,
            "bt_expectancy_pct": 2.5,
            "bt_regime_signals": 7,
            "bt_regime_ev_pct": -2.4,
            "bt_active_regime": "BEAR_BELOW_SMA200",
            "cvar_95_pct": -8.0,
        }
        macro_ok = {"regime": "NORMAL_SPOT_SCAN"}
        res_el = ms.evaluate_trade_eligibility(eligible_base, macro_ok)
        self.assertFalse(res_el["trade_eligible"])
        self.assertTrue(any("Expectancy rezim aktif" in r for r in res_el["eligibility_reject_reasons"]))

    def test_btc_flush_resilience_and_seller_exhaustion_clv(self):
        # 1. BTC Flush-Day Resilience: altcoin outperforms BTC on BTC's 5 worst drop days
        btc_closes = [100.0]
        alt_closes = [50.0]
        for d in range(1, 35):
            if d in (5, 11, 17, 23, 29):
                btc_ret = -0.045  # BTC -4.5% flush day
                alt_ret = -0.015  # Alt holds up (+3.0% excess resilience)
            else:
                btc_ret = 0.002
                alt_ret = 0.002
            btc_closes.append(btc_closes[-1] * (1.0 + btc_ret))
            alt_closes.append(alt_closes[-1] * (1.0 + alt_ret))

        rs = ms.calc_relative_strength(alt_closes, btc_closes)
        self.assertIsNotNone(rs["flush_resilience_pct"])
        self.assertGreaterEqual(rs["flush_resilience_pct"], 2.5)
        self.assertEqual(rs["flush_win_days_5"], 5)
        self.assertTrue(rs["flush_resilience_bullish"])

        # 2. Seller-Exhaustion Pinbar / CLV Reclaim
        k1d_bull = [
            {"high": 105.0, "low": 95.0, "close": 100.0, "quote_volume": 2_000_000.0}
            for _ in range(34)
        ] + [{"high": 102.0, "low": 90.0, "close": 100.5, "quote_volume": 2_000_000.0}]
        cmf_bull = ms.calc_cmf_and_amihud(k1d_bull)
        self.assertGreaterEqual(cmf_bull["clv_1d"], 0.70)
        self.assertGreaterEqual(cmf_bull["lower_wick_ratio_1d"], 0.35)
        self.assertTrue(cmf_bull["seller_exhaustion_reclaim"])

        k1d_bear = k1d_bull[:-1] + [{"high": 102.0, "low": 90.0, "close": 90.5, "quote_volume": 2_000_000.0}]
        cmf_bear = ms.calc_cmf_and_amihud(k1d_bear)
        self.assertLess(cmf_bear["clv_1d"], 0.0)
        self.assertFalse(cmf_bear["seller_exhaustion_reclaim"])

    def test_universe_market_breadth_and_waterfall_gate(self):
        # 1. Broad altcoin waterfall (>= 65% falling knives)
        waterfall_assets = [
            {
                "symbol": f"COIN{i}",
                "benchmark": False,
                "price": 9.0,
                "ema50_1d": 11.0,
                "falling_knife_risk": i < 8,  # 8/10 = 80% falling knives
                "seller_exhaustion_reclaim": False,
                "wyckoff_sfp_bullish": False,
                "flush_resilience_bullish": False,
            }
            for i in range(10)
        ]
        b_wf = ms.calc_universe_market_breadth(waterfall_assets)
        self.assertEqual(b_wf["breadth_universe_count"], 10)
        self.assertEqual(b_wf["breadth_falling_knife_pct"], 80.0)
        self.assertEqual(b_wf["breadth_regime"], "BROAD_ALT_WATERFALL")

        # 2. Breadth Thrust Expansion (>= 55% reclaim) & Healthy Bull Breadth (>= 50% above EMA50)
        thrust_assets = [
            {
                "symbol": f"THRUST{i}",
                "benchmark": False,
                "price": 12.0 if i < 7 else 9.0,
                "ema50_1d": 10.0,
                "falling_knife_risk": i == 9,
                "seller_exhaustion_reclaim": True,
                "wyckoff_sfp_bullish": False,
                "flush_resilience_bullish": True,
            }
            for i in range(10)
        ]
        b_thrust = ms.calc_universe_market_breadth(thrust_assets)
        self.assertEqual(b_thrust["breadth_regime"], "BREADTH_THRUST_EXPANSION")

        bull_assets = [{**a, "seller_exhaustion_reclaim": False, "flush_resilience_bullish": False} for a in thrust_assets]
        b_bull = ms.calc_universe_market_breadth(bull_assets)
        self.assertEqual(b_bull["breadth_regime"], "HEALTHY_BULL_BREADTH")

        # 3. Waterfall regime tightens min Bayesian posterior win probability from 55.0% to 57.5%
        marginal_candidate = {
            "symbol": "ALT",
            "scores": {"total": 72.0},
            "consensus_count": 3,
            "falling_knife_risk": False,
            "posterior_win_prob_pct": 56.2,
            "max_position_size_pct": 3.5,
            "bt_signals": 8,
            "bt_expectancy_pct": 3.0,
            "bt_regime_signals": 5,
            "bt_regime_ev_pct": 2.5,
            "cvar_95_pct": -8.0,
        }
        res_normal = ms.evaluate_trade_eligibility(
            marginal_candidate,
            {"regime": "NORMAL_SPOT_SCAN", "breadth_regime": "SELECTIVE_ROTATION"},
        )
        res_waterfall = ms.evaluate_trade_eligibility(
            marginal_candidate,
            {"regime": "NORMAL_SPOT_SCAN", "breadth_regime": "BROAD_ALT_WATERFALL"},
        )
        self.assertTrue(res_normal["trade_eligible"])
        self.assertFalse(res_waterfall["trade_eligible"])
        self.assertTrue(any("57.5%" in r for r in res_waterfall["eligibility_reject_reasons"]))

    def test_4h_bos_and_composite_conviction_index_ranking(self):
        # 1. 4H Break of Structure (BOS) + 12h taker buy ratio >= 51% -> BULL_BOS_CONFIRMED
        # Build 42 synthetic 4H klines where the last closed candle (-2) breaks above prior 5-bar swing high
        klines_4h = []
        for i in range(40):
            klines_4h.append([i * 14400000, "10.0", "10.5", "9.7", "10.1", "1000", 0, "10000", 100, "550", "5500", "0"])
        # Latest closed 4H bar (-2) breaks above 10.5 with 10.85 close and strong taker buy
        klines_4h.append([40 * 14400000, "10.2", "10.95", "10.15", "10.85", "2000", 0, "21700", 200, "1300", "14105", "0"])
        # Live forming bar (-1)
        klines_4h.append([41 * 14400000, "10.85", "11.00", "10.75", "10.92", "800", 0, "8736", 80, "480", "5240", "0"])

        with unittest.mock.patch.object(ms, "http_get_json_resilient", return_value=klines_4h):
            res_4h = ms.fetch_4h_entry_confirmation("TESTUSDT")
        self.assertTrue(res_4h["bos_4h_bull"])
        self.assertGreaterEqual(res_4h["taker_buy_4h_pct"], 51.0)
        self.assertEqual(res_4h["entry_4h_status"], "BULL_BOS_CONFIRMED")

        # 2. Composite Conviction Index prioritizes strong probability + asymmetry + catalysts over raw score alone
        high_score_low_edge = {
            "scores": {"total": 75.0},
            "posterior_win_prob_pct": 55.2,
            "bt_expectancy_pct": 0.6,
            "bt_regime_signals": 5,
            "bt_regime_ev_pct": 0.4,
            "struct_rr_ratio": 1.1,
            "cvar_95_pct": -14.5,
            "entry_4h_status": "NEUTRAL_WAIT",
        }
        high_conviction_catalyst = {
            "scores": {"total": 72.5},
            "posterior_win_prob_pct": 66.0,
            "bt_expectancy_pct": 4.8,
            "bt_regime_signals": 6,
            "bt_regime_ev_pct": 5.5,
            "struct_rr_ratio": 2.4,
            "cvar_95_pct": -7.5,
            "wyckoff_sfp_bullish": True,
            "flush_resilience_bullish": True,
            "seller_exhaustion_reclaim": True,
            "entry_4h_status": "BULL_BOS_CONFIRMED",
        }
        ci_low = ms.calc_conviction_index(high_score_low_edge)
        ci_high = ms.calc_conviction_index(high_conviction_catalyst)
        self.assertGreater(ci_high, ci_low + 8.0)


class TestQuantScienceV11PriorityOneEngines(unittest.TestCase):
    def test_garman_klass_volatility_and_intraday_stress_sizing(self):
        # High intraday whipsaw candles: close barely moves (+/-0.5%) while high/low swings +/-9%
        whipsaw = []
        px = 100.0
        for i in range(20):
            c = px * (1.004 if i % 2 == 0 else 0.996)
            whipsaw.append({"open": px, "high": px * 1.09, "low": px * 0.91, "close": c})
            px = c
        gk_hi = ms.calc_garman_klass_volatility(whipsaw, window=14)
        self.assertIsNotNone(gk_hi["gk_vol_14d_pct"])
        self.assertIsNotNone(gk_hi["intraday_stress_ratio"])
        self.assertGreater(gk_hi["intraday_stress_ratio"], 1.30)
        self.assertTrue(gk_hi["intraday_stress_high"])

        # Calm trending candles: close-to-close moves ~2%, small wicks => ISR <= 1.15
        calm = []
        px = 100.0
        for i in range(20):
            c = px * (1.025 if i % 2 == 0 else 0.985)
            calm.append({"open": px, "high": max(px, c) * 1.003, "low": min(px, c) * 0.997, "close": c})
            px = c
        gk_lo = ms.calc_garman_klass_volatility(calm, window=14)
        self.assertLessEqual(gk_lo["intraday_stress_ratio"], 1.15)
        self.assertFalse(gk_lo["intraday_stress_high"])

        # apply_portfolio_correlation_and_heat applies 0.80x haircut on high GK ISR
        a_hi = {"symbol": "WHIP", "scores": {"total": 75.0}, "max_position_size_pct": 10.0, "intraday_stress_ratio": 1.65, "_log_returns_60d": []}
        a_lo = {"symbol": "CALM", "scores": {"total": 75.0}, "max_position_size_pct": 10.0, "intraday_stress_ratio": 0.95, "_log_returns_60d": []}
        ms.apply_portfolio_correlation_and_heat([a_hi, a_lo], {"positions": []})
        self.assertTrue(a_hi["gk_stress_haircut_applied"])
        self.assertFalse(a_lo["gk_stress_haircut_applied"])
        self.assertAlmostEqual(a_hi["max_position_size_pct"], 8.0, places=1)
        self.assertAlmostEqual(a_lo["max_position_size_pct"], 10.0, places=1)

    def test_ledoit_wolf_shrinkage_hrp_and_spectral_absorption_ratio(self):
        # 1. Analytical Ledoit-Wolf shrinkage produces symmetric PD matrix with delta in [0, 1]
        rng = ms.random.Random(7)
        mat = [[rng.gauss(0.0, 0.02) for _ in range(5)] for _ in range(40)]
        cov_lw, delta = ms._ledoit_wolf_shrink_cov(mat)
        self.assertEqual(len(cov_lw), 5)
        self.assertGreaterEqual(delta, 0.0)
        self.assertLessEqual(delta, 1.0)
        for i in range(5):
            self.assertGreater(cov_lw[i][i], 0.0)
            for j in range(5):
                self.assertAlmostEqual(cov_lw[i][j], cov_lw[j][i], places=10)

        # 2. Spectral Absorption Ratio detects systemic lockstep jump on trailing 30D vs prior uncorrelated regime
        assets = []
        common_shock = [rng.gauss(0.0, 0.04) for _ in range(30)]
        for idx in range(7):
            # First 30 days independent random noise; last 30 days driven 95% by common systemic factor
            r_indep = [rng.gauss(0.0, 0.025) for _ in range(30)]
            r_lock = [0.95 * common_shock[k] + 0.05 * rng.gauss(0.0, 0.01) for k in range(30)]
            assets.append({"symbol": f"ALT{idx}", "benchmark": False, "_log_returns_60d": r_indep + r_lock})

        ar_res = ms.calc_spectral_absorption_ratio(assets, n_components=2, ar_threshold=0.72, z_threshold=1.0)
        self.assertIsNotNone(ar_res["absorption_ratio"])
        self.assertGreaterEqual(ar_res["absorption_ratio"], 0.80)
        self.assertGreater(ar_res["absorption_ratio_zscore"], 1.0)
        self.assertTrue(ar_res["absorption_fragility_alert"])

        # 3. HRP weights with Ledoit-Wolf shrinkage still sum cleanly to 100.0%
        hrp_w = ms.calc_hrp_portfolio_weights(assets[:4])
        self.assertEqual(len(hrp_w), 4)
        self.assertAlmostEqual(sum(hrp_w.values()), 100.0, places=1)

    def test_distance_decayed_l2_obi_anti_spoofing_and_conviction(self):
        # Near-mid genuine bid wall (-0.1%) vs massive distant spoof ask wall (+1.9%)
        # Raw +/-2% depth has ask >> bid, but distance-decayed OBI must recognize strong near-mid bid absorption!
        fake_depth = {
            "bids": [["99.90", "2500.0"], ["99.80", "2000.0"]],   # ~$449k right next to mid (~100.0)
            "asks": [["100.10", "500.0"], ["101.90", "8000.0"]],  # $50k near mid + $815k spoof far away at +1.9%
        }
        with unittest.mock.patch.object(ms, "http_get_json_resilient", return_value=fake_depth):
            ob = ms.fetch_orderbook_metrics("TESTUSDT")
        self.assertLess(ob["ob_imbalance_ratio"], 0.6)  # raw +/-2% ratio fooled by distant spoof wall
        self.assertIsNotNone(ob["obi_decayed"])
        self.assertGreaterEqual(ob["obi_decayed"], 0.25)  # distance-decayed OBI beats spoofing
        self.assertEqual(ob["obi_status"], "STRONG_BID_ABSORPTION")

        # calc_conviction_index gently rewards STRONG_BID_ABSORPTION vs HEAVY_ASK_PRESSURE
        base_a = {
            "scores": {"total": 72.0},
            "posterior_win_prob_pct": 62.0,
            "bt_expectancy_pct": 4.0,
            "struct_rr_ratio": 2.0,
            "mc_cvar_95_pct": -20.0,
        }
        ci_bid = ms.calc_conviction_index({**base_a, "orderbook": {"obi_decayed": 0.45}})
        ci_ask = ms.calc_conviction_index({**base_a, "orderbook": {"obi_decayed": -0.60}})
        self.assertGreater(ci_bid, ci_ask)

    def test_position_monitor_consistent_table_and_telegram_always_sent_when_open(self) -> None:
        import contextlib
        import io

        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            orig_wl, orig_pw, orig_cache, orig_cfg, orig_base, orig_data, orig_ls = (
                ms.WATCHLIST_PATH,
                ms.PAPER_WALLET_PATH,
                ms.CACHE_PATH,
                ms.CONFIG_PATH,
                ms.BASE_DIR,
                ms.DATA_DIR,
                ms.LATEST_SCAN_PATH,
            )
            orig_fetch_k = ms.fetch_binance_klines
            orig_fetch_ob = ms.fetch_orderbook_metrics
            orig_urlopen = ms.urllib.request.urlopen
            captured_payloads: list[dict[str, Any]] = []

            class _DummyResp:
                def __enter__(self) -> "_DummyResp":
                    return self

                def __exit__(self, *args: Any) -> None:
                    return None

            def _fake_urlopen(req: Any, timeout: int = 8) -> _DummyResp:
                captured_payloads.append(ms.json.loads(req.data.decode("utf-8")))
                return _DummyResp()

            def _fake_klines(symbol: str, interval: str, limit: int, cache_store: dict[str, Any], warnings: list[str]) -> tuple[list[dict[str, float]], str]:
                px = 61000.0 if symbol == "BTCUSDT" else 73.0
                bars = [
                    {
                        "open": px * 0.99,
                        "high": px * 1.02,
                        "low": px * 0.98,
                        "close": px,
                        "quote_volume": 1_000_000.0,
                        "taker_buy_quote": 510_000.0,
                    }
                    for _ in range(25)
                ]
                return bars, "binance_spot"

            try:
                ms.WATCHLIST_PATH = tpath / "watchlist_state.json"
                ms.PAPER_WALLET_PATH = tpath / "paper_wallet.json"
                ms.CACHE_PATH = tpath / "api_cache.json"
                ms.CONFIG_PATH = tpath / "scanner_config.json"
                ms.BASE_DIR = tpath
                ms.DATA_DIR = tpath / "data"
                ms.DATA_DIR.mkdir(parents=True, exist_ok=True)
                ms.LATEST_SCAN_PATH = ms.DATA_DIR / "latest_scan.json"

                today_iso = ms.datetime.now(ms.timezone.utc).astimezone().date().isoformat()
                ms.save_json(
                    ms.CONFIG_PATH,
                    {
                        **ms.DEFAULT_CONFIG,
                        "notifications": {
                            "enabled": True,
                            "telegram_bot_token": "tok_test",
                            "telegram_chat_id": "999",
                            "discord_webhook_url": "",
                            "notify_on_state_transition_only": False,
                        },
                    },
                )
                ms.save_json(ms.CACHE_PATH, {})
                ms.save_json(
                    ms.WATCHLIST_PATH,
                    {
                        "cooldown_days": 5,
                        "positions": [
                            {
                                "id": f"{today_iso}-SOL",
                                "date_added": today_iso,
                                "symbol": "SOL",
                                "binance_symbol": "SOLUSDT",
                                "status": "PAPER_TRACKED",
                                "sim_initialized": True,
                                "sim_alloc_pct": 4.6,
                                "sim_budget_usd": 460.0,
                                "tranches_filled": [1],
                                "invested_usd": 184.0,
                                "cost_basis_remaining_usd": 184.0,
                                "total_qty_bought": 2.571988,
                                "remaining_qty": 2.571988,
                                "avg_entry_price": 71.54,
                                "reference_spot_price": 71.54,
                                "blended_dca_target": 67.62,
                                "dca_tranche_1": [69.64, 71.90],
                                "dca_tranche_2": [65.85, 68.51],
                                "dca_tranche_3": [61.68, 64.72],
                                "cut_loss": 57.66,
                                "tp1": 91.99,
                                "tp2": 111.50,
                                "tp1_exit_pct": 35.0,
                                "max_hold_days": 30,
                            }
                        ],
                    },
                )
                pw = ms.default_paper_wallet()
                pw["cash_balance_usd"] = 9816.0
                ms.save_json(ms.PAPER_WALLET_PATH, pw)

                ms.fetch_binance_klines = _fake_klines
                ms.fetch_orderbook_metrics = lambda bsym: {"spread_bps": 1.5, "bid_depth_2pct_usd": 500000.0}
                ms.urllib.request.urlopen = _fake_urlopen

                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    res = ms.run_position_monitor(dry_run=False)
                out = buf.getvalue()

                self.assertEqual(res["active_positions"], 1)
                self.assertFalse(res["state_changed"])
                self.assertEqual(res["telegram_status"], "SENT")
                self.assertEqual(len(captured_payloads), 1)
                self.assertIn("MONITOR POSISI SPOT (3H)", captured_payloads[0]["text"])
                self.assertIn("Modal $184.00 → <b>$187.76</b>", captured_payloads[0]["text"])
                self.assertIn("SOL", captured_payloads[0]["text"])
                self.assertIn("### [MONITOR STATUS & RINGKASAN EKSEKUSI]", out)
                self.assertIn("### [DOMPET VIRTUAL $10,000]", out)
                self.assertIn("### [DETAIL POSISI VIRTUAL AKTIF]", out)
                self.assertIn("### [EVENT & ALERT INTRADAY]", out)
                self.assertIn("**SOL**", out)

                # When notify_on_state_transition_only=True and state_changed=False, Telegram is skipped
                ms.save_json(
                    ms.CONFIG_PATH,
                    {
                        **ms.DEFAULT_CONFIG,
                        "notifications": {
                            "enabled": True,
                            "telegram_bot_token": "tok_test",
                            "telegram_chat_id": "999",
                            "discord_webhook_url": "",
                            "notify_on_state_transition_only": True,
                        },
                    },
                )
                buf2 = io.StringIO()
                with contextlib.redirect_stdout(buf2):
                    res2 = ms.run_position_monitor(dry_run=False)
                self.assertEqual(res2["telegram_status"], "SKIPPED (notify_on_state_transition_only=true)")
                self.assertEqual(len(captured_payloads), 1)
            finally:
                ms.WATCHLIST_PATH = orig_wl
                ms.PAPER_WALLET_PATH = orig_pw
                ms.CACHE_PATH = orig_cache
                ms.CONFIG_PATH = orig_cfg
                ms.BASE_DIR = orig_base
                ms.DATA_DIR = orig_data
                ms.LATEST_SCAN_PATH = orig_ls
                ms.fetch_binance_klines = orig_fetch_k
                ms.fetch_orderbook_metrics = orig_fetch_ob
                ms.urllib.request.urlopen = orig_urlopen


class TestQuantScienceV11MinorFixes(unittest.TestCase):
    def test_ledoit_wolf_off_diagonal_shrinkage_not_pegged_and_hrp_prioritizes_eligible(self):
        # 1. Heterogeneous 2-block 20-asset / 30-bar matrix must NOT peg Ledoit-Wolf delta at 1.0
        rng = ms.random.Random(19)
        f1 = [rng.gauss(0.0, 0.03) for _ in range(30)]
        f2 = [rng.gauss(0.0, 0.03) for _ in range(30)]
        mat = []
        for t in range(30):
            row = []
            for j in range(20):
                fac = f1[t] if j < 10 else f2[t]
                row.append(0.85 * fac + 0.15 * rng.gauss(0.0, 0.015))
            mat.append(row)
        cov_lw, delta = ms._ledoit_wolf_shrink_cov(mat)
        self.assertEqual(len(cov_lw), 20)
        self.assertGreater(delta, 0.0)
        self.assertLess(delta, 0.90)

        # 2. HRP pool prioritizes non-falling-knife high-conviction eligible candidates over high-score falling knives
        pool = []
        for i in range(9):
            pool.append(
                {
                    "symbol": f"KNIFE{i}",
                    "benchmark": False,
                    "scores": {"total": 85.0},
                    "falling_knife_risk": True,
                    "posterior_win_prob_pct": 52.0,
                    "max_position_size_pct": 5.0,
                    "_log_returns_60d": [rng.gauss(0.0, 0.025) for _ in range(50)],
                }
            )
        pool.append(
            {
                "symbol": "TAO",
                "benchmark": False,
                "scores": {"total": 67.5},
                "falling_knife_risk": False,
                "posterior_win_prob_pct": 73.1,
                "bt_expectancy_pct": 10.7,
                "struct_rr_ratio": 1.6,
                "mc_cvar_95_pct": -30.0,
                "max_position_size_pct": 5.2,
                "_log_returns_60d": [rng.gauss(0.0, 0.03) for _ in range(50)],
            }
        )
        heat = ms.apply_portfolio_correlation_and_heat(pool, {"positions": []})
        self.assertIn("TAO", heat["hrp_weights"])
        self.assertIsNotNone(pool[-1]["hrp_weight_pct"])

    def test_wyckoff_sfp_rejects_failed_spring_and_doji_wick(self):
        base_bars = [
            {"open": 101.0, "high": 103.0, "low": 100.0 + (i % 3) * 0.4, "close": 101.5, "quote_volume": 1000.0}
            for i in range(35)
        ]
        spring_bar = {"open": 100.4, "high": 102.0, "low": 95.0, "close": 101.2, "quote_volume": 2200.0}
        # Fresh valid spring -> True with sfp_bars_ago == 0
        res_ok = ms.calc_wyckoff_sfp(base_bars + [spring_bar])
        self.assertTrue(res_ok["wyckoff_sfp_bullish"])
        self.assertEqual(res_ok["sfp_bars_ago"], 0)

        # Failed spring: next bar closes BELOW prior_low_30 (100.0) -> must return False
        failed_next = {"open": 100.8, "high": 101.0, "low": 97.5, "close": 98.8, "quote_volume": 1500.0}
        res_fail = ms.calc_wyckoff_sfp(base_bars + [spring_bar, failed_next])
        self.assertFalse(res_fail["wyckoff_sfp_bullish"])

        # Doji with tiny lower wick share (<40% of bar range) must be rejected
        doji_bar = {"open": 100.1, "high": 105.0, "low": 99.7, "close": 100.15, "quote_volume": 2500.0}
        res_doji = ms.calc_wyckoff_sfp(base_bars + [doji_bar])
        self.assertFalse(res_doji["wyckoff_sfp_bullish"])

    def test_intraday_high_tp1_day0_sl_guard_and_filled_tranche_alert_filter(self):
        wallet = ms.default_paper_wallet()
        wl = {
            "cooldown_days": 5,
            "positions": [
                {
                    "id": "2026-11-24-TEST",
                    "date_added": "2026-11-24",
                    "symbol": "TEST",
                    "name": "TestCoin",
                    "status": "PAPER_TRACKED",
                    "reference_spot_price": 10.0,
                    "blended_dca_target": 9.3,
                    "dca_tranche_1": [9.8, 10.2],
                    "dca_tranche_2": [9.0, 9.4],
                    "dca_tranche_3": [8.2, 8.6],
                    "cut_loss": 8.0,
                    "tp1": 12.0,
                    "tp2": 15.0,
                    "tp1_exit_pct": 50.0,
                    "sim_alloc_pct": 5.0,
                }
            ],
        }
        # 1. Day-0 (age_days == 0): yesterday's closed_1d_close below cut_loss must NOT stop out a brand-new position
        # Also filled Tranche 1 must NOT emit a DCA Tranche 1 price alert
        assets_d0 = {
            "TEST": {"price": 10.0, "closed_1d_close": 7.5, "low_24h": 9.9, "high_24h": 12.5, "bullish_divergence": False}
        }
        audited0, alerts0, _, _ = ms.evaluate_portfolio(date(2026, 11, 24), wl, assets_d0, paper_wallet=wallet)
        self.assertEqual(audited0[0]["status"], "PAPER_TRACKED")
        self.assertFalse(any("DCA Tranche 1" in a for a in alerts0))

        # 2. Day-1 (age_days == 1): intraday high_24h >= tp1 triggers TP1_HIT even if live_price pulled back below tp1
        assets_d1 = {
            "TEST": {"price": 11.4, "closed_1d_close": 10.2, "low_24h": 9.9, "high_24h": 12.25, "bullish_divergence": False}
        }
        audited1, alerts1, _, changed1 = ms.evaluate_portfolio(date(2026, 11, 25), wl, assets_d1, paper_wallet=wallet)
        self.assertTrue(changed1)
        self.assertEqual(audited1[0]["status"], "TP1_HIT")
        self.assertTrue(any("TARGET TP1" in a for a in alerts1))

    def test_register_pick_preserves_sim_state_and_dashboard_clean_formatting(self):
        # 1. Dashboard detail formatter renders commits_14d_sampled and N/A cleanly (never Nonec / Nonex / None%)
        sample = {
            "symbol": "TAO",
            "scores": {"total": 67.5},
            "conviction_index": 61.5,
            "confidence_tier": "HIGH_CONVICTION (4/4)",
            "hrp_weight_pct": 6.2,
            "pf_ratio": None,
            "fee_yield_pct": None,
            "fundamental_value_tier": "NO_FEE_DATA",
            "github": {"dev_status": "ACTIVE", "commits_14d_sampled": 24},
            "tvl_trend": {"organic_tvl_delta_30d_pct": None},
            "orderbook": {"spread_bps": 4.2, "bid_depth_2pct_usd": 450000.0, "obi_decayed": 0.12, "obi_status": "BALANCED"},
            "entry_4h": {"entry_4h_status": "STABILIZING", "rsi_4h": 50.0, "bos_4h_bull": False, "taker_buy_4h_pct": 51.0},
            "vpin": {"vpin_score": 0.09, "vpin_sell_toxicity": 0.03, "vpin_status": "BALANCED"},
            "cross_exchange": {"dispersion_bps": 10.0},
        }
        md_lines = "\n".join(ms._build_quant_details_lines([sample], "test"))
        self.assertIn("`24c`", md_lines)
        self.assertNotIn("Nonec", md_lines)
        self.assertNotIn("Nonex", md_lines)
        self.assertNotIn("None%", md_lines)
        self.assertIn("P/F `N/A` • Yield `N/A`", md_lines)

        # 2. register_pick metadata update on an already-initialized same-day position must NOT double-debit cash
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            wl_p = tmp_p / "watchlist_state.json"
            pw_p = tmp_p / "paper_wallet.json"
            ls_p = tmp_p / "latest_scan.json"
            db_p = tmp_p / "DASHBOARD.md"
            today_str = ms.datetime.now(ms.timezone.utc).astimezone().date().isoformat()
            pos_id = f"{today_str}-SOL"
            init_wl = {
                "cooldown_days": 5,
                "positions": [
                    {
                        "id": pos_id,
                        "date_added": today_str,
                        "symbol": "SOL",
                        "name": "Solana",
                        "status": "PAPER_TRACKED",
                        "auto_registered": True,
                        "sim_initialized": True,
                        "sim_budget_usd": 400.0,
                        "tranches_filled": [1],
                        "invested_usd": 160.0,
                        "cost_basis_remaining_usd": 160.0,
                        "total_qty_bought": 2.0,
                        "remaining_qty": 2.0,
                        "avg_entry_price": 80.0,
                        "realized_pnl_usd": 0.0,
                        "tp1_partial_executed": False,
                        "runner_status": "OPEN",
                        "reference_spot_price": 80.0,
                        "blended_dca_target": 76.0,
                        "dca_tranche_1": [78.0, 81.0],
                        "dca_tranche_2": [74.0, 77.0],
                        "dca_tranche_3": [70.0, 73.0],
                        "cut_loss": 65.0,
                        "tp1": 100.0,
                        "tp2": 120.0,
                        "tp1_exit_pct": 40.0,
                        "sim_alloc_pct": 4.0,
                    }
                ],
            }
            init_pw = ms.default_paper_wallet()
            init_pw["cash_balance_usd"] = 9840.0
            ms.save_json(wl_p, init_wl)
            ms.save_json(pw_p, init_pw)
            ms.save_json(
                ls_p,
                {
                    "assets": [
                        {
                            "symbol": "SOL",
                            "price": 80.0,
                            "closed_1d_close": 80.0,
                            "alg_blended_dca": 76.0,
                            "alg_dca1": [78.0, 81.0],
                            "alg_dca2": [74.0, 77.0],
                            "alg_dca3": [70.0, 73.0],
                            "alg_cut_loss": 65.0,
                            "alg_tp1_price": 100.0,
                            "alg_tp2_price": 120.0,
                            "alg_tp1_exit_pct": 40.0,
                            "max_position_size_pct": 4.0,
                            "posterior_win_prob_pct": 66.0,
                        }
                    ]
                },
            )
            orig_wl, orig_pw, orig_ls, orig_db = ms.WATCHLIST_PATH, ms.PAPER_WALLET_PATH, ms.LATEST_SCAN_PATH, ms.DASHBOARD_PATH
            try:
                ms.WATCHLIST_PATH, ms.PAPER_WALLET_PATH, ms.LATEST_SCAN_PATH, ms.DASHBOARD_PATH = wl_p, pw_p, ls_p, db_p
                args = ms.build_parser().parse_args(
                    ["--register-pick", "--symbol", "SOL", "--thesis", "Updated Stage-2 thesis", "--report", "reports/test.md"]
                )
                ms.register_pick(args)
                pw_after = ms.load_json(pw_p, {})
                wl_after = ms.load_json(wl_p, {})
                self.assertAlmostEqual(pw_after["cash_balance_usd"], 9840.0, places=2)
                self.assertTrue(wl_after["positions"][0]["sim_initialized"])
                self.assertEqual(wl_after["positions"][0]["tranches_filled"], [1])
                self.assertEqual(wl_after["positions"][0]["thesis_summary"], "Updated Stage-2 thesis")
            finally:
                ms.WATCHLIST_PATH, ms.PAPER_WALLET_PATH, ms.LATEST_SCAN_PATH, ms.DASHBOARD_PATH = orig_wl, orig_pw, orig_ls, orig_db


class TestQuantScienceV11ResilienceHardening(unittest.TestCase):
    """Regression tests for Quant Science v11.2.0 resilience & analytical fidelity upgrades."""

    def test_atomic_write_backup_and_corrupt_json_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            pw_p = Path(tmp) / "paper_wallet.json"
            bak_p = pw_p.with_suffix(".json.bak")
            ms.save_json(pw_p, {"cash_balance_usd": 9000.0, "rev": 1})
            self.assertFalse(bak_p.exists())
            ms.save_json(pw_p, {"cash_balance_usd": 8500.0, "rev": 2})
            self.assertTrue(bak_p.exists())
            self.assertEqual(ms.load_json(bak_p, {})["rev"], 1)
            # Corrupt primary file and verify load_json recovers from .bak
            pw_p.write_text("{corrupt_json_truncated", encoding="utf-8")
            recovered = ms.load_json(pw_p, {"cash_balance_usd": 10000.0, "rev": 0})
            self.assertEqual(recovered["rev"], 1)
            self.assertEqual(recovered["cash_balance_usd"], 9000.0)
            # Ensure no stray .tmp files left behind
            tmp_files = list(Path(tmp).glob("*.tmp"))
            self.assertEqual(tmp_files, [])

    def test_fail_closed_microstructure_gate_and_missing_btc_risk_off(self):
        # 1. Fail-closed when both Orderbook and 4H feeds are unavailable
        blind_asset = {
            "symbol": "SOL",
            "trade_eligible": True,
            "eligibility_reject_reasons": [],
            "orderbook": {"spread_bps": None, "bid_depth_2pct_usd": None, "obi_status": "UNAVAILABLE"},
            "entry_4h": {"intraday_4h_waterfall": False, "entry_4h_status": "UNAVAILABLE"},
            "tvl_trend": {},
            "vpin": {},
            "cross_exchange": {},
        }
        ms.apply_microstructure_hard_gate(blind_asset)
        self.assertTrue(blind_asset["microstructure_gate_reject"])
        self.assertFalse(blind_asset["trade_eligible"])
        self.assertTrue(any("fail-closed" in r for r in blind_asset["eligibility_reject_reasons"]))

        # 2. Dual-host fallback in fetch_orderbook_metrics (vision fails -> api.binance.com succeeds)
        def _mock_ob(url: str, **kwargs):
            if "data-api.binance.vision" in url:
                return None
            return {"bids": [["100.0", "500.0"]], "asks": [["100.05", "400.0"]]}

        with unittest.mock.patch.object(ms, "http_get_json_resilient", side_effect=_mock_ob):
            ob = ms.fetch_orderbook_metrics("SOLUSDT")
        self.assertIsNotNone(ob["spread_bps"])
        self.assertLess(ob["spread_bps"], 10.0)

        # 3. Missing BTC telemetry forces btc_risk_off = True (defensive Stand-Aside)
        cal = {"blackout_days_before": 2, "warning_days_before": 7, "events": [{"date": "2026-12-20", "name": "FOMC"}]}
        macro_none = ms.evaluate_macro_regime(date(2026, 11, 20), cal, None, {"value": 45})
        self.assertTrue(macro_none["btc_risk_off"])
        self.assertTrue(any("tidak tersedia" in n for n in macro_none["btc_notes"]))

        macro_no_px = ms.evaluate_macro_regime(date(2026, 11, 20), cal, {"price": None}, {"value": 45})
        self.assertTrue(macro_no_px["btc_risk_off"])

    def test_stale_cache_degraded_eligibility_and_homogeneous_rank_ic_horizon(self):
        # 1. Stale (>24h) vs fresh (<24h) cache fallback + open_time preservation
        row_7 = [1700000000000.0, 100.0, 105.0, 98.0, 102.0, 500000.0, 260000.0]
        stale_store = {
            "klines_SOLUSDT_1d": {
                "timestamp": ms.time.time() - (30.0 * 3600.0),
                "data": [row_7],
            }
        }
        fresh_store = {
            "klines_SOLUSDT_1d": {
                "timestamp": ms.time.time() - (2.0 * 3600.0),
                "data": [row_7],
            }
        }
        w_stale: list[str] = []
        w_fresh: list[str] = []
        with unittest.mock.patch.object(ms, "_fetch_binance_paginated", return_value=[]), unittest.mock.patch.object(
            ms, "http_get_json_resilient", return_value=None
        ):
            k_stale, src_stale = ms.fetch_binance_klines("SOLUSDT", "1d", 10, stale_store, w_stale)
            k_fresh, src_fresh = ms.fetch_binance_klines("SOLUSDT", "1d", 10, fresh_store, w_fresh)
        self.assertEqual(src_stale, "local_cache_stale")
        self.assertEqual(k_stale[0]["open_time"], 1700000000000.0)
        self.assertTrue(any("STALE CACHE WARNING" in w for w in w_stale))
        self.assertEqual(src_fresh, "local_cache")
        self.assertEqual(k_fresh[0]["open_time"], 1700000000000.0)

        # 2. evaluate_trade_eligibility blocks data_degraded & data_stale
        macro_ok = {"macro_blackout": False, "btc_risk_off": False, "market_overheated": False}
        good_asset = {
            "rsi_1d_closed": 40.0,
            "zscore_50d": -0.6,
            "structure": "Accumulation",
            "falling_knife_risk": False,
            "consensus_count": 3,
            "posterior_win_prob_pct": 62.0,
            "max_position_size_pct": 5.0,
            "data_degraded": False,
            "data_stale": False,
        }
        self.assertTrue(ms.evaluate_trade_eligibility(good_asset, macro_ok)["trade_eligible"])
        res_deg = ms.evaluate_trade_eligibility({**good_asset, "data_degraded": True}, macro_ok)
        self.assertFalse(res_deg["trade_eligible"])
        self.assertTrue(any("<200 candle" in r for r in res_deg["eligibility_reject_reasons"]))
        res_stl = ms.evaluate_trade_eligibility({**good_asset, "data_stale": True}, macro_ok)
        self.assertFalse(res_stl["trade_eligible"])
        self.assertTrue(any("cache usang" in r for r in res_stl["eligibility_reject_reasons"]))

        # 3. Homogeneous 7..21d Rank IC horizon ignores stale 60d-old snapshot with no forward snapshot
        today = date(2026, 11, 20)
        syms = [f"C{i}" for i in range(8)]
        snap_scores = {
            s: {"price": 100.0, "total": float(20 + i * 5), "technical": float(5 + i), "tokenomics": 10.0, "onchain": 10.0, "liquidity": 10.0}
            for i, s in enumerate(syms)
        }
        live_assets = {s: {"price": 100.0 + (i + 1) * 3.0} for i, s in enumerate(syms)}
        with tempfile.TemporaryDirectory() as tmp:
            hp = Path(tmp) / "scans_history.jsonl"
            lines = [
                ms.json.dumps({"date": (today - ms.timedelta(days=60)).isoformat(), "asset_scores": snap_scores}),
                ms.json.dumps({"date": (today - ms.timedelta(days=14)).isoformat(), "asset_scores": snap_scores}),
            ]
            hp.write_text("\n".join(lines) + "\n", encoding="utf-8")
            ic_res = ms.calc_spearman_rank_ic_and_weights(today, live_assets, history_path=hp)
            self.assertEqual(ic_res["snapshots_evaluated"], 1)

    def test_strict_pure_spot_cash_guard_prevents_overflow_debt(self):
        today = date(2026, 11, 20)
        # 1. DCA skipped when cash < $25
        pw_empty = ms.default_paper_wallet()
        pw_empty["cash_balance_usd"] = 10.0
        pos_skip = {
            "id": "2026-11-18-SOL",
            "symbol": "SOL",
            "sim_budget_usd": 500.0,
            "dca_tranche_2": [70.0, 75.0],
            "dca_tranche_3": [64.0, 69.0],
            "cut_loss": 60.0,
            "tranches_filled": [1],
            "invested_usd": 200.0,
            "cost_basis_remaining_usd": 200.0,
            "total_qty_bought": 2.5,
            "remaining_qty": 2.5,
            "avg_entry_price": 80.0,
        }
        alerts_skip: list[str] = []
        did_skip = ms._maybe_fill_paper_dca(today, pos_skip, 72.0, pw_empty, alerts_skip, age_days=2)
        self.assertFalse(did_skip)
        self.assertEqual(pw_empty["overflow_capital_deployed_usd"], 0.0)
        self.assertEqual(pw_empty["cash_balance_usd"], 10.0)
        self.assertTrue(any("CASH GUARD" in a for a in alerts_skip))

        # 2. DCA capped to remaining available cash ($100 < $175 planned T2), zero overflow
        pw_cap = ms.default_paper_wallet()
        pw_cap["cash_balance_usd"] = 100.0
        pos_cap = dict(pos_skip)
        pos_cap["tranches_filled"] = [1]
        alerts_cap: list[str] = []
        did_cap = ms._maybe_fill_paper_dca(today, pos_cap, 72.0, pw_cap, alerts_cap, age_days=2)
        self.assertTrue(did_cap)
        self.assertEqual(pw_cap["cash_balance_usd"], 0.0)
        self.assertEqual(pw_cap["overflow_capital_deployed_usd"], 0.0)
        self.assertAlmostEqual(pos_cap["invested_usd"], 300.0, places=2)

        # 3. auto_register_daily_paper_picks skips new entry when cash < required T1
        pw_low = ms.default_paper_wallet()
        pw_low["cash_balance_usd"] = 50.0
        wl_low = {"cooldown_days": 5, "positions": []}
        cand = {
            "symbol": "QNT",
            "name": "Quant",
            "price": 70.0,
            "max_position_size_pct": 5.0,
            "alg_tp1_price": 85.0,
            "alg_tp2_price": 100.0,
            "alg_cut_loss": 60.0,
            "alg_blended_dca": 68.0,
            "alg_dca1": [69.0, 71.0],
            "alg_dca2": [66.0, 68.0],
            "alg_dca3": [62.0, 65.0],
            "scores": {"total": 75.0},
            "posterior_win_prob_pct": 62.0,
        }
        r_alerts: list[str] = []
        added = ms.auto_register_daily_paper_picks(
            today, [cand], wl_low, pw_low, {"QNT": cand}, {**ms.DEFAULT_CONFIG, "dip_sleeve_max_slots": 2}, r_alerts
        )
        self.assertEqual(added, 0)
        self.assertEqual(pw_low["overflow_capital_deployed_usd"], 0.0)
        self.assertTrue(any("CASH GUARD" in a for a in r_alerts))

    def test_configurable_portfolio_heat_and_optimal_8_slot_capacity(self):
        # Verify Optimal defaults (8 slots, 10% heat, 2 per sector) & configurable override
        self.assertEqual(ms.DEFAULT_CONFIG["max_active_paper_positions"], 8)
        self.assertEqual(ms.DEFAULT_CONFIG["max_positions_per_sector"], 2)
        self.assertAlmostEqual(ms.DEFAULT_CONFIG["max_portfolio_heat_pct"], 10.0, places=2)

        wl = {
            "positions": [
                {
                    "id": f"2026-11-20-{sym}",
                    "symbol": sym,
                    "status": "PAPER_TRACKED",
                    "sim_alloc_pct": 6.0,
                    "reference_spot_price": 100.0,
                    "cut_loss": 85.0,  # 0.90% heat each -> 5 * 0.90 = 4.50%
                }
                for sym in ("SOL", "TRX", "XRP", "ZEC", "RENDER")
            ]
        }
        assets = [{"symbol": "LINK", "benchmark": False, "btc_r2_30d": 0.5, "scores": {"total": 78.0}, "max_position_size_pct": 8.0, "_log_returns_60d": []}]
        heat_def = ms.apply_portfolio_correlation_and_heat(assets, wl, config=ms.DEFAULT_CONFIG)
        self.assertAlmostEqual(heat_def["max_heat_pct"], 10.0, places=2)
        self.assertAlmostEqual(heat_def["current_heat_pct"], 4.5, places=2)
        self.assertAlmostEqual(heat_def["remaining_heat_pct"], 5.5, places=2)
        self.assertFalse(heat_def["heat_capped"])

        # Custom config override (e.g. 8.0% heat) propagates cleanly to monitor report too
        heat_custom = ms.apply_portfolio_correlation_and_heat(
            assets, wl, config={**ms.DEFAULT_CONFIG, "max_portfolio_heat_pct": 8.0}
        )
        self.assertAlmostEqual(heat_custom["max_heat_pct"], 8.0, places=2)
        self.assertAlmostEqual(heat_custom["remaining_heat_pct"], 3.5, places=2)
        rep = ms._format_position_monitor_report(
            "2026-11-26T23:00:00+03:00",
            ms.summarize_paper_wallet(date(2026, 11, 26), ms.default_paper_wallet(), []),
            heat_custom,
            [],
            [],
            False,
            [],
            "SKIPPED",
        )
        self.assertIn("4.50% / 8.0% max", rep)

    def test_institutional_backtest_realism_psr_true_sortino_bootstrap_and_benchmarks(self):
        # 1. Probabilistic Sharpe Ratio (PSR) cleanly separates strong positive drift from noisy zero-mean returns
        pos_rets = [0.008 if i % 3 != 0 else -0.003 for i in range(180)]
        flat_rets = [0.01 if i % 2 == 0 else -0.01 for i in range(180)]
        psr_pos = ms._calc_probabilistic_sharpe_ratio(pos_rets)
        psr_flat = ms._calc_probabilistic_sharpe_ratio(flat_rets)
        self.assertIsNotNone(psr_pos)
        self.assertGreater(psr_pos, 95.0)
        self.assertAlmostEqual(psr_flat, 50.0, delta=5.0)

        # 2. Deterministic Circular Block Bootstrap CI is reproducible and properly ordered (lo <= hi)
        ci1 = ms._calc_block_bootstrap_portfolio_ci(pos_rets, n_boot=120, block_len=15, seed=42)
        ci2 = ms._calc_block_bootstrap_portfolio_ci(pos_rets, n_boot=120, block_len=15, seed=42)
        self.assertEqual(ci1, ci2)
        self.assertLessEqual(ci1["roi_lo_pct"], ci1["roi_hi_pct"])
        self.assertLessEqual(ci1["sharpe_lo"], ci1["sharpe_hi"])
        self.assertLessEqual(ci1["max_dd_worst_95_pct"], 0.0)

        # 3. Full backtest emits Next-Bar Open + slippage, True Sortino (>= Sharpe when positively skewed), benchmarks, yearly & regime breakdown
        base_ts = int(ms.datetime(2025, 1, 1, tzinfo=ms.timezone.utc).timestamp() * 1000)

        def _mk_series(base_px: float, phase: float, n: int = 240):
            rows = []
            for t in range(n):
                wave = math.sin(t * 0.22 + phase)
                c = base_px * (1.0 + 0.0012 * t) * (1.0 + 0.14 * wave)
                rows.append({
                    "open_time": base_ts + t * 86400000,
                    "open": round(c * 0.996, 4),
                    "high": round(c * 1.038, 4),
                    "low": round(c * 0.964, 4),
                    "close": round(c, 4),
                    "quote_volume": 50_000_000.0,
                    "taker_buy_quote": 26_000_000.0,
                })
            return rows

        klines = {
            "BTC": _mk_series(60000.0, 0.0),
            "SOL": _mk_series(100.0, 0.9),
            "LINK": _mk_series(15.0, 2.2),
            "NEAR": _mk_series(4.0, 3.6),
        }
        bt = ms.run_portfolio_walk_forward_backtest(klines, config={**ms.DEFAULT_CONFIG, "dip_sleeve_max_slots": 2}, initial_capital=10000.0)
        self.assertIn("Next-Bar Open[t+1]", bt["execution_model"])
        self.assertGreater(bt["total_trades"], 0)
        self.assertGreater(bt["total_slippage_paid_usd"], 0.0)
        self.assertIsNotNone(bt["sharpe_t_stat"])
        self.assertIsNotNone(bt["probabilistic_sharpe_pct"])
        self.assertIsNotNone(bt["ulcer_index"])
        self.assertIsNotNone(bt["avg_hold_days"])
        self.assertIn("btc_bh", bt["benchmarks"])
        self.assertIn("ew_altcoins_bh", bt["benchmarks"])
        self.assertIn("2025", bt["yearly_roi_pct"])
        self.assertIn("bull_days", bt["regime_breakdown"])
        self.assertIsNotNone(bt["bootstrap_95ci"]["roi_lo_pct"])
        # True Sortino (dividing by N) must be >= Sharpe when strategy has positive mean return
        if bt["sharpe_ratio"] and bt["sharpe_ratio"] > 0 and bt["sortino_ratio"] is not None:
            self.assertGreaterEqual(bt["sortino_ratio"], bt["sharpe_ratio"])

        # 4. CPCV default embargo_bars is 20 (hold-aligned) and runs cleanly with Next-Bar Open
        cpcv = ms.run_cpcv_pbo_audit(klines, config=ms.DEFAULT_CONFIG)
        self.assertEqual(cpcv["embargo_bars"], 20)
        self.assertEqual(cpcv["status"], "OK")
        self.assertEqual(cpcv["n_combinations"], 15)

    def test_rolling_90d_circuit_breaker_resets_after_window_and_entry_regime_autopsy(self):
        # 1. Stale ATH >90d ago ($12,000) does NOT trap Rolling-90D CB when recent 90d curve stabilized at $10,200 -> $9,800 (-3.9%)
        wl = {"positions": []}
        wallet_stale_ath = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [
                {"date": "2026-05-01", "equity_usd": 12000.0},  # >90d old ATH (should roll off!)
                {"date": "2026-09-15", "equity_usd": 10200.0},
                {"date": "2026-11-26", "equity_usd": 9800.0},   # -3.92% vs 90d peak (>-10% threshold)
            ],
        }
        assets_clean = [
            {"symbol": "QNT", "benchmark": False, "btc_r2_30d": 0.4, "scores": {"total": 78.0}, "max_position_size_pct": 8.0, "_log_returns_60d": []}
        ]
        legacy_cb_cfg = {**ms.DEFAULT_CONFIG, "equity_curve_ema_days": 0}
        heat_ok = ms.apply_portfolio_correlation_and_heat(assets_clean, wl, paper_wallet=wallet_stale_ath, config=legacy_cb_cfg)
        self.assertFalse(heat_ok["circuit_breaker_active"])
        self.assertAlmostEqual(heat_ok["circuit_breaker_drawdown_pct"], -3.92, places=2)
        self.assertAlmostEqual(assets_clean[0]["max_position_size_pct"], 8.0, places=1)

        # 2. Recent crash within 90d ($11,000 -> $9,790 = -11.0% <= -10.0%) triggers Rolling-90D CB (0.5x)
        wallet_crash = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [
                {"date": "2026-10-15", "equity_usd": 11000.0},
                {"date": "2026-11-26", "equity_usd": 9790.0},
            ],
        }
        assets_crash = [
            {"symbol": "QNT", "benchmark": False, "btc_r2_30d": 0.4, "scores": {"total": 78.0}, "max_position_size_pct": 8.0, "_log_returns_60d": []}
        ]
        heat_cb = ms.apply_portfolio_correlation_and_heat(assets_crash, wl, paper_wallet=wallet_crash, config=legacy_cb_cfg)
        self.assertTrue(heat_cb["circuit_breaker_active"])
        self.assertAlmostEqual(heat_cb["circuit_breaker_drawdown_pct"], -11.0, places=2)
        self.assertAlmostEqual(assets_crash[0]["max_position_size_pct"], 4.0, places=1)

        # 3. Backtest populates entry_regime_breakdown and labels Rolling-90D DD CB
        base_ts = int(ms.datetime(2025, 1, 1, tzinfo=ms.timezone.utc).timestamp() * 1000)

        def _mk(px: float, ph: float, n: int = 260):
            return [
                {
                    "open_time": base_ts + t * 86400000,
                    "open": round(px * (1.0 + 0.15 * math.sin(t * 0.2 + ph)) * 0.997, 4),
                    "high": round(px * (1.0 + 0.15 * math.sin(t * 0.2 + ph)) * 1.035, 4),
                    "low": round(px * (1.0 + 0.15 * math.sin(t * 0.2 + ph)) * 0.965, 4),
                    "close": round(px * (1.0 + 0.15 * math.sin(t * 0.2 + ph)), 4),
                    "quote_volume": 40_000_000.0,
                    "taker_buy_quote": 21_000_000.0,
                }
                for t in range(n)
            ]

        bt = ms.run_portfolio_walk_forward_backtest(
            {"BTC": _mk(60000.0, 0.0), "SOL": _mk(100.0, 1.0), "LINK": _mk(15.0, 2.5)},
            config={**legacy_cb_cfg, "dip_sleeve_max_slots": 2},
        )
        self.assertIn("Rolling-90D DD CB -10.0%", bt["execution_model"])
        self.assertIsInstance(bt.get("entry_regime_breakdown"), dict)
        self.assertGreater(len(bt["entry_regime_breakdown"]), 0)

    def test_per_asset_backtest_realism_parity_and_auto_portfolio_sync(self):
        # 1. Per-asset _simulate_3tranche_trade uses Next-Bar Open[t+1] (not close[t]), slippage, & no same-bar TP1+TP2
        # Bar 0 close=100, Bar 1 open=110 (gap up), huge high=160 -> TP2 hit disallowed on same bar as TP1; must exit Bar 2
        opens = [100.0, 110.0, 115.0, 115.0]
        highs = [101.0, 160.0, 160.0, 160.0]
        lows = [99.0, 90.0, 112.0, 112.0]  # Bar 1 low=90 would trigger DCA if optimistic, must NOT trigger DCA when TP1 hit same bar!
        closes = [100.0, 120.0, 140.0, 140.0]
        ret_pess, exit_bar = ms._simulate_3tranche_trade(
            highs, lows, closes, 0, atr_t=5.0, end_k=3, fee_side=0.00125,
            opens=opens, entry_slip_bps=10.0, sl_slip_bps=25.0,
        )
        # Because Bar 1 cannot do TP1+TP2 on the same bar, exit must be >= Bar 2
        self.assertGreaterEqual(exit_bar, 2)
        # Compute exact expected return: entry1 = 110 * 1.001 = 110.11; tp1 = 120.11; tp2 = 129.11
        # Since no DCA allowed after TP1 hit at bar 1, 50% sold @ tp1 (120.11) on Bar 1, 50% sold @ tp2 (129.11) on Bar 2
        e1 = 110.0 * 1.001
        tp1_ex = e1 + 10.0
        tp2_ex = e1 + 19.0
        exp_cash_out = (0.5 * (0.40 / e1) * tp1_ex + 0.5 * (0.40 / e1) * tp2_ex) * (1.0 - 0.00125)
        exp_cash_in = 0.40 * (1.0 + 0.00125)
        exp_ret = ((exp_cash_out - exp_cash_in) / exp_cash_in) * 100.0
        self.assertAlmostEqual(ret_pess, exp_ret, places=4)

        # 2. Stop-loss applies adverse SL slippage (sl_slip_bps=25 -> lower return than 0 slippage)
        o_sl = [100.0, 100.0, 80.0, 80.0]
        h_sl = [101.0, 101.0, 81.0, 81.0]
        l_sl = [99.0, 99.0, 79.0, 79.0]
        c_sl = [100.0, 99.0, 80.0, 80.0]
        ret_sl_0, _ = ms._simulate_3tranche_trade(h_sl, l_sl, c_sl, 0, atr_t=5.0, end_k=3, opens=o_sl, entry_slip_bps=0.0, sl_slip_bps=0.0)
        ret_sl_25, ex_sl = ms._simulate_3tranche_trade(h_sl, l_sl, c_sl, 0, atr_t=5.0, end_k=3, opens=o_sl, entry_slip_bps=10.0, sl_slip_bps=25.0)
        self.assertEqual(ex_sl, 2)
        self.assertLess(ret_sl_25, ret_sl_0 - 0.20)

        # 3. Auto-portfolio backtest helper writes synchronized PORTFOLIO_BACKTEST.md & JSON cleanly
        base_ts = int(ms.datetime(2025, 1, 1, tzinfo=ms.timezone.utc).timestamp() * 1000)

        def _mk(px: float, ph: float, n: int = 240):
            return [
                {
                    "open_time": base_ts + t * 86400000,
                    "open": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 0.996, 4),
                    "high": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 1.036, 4),
                    "low": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 0.964, 4),
                    "close": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)), 4),
                    "quote_volume": 45_000_000.0,
                    "taker_buy_quote": 23_000_000.0,
                }
                for t in range(n)
            ]

        kmap = {"BTC": _mk(60000.0, 0.0), "SOL": _mk(100.0, 1.0), "LINK": _mk(15.0, 2.4)}
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            orig_md, orig_js = ms.PORTFOLIO_BACKTEST_MD_PATH, ms.PORTFOLIO_BACKTEST_JSON_PATH
            try:
                ms.PORTFOLIO_BACKTEST_MD_PATH = tpath / "PORTFOLIO_BACKTEST.md"
                ms.PORTFOLIO_BACKTEST_JSON_PATH = tpath / "portfolio_backtest_latest.json"
                res = ms.generate_portfolio_backtest_artifacts(kmap, config=ms.DEFAULT_CONFIG, dry_run=False, quiet=True)
                self.assertTrue(ms.PORTFOLIO_BACKTEST_MD_PATH.exists())
                self.assertTrue(ms.PORTFOLIO_BACKTEST_JSON_PATH.exists())
                self.assertIn(f"Quant Science v{ms.SCANNER_VERSION}", ms.PORTFOLIO_BACKTEST_MD_PATH.read_text(encoding="utf-8"))
                self.assertIsNotNone(res.get("cpcv_pbo_audit"))
            finally:
                ms.PORTFOLIO_BACKTEST_MD_PATH, ms.PORTFOLIO_BACKTEST_JSON_PATH = orig_md, orig_js

    def test_v1141_minor_fixes_open_position_filter_dashboard_and_discovery(self):
        # 1. Open active positions are excluded from new-entry candidates even after cooldown expires
        pool = [
            {"symbol": "ICP", "trade_eligible": True},
            {"symbol": "RENDER", "trade_eligible": True},
            {"symbol": "LINK", "trade_eligible": True},
            {"symbol": "TAO", "trade_eligible": True},
        ]
        filtered = ms.filter_new_entry_candidates(pool, cooldown_symbols={"ICP"}, active_symbols=["render", "ICP"])
        self.assertEqual([a["symbol"] for a in filtered], ["LINK", "TAO"])

        # 2. Active GitHub repo for TAO & ZEC excluded under Indonesia/Tokocrypto regulation
        u_map = {c["symbol"]: c["github_repo"] for c in ms.UNIVERSE}
        self.assertEqual(u_map.get("TAO"), "RaoFoundation/subtensor")
        self.assertNotIn("ZEC", u_map)
        self.assertEqual(ms.DEFAULT_CONFIG["version"], ms.SCANNER_VERSION)

        # 3. DASHBOARD.md polish: single AR badge, slot cap, Rolling-90D CB, 1500D backtest row, dynamic heat_max glossary
        with tempfile.TemporaryDirectory() as tmp:
            orig_dash = ms.DASHBOARD_PATH
            try:
                ms.DASHBOARD_PATH = Path(tmp) / "DASHBOARD.md"
                ms.write_dashboard(
                    "2026-11-28T15:00:00+03:00",
                    {"value": 25, "classification": "Fear", "delta_1d": 2},
                    {"regime": "NORMAL_SPOT_SCAN", "verdict_rule": "OK", "upcoming_events": []},
                    None,
                    None,
                    [],
                    {"total_count": 7, "active_count": 7, "win_rate_pct": None, "brier_score": None},
                    {
                        "current_heat_pct": 8.04,
                        "max_heat_pct": 10.0,
                        "remaining_heat_pct": 1.96,
                        "max_active_positions": 8,
                        "max_per_sector": 2,
                        "sector_counts": {},
                        "circuit_breaker_active": False,
                        "circuit_breaker_drawdown_pct": 0.0,
                        "circuit_breaker_window_days": 90,
                        "circuit_breaker_threshold_pct": -10.0,
                        "absorption_ratio": 0.698,
                        "absorption_ratio_zscore": 0.71,
                        "absorption_lw_delta": 1.0,
                        "absorption_fragility_alert": False,
                        "absorption_assets_used": 25,
                    },
                    [],
                    [],
                    [],
                    portfolio_bt_summary={
                        "net_roi_pct": 44.70,
                        "max_drawdown_pct": -23.19,
                        "sharpe_ratio": 0.56,
                        "probabilistic_sharpe_pct": 86.8,
                        "pbo_pct": 13.3,
                        "overfit_verdict": "LOW_OVERFIT_RISK",
                    },
                )
                dash_txt = ms.DASHBOARD_PATH.read_text(encoding="utf-8")
                self.assertIn(f"Quant Science v{ms.SCANNER_VERSION}", dash_txt)
                self.assertIn("(**7 / 8** Aktif)", dash_txt)
                self.assertIn("(90D DD `0.00%` / `-10%`)", dash_txt)
                self.assertIn("| **Spectral Absorption (Ledoit–Wolf)** | 🟢 Normal | `AR=0.698`", dash_txt)
                self.assertNotIn("🟢 Normal | 🟢 Normal", dash_txt)
                self.assertIn("**Backtest Portofolio 1500D**", dash_txt)
                self.assertIn("Net ROI **`+44.70%`**", dash_txt)
                self.assertIn("maksimal `10.0%` risiko paralel", dash_txt)
                self.assertNotIn("maksimal `6.0%`", dash_txt)
            finally:
                ms.DASHBOARD_PATH = orig_dash

        # 4. discover_candidates.py word-boundary blacklist + config slippage/fee forwarding
        import discover_candidates as dc

        ok_beta, _ = dc.classify_external_pre_screen({"symbol": "BETA", "id": "beta-network", "name": "Beta Network", "current_price": 2.5})
        ok_cat_sub, _ = dc.classify_external_pre_screen({"symbol": "CTLY", "id": "catalyst-protocol", "name": "Catalyst Protocol", "current_price": 3.0})
        bad_cat_word, _ = dc.classify_external_pre_screen({"symbol": "MEOW", "id": "cat-coin", "name": "Cat Coin", "current_price": 0.5})
        bad_usd_word, _ = dc.classify_external_pre_screen({"symbol": "XUSD", "id": "synthetic-usd", "name": "Synthetic USD", "current_price": 2.0})
        bad_doge_sub, _ = dc.classify_external_pre_screen({"symbol": "BDOGE", "id": "babydoge", "name": "BabyDoge", "current_price": 0.01})
        self.assertTrue(ok_beta)
        self.assertTrue(ok_cat_sub)
        self.assertFalse(bad_cat_word)
        self.assertFalse(bad_usd_word)
        self.assertFalse(bad_doge_sub)

        captured_bt_kwargs: dict[str, Any] = {}
        orig_fetch = ms.fetch_binance_klines
        orig_bt = ms.run_walk_forward_backtest
        try:
            fake_candles = [
                {"open": 10.0, "high": 10.5, "low": 9.5, "close": 10.0 + (i % 5) * 0.1, "quote_volume": 50_000_000.0}
                for i in range(400)
            ]
            ms.fetch_binance_klines = lambda *a, **kw: (fake_candles, "MOCK")

            def _fake_bt(highs, lows, closes, opens=None, entry_slip_bps=10.0, sl_slip_bps=25.0, fee_bps=12.5):
                captured_bt_kwargs.update({
                    "entry_slip_bps": entry_slip_bps,
                    "sl_slip_bps": sl_slip_bps,
                    "fee_bps": fee_bps,
                })
                return {"bt_signals": 12, "bt_win_rate_pct": 60.0, "bt_expectancy_pct": 5.0, "bt_pvalue": 0.1, "bt_regime_stable": True}

            ms.run_walk_forward_backtest = _fake_bt
            custom_cfg = {**ms.DEFAULT_CONFIG, "dip_sleeve_max_slots": 2, "backtest_entry_slippage_bps": 15.0, "backtest_sl_slippage_bps": 30.0, "paper_fee_bps": 20.0}
            res_cand = dc.evaluate_external_candidate(
                {"symbol": "TEST", "id": "test-coin", "name": "Test", "market_cap": 500_000_000, "total_volume": 30_000_000, "current_price": 10.0},
                {"TESTUSDT"},
                config=custom_cfg,
            )
            self.assertIsNotNone(res_cand)
            self.assertEqual(captured_bt_kwargs, {"entry_slip_bps": 15.0, "sl_slip_bps": 30.0, "fee_bps": 20.0})
        finally:
            ms.fetch_binance_klines = orig_fetch
            ms.run_walk_forward_backtest = orig_bt

    def test_v1150_abdi_ranaldo_chl_spread_and_cgw_volume_reversal(self):
        # 1. Abdi & Ranaldo (2017, RFS) causal 21D CHL effective spread: tight liquid bars vs wide illiquid bounce
        tight_bars = [
            {"open": 100.0, "high": 100.6, "low": 99.4, "close": 100.1 if i % 2 == 0 else 99.9, "quote_volume": 50_000_000.0}
            for i in range(35)
        ]
        res_tight = ms.calc_abdi_ranaldo_and_cgw(tight_bars, max_spread_bps=250.0)
        self.assertIsNotNone(res_tight["ar_spread_21d_bps"])
        self.assertLess(res_tight["ar_spread_21d_bps"], 100.0)
        self.assertFalse(res_tight["ar_spread_illiquid_alert"])

        # Alternating bid-ask close bounces near high/low with wide mid-range shift -> wide CHL effective spread
        wide_bars = [
            {
                "open": 100.0,
                "high": 112.0 if i % 2 == 0 else 101.0,
                "low": 99.0 if i % 2 == 0 else 88.0,
                "close": 111.5 if i % 2 == 0 else 88.5,
                "quote_volume": 10_000_000.0,
            }
            for i in range(35)
        ]
        res_wide = ms.calc_abdi_ranaldo_and_cgw(wide_bars, max_spread_bps=250.0)
        self.assertIsNotNone(res_wide["ar_spread_21d_bps"])
        self.assertGreaterEqual(res_wide["ar_spread_21d_bps"], 250.0)
        self.assertTrue(res_wide["ar_spread_illiquid_alert"])

        # Eligibility gate must reject assets tripping ar_spread_illiquid_alert
        elig_rej = ms.evaluate_trade_eligibility(
            {
                "rsi_1d_closed": 34.0,
                "zscore_50d": -1.8,
                "consensus_count": 3,
                "posterior_win_prob_pct": 66.0,
                "max_position_size_pct": 8.0,
                "ar_spread_21d_bps": res_wide["ar_spread_21d_bps"],
                "ar_spread_max_bps": 250.0,
                "ar_spread_illiquid_alert": True,
            },
            {"regime": "NORMAL_SPOT_SCAN"},
        )
        self.assertFalse(elig_rej["trade_eligible"])
        self.assertTrue(any("Abdi-Ranaldo" in r for r in elig_rej["eligibility_reject_reasons"]))

        # 2. Campbell, Grossman & Wang (1993, QJE) Volume-Shock Reversal Interaction
        # High-volume pullback (3x volume on -10% 3-day drop) -> strong positive reversal score & capitulation flag
        cgw_hi = [
            {"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "quote_volume": 10_000_000.0}
            for _ in range(32)
        ] + [
            {"open": 98.0, "high": 99.0, "low": 95.0, "close": 96.0, "quote_volume": 30_000_000.0},
            {"open": 96.0, "high": 96.5, "low": 92.0, "close": 93.0, "quote_volume": 32_000_000.0},
            {"open": 93.0, "high": 94.0, "low": 89.0, "close": 90.0, "quote_volume": 35_000_000.0},
        ]
        # Low-volume bleed (0.4x volume on identical -10% drop) -> negative reversal score (slow drift, no forced liquidation)
        cgw_lo = [
            {"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "quote_volume": 10_000_000.0}
            for _ in range(32)
        ] + [
            {"open": 98.0, "high": 99.0, "low": 95.0, "close": 96.0, "quote_volume": 4_000_000.0},
            {"open": 96.0, "high": 96.5, "low": 92.0, "close": 93.0, "quote_volume": 4_000_000.0},
            {"open": 93.0, "high": 94.0, "low": 89.0, "close": 90.0, "quote_volume": 4_000_000.0},
        ]
        r_hi = ms.calc_abdi_ranaldo_and_cgw(cgw_hi)
        r_lo = ms.calc_abdi_ranaldo_and_cgw(cgw_lo)
        self.assertGreater(r_hi["cgw_vol_reversal"], 4.0)
        self.assertTrue(r_hi["cgw_capitulation_reversal"])
        self.assertLess(r_lo["cgw_vol_reversal"], 0.0)
        self.assertFalse(r_lo["cgw_capitulation_reversal"])

        # Conviction index ranks high-volume capitulation bounce + tight CHL spread higher than low-volume bleed
        base_asset = {"scores": {"total": 70.0}, "posterior_win_prob_pct": 65.0, "bt_expectancy_pct": 5.0, "struct_rr_ratio": 2.0, "mc_cvar_95_pct": -22.0}
        c_hi = ms.calc_conviction_index({**base_asset, "cgw_vol_reversal": r_hi["cgw_vol_reversal"], "ar_spread_21d_bps": 85.0})
        c_lo = ms.calc_conviction_index({**base_asset, "cgw_vol_reversal": r_lo["cgw_vol_reversal"], "ar_spread_21d_bps": 190.0})
        self.assertGreater(c_hi, c_lo)

        # 3. Portfolio backtest parity exposes ar_spread_blocked & execution_model tags
        base_ts = int(ms.datetime(2025, 1, 1, tzinfo=ms.timezone.utc).timestamp() * 1000)

        def _mk(px: float, ph: float, n: int = 220):
            return [
                {
                    "open_time": base_ts + t * 86400000,
                    "open": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 0.996, 4),
                    "high": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 1.036, 4),
                    "low": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 0.964, 4),
                    "close": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)), 4),
                    "quote_volume": 40_000_000.0,
                    "taker_buy_quote": 21_000_000.0,
                }
                for t in range(n)
            ]

        bt = ms.run_portfolio_walk_forward_backtest(
            {"BTC": _mk(60000.0, 0.0), "SOL": _mk(100.0, 1.0), "LINK": _mk(15.0, 2.4)},
            config=ms.DEFAULT_CONFIG,
        )
        self.assertIn("Abdi-Ranaldo CHL", bt["execution_model"])
        self.assertIn("CGW VolRev", bt["execution_model"])
        self.assertIn("ar_spread_blocked", bt)

    def test_v1151_macro_aware_dca_freeze_live_and_backtest(self):
        # 1. Live evaluate_portfolio freezes DCA T2/T3 on macro block while preserving SL protection
        today = date(2026, 12, 5)
        wallet = {
            "initial_balance_usd": 10000.0,
            "cash_balance_usd": 9600.0,
            "realized_profit_usd": 0.0,
            "realized_loss_usd": 0.0,
            "net_realized_pnl_usd": 0.0,
            "total_fees_paid_usd": 0.0,
            "trade_history": [],
            "equity_curve": [],
        }
        pos = {
            "id": "2026-12-01-SOL",
            "date_added": "2026-12-01",
            "symbol": "SOL",
            "name": "Solana",
            "status": "PAPER_TRACKED",
            "reference_spot_price": 100.0,
            "blended_dca_target": 95.0,
            "dca_tranche_1": [98.0, 101.0],
            "dca_tranche_2": [92.0, 95.0],
            "dca_tranche_3": [86.0, 90.0],
            "cut_loss": 80.0,
            "tp1": 120.0,
            "tp2": 140.0,
            "sim_initialized": True,
            "sim_budget_usd": 1000.0,
            "tranches_filled": [1],
            "invested_usd": 400.0,
            "cost_basis_remaining_usd": 400.0,
            "total_qty_bought": 4.0,
            "remaining_qty": 4.0,
            "avg_entry_price": 100.0,
            "realized_pnl_usd": 0.0,
            "tp1_partial_executed": False,
        }
        wl = {"positions": [pos]}
        # Price drops into T2+T3 zone ($88) during EXTREME_RISK_OFF (still above SL $80)
        assets_map = {"SOL": {"price": 88.0, "closed_1d_close": 89.0, "low_24h": 87.0, "high_24h": 92.0}}
        _, alerts, _, changed = ms.evaluate_portfolio(
            today, wl, assets_map, paper_wallet=wallet, freeze_dca=True, freeze_reason="EXTREME_RISK_OFF"
        )
        self.assertEqual(pos["tranches_filled"], [1])
        self.assertEqual(wallet["cash_balance_usd"], 9600.0)
        self.assertTrue(any("[DCA FREEZE - SOL]" in a for a in alerts))
        self.assertFalse(changed)

        # Cut-Loss MUST still execute even when freeze_dca=True
        assets_sl = {"SOL": {"price": 78.0, "closed_1d_close": 78.0, "low_24h": 77.0, "high_24h": 82.0}}
        _, alerts_sl, _, changed_sl = ms.evaluate_portfolio(
            today, wl, assets_sl, paper_wallet=wallet, freeze_dca=True, freeze_reason="EXTREME_RISK_OFF"
        )
        self.assertEqual(pos["status"], "STOPPED_OUT")
        self.assertTrue(changed_sl)
        self.assertTrue(any("STOPPED_OUT" in a for a in alerts_sl))

        # 2. Portfolio backtest parity exposes dca_frozen_count & Macro-Aware DCA Freeze tag
        base_ts = int(ms.datetime(2025, 1, 1, tzinfo=ms.timezone.utc).timestamp() * 1000)

        def _mk(px: float, ph: float, n: int = 220):
            return [
                {
                    "open_time": base_ts + t * 86400000,
                    "open": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 0.996, 4),
                    "high": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 1.036, 4),
                    "low": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)) * 0.964, 4),
                    "close": round(px * (1.0 + 0.14 * math.sin(t * 0.22 + ph)), 4),
                    "quote_volume": 40_000_000.0,
                    "taker_buy_quote": 21_000_000.0,
                }
                for t in range(n)
            ]

        bt = ms.run_portfolio_walk_forward_backtest(
            {"BTC": _mk(60000.0, 0.0), "SOL": _mk(100.0, 1.0), "LINK": _mk(15.0, 2.4)},
            config=ms.DEFAULT_CONFIG,
        )
        self.assertIn("Macro-Aware DCA Freeze", bt["execution_model"])
        self.assertIn("dca_frozen_count", bt)

    def test_v1200_dual_engine_donchian_chandelier_live_and_backtest(self):
        # 1. Causal Donchian 20D High Breakout & Chandelier Exit calculation
        bars = [{"open": 100.0, "high": 105.0, "low": 98.0, "close": 101.0} for _ in range(25)]
        bars.append({"open": 104.0, "high": 112.0, "low": 103.0, "close": 110.0})
        dc = ms.calc_donchian_chandelier(bars, atr_14=3.0, cmf_20d=0.15)
        self.assertTrue(dc["donchian_breakout_bull"])
        self.assertAlmostEqual(dc["donchian_high_20d"], 105.0, places=2)
        self.assertAlmostEqual(dc["chandelier_stop_price"], 112.0 - 10.5, places=2)

        # 2. Trend eligibility allows breakout during market_overheated, blocks on btc_risk_off or wide AR-CHL spread
        cand = {
            "symbol": "SOL",
            "name": "Solana",
            "price": 110.0,
            "benchmark": False,
            "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
            "cmf_20d": 0.15,
            "ar_spread_21d_bps": 95.0,
            "ar_spread_illiquid_alert": False,
            **dc,
        }
        el_ok = ms.evaluate_trend_breakout_eligibility(cand, {"market_overheated": True, "btc_risk_off": False})
        self.assertTrue(el_ok["trend_eligible"])
        el_blk = ms.evaluate_trend_breakout_eligibility(cand, {"btc_risk_off": True})
        self.assertFalse(el_blk["trend_eligible"])

        # 3. Live auto-register Trend-Breakout (100% 1-tranche), Chandelier ratchet & profit exit
        with tempfile.TemporaryDirectory() as tmp:
            orig_base = ms.BASE_DIR
            try:
                ms.BASE_DIR = Path(tmp)
                wl: dict[str, Any] = {"positions": []}
                pw = {
                    "initial_balance_usd": 10000.0,
                    "cash_balance_usd": 10000.0,
                    "realized_profit_usd": 0.0,
                    "realized_loss_usd": 0.0,
                    "net_realized_pnl_usd": 0.0,
                    "total_fees_paid_usd": 0.0,
                    "trade_history": [],
                    "equity_curve": [],
                }
                alerts: list[str] = []
                added = ms.auto_register_daily_paper_picks(
                    date(2026, 12, 7),
                    [],
                    wl,
                    pw,
                    {"SOL": cand},
                    {**ms.DEFAULT_CONFIG, "data_uncertainty_haircut_mult": 1.0},
                    alerts,
                    trend_candidates=[cand],
                )
                self.assertEqual(added, 1)
                pos = wl["positions"][0]
                self.assertEqual(pos["strategy_sleeve"], "TREND_BREAKOUT")
                self.assertAlmostEqual(pos["invested_usd"], 2600.0, places=1)
                self.assertIsNone(pos["tp1"])

                # Next day price rallies to 140 -> Chandelier stop ratchets up to 125 (above avg 110)
                _, al_up, _, chg_up = ms.evaluate_portfolio(
                    date(2026, 12, 10),
                    wl,
                    {"SOL": {"price": 140.0, "closed_1d_close": 138.0, "high_24h": 142.0, "low_24h": 135.0, "chandelier_stop_price": 125.0}},
                    paper_wallet=pw,
                )
                self.assertTrue(chg_up)
                self.assertAlmostEqual(pos["cut_loss"], 125.0, places=2)
                self.assertTrue(any("[CHANDELIER TRAIL - SOL]" in a for a in al_up))

                # Later 1D close drops to 122 (< 125 Chandelier stop, still > 110 entry) -> profitable trailing exit!
                _, al_ex, _, _ = ms.evaluate_portfolio(
                    date(2026, 12, 12),
                    wl,
                    {"SOL": {"price": 122.0, "closed_1d_close": 122.0, "high_24h": 126.0, "low_24h": 120.0, "chandelier_stop_price": 124.0}},
                    paper_wallet=pw,
                )
                self.assertEqual(pos["status"], "TP2_HIT")
                self.assertEqual(pos["runner_status"], "CLOSED_CHANDELIER_PROFIT")
                self.assertGreater(pos["realized_pnl_usd"], 0.0)
                self.assertTrue(any("CHANDELIER PROFIT EXIT" in a for a in al_ex))
            finally:
                ms.BASE_DIR = orig_base

        # 4. Portfolio backtest Dual-Engine parity
        base_ts = int(ms.datetime(2025, 1, 1, tzinfo=ms.timezone.utc).timestamp() * 1000)

        def _mk(px: float, ph: float, n: int = 240, drift: float = 0.0):
            return [
                {
                    "open_time": base_ts + t * 86400000,
                    "open": round(px * ((1.0 + drift) ** t) * (1.0 + 0.14 * math.sin(t * 0.20 + ph)) * 0.996, 4),
                    "high": round(px * ((1.0 + drift) ** t) * (1.0 + 0.14 * math.sin(t * 0.20 + ph)) * 1.022, 4),
                    "low": round(px * ((1.0 + drift) ** t) * (1.0 + 0.14 * math.sin(t * 0.20 + ph)) * 0.978, 4),
                    "close": round(px * ((1.0 + drift) ** t) * (1.0 + 0.14 * math.sin(t * 0.20 + ph)), 4),
                    "quote_volume": 45_000_000.0,
                    "taker_buy_quote": 23_000_000.0,
                }
                for t in range(n)
            ]

        bt = ms.run_portfolio_walk_forward_backtest(
            {"BTC": _mk(60000.0, 0.0), "SOL": _mk(100.0, 1.0, drift=0.004), "LINK": _mk(15.0, 2.4)},
            config=ms.DEFAULT_CONFIG,
        )
        self.assertIn("Dual-Engine (6T+0D Donchian16D/Ch3.5x + VolRisk 2.5% + Winner Pyramid + IsoHeat 3.0% + Dip BTC>EMA50)", bt["execution_model"])
        self.assertIsInstance(bt.get("sleeve_breakdown"), dict)
        self.assertIn("TREND_BREAKOUT", bt["sleeve_breakdown"])

    def test_v1210_isolated_heat_dip_ema50_and_trend_cpcv(self):
        # 1. Isolated sleeve heat: Trend positions filling >9% total heat must NOT starve Dip's isolated 3.0% heat cap
        wl = {
            "positions": [
                {
                    "symbol": f"TR{i}",
                    "status": "ACTIVE_DCA",
                    "strategy_sleeve": "TREND_BREAKOUT",
                    "sim_alloc_pct": 12.0,
                    "avg_entry_price": 100.0,
                    "cut_loss": 75.0,
                }
                for i in range(4)
            ]
        }
        snap = ms._compute_active_heat_and_sectors(wl, init_cap=10000.0, max_heat=10.0, dip_max_heat=3.0)
        self.assertGreaterEqual(snap["current_heat_pct"], 10.0)
        self.assertEqual(snap["dip_heat_pct"], 0.0)
        self.assertEqual(snap["dip_remaining_heat_pct"], 3.0)

        # Dip candidate sizing must remain un-haircutted when only Trend heat is full
        cand_dip = {
            "symbol": "LINK",
            "benchmark": False,
            "scores": {"total": 72.0},
            "posterior_win_prob_pct": 62.0,
            "max_position_size_pct": 8.0,
            "_log_returns_60d": [0.005 * ((-1) ** k) for k in range(40)],
        }
        res_heat = ms.apply_portfolio_correlation_and_heat(
            [cand_dip], wl, paper_wallet={"initial_balance_usd": 10000.0}, config=ms.DEFAULT_CONFIG
        )
        self.assertTrue(res_heat["isolated_sleeve_heat"])
        self.assertEqual(res_heat["dip_remaining_heat_pct"], 3.0)
        self.assertAlmostEqual(cand_dip["max_position_size_pct"], 8.0, places=1)

        # 2. Live BTC > EMA50 gate blocks Sleeve 2 Dip-Reversion in bear regime without blocking Sleeve 1 Trend-Breakout
        macro_bear = ms.evaluate_macro_regime(
            date(2026, 12, 7),
            {"events": []},
            {"price": 50000.0, "ema50_1d": 62000.0, "s1_support": 45000.0, "change_24h_pct": -1.0, "rsi_1d_closed": 42.0},
            {"value": 35, "delta_1d": 0},
        )
        self.assertFalse(macro_bear["btc_above_ema50"])
        good_dip = {
            "symbol": "LINK",
            "rsi_1d_closed": 34.0,
            "zscore_50d": -1.2,
            "structure": "Accumulation",
            "falling_knife_risk": False,
            "consensus_count": 3,
            "posterior_win_prob_pct": 62.0,
            "max_position_size_pct": 6.0,
        }
        el_bear = ms.evaluate_trade_eligibility(good_dip, macro_bear, config=ms.DEFAULT_CONFIG)
        self.assertFalse(el_bear["trade_eligible"])
        self.assertTrue(any("EMA50" in r for r in el_bear["eligibility_reject_reasons"]))

        macro_bull = {**macro_bear, "btc_above_ema50": True}
        el_bull = ms.evaluate_trade_eligibility(good_dip, macro_bull, config=ms.DEFAULT_CONFIG)
        self.assertTrue(el_bull["trade_eligible"])

        # 3. CPCV/PBO audits Donchian+Chandelier Trend-Breakout grid when dual_engine_enabled=True
        base_ts = int(ms.datetime(2025, 1, 1, tzinfo=ms.timezone.utc).timestamp() * 1000)

        def _mk(px: float, ph: float, n: int = 240, drift: float = 0.002):
            return [
                {
                    "open_time": base_ts + t * 86400000,
                    "open": round(px * ((1.0 + drift) ** t) * (1.0 + 0.10 * math.sin(t * 0.22 + ph)) * 0.996, 4),
                    "high": round(px * ((1.0 + drift) ** t) * (1.0 + 0.10 * math.sin(t * 0.22 + ph)) * 1.022, 4),
                    "low": round(px * ((1.0 + drift) ** t) * (1.0 + 0.10 * math.sin(t * 0.22 + ph)) * 0.978, 4),
                    "close": round(px * ((1.0 + drift) ** t) * (1.0 + 0.10 * math.sin(t * 0.22 + ph)), 4),
                    "quote_volume": 45_000_000.0,
                    "taker_buy_quote": 23_000_000.0,
                }
                for t in range(n)
            ]

        kmap = {"BTC": _mk(60000.0, 0.0, drift=0.001), "SOL": _mk(100.0, 1.0, drift=0.003), "LINK": _mk(15.0, 2.2, drift=0.0025)}
        cpcv_tr = ms.run_cpcv_pbo_audit(kmap, config=ms.DEFAULT_CONFIG, n_groups=6, k_test=2, embargo_bars=10)
        self.assertEqual(cpcv_tr["status"], "OK")
        self.assertEqual(cpcv_tr["engine_audited"], "TREND_BREAKOUT_DONCHIAN_CHANDELIER")
        self.assertIsNotNone(cpcv_tr["grid_min_sharpe"])
        self.assertIsNotNone(cpcv_tr["grid_max_sharpe"])

        cpcv_dp = ms.run_cpcv_pbo_audit(
            kmap, config={**ms.DEFAULT_CONFIG, "dual_engine_enabled": False}, n_groups=6, k_test=2, embargo_bars=10
        )
        self.assertEqual(cpcv_dp["engine_audited"], "DIP_REVERSION_RSI_TP")

    def test_v1220_tri_engine_winner_pyramiding_and_momentum_rotation(self):
        # 1. Causal Sharpe-Momentum 28D & high10_prev computation
        bars = [
            {"open": 100.0 + i * 0.8, "high": 102.0 + i * 0.8, "low": 99.0 + i * 0.8, "close": 101.0 + i * 0.8}
            for i in range(35)
        ]
        dc = ms.calc_donchian_chandelier(bars, atr_14=3.0, cmf_20d=0.12)
        self.assertIsNotNone(dc["high10_prev"])
        self.assertIsNotNone(dc["ret_28d_pct"])
        self.assertGreater(dc["ret_28d_pct"], 10.0)
        self.assertIsNotNone(dc["sharpe_mom_28d"])
        self.assertGreater(dc["sharpe_mom_28d"], 0.0)

        # 2. Momentum Rotation ranking gated on BTC > EMA50
        cands = [
            {"symbol": "SOL", "benchmark": False, "price": 150.0, "ema50_1d": 120.0, "atr_14": 6.0, "ret_28d_pct": 25.0, "sharpe_mom_28d": 1.8},
            {"symbol": "ICP", "benchmark": False, "price": 12.0, "ema50_1d": 10.0, "atr_14": 0.6, "ret_28d_pct": 18.0, "sharpe_mom_28d": 1.2},
            {"symbol": "LINK", "benchmark": False, "price": 14.0, "ema50_1d": 15.0, "atr_14": 0.7, "ret_28d_pct": 12.0, "sharpe_mom_28d": 0.9},
        ]
        # v12.10.0 default: MOM_ROTATION is disabled (Pure Trend-Breakout 6T+0M)
        self.assertFalse(ms.DEFAULT_CONFIG["mom_rotation_enabled"])
        keep_def, ranked_def = ms.evaluate_momentum_rotation_candidates(cands, {"btc_above_ema50": True})
        self.assertEqual((keep_def, ranked_def), (set(), []))

        # When explicitly enabled, Momentum Rotation ranking stays gated on BTC > EMA50
        mom_cfg = {**ms.DEFAULT_CONFIG, "mom_rotation_enabled": True}
        keep_bull, ranked_bull = ms.evaluate_momentum_rotation_candidates(cands, {"btc_above_ema50": True}, config=mom_cfg)
        self.assertEqual([a["symbol"] for a in ranked_bull], ["SOL", "ICP"])
        self.assertIn("SOL", keep_bull)
        keep_bear, ranked_bear = ms.evaluate_momentum_rotation_candidates(cands, {"btc_above_ema50": False}, config=mom_cfg)
        self.assertEqual(ranked_bear, [])
        self.assertEqual(keep_bear, set())

        # 3. Live Anti-Martingale Winner Pyramiding (+50%) & Momentum Rotation Exit
        pw = {
            "initial_balance_usd": 10000.0,
            "cash_balance_usd": 7000.0,
            "realized_profit_usd": 0.0,
            "realized_loss_usd": 0.0,
            "net_realized_pnl_usd": 0.0,
            "total_fees_paid_usd": 0.0,
            "trade_history": [],
            "equity_curve": [],
        }
        wl = {
            "positions": [
                {
                    "id": "2026-12-01-SOL",
                    "date_added": "2026-12-01",
                    "symbol": "SOL",
                    "strategy_sleeve": "TREND_BREAKOUT",
                    "status": "PAPER_TRACKED",
                    "sim_initialized": True,
                    "sim_budget_usd": 1200.0,
                    "invested_usd": 1200.0,
                    "cost_basis_remaining_usd": 1200.0,
                    "total_qty_bought": 12.0,
                    "remaining_qty": 12.0,
                    "avg_entry_price": 100.0,
                    "reference_spot_price": 100.0,
                    "atr_entry": 5.0,
                    "cut_loss": 98.0,
                    "high_since_entry": 115.0,
                    "pyramided": False,
                },
                {
                    "id": "2026-12-01-ICP",
                    "date_added": "2026-12-01",
                    "symbol": "ICP",
                    "strategy_sleeve": "MOM_ROTATION",
                    "status": "PAPER_TRACKED",
                    "sim_initialized": True,
                    "sim_budget_usd": 1400.0,
                    "invested_usd": 1400.0,
                    "cost_basis_remaining_usd": 1400.0,
                    "total_qty_bought": 100.0,
                    "remaining_qty": 100.0,
                    "avg_entry_price": 14.0,
                    "reference_spot_price": 14.0,
                    "atr_entry": 0.8,
                    "cut_loss": 11.5,
                    "high_since_entry": 16.0,
                },
            ]
        }
        assets_map = {
            "SOL": {"price": 116.0, "closed_1d_close": 116.0, "high_24h": 117.0, "low_24h": 112.0, "atr_14": 5.0, "high10_prev": 112.0, "chandelier_stop_price": 102.0},
            "ICP": {"price": 15.5, "closed_1d_close": 15.5, "high_24h": 15.8, "low_24h": 15.0, "atr_14": 0.8},
        }
        _, alerts, _, changed = ms.evaluate_portfolio(
            date(2026, 12, 7), wl, assets_map, paper_wallet=pw, config=ms.DEFAULT_CONFIG, mom_top_keep_syms={"SOL"}
        )
        self.assertTrue(changed)
        sol_pos, icp_pos = wl["positions"][0], wl["positions"][1]
        self.assertTrue(sol_pos["pyramided"])
        self.assertAlmostEqual(sol_pos["invested_usd"], 1800.0, places=1)
        self.assertGreaterEqual(sol_pos["cut_loss"], round(sol_pos["avg_entry_price"] * 0.99, 6))
        self.assertTrue(any("[PYRAMID ADD-ON - SOL]" in a for a in alerts))
        self.assertEqual(icp_pos["runner_status"], "CLOSED_ROTATION_EXIT")
        self.assertTrue(any("MOMENTUM ROTATION EXIT" in a for a in alerts))

    def test_v1230_chandelier_35_and_carver_vol_target_sizing(self):
        # Smooth low-vol trend (10% stop distance) -> 2.5% / 10% = 25.0% (within 26.0% ceiling)
        smooth_a = ms.calc_vol_target_alloc_pct(100.0, 90.0, config=ms.DEFAULT_CONFIG)
        self.assertAlmostEqual(smooth_a, 25.0, places=2)
        # Medium-vol trend (16% stop distance) -> 2.5% / 16% = 15.62%
        med_a = ms.calc_vol_target_alloc_pct(100.0, 84.0, config=ms.DEFAULT_CONFIG)
        self.assertAlmostEqual(med_a, 15.62, places=2)
        # Wild high-vol coin (50% stop distance) -> 2.5% / 50% = 5% floored at 6.0%
        wild_a = ms.calc_vol_target_alloc_pct(100.0, 50.0, config=ms.DEFAULT_CONFIG)
        self.assertAlmostEqual(wild_a, 6.0, places=2)
        # Disabled fallback returns flat allocation
        flat_a = ms.calc_vol_target_alloc_pct(100.0, 90.0, config={**ms.DEFAULT_CONFIG, "vol_target_sizing_enabled": False}, fallback_alloc_pct=12.0)
        self.assertAlmostEqual(flat_a, 12.0, places=2)
        self.assertAlmostEqual(ms.DEFAULT_CONFIG["trend_chandelier_atr_mult"], 3.5, places=2)

    def test_v1240_half_compounding_live_and_backtest(self):
        # 1. Half Compounding formula: profit compounds 50%, drawdown shrinks proportionally to 25% floor
        self.assertAlmostEqual(ms.DEFAULT_CONFIG["compounding_profit_fraction"], 0.50, places=2)
        self.assertAlmostEqual(ms.calc_compounding_capital_base(10000.0, 16000.0, ms.DEFAULT_CONFIG), 13000.0, places=2)
        self.assertAlmostEqual(ms.calc_compounding_capital_base(10000.0, 10000.0, ms.DEFAULT_CONFIG), 10000.0, places=2)
        self.assertAlmostEqual(ms.calc_compounding_capital_base(10000.0, 8000.0, ms.DEFAULT_CONFIG), 8000.0, places=2)
        self.assertAlmostEqual(ms.calc_compounding_capital_base(10000.0, 1000.0, ms.DEFAULT_CONFIG), 2500.0, places=2)
        self.assertAlmostEqual(
            ms.calc_compounding_capital_base(10000.0, 16000.0, {**ms.DEFAULT_CONFIG, "compounding_profit_fraction": 0.0}),
            10000.0,
            places=2,
        )

        # 2. Live auto_register_daily_paper_picks scales budget with Half Compounding base ($16k eq -> $13k base)
        wallet = {
            "initial_balance_usd": 10000.0,
            "cash_balance_usd": 16000.0,
            "trades": [],
            "equity_curve": [],
        }
        wl = {"positions": []}
        cand = {
            "symbol": "SOL",
            "name": "Solana",
            "coingecko_id": "solana",
            "binance_symbol": "SOLUSDT",
            "price": 100.0,
            "chandelier_stop_price": 90.0,  # 10% stop -> 22.0% Carver VolTarget alloc
            "atr_14": 2.8,
            "donchian_high_20d": 98.0,
            "donchian_breakout_pct": 2.04,
            "cmf_20d": 0.15,
            "ar_spread_21d_bps": 25.0,
            "shariah_tier": "TIER 1",
            "sector_group": "L1",
            "orderbook": {"spread_bps": 5.0, "bid_depth_2pct_usd": 500000.0},
        }
        alerts = []
        with tempfile.TemporaryDirectory() as tmpd:
            orig_base = ms.BASE_DIR
            try:
                ms.BASE_DIR = Path(tmpd)
                added = ms.auto_register_daily_paper_picks(
                    date(2026, 12, 9),
                    [],
                    wl,
                    wallet,
                    {"SOL": cand},
                    dict(ms.DEFAULT_CONFIG),
                    alerts,
                    trend_candidates=[cand],
                )
            finally:
                ms.BASE_DIR = orig_base
        self.assertEqual(added, 1)
        self.assertAlmostEqual(wl["positions"][0]["sim_budget_usd"], 3250.0, places=2)

        # 3. Portfolio backtest parity tags Comp 50% when active and omits when 0%
        kl = {
            "BTC": [{"open": 100 + i, "high": 102 + i, "low": 99 + i, "close": 101 + i, "quote_volume": 1e8, "date": f"2026-01-{(i % 28) + 1:02d}"} for i in range(85)],
            "SOL": [{"open": 50 + 0.5 * i, "high": 51 + 0.5 * i, "low": 49 + 0.5 * i, "close": 50.5 + 0.5 * i, "quote_volume": 5e7, "date": f"2026-01-{(i % 28) + 1:02d}"} for i in range(85)],
        }
        bt_comp = ms.run_portfolio_walk_forward_backtest(kl, config={**ms.DEFAULT_CONFIG, "dynamic_compounding_enabled": False})
        self.assertIn("Comp 50%", bt_comp["execution_model"])
        bt_static = ms.run_portfolio_walk_forward_backtest(kl, config={**ms.DEFAULT_CONFIG, "compounding_profit_fraction": 0.0})
        self.assertNotIn("Comp 50%", bt_static["execution_model"])

    def test_v1250_equity_curve_ema30_live_and_backtest(self):
        self.assertEqual(ms.DEFAULT_CONFIG["equity_curve_ema_days"], 20)
        self.assertAlmostEqual(ms.DEFAULT_CONFIG["equity_curve_below_ema_mult"], 0.65, places=2)
        # 1. Helper calc_equity_curve_ema reacts smoothly to equity trends
        ema_up = ms.calc_equity_curve_ema([10000.0, 10200.0, 10500.0, 11000.0], span=30)
        self.assertIsNotNone(ema_up)
        self.assertLess(ema_up, 11000.0)
        ema_dn = ms.calc_equity_curve_ema([10000.0, 9900.0, 9700.0, 9500.0], span=30)
        self.assertGreater(ema_dn, 9500.0)

        # 2. Live apply_portfolio_correlation_and_heat applies 0.65x when equity < EMA30 and 1.0x when >= EMA30
        wl = {"positions": []}
        w_below = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [
                {"date": "2026-11-01", "equity_usd": 11000.0},
                {"date": "2026-11-15", "equity_usd": 10600.0},
                {"date": "2026-12-01", "equity_usd": 10200.0},
            ],
        }
        a_below = [{"symbol": "QNT", "benchmark": False, "btc_r2_30d": 0.4, "scores": {"total": 78.0}, "max_position_size_pct": 10.0, "_log_returns_60d": []}]
        h_below = ms.apply_portfolio_correlation_and_heat(a_below, wl, paper_wallet=w_below, config=dict(ms.DEFAULT_CONFIG))
        self.assertTrue(h_below["circuit_breaker_active"])
        self.assertAlmostEqual(a_below[0]["max_position_size_pct"], 6.5, places=1)

        w_above = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [
                {"date": "2026-11-01", "equity_usd": 10000.0},
                {"date": "2026-11-15", "equity_usd": 10400.0},
                {"date": "2026-12-01", "equity_usd": 10800.0},
            ],
        }
        a_above = [{"symbol": "QNT", "benchmark": False, "btc_r2_30d": 0.4, "scores": {"total": 78.0}, "max_position_size_pct": 10.0, "_log_returns_60d": []}]
        h_above = ms.apply_portfolio_correlation_and_heat(a_above, wl, paper_wallet=w_above, config=dict(ms.DEFAULT_CONFIG))
        self.assertFalse(h_above["circuit_breaker_active"])
        self.assertAlmostEqual(a_above[0]["max_position_size_pct"], 10.0, places=1)

        # 3. Backtest labels EqCurve EMA30 (0.65x) by default
        kl = {
            "BTC": [{"open": 100 + i, "high": 102 + i, "low": 99 + i, "close": 101 + i, "quote_volume": 1e8, "date": f"2026-01-{(i % 28) + 1:02d}"} for i in range(85)],
            "SOL": [{"open": 50 + 0.5 * i, "high": 51 + 0.5 * i, "low": 49 + 0.5 * i, "close": 50.5 + 0.5 * i, "quote_volume": 5e7, "date": f"2026-01-{(i % 28) + 1:02d}"} for i in range(85)],
        }
        bt_eq = ms.run_portfolio_walk_forward_backtest(kl, config=dict(ms.DEFAULT_CONFIG))
        self.assertIn("EqCurve EMA20 (0.65x)", bt_eq["execution_model"])

    def test_v1260_btc_eth_trend_and_dynamic_compounding_ladder(self):
        # 1. Config defaults & Dynamic Compounding Ladder (75% Bull+HotHand / 50% Neutral / 35% Below EMA)
        self.assertTrue(ms.DEFAULT_CONFIG["trend_include_btc_eth"])
        self.assertTrue(ms.DEFAULT_CONFIG["dynamic_compounding_enabled"])
        self.assertAlmostEqual(ms.resolve_dynamic_compounding_fraction(ms.DEFAULT_CONFIG, eq_above_ema=True, btc_above_ema50=True), 0.75, places=2)
        self.assertAlmostEqual(ms.resolve_dynamic_compounding_fraction(ms.DEFAULT_CONFIG, eq_above_ema=True, btc_above_ema50=False), 0.50, places=2)
        self.assertAlmostEqual(ms.resolve_dynamic_compounding_fraction(ms.DEFAULT_CONFIG, eq_above_ema=False, btc_above_ema50=True), 0.35, places=2)

        # 2. Live evaluate_trend_breakout_eligibility allows BTC/ETH when trend_include_btc_eth=True
        btc_asset = {
            "symbol": "BTC",
            "benchmark": True,
            "price": 100000.0,
            "donchian_breakout_bull": True,
            "chandelier_stop_price": 90000.0,
            "data_degraded": False,
            "data_stale": False,
            "sector_cap_exceeded": False,
            "ar_spread_illiquid_alert": False,
            "microstructure_gate_reject": False,
        }
        macro_ok = {"macro_blackout": False, "btc_risk_off": False}
        elig_on = ms.evaluate_trend_breakout_eligibility(btc_asset, macro_ok, config=ms.DEFAULT_CONFIG)
        self.assertTrue(elig_on["trend_eligible"])
        elig_off = ms.evaluate_trend_breakout_eligibility(btc_asset, macro_ok, config={**ms.DEFAULT_CONFIG, "trend_include_btc_eth": False})
        self.assertFalse(elig_off["trend_eligible"])

        # 3. Live auto_register_daily_paper_picks scales BTC breakout with 75% DynComp ($16k eq -> $14.5k base -> 22% = $3,190)
        wallet_bull = {
            "initial_balance_usd": 10000.0,
            "cash_balance_usd": 16000.0,
            "trades": [],
            "equity_curve": [
                {"date": "2026-11-01", "equity_usd": 12000.0},
                {"date": "2026-12-08", "equity_usd": 16000.0},
            ],
        }
        wl = {"positions": []}
        btc_cand = {
            "symbol": "BTC",
            "name": "Bitcoin",
            "coingecko_id": "bitcoin",
            "binance_symbol": "BTCUSDT",
            "price": 100000.0,
            "closed_1d_close": 100000.0,
            "ema50": 90000.0,
            "chandelier_stop_price": 90000.0,
            "atr_14": 2800.0,
            "donchian_high_20d": 98000.0,
            "donchian_breakout_pct": 2.04,
            "cmf_20d": 0.15,
            "ar_spread_21d_bps": 10.0,
            "shariah_tier": "TIER 1",
            "sector_group": "L1_BTC",
            "orderbook": {"spread_bps": 2.0, "bid_depth_2pct_usd": 5000000.0},
        }
        with tempfile.TemporaryDirectory() as tmpd:
            orig_base = ms.BASE_DIR
            try:
                ms.BASE_DIR = Path(tmpd)
                added = ms.auto_register_daily_paper_picks(
                    date(2026, 12, 9),
                    [],
                    wl,
                    wallet_bull,
                    {"BTC": btc_cand},
                    dict(ms.DEFAULT_CONFIG),
                    [],
                    trend_candidates=[btc_cand],
                )
            finally:
                ms.BASE_DIR = orig_base
        self.assertEqual(added, 1)
        self.assertEqual(wl["positions"][0]["symbol"], "BTC")
        self.assertAlmostEqual(wl["positions"][0]["sim_budget_usd"], 3625.0, places=2)

        # 4. Backtest exposes DynComp 75/50/35% and BTC/ETH Trend tags
        kl = {
            "BTC": [{"open": 100 + i, "high": 102 + i, "low": 99 + i, "close": 101 + i, "quote_volume": 1e8, "date": f"2026-01-{(i % 28) + 1:02d}"} for i in range(85)],
            "SOL": [{"open": 50 + 0.5 * i, "high": 51 + 0.5 * i, "low": 49 + 0.5 * i, "close": 50.5 + 0.5 * i, "quote_volume": 5e7, "date": f"2026-01-{(i % 28) + 1:02d}"} for i in range(85)],
        }
        bt = ms.run_portfolio_walk_forward_backtest(kl, config=dict(ms.DEFAULT_CONFIG))
        self.assertIn("DynComp 75/50/35%", bt["execution_model"])
        self.assertIn("BTC/ETH Trend", bt["execution_model"])

    def test_v1270_ops_backup_drift_order_tickets_web_dashboard_and_stress(self):
        import ops_analytics
        import stress_test_suite
        import web_dashboard

        # 1. Auto-backup 30D with pruning
        with tempfile.TemporaryDirectory() as tmpd:
            td = Path(tmpd)
            (td / "state").mkdir(parents=True)
            (td / "history").mkdir(parents=True)
            (td / "state" / "paper_wallet.json").write_text('{"initial_balance_usd": 10000.0, "cash_balance_usd": 10000.0}', encoding="utf-8")
            (td / "state" / "watchlist_state.json").write_text('{"positions": []}', encoding="utf-8")
            (td / "history" / "trade_journal.jsonl").write_text("", encoding="utf-8")
            old_bkp = td / "state" / "backups" / "2026-10-01"
            old_bkp.mkdir(parents=True)
            bkp = ops_analytics.backup_critical_state(td, today=date(2026, 12, 9), keep_days=30)
            self.assertIn("paper_wallet.json", bkp["files_backed_up"])
            self.assertIn("2026-10-01", bkp["pruned_dirs"])
            self.assertFalse(old_bkp.exists())

            # 2. Web dashboard generates self-contained HTML offline
            out_html = web_dashboard.generate_web_dashboard(base_dir=td, output_path=td / "reports" / "dashboard.html")
            self.assertTrue(out_html.exists())
            html_txt = out_html.read_text(encoding="utf-8")
            self.assertIn("eqCanvas", html_txt)
            self.assertIn("ddCanvas", html_txt)
            self.assertIn("capUsd", html_txt)

        # 3. Live-vs-Backtest Drift Scorecard
        pw_ok = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [{"date": "2026-12-01", "equity_usd": 10000.0}, {"date": "2026-12-09", "equity_usd": 10800.0}],
            "trades": [{"action": "SELL_TP1", "realized_pnl_usd": 100.0, "slippage_bps": 8.0}] * 10,
        }
        dr_ok = ops_analytics.compute_live_vs_backtest_drift(pw_ok, {"win_rate_pct": 35.0, "max_drawdown_pct": -35.0}, config=ms.DEFAULT_CONFIG)
        self.assertEqual(dr_ok["status"], "ON_TRACK")
        self.assertTrue(dr_ok["equity_above_ema"])

        pw_slip = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [{"date": "2026-12-09", "equity_usd": 9800.0}],
            "trades": [{"action": "BUY_T1", "slippage_bps": 45.0}],
        }
        dr_alert = ops_analytics.compute_live_vs_backtest_drift(pw_slip, {"win_rate_pct": 35.0, "max_drawdown_pct": -35.0}, config=ms.DEFAULT_CONFIG)
        self.assertEqual(dr_alert["status"], "DRIFT_ALERT")

        # 4. Real-Money Order Ticket calculator (USD + IDR)
        tickets = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[{"symbol": "BTC", "price": 100000.0, "chandelier_stop_price": 90000.0}],
            dip_candidates=[{"symbol": "SOL", "price": 200.0, "max_position_size_pct": 10.0, "alg_cut_loss": 180.0, "alg_tp1_price": 230.0, "alg_tp2_price": 260.0}],
            capital_usd=1000.0,
            usd_to_idr=16000.0,
            config=ms.DEFAULT_CONFIG,
        )
        self.assertEqual(len(tickets), 2)
        self.assertEqual(tickets[0]["pair"], "BTC/USDT")
        self.assertAlmostEqual(tickets[0]["buy_now_usd"], 250.0, places=2)
        self.assertEqual(tickets[0]["buy_now_idr"], 4000000)
        self.assertEqual(tickets[1]["pair"], "SOL/USDT")
        self.assertAlmostEqual(tickets[1]["buy_now_usd"], 40.0, places=2)  # 10% * 40% T1

        # 5. Stress test Monte Carlo & LUNA/FTT collapse injector
        mc = stress_test_suite.run_monte_carlo_block_bootstrap([0.002, -0.001, 0.003] * 30, n_sims=100, block_len=5, seed=7)
        self.assertEqual(mc["n_sims"], 100)
        self.assertLessEqual(mc["final_equity_p5_usd"], mc["final_equity_median_usd"])
        self.assertLessEqual(mc["final_equity_median_usd"], mc["final_equity_p95_usd"])

        # 6. Telegram visual PNG renders in mobile portrait orientation (height > width, 900x1440)
        import telegram_visuals as tv
        if tv.PIL_AVAILABLE:
            import io as _io
            from PIL import Image as _Img

            png_b = tv.render_dashboard_png(
                "2026-12-09T12:00:00+03:00",
                ms.SCANNER_VERSION,
                {"regime": "NORMAL_SPOT_SCAN"},
                {"active": True, "reason": "Stand aside"},
                {"initial_balance_usd": 10000.0, "cash_balance_usd": 10000.0, "net_after_fees_equity_usd": 10000.0},
            )
            self.assertIsNotNone(png_b)
            w_px, h_px = _Img.open(_io.BytesIO(png_b)).size
            self.assertGreater(h_px, w_px)
            self.assertEqual((w_px, h_px), (900, 1440))

    def test_v1280_kaufman_er20_and_breakeven_shield_live_and_backtest(self):
        self.assertAlmostEqual(ms.DEFAULT_CONFIG["trend_min_kaufman_er20"], 0.25, places=2)
        self.assertAlmostEqual(ms.DEFAULT_CONFIG["trend_max_initial_sl_pct"], 20.0, places=2)
        self.assertAlmostEqual(ms.DEFAULT_CONFIG["trend_breakeven_shield_atr"], 1.7, places=2)

        # 1. Kaufman ER_20 separates clean trends (>0.25) from noisy chop (<0.25)
        clean_c = [100.0 + i * 1.5 for i in range(30)]
        res_clean = ms.calc_ttm_squeeze_and_kaufman_er([c + 1 for c in clean_c], [c - 1 for c in clean_c], clean_c)
        self.assertGreater(res_clean["kaufman_er_20"], 0.90)
        chop_c = [100.0 + (2.0 if i % 2 == 0 else -2.0) for i in range(30)]
        res_chop = ms.calc_ttm_squeeze_and_kaufman_er([c + 1 for c in chop_c], [c - 1 for c in chop_c], chop_c)
        self.assertLess(res_chop["kaufman_er_20"], 0.25)

        # 2. Live evaluate_trend_breakout_eligibility blocks noisy ER_20 < 0.25 and allows >= 0.25
        base_a = {
            "symbol": "SOL",
            "benchmark": False,
            "price": 150.0,
            "donchian_breakout_bull": True,
            "chandelier_stop_price": 135.0,
            "data_degraded": False,
            "data_stale": False,
            "sector_cap_exceeded": False,
            "ar_spread_illiquid_alert": False,
            "microstructure_gate_reject": False,
        }
        macro_ok = {"macro_blackout": False, "btc_risk_off": False}
        self.assertFalse(ms.evaluate_trend_breakout_eligibility({**base_a, "kaufman_er_20": 0.15}, macro_ok, ms.DEFAULT_CONFIG)["trend_eligible"])
        self.assertTrue(ms.evaluate_trend_breakout_eligibility({**base_a, "kaufman_er_20": 0.42}, macro_ok, ms.DEFAULT_CONFIG)["trend_eligible"])

        # 3. Live evaluate_portfolio locks Breakeven Shield (+0.2%) once TREND_BREAKOUT reaches +1.8x ATR
        pos_be = {
            "id": "2026-12-01-SOL",
            "date_added": "2026-12-01",
            "strategy_sleeve": "TREND_BREAKOUT",
            "symbol": "SOL",
            "status": "PAPER_TRACKED",
            "reference_spot_price": 100.0,
            "avg_entry_price": 100.0,
            "high_since_entry": 109.0,  # >= 100 + 1.7 * 5.0 = 108.5
            "cut_loss": 92.0,
            "atr_entry": 5.0,
            "sim_initialized": True,
            "remaining_qty": 10.0,
            "cost_basis_remaining_usd": 1000.0,
        }
        wl = {"cooldown_days": 5, "positions": [pos_be]}
        assets_be = {"SOL": {"symbol": "SOL", "price": 108.0, "closed_1d_close": 108.0, "high_24h": 109.5, "atr_14": 5.0, "chandelier_stop_price": 92.0}}
        _, alerts, _, changed = ms.evaluate_portfolio(date(2026, 12, 9), wl, assets_be, config=dict(ms.DEFAULT_CONFIG))
        self.assertTrue(changed)
        self.assertAlmostEqual(pos_be["cut_loss"], 100.2, places=2)
        self.assertTrue(any("BREAKEVEN SHIELD" in a for a in alerts))

        # 4. Backtest exposes ER20>=0.25 + MaxSL<=20% + BE1.7x in execution_model
        kl = {
            "BTC": [{"open": 100 + i, "high": 102 + i, "low": 99 + i, "close": 101 + i, "quote_volume": 1e8, "date": f"2026-01-{(i % 28) + 1:02d}"} for i in range(85)],
            "SOL": [{"open": 50 + 0.5 * i, "high": 51 + 0.5 * i, "low": 49 + 0.5 * i, "close": 50.5 + 0.5 * i, "quote_volume": 5e7, "date": f"2026-01-{(i % 28) + 1:02d}"} for i in range(85)],
        }
        bt = ms.run_portfolio_walk_forward_backtest(kl, config=dict(ms.DEFAULT_CONFIG))
        self.assertIn("ER20>=0.25 + MaxSL<=20% + BE1.7x", bt["execution_model"])

    def test_v1290_hardening_sanity_uncertainty_premacro_and_pure_trend_mom(self):
        # 1. Pure Trend+Momentum default (dip_sleeve_max_slots = 0)
        self.assertEqual(ms.DEFAULT_CONFIG["dip_sleeve_max_slots"], 0)

        # 2. Outlier Price Sanity Guard catches >35% single-tick API glitches
        self.assertTrue(ms.is_outlier_price_anomaly(50.0, 100.0, max_jump_pct=35.0))
        self.assertTrue(ms.is_outlier_price_anomaly(150.0, 100.0, max_jump_pct=35.0))
        self.assertFalse(ms.is_outlier_price_anomaly(110.0, 100.0, max_jump_pct=35.0))

        # 3. Data Completeness Uncertainty Haircut (0.75x when >30% external fields missing)
        full_a = {"price": 100.0, "atr_14": 4.0, "ema50_1d": 95.0, "cmf_20d": 0.1, "orderbook": {}, "circulating_supply_pct": 90.0}
        sparse_a = {"price": 100.0, "atr_14": 4.0}
        self.assertAlmostEqual(ms.calc_data_completeness_mult(full_a, ms.DEFAULT_CONFIG), 1.0, places=2)
        self.assertAlmostEqual(ms.calc_data_completeness_mult(sparse_a, ms.DEFAULT_CONFIG), 0.75, places=2)

        # 4. Live evaluate_portfolio applies Pre-Macro H-0 Profit Shield (+1.0x ATR -> BE)
        pos_pm = {
            "id": "2026-12-01-SOL",
            "date_added": "2026-12-01",
            "strategy_sleeve": "TREND_BREAKOUT",
            "symbol": "SOL",
            "status": "PAPER_TRACKED",
            "reference_spot_price": 100.0,
            "avg_entry_price": 100.0,
            "high_since_entry": 106.0,
            "cut_loss": 90.0,
            "atr_entry": 5.0,
            "sim_initialized": True,
            "remaining_qty": 10.0,
            "cost_basis_remaining_usd": 1000.0,
        }
        wl = {"cooldown_days": 5, "positions": [pos_pm]}
        assets_pm = {"SOL": {"symbol": "SOL", "price": 106.0, "closed_1d_close": 106.0, "high_24h": 106.0, "atr_14": 5.0, "chandelier_stop_price": 90.0}}
        _, alerts_pm, _, changed_pm = ms.evaluate_portfolio(
            date(2026, 12, 9), wl, assets_pm, config=dict(ms.DEFAULT_CONFIG), macro_event_h0=True
        )
        self.assertTrue(changed_pm)
        self.assertAlmostEqual(pos_pm["cut_loss"], 100.2, places=2)
        self.assertTrue(any("PRE-MACRO SHIELD" in a for a in alerts_pm))

    def test_v1210_catastrophic_guard_near_breakout_radar_and_macro_countdown(self):
        import ops_analytics

        # 1. Near-Breakout Radar: filters <=5% below DC20 & ER>=0.25, ranks closest first with IMMINENT/HOT/WATCH tiers
        sample_assets = [
            {"symbol": "IMM", "price": 98.5, "donchian_high_20d": 100.0, "kaufman_er_14": 0.42},    # 1.5% -> IMMINENT
            {"symbol": "HOT", "price": 97.4, "donchian_high_20d": 100.0, "kaufman_er_14": 0.35},    # 2.6% -> HOT
            {"symbol": "WCH", "price": 95.8, "donchian_high_20d": 100.0, "kaufman_er_14": 0.28},    # 4.2% -> WATCH
            {"symbol": "NOISE", "price": 99.0, "donchian_high_20d": 100.0, "kaufman_er_14": 0.12},  # ER < 0.25 -> excluded
            {"symbol": "FAR", "price": 90.0, "donchian_high_20d": 100.0, "kaufman_er_14": 0.60},    # >5% -> excluded
            {"symbol": "DONE", "price": 102.0, "donchian_high_20d": 100.0, "kaufman_er_14": 0.50},  # already broken out -> excluded
        ]
        radar = ops_analytics.compute_near_breakout_radar(sample_assets, held_symbols={"HOT"}, max_dist_pct=5.0, min_er=0.25)
        self.assertEqual([r["symbol"] for r in radar], ["IMM", "HOT", "WCH"])
        self.assertEqual(radar[0]["tier"], "IMMINENT")
        self.assertEqual(radar[1]["tier"], "HOT")
        self.assertTrue(radar[1]["already_held"])
        self.assertEqual(radar[2]["tier"], "WATCH")

        # 2. Macro Countdown reads config/macro_calendar.json cleanly
        cd = ops_analytics.get_upcoming_macro_countdown(ms.BASE_DIR, today=date(2026, 12, 10), limit=3)
        self.assertGreaterEqual(len(cd), 1)
        self.assertEqual(cd[0]["date"], "2026-12-10")
        self.assertEqual(cd[0]["countdown_label"], "H-0 (HARI INI)")
        self.assertEqual(cd[0]["status"], "BLACKOUT")

        # 3. Catastrophic Intraday & Stablecoin Depeg Guard (Alert-Only: requires BOTH -25% AND 4.0xATR)
        pos_list = [{"symbol": "SOL", "avg_entry_price": 100.0}]
        # Normal volatile wick (-15%) -> SAFE
        g_safe = ops_analytics.evaluate_catastrophic_intraday_and_depeg(
            pos_list,
            {"SOL": {"price": 86.0, "low_24h": 85.0, "closed_1d_close": 100.0, "atr_14": 5.0}},
            stablecoin_price=0.9998,
        )
        self.assertEqual(g_safe["status"], "SAFE")
        self.assertEqual(len(g_safe["alerts"]), 0)

        # Compound flash-crash (-30% & 6.0xATR) + USDC depeg (0.94) -> EMERGENCY with 2 alerts
        g_emg = ops_analytics.evaluate_catastrophic_intraday_and_depeg(
            pos_list,
            {"SOL": {"price": 72.0, "low_24h": 70.0, "closed_1d_close": 100.0, "atr_14": 5.0}},
            stablecoin_price=0.9400,
            now_str="2026-12-10T01:00:00+03:00",
        )
        self.assertEqual(g_emg["status"], "EMERGENCY")
        self.assertEqual(len(g_emg["alerts"]), 2)
        emg_msg = ops_analytics.format_emergency_guard_telegram(g_emg)
        self.assertIn("CATASTROPHIC GUARD", emg_msg)
        self.assertIn("STABLECOIN DEPEG", emg_msg)

    def test_v1210_skenario_a_tokocrypto_readonly_sync_manual_and_dashboard(self):
        import hashlib
        import hmac
        import tokocrypto_sync as ts
        import web_dashboard

        # 1. Exact HMAC-SHA256 signing verification
        qs, sig = ts.TokocryptoReadOnlyClient.sign_params(
            {"recvWindow": 5000, "timestamp": 1700000000000},
            "test_secret_key",
        )
        expected_sig = hmac.new(
            b"test_secret_key",
            b"recvWindow=5000&timestamp=1700000000000",
            hashlib.sha256,
        ).hexdigest()
        self.assertEqual(sig, expected_sig)
        self.assertTrue(qs.endswith(f"&signature={expected_sig}"))

        # 2. Mocked Read-Only Tokocrypto sync: canWithdraw warning + UNIVERSE filter + filled order slippage & PMK 50/2025 tax
        class _FakeTkoClient(ts.TokocryptoReadOnlyClient):
            def __init__(self):
                super().__init__("k", "s")

            def get_spot_account(self):
                return {
                    "can_trade": False,
                    "can_withdraw": True,  # must trigger security warning
                    "can_deposit": True,
                    "maker_commission_bps": 10.0,
                    "taker_commission_bps": 15.0,
                    "assets": [
                        {"asset": "USDT", "free": 600.0, "locked": 0.0, "total": 600.0},
                        {"asset": "SOL", "free": 3.0, "locked": 0.0, "total": 3.0},      # in UNIVERSE ($450)
                        {"asset": "PEPE", "free": 10000.0, "locked": 0.0, "total": 10000.0},  # NOT in UNIVERSE -> filtered out
                        {"asset": "NEAR", "free": 0.01, "locked": 0.0, "total": 0.01},   # <$1 dust -> filtered out
                    ],
                }

            def get_filled_orders(self, symbol_pair, start_time_ms=None, limit=50):
                if symbol_pair == "SOL_USDT":
                    return [
                        {
                            "order_id": "TKO-9001",
                            "source": "tokocrypto_api",
                            "date": "2026-12-10",
                            "timestamp_ms": 1796889600000,
                            "symbol": "SOL",
                            "pair": "SOL_USDT",
                            "side": "BUY",
                            "price": 150.30,  # +20 bps slippage vs 150.00 ref
                            "qty": 3.0,
                            "usd_amount": 450.90,
                        }
                    ]
                return []

        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            cfg = {
                **ms.DEFAULT_CONFIG,
                "real_money_capital_usd": 1000.0,
                "usd_to_idr_rate": 16000.0,
                "real_money_sync": {
                    **ms.DEFAULT_CONFIG["real_money_sync"],
                    "enabled": True,
                    "filter_to_universe": True,
                    "fee_bps": 15.0,
                    "pph22_tax_bps": 21.0,
                    "show_nominal_in_telegram": False,
                },
            }
            live_px = {"SOL": 150.0, "NEAR": 3.0, "PEPE": 0.001}
            res = ts.sync_real_money_portfolio(
                troot,
                config=cfg,
                live_prices=live_px,
                universe_symbols={"SOL", "NEAR", "BTC"},
                latest_scan={"assets": [{"symbol": "SOL", "price": 150.0}], "trend_top3": [{"symbol": "SOL", "price": 150.0}]},
                paper_wallet={"initial_balance_usd": 10000.0, "equity_curve": [{"date": "2026-12-10", "equity_usd": 10200.0}]},
                client=_FakeTkoClient(),
            )
            self.assertTrue(res["synced"])
            self.assertEqual(res["mode"], "TOKOCRYPTO_READ_ONLY")
            self.assertAlmostEqual(res["total_equity_usd"], 1050.0, places=2)  # 600 USDT + 3 * 150 SOL
            self.assertEqual(res["holdings_count"], 1)  # only SOL (PEPE excluded, NEAR dust excluded)
            self.assertTrue(any("WITHDRAW" in w for w in res["security_warnings"]))
            self.assertEqual(res["new_fills"], 1)

            # Reconciliation checks initial NAV=100.0 (0.0% TWR on bootstrap), slippage (+20.0 bps), and PMK 50/2025 tax (0.21%)
            rec = ts.reconcile_real_vs_paper(
                res["wallet"],
                {"initial_balance_usd": 10000.0, "equity_curve": [{"date": "2026-12-10", "equity_usd": 10200.0}]},
                live_prices=live_px,
                config=cfg,
            )
            self.assertAlmostEqual(rec["nav_index"], 100.0, places=2)
            self.assertAlmostEqual(rec["real_twr_pct"], 0.0, places=2)
            self.assertAlmostEqual(rec["paper_roi_pct"], 2.0, places=2)
            self.assertAlmostEqual(rec["avg_real_slippage_bps"], 20.0, places=1)
            self.assertAlmostEqual(rec["total_pph22_tax_usd"], round(450.90 * 0.0021, 2), places=2)

            # Privacy-preserving Telegram line hides nominal $ and Rp when show_nominal=False
            tg_line = ts.format_real_money_telegram_line(rec, show_nominal=False)
            self.assertIn("+0.00%", tg_line)
            self.assertNotIn("Rp ", tg_line)
            self.assertNotIn("$1,050", tg_line)

            # Manual trade fallback works cleanly
            man = ts.log_manual_real_trade(
                troot, symbol="NEAR", side="BUY", price=3.03, qty=50.0, signal_ref_price=3.00, config=cfg
            )
            self.assertAlmostEqual(man["entry"]["slippage_bps"], 100.0, places=1)
            self.assertEqual(man["entry"]["source"], "manual_ledger")

            # Dashboard HTML renders Real-Money panel & Mask Saldo toggle cleanly
            out_html = web_dashboard.generate_web_dashboard(base_dir=troot, output_path=troot / "dash.html")
            txt = out_html.read_text(encoding="utf-8")
            self.assertIn("Real-Money Portfolio vs Paper Simulation", txt)
            self.assertIn("toggleMaskSaldo()", txt)
            self.assertIn("PERINGATAN KEAMANAN API KEY", txt)

    def test_v1210_auto_deposit_withdraw_and_twr_nav_immunity(self):
        import tokocrypto_sync as ts

        class _StatefulTkoClient(ts.TokocryptoReadOnlyClient):
            def __init__(self):
                super().__init__("k", "s")
                self.assets = [
                    {"asset": "USDT", "free": 500.0, "locked": 0.0, "total": 500.0},
                    {"asset": "SOL", "free": 5.0, "locked": 0.0, "total": 5.0},  # 5 * $100 = $500 -> total $1,000
                ]

            def get_spot_account(self):
                return {"can_trade": True, "can_withdraw": False, "can_deposit": True, "assets": list(self.assets)}

            def get_filled_orders(self, symbol_pair, start_time_ms=None, limit=50):
                return []

            def get_crypto_deposits(self, start_time_ms=None):
                return []

        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            cfg = {**ms.DEFAULT_CONFIG, "usd_to_idr_rate": 16000.0, "real_money_sync": {**ms.DEFAULT_CONFIG["real_money_sync"], "enabled": True}}
            cli = _StatefulTkoClient()

            # Sync 1: Bootstrap at $1,000 -> NAV=100.0, TWR=0.0%
            r1 = ts.sync_real_money_portfolio(troot, config=cfg, live_prices={"SOL": 100.0}, universe_symbols={"SOL"}, client=cli)
            rec1 = ts.reconcile_real_vs_paper(r1["wallet"], {}, live_prices={"SOL": 100.0}, config=cfg)
            self.assertAlmostEqual(rec1["nav_index"], 100.0, places=2)
            self.assertAlmostEqual(rec1["real_twr_pct"], 0.0, places=2)
            self.assertAlmostEqual(rec1["net_contributed_usd"], 1000.0, places=2)

            # Sync 2: SOL rallies $100 -> $120 (+$100 profit, equity $1,100) -> NAV=110.0, TWR=+10.0%
            r2 = ts.sync_real_money_portfolio(troot, config=cfg, live_prices={"SOL": 120.0}, universe_symbols={"SOL"}, client=cli)
            rec2 = ts.reconcile_real_vs_paper(r2["wallet"], {}, live_prices={"SOL": 120.0}, config=cfg)
            self.assertAlmostEqual(rec2["nav_index"], 110.0, places=2)
            self.assertAlmostEqual(rec2["real_twr_pct"], 10.0, places=2)
            self.assertAlmostEqual(rec2["net_profit_usd"], 100.0, places=2)

            # Sync 3: User deposits Rp 16,000,000 (+$1,000 IDR via bank VA, ZERO manual command!)
            cli.assets.append({"asset": "IDR", "free": 16000000.0, "locked": 0.0, "total": 16000000.0})
            r3 = ts.sync_real_money_portfolio(troot, config=cfg, live_prices={"SOL": 120.0}, universe_symbols={"SOL"}, client=cli)
            rec3 = ts.reconcile_real_vs_paper(r3["wallet"], {}, live_prices={"SOL": 120.0}, config=cfg)
            self.assertAlmostEqual(rec3["real_equity_usd"], 2100.0, places=2)
            self.assertAlmostEqual(rec3["net_contributed_usd"], 2000.0, places=2)
            self.assertAlmostEqual(rec3["net_profit_usd"], 100.0, places=2)   # Profit stays $100, NOT fake $1,100!
            self.assertAlmostEqual(rec3["nav_index"], 110.0, places=2)        # NAV stays 110.0!
            self.assertAlmostEqual(rec3["real_twr_pct"], 10.0, places=2)      # TWR stays +10.0%!
            self.assertEqual(rec3["cashflows"][0]["type"], "AUTO_DEPOSIT")

            # Sync 4: User withdraws Rp 8,000,000 (-$500) -> equity $1,600, contrib $1,500, NAV STILL 110.0!
            cli.assets[-1] = {"asset": "IDR", "free": 8000000.0, "locked": 0.0, "total": 8000000.0}
            r4 = ts.sync_real_money_portfolio(troot, config=cfg, live_prices={"SOL": 120.0}, universe_symbols={"SOL"}, client=cli)
            rec4 = ts.reconcile_real_vs_paper(r4["wallet"], {}, live_prices={"SOL": 120.0}, config=cfg)
            self.assertAlmostEqual(rec4["real_equity_usd"], 1600.0, places=2)
            self.assertAlmostEqual(rec4["net_contributed_usd"], 1500.0, places=2)
            self.assertAlmostEqual(rec4["net_profit_usd"], 100.0, places=2)
            self.assertAlmostEqual(rec4["nav_index"], 110.0, places=2)
            self.assertAlmostEqual(rec4["real_twr_pct"], 10.0, places=2)
            self.assertEqual(rec4["cashflows"][0]["type"], "AUTO_WITHDRAW")

    def test_v1210_adaptive_small_cap_order_tickets_and_tokocrypto_min(self):
        import ops_analytics
        import web_dashboard

        cands = [
            {"symbol": "SOL", "price": 150.0, "chandelier_stop_price": 135.0},
            {"symbol": "NEAR", "price": 3.0, "chandelier_stop_price": 2.7},
        ]

        # 1. Smart 6-Slot Hybrid ($31.25 / Rp 500rb): SOL uses _IDR (25% vol-target = $7.81 READY_IDR), NEAR uses _USDT ($7.81 READY, NOT skipped!)
        t_s1 = ops_analytics.build_real_money_order_tickets(
            trend_candidates=cands,
            capital_usd=31.25,
            usd_to_idr=16000.0,
            config=ms.DEFAULT_CONFIG,
            supported_idr_symbols={"SOL"},
        )
        self.assertEqual(t_s1[0]["adaptive_stage"], 1)
        self.assertEqual(t_s1[0]["recommended_pair"], "SOL/IDR")
        self.assertTrue(t_s1[0]["has_idr_pair"])
        self.assertAlmostEqual(t_s1[0]["buy_now_usd"], 7.81, places=2)
        self.assertEqual(t_s1[0]["tokocrypto_status"], "READY_IDR")
        self.assertAlmostEqual(t_s1[0]["emergency_sl_price"], 135.0 * 0.95, places=4)
        self.assertEqual(t_s1[1]["recommended_pair"], "NEAR/USDT")
        self.assertAlmostEqual(t_s1[1]["buy_now_usd"], 7.81, places=2)
        self.assertEqual(t_s1[1]["tokocrypto_status"], "READY")

        # 2. Smart Floor _USDT ($25 capital, 12.5% vol-target = $3.125 -> safe floor $5.20 = 20.8% <= 26% READY)
        t_fl = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[{"symbol": "NEAR", "price": 3.0, "chandelier_stop_price": 2.4}],
            capital_usd=25.0,
            usd_to_idr=16000.0,
            config=ms.DEFAULT_CONFIG,
            supported_idr_symbols=set(),
        )
        self.assertAlmostEqual(t_fl[0]["buy_now_usd"], 5.20, places=2)
        self.assertEqual(t_fl[0]["tokocrypto_status"], "READY")

        # 3. Over-concentration guard ($12 capital on _USDT-only: $5.20 / $12 = 43.3% > 26% -> BELOW_MIN_5)
        t_tiny = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[{"symbol": "NEAR", "price": 3.0, "chandelier_stop_price": 2.4}],
            capital_usd=12.0,
            config=ms.DEFAULT_CONFIG,
            supported_idr_symbols=set(),
        )
        self.assertEqual(t_tiny[0]["tokocrypto_status"], "BELOW_MIN_5")

        # 4. Micro _IDR ($4.50 = Rp 72rb on SOL_IDR: Smart Floor Rp 21rb = 29.2% <= 30% -> READY_IDR; $3.28 = Rp 52.5k -> BELOW_MIN_IDR)
        t_idr_ok = ops_analytics.build_real_money_order_tickets(
            trend_candidates=cands[:1], capital_usd=4.50, usd_to_idr=16000.0, config=ms.DEFAULT_CONFIG, supported_idr_symbols={"SOL"}
        )
        self.assertEqual(t_idr_ok[0]["tokocrypto_status"], "READY_IDR")
        t_sub = ops_analytics.build_real_money_order_tickets(
            trend_candidates=cands[:1], capital_usd=3.28, usd_to_idr=16000.0, config=ms.DEFAULT_CONFIG, supported_idr_symbols={"SOL"}
        )
        self.assertEqual(t_sub[0]["tokocrypto_status"], "BELOW_MIN_IDR")

        # 5. Unsupported ZEC on Tokocrypto _USDT flags UNSUPPORTED_USDT
        t_zec = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[{"symbol": "ZEC", "price": 50.0, "chandelier_stop_price": 45.0}],
            capital_usd=200.0,
            config=ms.DEFAULT_CONFIG,
        )
        self.assertEqual(t_zec[0]["tokocrypto_status"], "UNSUPPORTED_USDT")

        # 6. Mid capital ($250): keeps pure vol-target 6%-26% (no forced 20%-25% override)
        t_s2 = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[{"symbol": "SOL", "price": 100.0, "chandelier_stop_price": 80.0}],
            capital_usd=250.0,
            config=ms.DEFAULT_CONFIG,
            supported_idr_symbols={"SOL"},
        )
        self.assertEqual(t_s2[0]["adaptive_stage"], 2)
        self.assertAlmostEqual(t_s2[0]["alloc_pct"], 12.5, places=1)
        self.assertEqual(t_s2[0]["tokocrypto_status"], "READY_IDR")

        # 7. Dashboard embeds interactive Smart 6-Slot toggle, IDR pairs, & daily Smart 6-Slot DCA hook
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            out_html = web_dashboard.generate_web_dashboard(base_dir=td, output_path=td / "dash.html")
            txt = out_html.read_text(encoding="utf-8")
            self.assertIn("autoAdaptCap", txt)
            self.assertIn("calcAdaptiveAlloc", txt)
            self.assertIn("Mode Auto-Adaptif Modal Kecil", txt)
            self.assertIn("dca_daily_smart6", txt)
            self.assertIn("Rencana Eksekusi Hari Ini", txt)
            self.assertIn("simToggleBtn", txt)
            self.assertIn("near_radar", txt)

    def test_v1210_idr_pair_dust_sell_and_swap_cashflow_guard(self):
        import tokocrypto_sync as ts
        from datetime import datetime, timezone

        # 1. TokocryptoReadOnlyClient passes type=-1 and normalizes BTC_IDR + /open/v1/orders/trades
        class _RawIdrClient(ts.TokocryptoReadOnlyClient):
            def __init__(self):
                super().__init__("k", "s")
                self.calls = []
                self.assets = [
                    {"asset": "BTC", "free": 0.00006118, "locked": 0.0, "total": 0.00006118},
                    {"asset": "IDR", "free": 4661.51, "locked": 0.0, "total": 4661.51},
                ]

            def _signed_get(self, endpoint, params=None):
                self.calls.append((endpoint, dict(params or {})))
                if endpoint == "/open/v1/account/spot":
                    return {"code": 0, "data": {"canTrade": 1, "canWithdraw": 0, "canDeposit": 1, "accountAssets": self.assets}}
                if endpoint == "/open/v1/orders":
                    assert (params or {}).get("type") == -1
                    if (params or {}).get("symbol") == "BTC_IDR" and len(self.assets) > 0 and self.assets[0]["total"] < 1e-5:
                        return {
                            "code": 0,
                            "data": {
                                "list": [
                                    {
                                        "orderId": "934692644",
                                        "symbol": "BTC_IDR",
                                        "side": 1,
                                        "executedQty": "0.00006",
                                        "executedPrice": "874286000",
                                        "executedQuoteQty": "52457.16",
                                        "createTime": 1796931182335,
                                    }
                                ]
                            },
                        }
                    return {"code": 0, "data": {"list": []}}
                if endpoint == "/open/v1/orders/trades":
                    if (params or {}).get("symbol") == "BTC_IDR":
                        return {
                            "code": 0,
                            "data": {
                                "list": [
                                    {
                                        "orderId": "934692644",
                                        "symbol": "BTC_IDR",
                                        "price": "874286079",
                                        "qty": "0.00006",
                                        "quoteQty": "52457.16",
                                        "commission": "104.91",
                                        "commissionAsset": "IDR",
                                        "taxAmount": "110.17",
                                        "cfxFee": "11.64",
                                        "extraFee": "0",
                                        "commissionInIDR": "104.91",
                                        "usdtIdrPrice": "18421.00",
                                    }
                                ]
                            },
                        }
                    return {"code": 0, "data": {"list": []}}
                if endpoint == "/open/v1/deposits":
                    return {"code": 0, "data": {"list": []}}
                raise RuntimeError(f"Unexpected endpoint {endpoint}")

            def get_spot_account(self):
                return {"can_trade": True, "can_withdraw": False, "can_deposit": True, "assets": list(self.assets)}

        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            cfg = {**ms.DEFAULT_CONFIG, "usd_to_idr_rate": 18421.0, "real_money_sync": {**ms.DEFAULT_CONFIG["real_money_sync"], "enabled": True}}
            cli = _RawIdrClient()
            t1 = datetime.fromtimestamp(1796931000, tz=timezone.utc)
            r1 = ts.sync_real_money_portfolio(
                troot,
                config=cfg,
                live_prices={"BTC": 49500.0},
                universe_symbols={"BTC", "SOL"},
                latest_scan={"assets": [{"symbol": "BTC", "price": 49500.0}, {"symbol": "SOL", "price": 150.0}]},
                client=cli,
                now_dt=t1,
                live_fx_idr=18421.0,
            )
            self.assertAlmostEqual(r1["total_equity_usd"], 3.28, places=2)

            # User sells 0.00006 BTC on BTC_IDR leaving <$1 dust (0.00000118 BTC) and Rp 56,891.95 IDR
            cli.assets = [
                {"asset": "BTC", "free": 0.00000118, "locked": 0.0, "total": 0.00000118},
                {"asset": "IDR", "free": 56891.95, "locked": 0.0, "total": 56891.95},
            ]
            t2 = datetime.fromtimestamp(1796931232, tz=timezone.utc)
            r2 = ts.sync_real_money_portfolio(
                troot,
                config=cfg,
                live_prices={"BTC": 47492.0},
                universe_symbols={"BTC", "SOL"},
                latest_scan={"assets": [{"symbol": "BTC", "price": 47492.0}, {"symbol": "SOL", "price": 150.0}]},
                client=cli,
                now_dt=t2,
                live_fx_idr=18421.0,
            )
            rec2 = ts.reconcile_real_vs_paper(r2["wallet"], {}, live_prices={"BTC": 47492.0}, config=cfg)
            self.assertEqual(r2["new_fills"], 1)
            self.assertEqual(rec2["cashflows"], [])  # MUST NOT fabricate an AUTO_DEPOSIT from selling BTC!
            self.assertAlmostEqual(rec2["net_contributed_usd"], 3.28, places=2)
            self.assertGreater(rec2["nav_index"], 90.0)
            self.assertAlmostEqual(rec2["net_profit_usd"], -0.19, places=2)
            self.assertAlmostEqual(rec2["recent_fills"][0]["price"], 874286000.0 / 18421.0, places=2)
            self.assertAlmostEqual(rec2["recent_fills"][0]["usd_amount"], round(52457.16 / 18421.0, 2), places=2)

        # 2. Even if fill history is absent (e.g. Tokocrypto Convert / Easy Sell), selling BTC -> IDR must NOT create AUTO_DEPOSIT,
        #    and partial live_prices must still fall back to latest_scan for other held symbols (SOL).
        class _ConvertSwapClient(ts.TokocryptoReadOnlyClient):
            def __init__(self):
                super().__init__("k", "s")
                self.assets = [
                    {"asset": "BTC", "free": 0.00006118, "locked": 0.0, "total": 0.00006118},
                    {"asset": "SOL", "free": 1.0, "locked": 0.0, "total": 1.0},
                    {"asset": "IDR", "free": 4661.51, "locked": 0.0, "total": 4661.51},
                ]

            def get_spot_account(self):
                return {"can_trade": True, "can_withdraw": False, "can_deposit": True, "assets": list(self.assets)}

            def get_filled_orders(self, symbol_pair, start_time_ms=None, limit=50):
                return []

            def get_crypto_deposits(self, start_time_ms=None):
                return []

        with tempfile.TemporaryDirectory() as tmp2:
            troot2 = Path(tmp2)
            cfg2 = {**ms.DEFAULT_CONFIG, "usd_to_idr_rate": 18421.0, "real_money_sync": {**ms.DEFAULT_CONFIG["real_money_sync"], "enabled": True}}
            cli2 = _ConvertSwapClient()
            scan2 = {"assets": [{"symbol": "BTC", "price": 48000.0}, {"symbol": "SOL", "price": 150.0}]}
            s1 = ts.sync_real_money_portfolio(
                troot2, config=cfg2, live_prices={"BTC": 48000.0}, universe_symbols={"BTC", "SOL"}, latest_scan=scan2, client=cli2, live_fx_idr=18421.0
            )
            # SOL must be valued at $150 from latest_scan even though live_prices only passed BTC
            self.assertAlmostEqual(s1["total_equity_usd"], 153.19, places=2)

            cli2.assets = [
                {"asset": "BTC", "free": 0.00000118, "locked": 0.0, "total": 0.00000118},
                {"asset": "SOL", "free": 1.0, "locked": 0.0, "total": 1.0},
                {"asset": "IDR", "free": 56891.95, "locked": 0.0, "total": 56891.95},
            ]
            s2 = ts.sync_real_money_portfolio(
                troot2, config=cfg2, live_prices={"BTC": 47500.0}, universe_symbols={"BTC", "SOL"}, latest_scan=scan2, client=cli2, live_fx_idr=18421.0
            )
            rec_s2 = ts.reconcile_real_vs_paper(s2["wallet"], {}, live_prices={"BTC": 47500.0, "SOL": 150.0}, config=cfg2)
            self.assertEqual(rec_s2["cashflows"], [])
            self.assertAlmostEqual(rec_s2["net_contributed_usd"], 153.19, places=2)

    def test_v1210_exact_idr_equity_fx_isolation_and_signal_only_slippage(self):
        import tokocrypto_sync as ts

        # 1. Signal ref lookup rejects non-signaled assets from latest_scan["assets"], accepts qualified picks
        scan_mix = {
            "generated_at": "2026-12-10T08:00:00+03:00",
            "assets": [
                {"symbol": "BTC", "price": 48776.65},
                {"symbol": "SOL", "price": 150.0},
            ],
            "trend_top3": [{"symbol": "SOL", "price": 150.0}],
            "real_money_order_tickets": [{"symbol": "SOL", "entry_limit_price": 150.0}],
        }
        self.assertIsNone(ts._lookup_signal_ref_price("BTC", "2026-12-10", scan_mix, None, side="BUY"))
        self.assertIsNone(ts._lookup_signal_ref_price("BTC", "2026-12-10", scan_mix, None, side="SELL"))
        self.assertAlmostEqual(ts._lookup_signal_ref_price("SOL", "2026-12-10", scan_mix, None, side="BUY"), 150.0, places=2)
        # Out-of-date scan must not leak ref price into next day's fill
        self.assertIsNone(ts._lookup_signal_ref_price("SOL", "2026-12-11", scan_mix, None, side="BUY"))

        # 2. Exact IDR accounting & net_contributed_idr FX isolation + Net Paper ROI match
        rw = {
            "mode": "TOKOCRYPTO_READ_ONLY",
            "last_synced_at": "2026-12-10T22:45:00+03:00",
            "usd_to_idr": 18421.0,
            "usd_to_idr_source": "tokocrypto_live",
            "initial_capital_usd": 3.09,
            "initial_capital_idr": 56892,
            "net_contributed_usd": 3.09,
            "net_contributed_idr": 56892,
            "nav_index": 100.0,
            "nav_units": round(56891.95 / 18421.0 / 100.0, 8),
            "idr_free": 56891.95,
            "idr_locked": 0.0,
            "usdt_free": 0.0,
            "usdt_locked": 0.0,
            "holdings": [],
            "synced_fills": [],
            "manual_fills": [],
        }
        pw_net = {
            "initial_balance_usd": 10000.0,
            "deduct_fees_from_cash": False,
            "total_fees_paid_usd": 12.68,
            "equity_curve": [{"date": "2026-12-10", "equity_usd": 9067.49}],
        }
        rec = ts.reconcile_real_vs_paper(rw, pw_net, config=ms.DEFAULT_CONFIG)
        self.assertEqual(rec["real_equity_idr"], 56892)   # exact unrounded IDR, NOT $3.09 * 18421 = 56921
        self.assertEqual(rec["net_contributed_idr"], 56892)
        self.assertEqual(rec["net_profit_idr"], 0)
        self.assertAlmostEqual(rec["real_twr_pct"], 0.0, places=2)
        # Paper ROI uses net-after-fee equity: (9067.49 - 12.68) / 10000 - 1 = -9.45%
        self.assertAlmostEqual(rec["paper_roi_pct"], -9.45, places=2)
        self.assertAlmostEqual(rec["roi_gap_pct"], 9.45, places=2)


        # 3. Bootstrap with tiny sub-$5 IDR balance (56891.95 @ 18427) starts at EXACT 100.00 NAV / 0.00% TWR (no +0.08% rounding error)
        class _MicroIdrClient(ts.TokocryptoReadOnlyClient):
            def __init__(self):
                super().__init__("k", "s")

            def get_spot_account(self):
                return {"can_trade": True, "can_withdraw": False, "can_deposit": True, "assets": [{"asset": "IDR", "free": 56891.95, "locked": 0.0, "total": 56891.95}]}

            def get_filled_orders(self, symbol_pair, start_time_ms=None, limit=50):
                return []

            def get_crypto_deposits(self, start_time_ms=None):
                return []

        with tempfile.TemporaryDirectory() as tmp3:
            r3 = ts.sync_real_money_portfolio(
                Path(tmp3),
                config={**ms.DEFAULT_CONFIG, "usd_to_idr_rate": 18427.0, "real_money_sync": {**ms.DEFAULT_CONFIG["real_money_sync"], "enabled": True}},
                live_prices={},
                universe_symbols={"BTC"},
                client=_MicroIdrClient(),
                live_fx_idr=18427.0,
            )
            rec3 = ts.reconcile_real_vs_paper(r3["wallet"], {}, config={**ms.DEFAULT_CONFIG, "usd_to_idr_rate": 18427.0})
            self.assertAlmostEqual(rec3["nav_index"], 100.0, places=2)
            self.assertAlmostEqual(rec3["real_twr_pct"], 0.0, places=2)
            self.assertEqual(rec3["real_equity_idr"], 56892)
            self.assertEqual(rec3["net_contributed_idr"], 56892)
            self.assertEqual(rec3["net_profit_idr"], 0)

    def test_v1210_tokocrypto_zec_auto_substitute_tickets_telegram_and_dashboard(self):
        import ops_analytics
        import web_dashboard

        cands_with_zec_first = [
            {"symbol": "ZEC", "price": 50.0, "chandelier_stop_price": 45.0, "donchian_breakout_pct": 4.2, "cmf_20d": 0.14},
            {"symbol": "SOL", "price": 150.0, "chandelier_stop_price": 135.0, "donchian_breakout_pct": 3.1, "cmf_20d": 0.10},
            {"symbol": "NEAR", "price": 3.0, "chandelier_stop_price": 2.7, "donchian_breakout_pct": 2.5, "cmf_20d": 0.08},
        ]

        # 1. Smart 6-Slot (<$100): ZEC at #1 is bypassed so SOL gets promoted to #1 BUY READY (25% vol-target = $7.50), NEAR also READY!
        t_s1 = ops_analytics.build_real_money_order_tickets(
            trend_candidates=cands_with_zec_first,
            capital_usd=30.0,
            usd_to_idr=16000.0,
            config=ms.DEFAULT_CONFIG,
        )
        self.assertEqual([t["symbol"] for t in t_s1], ["SOL", "NEAR", "ZEC"])
        self.assertEqual(t_s1[0]["tokocrypto_status"], "READY")
        self.assertAlmostEqual(t_s1[0]["buy_now_usd"], 7.50, places=2)
        self.assertEqual(t_s1[0]["substituted_from"], "ZEC")
        self.assertIn("Pengganti ZEC", t_s1[0]["tokocrypto_note"])
        self.assertEqual(t_s1[1]["tokocrypto_status"], "READY")
        self.assertEqual(t_s1[2]["tokocrypto_status"], "UNSUPPORTED_USDT")
        self.assertEqual(t_s1[2]["buy_now_usd"], 0.0)
        self.assertEqual(t_s1[2]["replaced_by"], "SOL")
        self.assertIn("diganti SOL/USDT", t_s1[2]["tokocrypto_note"])

        # 2. Stage 2 ($250): both SOL & NEAR become READY, while ZEC remains trailing non-buyable
        t_s2 = ops_analytics.build_real_money_order_tickets(
            trend_candidates=cands_with_zec_first,
            capital_usd=250.0,
            usd_to_idr=16000.0,
            config=ms.DEFAULT_CONFIG,
        )
        self.assertEqual([t["tokocrypto_status"] for t in t_s2], ["READY", "READY", "UNSUPPORTED_USDT"])
        self.assertEqual(t_s2[0]["substituted_from"], "ZEC")
        self.assertGreater(t_s2[1]["buy_now_usd"], 40.0)

        # 3. Telegram formatter shows Non-Tokocrypto tag on ZEC and surfaces #3 Tokocrypto replacement NEAR
        tg_html, plain_txt = ms._format_telegram_html(
            now_str="2026-12-11T08:00:00+03:00",
            macro_status={"regime": "BULL_SPOT_SCAN", "fng_value": 55, "btc_above_ema50": True},
            stand_aside_info={"active": False},
            top3=[],
            radar_alerts=[],
            paper_summary={"initial_balance_usd": 10000.0, "total_equity_usd": 10000.0, "cash_balance_usd": 10000.0, "total_roi_pct": 0.0},
            trend_top3=cands_with_zec_first,
            unsupported_symbols={"ZEC"},
        )
        self.assertIn("Non-Tokocrypto _USDT", tg_html)
        self.assertIn("Pengganti Tokocrypto _USDT:", tg_html)
        self.assertIn("NEAR", tg_html)
        self.assertIn("Pengganti Tokocrypto: NEAR", plain_txt)

        # 4. Dashboard JSON embeds unsupported_symbols & JS handles Pengganti + Diganti chips
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            out_html = web_dashboard.generate_web_dashboard(
                base_dir=td,
                output_path=td / "dash.html",
                order_tickets=t_s1,
            )
            txt = out_html.read_text(encoding="utf-8")
            self.assertIn("unsupported_symbols", txt)
            self.assertIn("Pengganti", txt)
            self.assertIn("Diganti", txt)

    def test_v1210_universe_health_freeze_guard_and_live_edge_health_dashboard(self):
        import html
        import json
        import ops_analytics
        import web_dashboard
        from datetime import date

        # 1. Universe Health Guard flags FREEZE_ENTRY on delisted/BREAK status, <$1M volume, or rank >150,
        #    WATCH on rank 101..150, and blocks new entries in both Trend & Dip eligibility gates.
        sample_assets = [
            {"symbol": "BTC", "benchmark": True, "price": 90000.0},
            {"symbol": "SOL", "binance_symbol": "SOLUSDT", "benchmark": False, "price": 150.0, "volume_24h": 500_000_000.0, "market_cap_rank": 6, "donchian_breakout_bull": True, "kaufman_er_20": 0.45, "chandelier_stop_price": 135.0},
            {"symbol": "BAD1", "binance_symbol": "BAD1USDT", "benchmark": False, "price": 1.0, "volume_24h": 5_000_000.0, "market_cap_rank": 90, "donchian_breakout_bull": True, "kaufman_er_20": 0.45, "chandelier_stop_price": 0.8},
            {"symbol": "BAD2", "binance_symbol": "BAD2USDT", "benchmark": False, "price": 2.0, "volume_24h": 400_000.0, "market_cap_rank": 165},
            {"symbol": "DRIFT", "binance_symbol": "DRIFTUSDT", "benchmark": False, "price": 3.0, "volume_24h": 20_000_000.0, "market_cap_rank": 120},
        ]
        spot_map = {
            "SOLUSDT": "TRADING",
            "BAD1USDT": "BREAK",
            "BAD2USDT": "TRADING",
            "DRIFTUSDT": "TRADING",
            "ETHUSDT": "TRADING",
            "XRPUSDT": "TRADING",
        }
        uh = ops_analytics.audit_universe_health(sample_assets, spot_statuses=spot_map, today=date(2026, 12, 11))
        self.assertEqual(uh["total_audited"], 4)
        self.assertEqual(uh["healthy_count"], 1)
        self.assertEqual(uh["watch_count"], 1)
        self.assertEqual(uh["freeze_count"], 2)
        self.assertEqual(set(uh["frozen_symbols"]), {"BAD1", "BAD2"})
        self.assertEqual(uh["watch_symbols"], ["DRIFT"])

        # Trend eligibility blocks FREEZE_ENTRY even with valid Donchian breakout & ER20
        tr_ok = ms.evaluate_trend_breakout_eligibility(sample_assets[1], {})
        tr_blk = ms.evaluate_trend_breakout_eligibility(sample_assets[2], {})
        self.assertTrue(tr_ok["trend_eligible"])
        self.assertFalse(tr_blk["trend_eligible"])
        self.assertTrue(any("FREEZE_ENTRY" in r for r in tr_blk["trend_reject_reasons"]))

        # 2. Live Edge Health computes GREEN, AMBER, and RED cleanly across trade regimes
        stress_ref = {"monte_carlo_1000x": {"max_dd_p5_worst_pct": -35.0, "prob_profit_pct": 100.0}}
        pw_green = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [{"date": f"2026-11-{i+1:02d}", "equity_usd": 10000.0 + i * 120.0} for i in range(20)],
            "trade_history": (
                [{"action": "TRAIL_EXIT", "pnl_usd": 250.0, "slippage_bps": 8.0} for _ in range(10)]
                + [{"action": "SL_CLOSE", "pnl_usd": -80.0, "slippage_bps": 9.0} for _ in range(10)]
            ),
        }
        dr_green = ops_analytics.compute_live_vs_backtest_drift(
            pw_green, {"win_rate_pct": 33.0, "max_drawdown_pct": -30.0}, config=ms.DEFAULT_CONFIG, stress_summary=stress_ref
        )
        self.assertEqual(dr_green["edge_health"]["status"], "GREEN")
        self.assertGreater(dr_green["edge_health"]["recent_profit_factor"], 2.0)

        pw_red = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [{"date": "2026-11-01", "equity_usd": 10000.0}, {"date": "2026-12-01", "equity_usd": 6200.0}],
            "trade_history": (
                [{"action": "TRAIL_EXIT", "pnl_usd": 60.0, "slippage_bps": 40.0} for _ in range(4)]
                + [{"action": "SL_CLOSE", "pnl_usd": -220.0, "slippage_bps": 42.0} for _ in range(18)]
            ),
        }
        dr_red = ops_analytics.compute_live_vs_backtest_drift(
            pw_red, {"win_rate_pct": 33.0, "max_drawdown_pct": -30.0}, config=ms.DEFAULT_CONFIG, stress_summary=stress_ref
        )
        self.assertEqual(dr_red["edge_health"]["status"], "RED")

        # 3. Dashboard renders full macro event text without [:34] truncation, Edge Health, and Universe Health card
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            (td / "config").mkdir(parents=True)
            (td / "data").mkdir(parents=True)
            long_event_name = "FOMC Interest Rate Decision & Extended Monetary Policy Press Conference"
            (td / "config" / "macro_calendar.json").write_text(
                json.dumps({
                    "blackout_days_before": 2,
                    "warning_days_before": 7,
                    "events": [{"date": "2099-05-01", "name": long_event_name, "severity": "HIGH"}],
                }),
                encoding="utf-8",
            )
            (td / "data" / "universe_health_latest.json").write_text(json.dumps(uh), encoding="utf-8")
            (td / "config" / "scanner_config.json").write_text(
                json.dumps({"version": "12.10.0", "mom_rotation_enabled": False, "dip_sleeve_max_slots": 0}),
                encoding="utf-8",
            )
            out_html = web_dashboard.generate_web_dashboard(
                base_dir=td,
                output_path=td / "dash.html",
                drift_info=dr_green,
            )
            html_txt = out_html.read_text(encoding="utf-8")
            self.assertIn(html.escape(long_event_name), html_txt)
            self.assertIn("Pure Trend-Breakout (6T+0M+0D)", html_txt)
            self.assertIn("GREEN", html_txt)
            self.assertIn("Universe Health", html_txt)
            self.assertIn("FREEZE_ENTRY", html_txt)

    def test_v1210_monthly_catchup_trigger_auto_universe_update_and_telegram(self):
        import discover_candidates as dc
        import json
        from datetime import date

        # 1. Catch-up monthly trigger: laptop off on Dec 1 -> catches up on Dec 5, then stops on Dec 6
        cfg = {**ms.DEFAULT_CONFIG, "run_monthly_discovery_on_day": 1}
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            h_p = td / "scans_history.jsonl"
            j_p = td / "trade_journal.jsonl"
            d_p = td / "discovery_latest.json"
            h_p.write_text('{"date":"2026-11-30"}\n', encoding="utf-8")
            d_p.write_text(json.dumps({"generated_at": "2026-11-01T08:00:00+03:00", "evaluated_count": 5}), encoding="utf-8")

            ok_dec5, reason_dec5 = ms.needs_bootstrap_discovery(
                date(2026, 12, 5), {"positions": []}, cfg, history_path=h_p, journal_path=j_p, discovery_path=d_p
            )
            self.assertTrue(ok_dec5)
            self.assertIn("2026-12", reason_dec5)

            # Once run on Dec 5, Dec 6 does NOT re-trigger
            d_p.write_text(json.dumps({"generated_at": "2026-12-05T08:00:00+03:00", "evaluated_count": 5}), encoding="utf-8")
            ok_dec6, _ = ms.needs_bootstrap_discovery(
                date(2026, 12, 6), {"positions": []}, cfg, history_path=h_p, journal_path=j_p, discovery_path=d_p
            )
            self.assertFalse(ok_dec6)

            # 2. apply_auto_universe_update: adds Top-100 winner, prunes >#125 non-open, protects open >#125, keeps #115 buffer
            cur_u = [
                {"symbol": "BTC", "name": "Bitcoin", "coingecko_id": "bitcoin", "binance_symbol": "BTCUSDT", "benchmark": True},
                {"symbol": "ETH", "name": "Ethereum", "coingecko_id": "ethereum", "binance_symbol": "ETHUSDT", "benchmark": True},
                {"symbol": "SOL", "name": "Solana", "coingecko_id": "solana", "binance_symbol": "SOLUSDT", "benchmark": False},
                {"symbol": "BUF", "name": "BufferCoin", "coingecko_id": "buffercoin", "binance_symbol": "BUFUSDT", "benchmark": False},
                {"symbol": "OLD1", "name": "DroppedFree", "coingecko_id": "dropped-free", "binance_symbol": "OLD1USDT", "benchmark": False},
                {"symbol": "OLD2", "name": "DroppedOpen", "coingecko_id": "dropped-open", "binance_symbol": "OLD2USDT", "benchmark": False},
            ]
            top125_mock = [
                {"symbol": "BTC", "id": "bitcoin", "market_cap_rank": 1},
                {"symbol": "ETH", "id": "ethereum", "market_cap_rank": 2},
                {"symbol": "SOL", "id": "solana", "market_cap_rank": 6},
                {"symbol": "NEW1", "id": "new-winner", "market_cap_rank": 55},
                {"symbol": "BUF", "id": "buffercoin", "market_cap_rank": 115},
            ] + [{"symbol": f"FIL{i}", "id": f"filler-{i}", "market_cap_rank": i + 10} for i in range(60)]

            eval_cands = [
                {
                    "symbol": "NEW1",
                    "name": "New Winner",
                    "coingecko_id": "new-winner",
                    "binance_symbol": "NEW1USDT",
                    "market_cap_rank": 55,
                    "discovery_score": 76.5,
                    "bt_expectancy_pct": 4.2,
                    "bt_win_rate_pct": 54.0,
                    "history_bars_1d": 800,
                },
                {
                    "symbol": "WEAK",
                    "name": "Weak Coin",
                    "coingecko_id": "weak-coin",
                    "binance_symbol": "WEAKUSDT",
                    "market_cap_rank": 80,
                    "discovery_score": 52.0,
                    "bt_expectancy_pct": 1.0,
                    "history_bars_1d": 500,
                },
            ]
            wl_mock = {"positions": [{"symbol": "OLD2", "status": "ACTIVE_DCA", "closed_at": None}]}
            reg_p = td / "universe_registry.json"
            upd = dc.apply_auto_universe_update(
                current_universe=cur_u,
                evaluated_candidates=eval_cands,
                top125_coins=top125_mock,
                watchlist=wl_mock,
                config=cfg,
                tokocrypto_supported={"NEW1", "SOL"},
                registry_path=reg_p,
                now_str="2026-12-05T08:00:00+03:00",
                dry_run=False,
            )
            self.assertEqual([a["symbol"] for a in upd["added"]], ["NEW1"])
            self.assertTrue(upd["added"][0]["tokocrypto_supported"])
            self.assertEqual([p["symbol"] for p in upd["pruned"]], ["OLD1"])
            self.assertEqual(upd["kept_protected_open"], ["OLD2"])
            self.assertEqual(upd["universe_count_before"], 6)
            self.assertEqual(upd["universe_count_after"], 6)
            self.assertTrue(reg_p.exists())

            # Reload test into ms.UNIVERSE safely with cleanup
            orig_univ = list(ms.UNIVERSE)
            try:
                ms.reload_universe(reg_p)
                syms_reloaded = [u["symbol"] for u in ms.UNIVERSE]
                self.assertIn("NEW1", syms_reloaded)
                self.assertIn("BUF", syms_reloaded)
                self.assertIn("OLD2", syms_reloaded)
                self.assertNotIn("OLD1", syms_reloaded)
            finally:
                ms.UNIVERSE[:] = orig_univ

            # 3. Telegram monthly discovery briefing contains clear summary
            tg_msg = ms.format_monthly_discovery_telegram(
                {
                    "reason": "Jadwal screening bulanan rutin (2026-12)",
                    "evaluated_count": 12,
                    "excluded_count": 65,
                    "universe_update": upd,
                    "top_candidates": [{"symbol": "WEAK", "rank": 80, "score": 52.0}],
                }
            )
            self.assertIn("NEW1", tg_msg)
            self.assertIn("OLD1", tg_msg)
            self.assertIn("OLD2", tg_msg)
            self.assertIn("+1", tg_msg)
            self.assertIn("-1", tg_msg)

    def test_v1210_sync_fixes_no_dip_leak_trend_discovery_and_honest_alerts(self):
        import discover_candidates as dc

        # 1. Trend-Breakout single-asset backtest in discover_candidates produces positive edge on trending series
        n = 420
        opens = []
        highs = []
        lows = []
        closes = []
        px = 10.0
        for i in range(n):
            # Clean multi-wave uptrend with real pullbacks so Donchian 20D breakouts fire & Chandelier exits complete
            phase = i % 70
            step = 1.018 if phase < 42 else 0.980
            op = px
            cl = px * step
            hi = max(op, cl) * 1.006
            lo = min(op, cl) * 0.994
            opens.append(round(op, 4))
            highs.append(round(hi, 4))
            lows.append(round(lo, 4))
            closes.append(round(cl, 4))
            px = cl

        bt_tr = dc.run_trend_breakout_asset_backtest(
            highs, lows, closes, opens=opens, entry_slip_bps=10.0, sl_slip_bps=25.0, fee_bps=12.5
        )
        self.assertEqual(bt_tr["bt_engine"], "TREND_BREAKOUT_DONCHIAN16_CH3.5")
        self.assertGreaterEqual(bt_tr["bt_signals"], 2)
        self.assertIsNotNone(bt_tr["bt_profit_factor"])
        self.assertGreater(bt_tr["bt_profit_factor"], 1.0)

        # 2. evaluate_external_candidate uses TREND_BREAKOUT_DONCHIAN16_CH3.5 by default in v12.13.1
        orig_fetch = ms.fetch_binance_klines
        try:
            bars = [
                {"open": opens[i], "high": highs[i], "low": lows[i], "close": closes[i], "quote_volume": 20_000_000.0}
                for i in range(n)
            ]
            ms.fetch_binance_klines = lambda *a, **kw: (bars, "mock")
            res = dc.evaluate_external_candidate(
                {"symbol": "TRND", "id": "trend-coin", "name": "TrendCoin", "market_cap": 600_000_000, "total_volume": 35_000_000, "current_price": closes[-1], "market_cap_rank": 40},
                {"TRNDUSDT"},
                config=ms.DEFAULT_CONFIG,
            )
            self.assertIsNotNone(res)
            self.assertEqual(res["bt_engine"], "TREND_BREAKOUT_DONCHIAN16_CH3.5")
            self.assertIn("bt_profit_factor", res)
            self.assertIn("kaufman_er_20", res)
        finally:
            ms.fetch_binance_klines = orig_fetch

        # 3. Auto-Paper Trend report note reflects configured 3.5xATR (no hardcoded 3.0xATR)
        src_ms = Path(ms.__file__).read_text(encoding="utf-8")
        self.assertNotIn("HighestHigh_22 - 3.0×ATR", src_ms)
        self.assertIn("if dip_slots_cfg > 0 and not macro_blocked and qualified_candidates:", src_ms)

        # 4. Position monitor report includes clickable dashboard.html link at footer
        rep_dash = ms._format_position_monitor_report(
            "2026-12-12T09:15:00+03:00",
            ms.summarize_paper_wallet(date(2026, 12, 12), ms.default_paper_wallet(), []),
            {"current_heat_pct": 0.0, "max_heat_pct": 10.0, "remaining_heat_pct": 10.0, "sector_counts": {}, "max_per_sector": 2},
            [],
            [],
            False,
            [],
            "SKIPPED",
        )
        self.assertIn("dashboard.html", rep_dash)
        self.assertIn("file:///", rep_dash)

    def test_v1210_web_dashboard_daily_pnl_virtual_and_deposit_immune_real(self):
        import json
        import web_dashboard

        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            (td / "state").mkdir(parents=True, exist_ok=True)
            (td / "config").mkdir(parents=True, exist_ok=True)
            (td / "reports").mkdir(parents=True, exist_ok=True)
            (td / "data").mkdir(parents=True, exist_ok=True)
            (td / "config" / "scanner_config.json").write_text(
                json.dumps(
                    {
                        "real_money_sync": {"usd_to_idr": 16000.0},
                        "trend_sleeve_max_slots": 6,
                        "mom_rotation_enabled": False,
                        "dip_sleeve_max_slots": 0,
                    }
                ),
                encoding="utf-8",
            )
            (td / "data" / "portfolio_backtest_latest.json").write_text(
                json.dumps(
                    {
                        "period_start": "2022-12-24",
                        "period_end": "2026-12-11",
                        "bars_simulated": 1449,
                        "assets_tested": 25,
                        "final_equity_usd": 58202.26,
                        "net_roi_pct": 482.02,
                        "cagr_pct": 55.84,
                        "max_drawdown_pct": -33.9,
                        "calmar_ratio": 1.65,
                        "sharpe_ratio": 1.37,
                        "win_rate_pct": 28.3,
                        "total_trades": 180,
                        "profit_factor": 2.77,
                        "cpcv_pbo_audit": {"overfit_verdict": "ROBUST_PLATEAU", "oos_positive_pct": 73.3},
                    }
                ),
                encoding="utf-8",
            )
            (td / "data" / "latest_scan.json").write_text(
                json.dumps({"live_vs_backtest_drift": {"backtest_win_rate_pct": None, "live_closed_trades": 0}}),
                encoding="utf-8",
            )
            pw = ms.default_paper_wallet()
            pw["cash_balance_usd"] = 10350.0
            pw["equity_curve"] = [
                {"date": "2026-12-10", "equity_usd": 10000.0, "roi_pct": 0.0},
                {"date": "2026-12-11", "equity_usd": 10350.0, "roi_pct": 3.5},
            ]
            (td / "state" / "paper_wallet.json").write_text(json.dumps(pw), encoding="utf-8")

            rw = {
                "mode": "TOKOCRYPTO_READ_ONLY",
                "last_synced_at": "2026-12-11T08:00:00Z",
                "usd_to_idr": 16000.0,
                "usdt_free": 155.0,
                "usdt_locked": 0.0,
                "idr_free": 0.0,
                "idr_locked": 0.0,
                "holdings": [],
                "net_contributed_usd": 150.0,
                "net_contributed_idr": 2400000,
                "nav_units": 155.0 / 105.0,
                "nav_index": 105.0,
                "cashflows": [
                    {"date": "2026-12-10", "type": "AUTO_DEPOSIT", "amount_usd": 100.0, "amount_idr": 1600000},
                    {"date": "2026-12-11", "type": "AUTO_DEPOSIT", "amount_usd": 50.0, "amount_idr": 800000},
                ],
                "equity_curve": [
                    {"date": "2026-12-10", "equity_usd": 100.0, "equity_idr": 1600000, "roi_pct": 0.0},
                    {"date": "2026-12-11", "equity_usd": 155.0, "equity_idr": 2480000, "roi_pct": 5.0},
                ],
            }
            (td / "state" / "real_money_wallet.json").write_text(json.dumps(rw), encoding="utf-8")

            out_html = web_dashboard.generate_web_dashboard(base_dir=td, output_path=td / "reports" / "dashboard.html")
            txt = out_html.read_text(encoding="utf-8")
            # Hero pill & Virtual Daily PnL (+350.00 / +3.50%)
            self.assertIn('id="heroDailyPnl"', txt)
            self.assertIn("+350.00$", txt)
            self.assertIn("+3.50%", txt)
            # Riwayat PNL Harian table & Real-Money cashflow-adjusted Daily PnL (+$5 / +Rp 80,000, NOT +$55)
            self.assertIn("Riwayat PNL Harian", txt)
            self.assertIn("+5.00$", txt)
            self.assertIn("Rp +80,000", txt)
            self.assertIn("+5.00% TWR", txt)
            self.assertNotIn("+55.00$", txt)
            self.assertIn("rm-secret", txt)
            # Audit & hygiene checks across views: single Daily PnL history table, max_slots=6, fallback WR=28.3%, View 6 1500D table
            self.assertEqual(txt.count("Riwayat PNL Harian"), 1)
            self.assertIn("Open Slots</div><div class=\"goal-num mono\">0 / 6</div>", txt)
            self.assertNotIn("None%", txt)
            self.assertNotIn("None bps", txt)
            self.assertIn("28.3% (BT)", txt)
            self.assertIn("1500D Walk-Forward Backtest", txt)
            self.assertIn("ROBUST_PLATEAU", txt)

    def test_v1210_initial_sl_cap_20pct_live_ticket_and_backtest(self):
        import ops_analytics

        # 1. cap_initial_stop_price clamps wide SL (-30%) up to -20% floor, preserves tight SL (-10%)
        self.assertAlmostEqual(ms.cap_initial_stop_price(100.0, 70.0, 20.0), 80.0, places=4)
        self.assertAlmostEqual(ms.cap_initial_stop_price(100.0, 90.0, 20.0), 90.0, places=4)

        # 2. Live Order Ticket clamps TREND_BREAKOUT initial SL to >= 80.0 (-20%) and computes vol-target alloc using 20% dist (2.5/20 = 12.5%)
        tks = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[{"symbol": "SOL", "price": 100.0, "chandelier_stop_price": 68.0}],
            capital_usd=1000.0,
            config=dict(ms.DEFAULT_CONFIG),
        )
        self.assertEqual(len(tks), 1)
        self.assertAlmostEqual(tks[0]["stop_loss_1d_close"], 80.0, places=2)
        self.assertAlmostEqual(tks[0]["base_alloc_pct"], 12.5, places=1)

        # 3. Live auto_register_daily_paper_picks applies 20% initial SL cap on opened TREND_BREAKOUT position
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            (td / "reports").mkdir(parents=True, exist_ok=True)
            orig_base = ms.BASE_DIR
            try:
                ms.BASE_DIR = td
                wl = {"positions": [], "cooldown_days": 5}
                pw = ms.default_paper_wallet()
                cand_sol = {
                    "symbol": "SOL",
                    "price": 100.0,
                    "chandelier_stop_price": 65.0,
                    "atr_14": 10.0,
                    "donchian_breakout_pct": 2.0,
                    "cmf_20d": 0.1,
                    "ar_spread_21d_bps": 40.0,
                    "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
                }
                cnt = ms.auto_register_daily_paper_picks(
                    date(2026, 12, 12),
                    [],
                    wl,
                    pw,
                    {"SOL": cand_sol},
                    {**ms.DEFAULT_CONFIG, "auto_paper_enabled": True},
                    [],
                    trend_candidates=[cand_sol],
                    mom_candidates=[],
                )
            finally:
                ms.BASE_DIR = orig_base
            self.assertEqual(cnt, 1)
            self.assertAlmostEqual(wl["positions"][0]["cut_loss"], 80.0, places=2)

    def test_v1210_real_money_deposit_aware_dynamic_compounding(self):
        import json
        import web_dashboard

        cfg = dict(ms.DEFAULT_CONFIG)
        # 1. Stage 1/2 (<= $500, e.g., Rp 500rb deposit ~$30): keeps 100% equity deployable
        self.assertAlmostEqual(ms.calc_real_money_compounding_base(30.0, 30.0, config=cfg, adaptive_small_cap=True), 30.0, places=2)

        # 2. Stage 3 (> $500): $700 deposited + $200 profit = $900 equity
        #    100% of $700 deposits preserved as principal; only 75% / 50% / 35% of $200 profit compounded
        self.assertAlmostEqual(
            ms.calc_real_money_compounding_base(700.0, 900.0, config=cfg, eq_above_ema=True, btc_above_ema50=True),
            850.0,
            places=2,
        )
        self.assertAlmostEqual(
            ms.calc_real_money_compounding_base(700.0, 900.0, config=cfg, eq_above_ema=True, btc_above_ema50=False),
            800.0,
            places=2,
        )
        self.assertAlmostEqual(
            ms.calc_real_money_compounding_base(700.0, 900.0, config=cfg, eq_above_ema=False, btc_above_ema50=False),
            770.0,
            places=2,
        )

        # 3. Web dashboard passes deposit-aware compounded base into default_capital_usd when equity > $500
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            (td / "state").mkdir(parents=True, exist_ok=True)
            (td / "data").mkdir(parents=True, exist_ok=True)
            (td / "config").mkdir(parents=True, exist_ok=True)
            pw = ms.default_paper_wallet()
            pw["equity_curve"] = [{"date": "2026-12-12", "equity_usd": 10500.0, "roi_pct": 5.0}]
            (td / "state" / "paper_wallet.json").write_text(json.dumps(pw), encoding="utf-8")
            (td / "data" / "latest_scan.json").write_text(
                json.dumps({"macro_status": {"btc_above_ema50": True}}),
                encoding="utf-8",
            )
            (td / "state" / "real_money_wallet.json").write_text(
                json.dumps({
                    "mode": "TOKOCRYPTO_READ_ONLY",
                    "last_synced_at": "2026-12-12T10:00:00Z",
                    "usd_to_idr": 16000.0,
                    "usdt_free": 900.0,
                    "holdings": [],
                    "net_contributed_usd": 700.0,
                    "net_contributed_idr": 11200000,
                }),
                encoding="utf-8",
            )
            out_html = web_dashboard.generate_web_dashboard(base_dir=td, output_path=td / "reports" / "dashboard.html")
            txt = out_html.read_text(encoding="utf-8")
            self.assertIn('"default_capital_usd": 850.0', txt)

    def test_v1210_monthly_returns_and_dca_simulator_widget(self):
        import json
        import web_dashboard

        # 1. Backtest emits monthly_returns with ym, sys_ret, btc_ret, regime
        base_ms = 1704067200000  # 2024-01-01 UTC
        kl = {
            "BTC": [
                {"open_time": base_ms + i * 86400000, "open": 40000 + i * 100, "high": 40500 + i * 100, "low": 39800 + i * 100, "close": 40200 + i * 100, "quote_volume": 1e8}
                for i in range(110)
            ],
            "SOL": [
                {"open_time": base_ms + i * 86400000, "open": 100 + i * 0.6, "high": 102 + i * 0.6, "low": 99 + i * 0.6, "close": 101 + i * 0.6, "quote_volume": 5e7}
                for i in range(110)
            ],
        }
        bt = ms.run_portfolio_walk_forward_backtest(kl, config=dict(ms.DEFAULT_CONFIG))
        m_rets = bt.get("monthly_returns") or []
        self.assertGreaterEqual(len(m_rets), 2)
        self.assertIn("ym", m_rets[0])
        self.assertIn("sys_ret", m_rets[0])
        self.assertIn("btc_ret", m_rets[0])
        self.assertIn("partial", m_rets[0])
        self.assertIn(m_rets[0]["regime"], {"BULL", "NEUTRAL", "BEAR"})

        # 2. Dashboard embeds interactive 1-8Y DCA & Dynamic Compounding Simulator widget + honest Point-A labels
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            (td / "data").mkdir(parents=True, exist_ok=True)
            (td / "data" / "stress_test_latest.json").write_text(
                json.dumps({"monthly_returns_8y": m_rets, "baseline_8y": {"max_drawdown_pct": -30.68}}),
                encoding="utf-8",
            )
            (td / "data" / "portfolio_backtest_latest.json").write_text(
                json.dumps({"net_roi_pct": 513.71, "cpcv_pbo_audit": {"pbo_pct": 73.3, "overfit_verdict": "ROBUST_PLATEAU"}}),
                encoding="utf-8",
            )
            (td / "data" / "latest_scan.json").write_text(
                json.dumps({"macro_status": {"btc_above_ema50": False}}),
                encoding="utf-8",
            )
            out_html = web_dashboard.generate_web_dashboard(base_dir=td, output_path=td / "reports" / "dashboard.html")
            txt = out_html.read_text(encoding="utf-8")
            self.assertIn('id="view-dca"', txt)
            self.assertIn('id="dcaMonthlyIdr"', txt)
            self.assertIn('id="dcaCompMode"', txt)
            self.assertIn('id="dcaSimCanvas"', txt)
            self.assertIn("runDcaSimulation", txt)
            self.assertIn('"dca_monthly_8y"', txt)
            self.assertNotIn("Zero-Overfit Verified", txt)
            self.assertNotIn("Lift 5.2", txt)
            self.assertIn("ROBUST_PLATEAU · PBO 73.3%", txt)
            self.assertIn("8Y Baseline MaxDD: -30.7%", txt)
            self.assertIn("50% Neutral", txt)

    def test_v1210_indonesia_tokocrypto_only_universe_and_backtest_exclusion(self):
        import discover_candidates as dc

        # 1. UNIVERSE excludes ZEC and defaults tokocrypto_only_universe=True
        self.assertTrue(ms.DEFAULT_CONFIG["tokocrypto_only_universe"])
        self.assertIn("ZEC", ms.DEFAULT_CONFIG["tokocrypto_excluded_symbols"])
        self.assertNotIn("ZEC", {u["symbol"] for u in ms.UNIVERSE})

        # 2. Portfolio backtest automatically excludes ZEC even if klines contain ZEC
        base_ms = 1704067200000
        kl = {
            "BTC": [{"open_time": base_ms + i * 86400000, "open": 40000 + i * 80, "high": 40400 + i * 80, "low": 39800 + i * 80, "close": 40100 + i * 80, "quote_volume": 1e8} for i in range(95)],
            "SOL": [{"open_time": base_ms + i * 86400000, "open": 100 + i * 0.5, "high": 102 + i * 0.5, "low": 99 + i * 0.5, "close": 101 + i * 0.5, "quote_volume": 5e7} for i in range(95)],
            "ZEC": [{"open_time": base_ms + i * 86400000, "open": 30 + i * 2.0, "high": 33 + i * 2.0, "low": 29 + i * 2.0, "close": 32 + i * 2.0, "quote_volume": 5e7} for i in range(95)],
        }
        bt = ms.run_portfolio_walk_forward_backtest(kl, config=dict(ms.DEFAULT_CONFIG))
        top_syms = {c["symbol"] for c in (bt.get("top_contributors") or [])}
        self.assertNotIn("ZEC", top_syms)
        self.assertEqual(bt["assets_tested"], 1)  # Only SOL (BTC benchmark, ZEC excluded)

        # 3. Monthly discovery blocks non-Tokocrypto coin from entering UNIVERSE
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            res = dc.apply_auto_universe_update(
                current_universe=[{"symbol": "BTC", "coingecko_id": "bitcoin", "benchmark": True}],
                evaluated_candidates=[
                    {"symbol": "XMR", "name": "Monero", "coingecko_id": "monero", "binance_symbol": "XMRUSDT", "market_cap_rank": 20, "history_bars_1d": 500, "discovery_score": 85.0, "bt_expectancy_pct": 5.0},
                    {"symbol": "SOL", "name": "Solana", "coingecko_id": "solana", "binance_symbol": "SOLUSDT", "market_cap_rank": 6, "history_bars_1d": 500, "discovery_score": 85.0, "bt_expectancy_pct": 5.0},
                ],
                top125_coins=[],
                config={"tokocrypto_only_universe": True, "auto_update_universe_enabled": True, "auto_universe_min_score": 65.0},
                tokocrypto_supported={"BTC", "SOL"},
                registry_path=td / "universe_registry.json",
                dry_run=True,
            )
            added_syms = {a["symbol"] for a in (res.get("added") or [])}
            self.assertIn("SOL", added_syms)
            self.assertNotIn("XMR", added_syms)

    def test_macro_capitulation_sniper_and_dashboard_integration(self) -> None:
        """v12.11.0: #6A Macro Capitulation Sniper triggers on BTC <= -55% ATH & < EMA200, standby otherwise."""
        base_ms = 1700000000000
        # 250 bars peaking at 100,000 then crashing to 40,000 (-60% from ATH, well below EMA200)
        crash_kl = []
        for i in range(250):
            px = 100000.0 if i < 200 else max(40000.0, 100000.0 - (i - 199) * 1500.0)
            crash_kl.append({"open_time": base_ms + i * 86400000, "open": px, "high": px * 1.01, "low": px * 0.99, "close": px})
        st_trig = ms.evaluate_macro_capitulation_sniper(crash_kl, config=dict(ms.DEFAULT_CONFIG), btc_above_ema50=False)
        self.assertTrue(st_trig["triggered"])
        self.assertEqual(st_trig["status"], "TRIGGERED")
        self.assertLessEqual(st_trig["btc_dd_from_ath_pct"], -55.0)
        self.assertTrue(st_trig["btc_below_ema200"])

        # Bull market near ATH -> STANDBY_BULL
        bull_kl = [
            {"open_time": base_ms + i * 86400000, "open": 50000 + i * 200.0, "high": 50500 + i * 200.0, "low": 49500 + i * 200.0, "close": 50200 + i * 200.0}
            for i in range(250)
        ]
        st_bull = ms.evaluate_macro_capitulation_sniper(bull_kl, config=dict(ms.DEFAULT_CONFIG), btc_above_ema50=True)
        self.assertFalse(st_bull["triggered"])
        self.assertEqual(st_bull["status"], "STANDBY_BULL")
        self.assertIn("BULL REGIME", st_bull["dca_cash_guidance"])

    def test_v12120_b5_anti_climax_cooldown_and_cap_no_overlap(self) -> None:
        """v12.12.0 B5: enforce maxBO <= 20%, cap_sniper_no_overlap, and cooldown = 1d in live & backtest."""
        self.assertEqual(ms.DEFAULT_CONFIG["trend_exit_cooldown_days"], 1)
        self.assertAlmostEqual(ms.DEFAULT_CONFIG["trend_max_breakout_pct"], 20.0, places=2)
        self.assertTrue(ms.DEFAULT_CONFIG["cap_sniper_no_overlap"])

        base_asset = {
            "symbol": "SOL",
            "price": 125.0,
            "donchian_breakout_bull": True,
            "donchian_breakout_pct": 24.5,  # > 20% anti-climax
            "kaufman_er_20": 0.40,
            "chandelier_stop_price": 105.0,
        }
        res_climax = ms.evaluate_trend_breakout_eligibility(base_asset, {}, config=dict(ms.DEFAULT_CONFIG))
        self.assertFalse(res_climax["trend_eligible"])
        self.assertTrue(any("Anti-Climax" in r for r in res_climax["trend_reject_reasons"]))

        ok_asset = {**base_asset, "donchian_breakout_pct": 12.0}
        res_ok = ms.evaluate_trend_breakout_eligibility(ok_asset, {}, config=dict(ms.DEFAULT_CONFIG))
        self.assertTrue(res_ok["trend_eligible"])

        ov_asset = {**ok_asset, "symbol": "BTC", "cap_sniper_overlap_blocked": True}
        res_ov = ms.evaluate_trend_breakout_eligibility(ov_asset, {}, config=dict(ms.DEFAULT_CONFIG))
        self.assertFalse(res_ov["trend_eligible"])
        self.assertTrue(any("Cap Sniper No-Overlap" in r for r in res_ov["trend_reject_reasons"]))

    def test_v12130_r6_donchian_16d_and_cap_sniper_btc_only(self) -> None:
        """v12.13.0 R6: Donchian 16D default + Cap Sniper 100% BTC Spot (ETH freed for Trend-Breakout)."""
        self.assertEqual(ms.DEFAULT_CONFIG["trend_donchian_days"], 16)
        self.assertEqual(ms.DEFAULT_CONFIG["cap_sniper_targets"], ["BTC"])

        base_ms = 1700000000000
        crash_kl = [
            {"open_time": base_ms + i * 86400000, "open": (100000.0 if i < 200 else max(40000.0, 100000.0 - (i - 199) * 1500.0)),
             "high": (101000.0 if i < 200 else max(40400.0, 101000.0 - (i - 199) * 1500.0)),
             "low": (99000.0 if i < 200 else max(39600.0, 99000.0 - (i - 199) * 1500.0)),
             "close": (100000.0 if i < 200 else max(40000.0, 100000.0 - (i - 199) * 1500.0))}
            for i in range(250)
        ]
        st = ms.evaluate_macro_capitulation_sniper(crash_kl, config=dict(ms.DEFAULT_CONFIG), btc_above_ema50=False)
        self.assertTrue(st["triggered"])
        self.assertEqual(st["targets"], ["BTC"])
        self.assertIn("100% BTC Spot", st["action_label"])

    def test_v12131_cap_sniper_live_auto_paper_free_cash_and_held_guard(self):
        import ops_analytics

        cap_trig = {
            "enabled": True,
            "triggered": True,
            "btc_price": 48000.0,
            "btc_dd_from_ath_pct": -62.0,
            "alloc_pct": 20.0,
            "tranches": 3,
            "spacing_days": 30,
            "targets": ["BTC"],
        }
        # 1. Real-Money Order Ticket emits CAP_SNIPER BTC/IDR + respects free cash cap & ALREADY_HELD guard
        tks = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[{"symbol": "SOL", "price": 100.0, "chandelier_stop_price": 85.0}],
            capital_usd=1000.0,
            usd_to_idr=16000.0,
            config=dict(ms.DEFAULT_CONFIG),
            supported_idr_symbols={"BTC", "SOL"},
            cap_sniper=cap_trig,
            available_cash_usd=50.0,
            held_symbols={"SOL"},
        )
        by_sym = {t["symbol"]: t for t in tks}
        self.assertEqual(by_sym["SOL"]["tokocrypto_status"], "ALREADY_HELD")
        self.assertEqual(by_sym["SOL"]["buy_now_usd"], 0.0)
        self.assertEqual(by_sym["BTC"]["sleeve"], "CAP_SNIPER")
        self.assertEqual(by_sym["BTC"]["recommended_pair"], "BTC/IDR")
        self.assertAlmostEqual(by_sym["BTC"]["buy_now_usd"], 50.0, places=2)
        self.assertIn("Dibatasi kas bebas", by_sym["BTC"]["tokocrypto_note"])

        # 2. Virtual $10K auto_register_cap_sniper_paper_pick opens Tranche 1/3 and respects 30d spacing
        wl = {"positions": []}
        pw = {"initial_balance_usd": 10000.0, "cash_balance_usd": 9000.0, "trades": [], "equity_curve": []}
        alerts = []
        n1 = ms.auto_register_cap_sniper_paper_pick(
            date(2026, 12, 14), cap_trig, wl, pw, {"BTC": {"price": 48000.0}}, dict(ms.DEFAULT_CONFIG), alerts
        )
        self.assertEqual(n1, 1)
        self.assertEqual(wl["positions"][0]["strategy_sleeve"], "CAP_SNIPER")
        self.assertEqual(wl["positions"][0]["cap_tranches_filled"], 1)
        # Same day or < 30 days later must NOT add Tranche 2
        n2_early = ms.auto_register_cap_sniper_paper_pick(
            date(2026, 12, 20), cap_trig, wl, pw, {"BTC": {"price": 47000.0}}, dict(ms.DEFAULT_CONFIG), alerts
        )
        self.assertEqual(n2_early, 0)
        # 31 days later adds Tranche 2/3 cleanly
        n2_ok = ms.auto_register_cap_sniper_paper_pick(
            date(2027, 1, 15), cap_trig, wl, pw, {"BTC": {"price": 46000.0}}, dict(ms.DEFAULT_CONFIG), alerts
        )
        self.assertEqual(n2_ok, 1)
        self.assertEqual(wl["positions"][0]["cap_tranches_filled"], 2)

    def test_v12131_bug_bounty_five_fixes(self):
        """Regression test for the 5 v12.13.1 bug bounty fixes:
        1. _resolve_telegram_credentials reads flat notifications keys (not dead nested .telegram).
        2. CAP_SNIPER profitable exit via Macro Trail logs TP2_HIT / SELL_CAP_SNIPER_TRAIL (not STOPPED_OUT).
        3. No klines_bt_map typo left in market_scanner.py.
        4. Real-money order ticket _extract_trend applies GK ISR (0.80x) & EqEMA20 (0.65x) haircuts.
        5. discover_candidates.run_trend_breakout_asset_backtest enforces max_breakout_pct, max_initial_sl_pct, cooldown_days, and dynamic bt_engine.
        """
        import ops_analytics
        import discover_candidates as dc

        # 1. Flat Telegram config resolution (and legacy nested fallback)
        en_f, tok_f, cid_f = ms._resolve_telegram_credentials(
            {"notifications": {"enabled": True, "telegram_bot_token": "tok_flat", "telegram_chat_id": "cid_flat"}}
        )
        self.assertTrue(en_f)
        self.assertEqual(tok_f, "tok_flat")
        self.assertEqual(cid_f, "cid_flat")
        en_l, tok_l, cid_l = ms._resolve_telegram_credentials(
            {"notifications": {"telegram": {"enabled": True, "bot_token": "tok_leg", "chat_id": "cid_leg"}}}
        )
        self.assertTrue(en_l)
        self.assertEqual(tok_l, "tok_leg")
        self.assertEqual(cid_l, "cid_leg")

        # 2. CAP_SNIPER profitable Macro Trail exit -> TP2_HIT & SELL_CAP_SNIPER_TRAIL
        wl_cap = {
            "positions": [
                {
                    "id": "2026-12-14-BTC-CAP",
                    "symbol": "BTC",
                    "strategy_sleeve": "CAP_SNIPER",
                    "status": "ACTIVE_DCA",
                    "date_added": "2026-12-14",
                    "sim_initialized": True,
                    "avg_entry_price": 47000.0,
                    "reference_spot_price": 47000.0,
                    "remaining_qty": 0.01,
                    "cost_basis_remaining_usd": 470.0,
                    "cut_loss": 68000.0,
                    "highest_price_since_entry": 85000.0,
                    "cap_macro_trail_active": True,
                    "tranches": [{"id": "T1", "status": "FILLED", "price": 47000.0, "qty": 0.01, "usd": 470.0}],
                }
            ]
        }
        pw_cap = {
            "initial_balance_usd": 10000.0,
            "cash_balance_usd": 9530.0,
            "trades": [],
            "equity_curve": [],
            "trailing_profit_exits_count": 0,
            "stopped_out_count": 0,
        }
        assets_cap = {
            "BTC": {
                "symbol": "BTC",
                "price": 67000.0,
                "closed_1d_close": 67000.0,
                "ema200_1d": 60000.0,
                "atr_14": 2000.0,
            }
        }
        _, alerts_cap, *_ = ms.evaluate_portfolio(
            date(2027, 6, 1), wl_cap, assets_cap, pw_cap, dict(ms.DEFAULT_CONFIG)
        )
        self.assertEqual(wl_cap["positions"][0]["status"], "TP2_HIT")
        self.assertEqual(wl_cap["positions"][0].get("runner_status"), "CLOSED_CAP_SNIPER_PROFIT")
        self.assertEqual(pw_cap["trailing_profit_exits_count"], 1)
        self.assertEqual(pw_cap["stopped_out_count"], 0)
        self.assertEqual(pw_cap["trade_history"][-1]["action"], "SELL_CAP_SNIPER_TRAIL")
        self.assertTrue(any("CAP SNIPER PROFIT EXIT" in a for a in alerts_cap))

        # 3. Typo klines_bt_map completely removed from market_scanner.py
        src_ms = Path(ms.__file__).read_text(encoding="utf-8")
        self.assertNotIn("klines_bt_map", src_ms)

        # 4. Real-money Order Ticket applies GK ISR (0.80x) & EqEMA20 (0.65x) haircuts
        base_cand = {
            "symbol": "ETH",
            "price": 3000.0,
            "chandelier_stop_price": 2700.0,  # 10% SL dist -> 2.5 / 10 * 100 = 25.0% raw alloc
            "composite_score": 80.0,
        }
        stressed_cand = dict(base_cand, gk_stress_haircut_applied=True, circuit_breaker_applied=True)
        tk_base = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[base_cand],
            mom_candidates=[],
            dip_candidates=[],
            capital_usd=1000.0,
            config=dict(ms.DEFAULT_CONFIG),
        )
        tk_stress = ops_analytics.build_real_money_order_tickets(
            trend_candidates=[stressed_cand],
            mom_candidates=[],
            dip_candidates=[],
            capital_usd=1000.0,
            config=dict(ms.DEFAULT_CONFIG),
        )
        self.assertEqual(tk_base[0]["alloc_pct"], 25.0)
        # 25.0 * 0.80 * 0.65 = 13.0%
        self.assertEqual(tk_stress[0]["alloc_pct"], 13.0)

        # 5. discover_candidates single-asset backtest supports dynamic label & Anti-Climax max_breakout_pct
        n_dc = 120
        opens_dc = [100.0] * n_dc
        highs_dc = [101.0] * n_dc
        lows_dc = [99.0] * n_dc
        closes_dc = [100.0] * n_dc
        # Single huge +35% climax breakout bar at t=50 then crash at t=60
        for t_i in range(50, 60):
            opens_dc[t_i] = 135.0
            highs_dc[t_i] = 138.0
            lows_dc[t_i] = 134.0
            closes_dc[t_i] = 136.0
        for t_i in range(60, n_dc):
            opens_dc[t_i] = 90.0
            highs_dc[t_i] = 92.0
            lows_dc[t_i] = 88.0
            closes_dc[t_i] = 90.0
        bt_blocked = dc.run_trend_breakout_asset_backtest(
            highs_dc, lows_dc, closes_dc, opens=opens_dc, max_breakout_pct=20.0, min_er20=0.0
        )
        bt_unblocked = dc.run_trend_breakout_asset_backtest(
            highs_dc, lows_dc, closes_dc, opens=opens_dc, max_breakout_pct=0.0, min_er20=0.0, donchian_days=20
        )
        self.assertEqual(bt_blocked["bt_engine"], "TREND_BREAKOUT_DONCHIAN16_CH3.5")
        self.assertEqual(bt_unblocked["bt_engine"], "TREND_BREAKOUT_DONCHIAN20_CH3.5")
        self.assertEqual(bt_blocked["bt_signals"], 0)
        self.assertGreaterEqual(bt_unblocked["bt_signals"], 1)

    def test_v12131_bug_bounty_round2_five_fixes(self):
        """Regression test for Round-2 bug bounty fixes:
        1. Order Ticket free-cash guard decrements remaining cash across multiple tickets.
        2. telegram_visuals uses EMA20 (not 2/31), Slot/6 (not /8), and handles macro_cap_sniper trigger.
        3. web_dashboard reads current_heat_pct (not nonexistent active_heat_pct) + CAP_SNIPER fallback.
        4. monitor_positions _fetch_mini includes high10_prev for 3H Winner Pyramiding.
        5. CPCV/PBO grid centers on active Don16_Ch3.5.
        """
        import ops_analytics
        import telegram_visuals as tv
        import web_dashboard as wd

        # 1. Multi-ticket free-cash guard never overspends available_cash_usd
        cands = [
            {"symbol": "ETH", "price": 3000.0, "chandelier_stop_price": 2700.0, "composite_score": 85.0},
            {"symbol": "SOL", "price": 150.0, "chandelier_stop_price": 135.0, "composite_score": 80.0},
        ]
        tks = ops_analytics.build_real_money_order_tickets(
            trend_candidates=cands,
            capital_usd=100.0,
            available_cash_usd=20.0,
            usd_to_idr=18000.0,
            config=dict(ms.DEFAULT_CONFIG),
            supported_idr_symbols={"ETH", "SOL"},
        )
        self.assertEqual(len(tks), 2)
        total_rec = sum(float(t["buy_now_usd"]) for t in tks)
        self.assertLessEqual(total_rec, 20.0 + 1e-6)
        self.assertEqual(tks[1]["tokocrypto_status"], "BELOW_MIN_IDR")
        self.assertEqual(tks[1]["buy_now_usd"], 0.0)

        # 2. telegram_visuals EMA20 + Slot/6 + Cap Sniper trigger support
        src_tv = Path(tv.__file__).read_text(encoding="utf-8")
        self.assertNotIn("2.0 / 31.0", src_tv)
        self.assertNotIn("EqCurve EMA30", src_tv)
        self.assertNotIn("Slot {len(active_pos)}/8", src_tv)
        png = tv.render_dashboard_png(
            now_str="2026-12-14T08:00:00+07:00",
            version=ms.SCANNER_VERSION,
            macro_status={"regime": "EXTREME_RISK_OFF"},
            stand_aside_info={"active": True, "reason": "Bear"},
            paper_summary={"initial_balance_usd": 10000.0, "total_equity_usd": 9900.0, "cash_balance_usd": 9400.0},
            macro_cap_sniper={"triggered": True, "targets": ["BTC"]},
            ema_span=20,
            max_slots=6,
        )
        if tv.PIL_AVAILABLE:
            self.assertIsInstance(png, bytes)
            self.assertGreater(len(png), 1000)

        # 3. web_dashboard reads current_heat_pct + CAP_SNIPER fallback
        src_wd = Path(wd.__file__).read_text(encoding="utf-8")
        self.assertIn('heat_info["current_heat_pct"]', src_wd)
        self.assertIn('slv_h == "CAP_SNIPER"', src_wd)

        # 4 & 5. market_scanner _fetch_mini includes high10_prev & CPCV grid includes Don16_Ch3.5
        src_ms = Path(ms.__file__).read_text(encoding="utf-8")
        self.assertIn('"high10_prev": dc_info.get("high10_prev")', src_ms)
        self.assertIn('("Don16_Ch3.5", 16, 3.5)', src_ms)

    def test_v12131_bug_bounty_round3_three_fixes(self):
        """Regression test for Round-3 bug bounty fixes:
        1. web_dashboard JS renderTickets tracks remCash across tickets and suppresses copy button below min.
        2. _record_trade_post_mortem classifies SELL_CHANDELIER_TRAILING & SELL_CAP_SNIPER_TRAIL as wins (not TIME_STOP_ROTATION).
        3. discover_candidates enforces tokocrypto_excluded_symbols even when tokocrypto_supported is provided.
        """
        import discover_candidates as dc
        import web_dashboard as wd

        # 1. JS renderTickets remCash & belowMinClamped guard
        src_wd = Path(wd.__file__).read_text(encoding="utf-8")
        self.assertIn("let remCash =", src_wd)
        self.assertIn("remCash = Math.max(0.0, remCash - buyUsd)", src_wd)
        self.assertIn("buyUsd > 0 && !belowMinClamped", src_wd)

        # 2. _record_trade_post_mortem outcome labels
        pos_ch = {"id": "p1", "symbol": "SOL", "date_added": "2026-01-01", "avg_entry_price": 100.0, "realized_pnl_usd": 250.0}
        ms._record_trade_post_mortem(date(2026, 2, 1), pos_ch, "SELL_CHANDELIER_TRAILING", 150.0, 250.0)
        self.assertEqual(pos_ch["post_mortem"]["outcome_vs_expectation"], "CHANDELIER_PROFIT_WIN")

        pos_cap = {"id": "p2", "symbol": "BTC", "date_added": "2026-12-14", "avg_entry_price": 47000.0, "realized_pnl_usd": 300.0}
        ms._record_trade_post_mortem(date(2027, 6, 1), pos_cap, "SELL_CAP_SNIPER_TRAIL", 70000.0, 300.0)
        self.assertEqual(pos_cap["post_mortem"]["outcome_vs_expectation"], "CAP_SNIPER_PROFIT_WIN")

        # 3. discover_candidates respects tokocrypto_excluded_symbols even when symbol is in tokocrypto_supported
        src_dc = Path(dc.__file__).read_text(encoding="utf-8")
        self.assertIn('excluded_tko = {str(s).upper() for s in (cfg.get("tokocrypto_excluded_symbols") or ["ZEC"])}', src_dc)
        self.assertIn("(sym not in excluded_tko)", src_dc)

    def test_v12131_mobile_dashboard_and_routine_fixes(self):
        """Regression test for v12.13.1 mobile interactive dashboard & routine audit fixes:
        1. SCANNER_VERSION and DEFAULT_CONFIG['version'] synced to '12.13.1'.
        2. market_scanner post_heat sync updates trend_heat_pct, dip_heat_pct, dip_remaining_heat_pct, dip_heat_capped.
        3. web_dashboard includes interactive mobile header/bottom dock, touch chart handlers,
           scoped #view-overview .tf-btn range selector, and adp.isReady copy-button guard.
        """
        import web_dashboard as wd

        self.assertEqual(ms.SCANNER_VERSION, "12.13.1")
        self.assertEqual(ms.DEFAULT_CONFIG["version"], "12.13.1")

        src_ms = Path(ms.__file__).read_text(encoding="utf-8")
        for key in ("trend_heat_pct", "dip_heat_pct", "dip_remaining_heat_pct", "dip_heat_capped"):
            self.assertIn(f'portfolio_heat["{key}"] = post_heat["{key}"]', src_ms)

        src_wd = Path(wd.__file__).read_text(encoding="utf-8")
        for token in (
            "viewport-fit=cover",
            'class="mobile-header"',
            'class="mobile-nav"',
            'id="mobileMaskBtn"',
            "c.ontouchstart",
            "c.ontouchmove",
            "#view-overview .tf-btn",
            "adp.isReady && buyUsd > 0 && !belowMinClamped",
        ):
            self.assertIn(token, src_wd)

    def test_sprint1_pwa_lan_server_qr_war_chest_and_mobile_exec_cards(self):
        """Regression test for Sprint 1 features:
        1. Pure-Python ISO/IEC 18004 QR encoder (format bits 0x77C4, V1-V4 sizing, SVG & ASCII).
        2. dashboard_server HTTP routes whitelist (/manifest.webmanifest, /sw.js, /icon.svg, /api/status, /api/qr, 404 on secrets).
        3. ops_analytics.compute_dca_war_chest_status monthly deposit tracking, streak, and regime modes.
        4. web_dashboard PWA manifest, QR modal, War-Chest card, and Mobile Order Execution Cards + checklist.
        """
        import http.client
        import json
        import threading
        from http.server import ThreadingHTTPServer

        import dashboard_server as ds
        import ops_analytics as oa
        import web_dashboard as wd

        # 1. QR ISO/IEC 18004 format bits & matrix sizing
        self.assertEqual(ds._qr_format_bits(0), 0x77C4)
        self.assertEqual(len(ds.generate_qr_matrix("http://1.2.3.4/")), 21)       # V1
        self.assertEqual(len(ds.generate_qr_matrix("http://192.168.1.141:8787/")), 25)  # V2
        svg = ds.qr_to_svg("http://192.168.1.141:8787/")
        self.assertIn("<svg ", svg)
        self.assertIn("<rect ", svg)
        ascii_qr = ds.qr_to_ascii("http://192.168.1.141:8787/")
        self.assertGreater(len(ascii_qr.splitlines()), 10)

        # 2. War-Chest & DCA Discipline tracker
        rw_sample = {
            "usd_to_idr": 18000.0,
            "usdt_free": 10.0,
            "idr_free": 500000.0,
            "cashflows": [
                {"date": "2026-10-05", "type": "DEPOSIT", "amount_idr": 1000000},
                {"date": "2026-11-03", "type": "DEPOSIT", "amount_idr": 1000000},
                {"date": "2026-12-02", "type": "DEPOSIT", "amount_idr": 600000},
            ],
        }
        wc_bear = oa.compute_dca_war_chest_status(
            rw_sample,
            {"macro_status": {"btc_above_ema50": False, "regime": "RISK_OFF"}},
            {"dca_monthly_target_idr": 1000000},
            today=date(2026, 12, 25),
        )
        self.assertEqual(wc_bear["mode"], "PARK_WAR_CHEST")
        self.assertEqual(wc_bear["deposited_this_month_idr"], 600000)
        self.assertEqual(wc_bear["remaining_this_month_idr"], 400000)
        self.assertEqual(wc_bear["streak_months"], 3)
        self.assertEqual(wc_bear["war_chest_idr"], 680000)

        wc_bull = oa.compute_dca_war_chest_status(
            rw_sample,
            {"macro_status": {"btc_above_ema50": True, "regime": "EXPANSION"}},
            today=date(2026, 12, 25),
        )
        self.assertEqual(wc_bull["mode"], "DEPLOY_BULL")

        wc_cap = oa.compute_dca_war_chest_status(
            rw_sample,
            {"macro_status": {"btc_above_ema50": False}, "macro_capitulation_sniper": {"triggered": True}},
            today=date(2026, 12, 25),
        )
        self.assertEqual(wc_cap["mode"], "DEPLOY_CAP_SNIPER")

        # 3. Live ephemeral HTTP server route whitelist + security 404 check
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            (tmp_p / "reports").mkdir(parents=True, exist_ok=True)
            (tmp_p / "config").mkdir(parents=True, exist_ok=True)
            (tmp_p / "config" / "scanner_config.json").write_text('{"api_secret":"TOPSECRET"}', encoding="utf-8")
            wd.generate_web_dashboard(base_dir=tmp_p, output_path=tmp_p / "reports" / "dashboard.html")

            handler_cls = ds.make_handler_class(tmp_p, "192.168.1.99", 0)
            srv = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
            port = srv.server_address[1]
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
                conn.request("GET", "/")
                r_home = conn.getresponse()
                body_home = r_home.read().decode("utf-8")
                self.assertEqual(r_home.status, 200)
                self.assertIn('id="warChestCard"', body_home)
                self.assertIn('id="mobileQrModal"', body_home)
                self.assertIn("exec-chk-box", body_home)
                self.assertIn("/manifest.webmanifest", body_home)

                conn.request("GET", "/manifest.webmanifest")
                r_man = conn.getresponse()
                man = json.loads(r_man.read().decode("utf-8"))
                self.assertEqual(r_man.status, 200)
                self.assertEqual(man["display"], "standalone")

                conn.request("GET", "/sw.js")
                r_sw = conn.getresponse()
                self.assertEqual(r_sw.status, 200)
                self.assertIn("serviceWorker" if False else "CACHE_NAME", r_sw.read().decode("utf-8"))

                conn.request("GET", "/api/qr")
                r_qr = conn.getresponse()
                qr_j = json.loads(r_qr.read().decode("utf-8"))
                self.assertEqual(r_qr.status, 200)
                self.assertIn("<svg ", qr_j["qr_svg"])

                conn.request("GET", "/api/status")
                r_st = conn.getresponse()
                st_j = json.loads(r_st.read().decode("utf-8"))
                self.assertEqual(r_st.status, 200)
                self.assertTrue(st_j["server_mode"])

                # Security: arbitrary/config paths MUST return 404
                for forbidden in ("/config/scanner_config.json", "/../config/scanner_config.json", "/state/real_money_wallet.json"):
                    conn.request("GET", forbidden)
                    r_f = conn.getresponse()
                    r_f.read()
                    self.assertEqual(r_f.status, 404, f"Forbidden path {forbidden} was not blocked!")
                conn.close()
            finally:
                srv.shutdown()
                srv.server_close()

    def test_sprint2_tearsheet_heatmap_pmk50_tax_and_whatif_sim(self):
        """Regression test for Sprint 2 features:
        1. ops_analytics.compute_portfolio_analytics_tearsheet (monthly live & 8Y, coin/sleeve attribution, MC corridor).
        2. ops_analytics.build_pmk50_tax_report (PMK 50/2025 0.21% PPh 22 Final, year filter, UTF-8 BOM CSV & MD).
        3. dashboard_server /api/tax-csv endpoint & web_dashboard Sprint 2 interactive UI widgets.
        """
        import http.client
        import threading
        from http.server import ThreadingHTTPServer

        import dashboard_server as ds
        import ops_analytics as oa
        import web_dashboard as wd

        # 1. Tearsheet analytics
        pw = {
            "initial_balance_usd": 10000.0,
            "equity_curve": [
                {"date": "2026-11-01", "equity_usd": 10000.0},
                {"date": "2026-11-30", "equity_usd": 10500.0},
                {"date": "2026-12-15", "equity_usd": 10290.0},
            ],
            "trade_history": [
                {"trade_id": "p1:BUY", "date": "2026-11-02", "symbol": "SOL", "action": "BUY_TREND_BREAKOUT", "fee_usd": 1.0},
                {"trade_id": "p1:SELL", "date": "2026-11-20", "symbol": "SOL", "action": "SELL_CHANDELIER_TRAILING", "pnl_usd": 500.0, "fee_usd": 1.2},
                {"trade_id": "p2:SELL", "date": "2026-12-10", "symbol": "AVAX", "action": "SELL_SL_1D_CLOSE", "pnl_usd": -210.0, "fee_usd": 0.8},
            ],
        }
        wl = {
            "positions": [
                {
                    "id": "p3",
                    "symbol": "BTC",
                    "status": "PAPER_TRACKED",
                    "strategy_sleeve": "CAP_SNIPER",
                    "remaining_qty": 0.02,
                    "cost_basis_remaining_usd": 1000.0,
                    "avg_entry_price": 50000.0,
                }
            ]
        }
        stress = {
            "monthly_returns_8y": [{"ym": "2026-11", "sys_ret": 0.045, "btc_ret": -0.10, "regime": "BEAR"}],
            "monte_carlo_1000x": {"max_dd_p95_best_pct": -29.0, "max_dd_median_pct": -40.6, "max_dd_p5_worst_pct": -57.0, "prob_profit_pct": 100.0},
        }
        ts = oa.compute_portfolio_analytics_tearsheet(pw, wl, live_prices={"BTC": 55000.0}, stress_summary=stress)
        self.assertEqual(len(ts["monthly_live"]), 2)
        self.assertAlmostEqual(ts["monthly_live"][0]["ret_pct"], 5.0, places=2)
        self.assertAlmostEqual(ts["monthly_live"][1]["ret_pct"], -2.0, places=2)
        self.assertEqual(ts["monthly_8y"][0]["ret_pct"], 4.5)
        self.assertEqual(ts["coin_attribution"][0]["symbol"], "SOL")
        self.assertEqual(ts["coin_attribution"][0]["total_pnl_usd"], 500.0)
        btc_row = [r for r in ts["coin_attribution"] if r["symbol"] == "BTC"][0]
        self.assertAlmostEqual(btc_row["floating_pnl_usd"], 100.0, places=2)
        self.assertEqual(ts["mc_corridor"]["status"], "OPTIMAL_BAND")

        # 2. PMK 50/2025 Tax Report
        rw = {
            "usd_to_idr": 18000.0,
            "synced_fills": [
                {"order_id": "101", "date": "2026-06-10", "symbol": "BTC", "pair": "BTC_IDR", "quote_asset": "IDR", "side": "BUY", "qty": 0.001, "price": 50000.0, "quote_amount": 900000.0, "actual_total_fee_idr": 900.0},
                {"order_id": "102", "date": "2026-07-15", "symbol": "BTC", "pair": "BTC_IDR", "quote_asset": "IDR", "side": "SELL", "qty": 0.001, "price": 55000.0, "quote_amount": 1000000.0, "actual_total_fee_idr": 1000.0},
                {"order_id": "103", "date": "2025-11-20", "symbol": "ETH", "pair": "ETH_IDR", "quote_asset": "IDR", "side": "SELL", "qty": 0.01, "price": 3000.0, "quote_amount": 500000.0, "actual_tax_amount": 1050.0, "actual_total_fee_idr": 500.0},
            ],
            "manual_fills": [],
        }
        rep_all = oa.build_pmk50_tax_report(rw)
        self.assertEqual(rep_all["available_years"], ["2026", "2025"])
        self.assertEqual(rep_all["fills_count"], 3)
        self.assertAlmostEqual(rep_all["total_pph22_idr"], 2100.0 + 1050.0, places=2)
        self.assertTrue(rep_all["csv_text"].startswith("\ufeffTanggal,Order_ID"))
        self.assertIn("PMK 50/2025", rep_all["markdown_text"])

        rep_2026 = oa.build_pmk50_tax_report(rw, year="2026")
        self.assertEqual(rep_2026["fills_count"], 2)
        self.assertAlmostEqual(rep_2026["total_pph22_idr"], 2100.0, places=2)

        # 3. Live /api/tax-csv endpoint + web_dashboard Sprint 2 HTML widgets
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            (tmp_p / "state").mkdir(parents=True, exist_ok=True)
            (tmp_p / "state" / "real_money_wallet.json").write_text(
                __import__("json").dumps(rw), encoding="utf-8"
            )
            out_html = wd.generate_web_dashboard(base_dir=tmp_p, output_path=tmp_p / "reports" / "dashboard.html")
            html_txt = out_html.read_text(encoding="utf-8")
            for tok in ('id="whatIfCard"', 'id="heatmapCard"', 'id="attributionCard"', 'id="taxExportCard"', "downloadTaxCsv", "downloadTaxMd", "renderWhatIfSim"):
                self.assertIn(tok, html_txt)

            handler_cls = ds.make_handler_class(tmp_p, "192.168.1.99", 0)
            srv = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
            port = srv.server_address[1]
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
                conn.request("GET", "/api/tax-csv?year=2026")
                r_csv = conn.getresponse()
                body_csv = r_csv.read().decode("utf-8")
                self.assertEqual(r_csv.status, 200)
                self.assertIn("text/csv", r_csv.getheader("Content-Type") or "")
                self.assertIn("2026-07-15", body_csv)
                self.assertNotIn("2025-11-20", body_csv)
                conn.close()
            finally:
                srv.shutdown()
                srv.server_close()

    def test_sprint3_watchdog_and_readonly_telegram_bot(self):
        """Regression test for Sprint 3 (#7 Cron Health Watchdog & #8 Read-Only Telegram Command Bot):
        1. record_system_heartbeat + evaluate_cron_health_watchdog detects HEALTHY, DAILY_SCAN_STALE,
           TOKOCRYPTO_API_ERROR (>=2 consecutive errors), and enforces alert cooldown anti-spam.
        2. telegram_bot.dispatch_command renders /help, /status, /radar, /dca, /health, /tax, /chart offline.
        3. telegram_bot strictly enforces owner chat_id whitelist (read-only security) & market_scanner supports --check-health.
        """
        from datetime import datetime, timedelta, timezone
        import json

        import ops_analytics as oa
        import telegram_bot as tb

        now_u = datetime(2026, 12, 25, 12, 0, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            (tmp_p / "state" / "backups" / "2026-12-25").mkdir(parents=True, exist_ok=True)
            (tmp_p / "data").mkdir(parents=True, exist_ok=True)
            (tmp_p / "config").mkdir(parents=True, exist_ok=True)

            # Seed clean state files
            (tmp_p / "state" / "paper_wallet.json").write_text(
                json.dumps({"initial_balance_usd": 10000.0, "cash_balance_usd": 8500.0, "equity_curve": [{"date": "2026-12-24", "equity_usd": 10000.0}, {"date": "2026-12-25", "equity_usd": 10120.0}]}),
                encoding="utf-8",
            )
            (tmp_p / "state" / "watchlist_state.json").write_text(json.dumps({"positions": []}), encoding="utf-8")
            (tmp_p / "state" / "real_money_wallet.json").write_text(
                json.dumps({"mode": "TOKOCRYPTO_READ_ONLY", "usd_to_idr": 18000.0, "usdt_free": 10.0, "idr_free": 200000.0, "nav_index": 101.2, "equity_curve": [{"date": "2026-12-25", "equity_usd": 21.1}], "synced_fills": [{"order_id": "1", "date": "2026-12-10", "symbol": "BTC", "pair": "BTC_IDR", "quote_asset": "IDR", "side": "SELL", "qty": 0.001, "price": 50000.0, "quote_amount": 1000000.0}]}),
                encoding="utf-8",
            )
            (tmp_p / "data" / "latest_scan.json").write_text(
                json.dumps({"generated_at": now_u.isoformat(), "macro_status": {"regime": "RISK_OFF", "btc_above_ema50": False}, "stand_aside": {"active": True}, "assets": []}),
                encoding="utf-8",
            )
            (tmp_p / "data" / "intraday_guard_latest.json").write_text(
                json.dumps({"checked_at": now_u.isoformat(), "alert_triggered": False, "usdc_usdt_price": 1.0002}),
                encoding="utf-8",
            )
            (tmp_p / "config" / "scanner_config.json").write_text(json.dumps({"version": "12.13.1"}), encoding="utf-8")

            # 1a. Healthy state
            oa.record_system_heartbeat(tmp_p, "daily_scan", ok=True, tokocrypto_ok=True, now_utc=now_u - timedelta(hours=2))
            oa.record_system_heartbeat(tmp_p, "monitor_3h", ok=True, tokocrypto_ok=True, now_utc=now_u - timedelta(hours=1))
            rep_ok = oa.evaluate_cron_health_watchdog(tmp_p, now_utc=now_u)
            self.assertEqual(rep_ok["status"], "HEALTHY")
            self.assertFalse(rep_ok["should_alert"])

            # 1b. Stale daily scan (>26.5h) + 2 consecutive Tokocrypto errors -> CRITICAL + should_alert=True
            oa.record_system_heartbeat(tmp_p, "daily_scan", ok=True, now_utc=now_u - timedelta(hours=30))
            (tmp_p / "data" / "latest_scan.json").write_text(
                json.dumps({"generated_at": (now_u - timedelta(hours=30)).isoformat(), "assets": []}),
                encoding="utf-8",
            )
            import os
            old_ts = (now_u - timedelta(hours=30)).timestamp()
            os.utime(tmp_p / "data" / "latest_scan.json", (old_ts, old_ts))
            oa.record_system_heartbeat(tmp_p, "monitor_3h", ok=True, tokocrypto_ok=False, tokocrypto_error="Timeout 1", now_utc=now_u - timedelta(hours=1))
            oa.record_system_heartbeat(tmp_p, "monitor_3h", ok=True, tokocrypto_ok=False, tokocrypto_error="Timeout 2", now_utc=now_u)
            rep_crit = oa.evaluate_cron_health_watchdog(tmp_p, now_utc=now_u)
            self.assertEqual(rep_crit["status"], "CRITICAL")
            self.assertTrue(rep_crit["should_alert"])
            codes = {i["code"] for i in rep_crit["issues"]}
            self.assertIn("DAILY_SCAN_STALE", codes)
            self.assertIn("TOKOCRYPTO_API_ERROR", codes)
            html_alert = oa.format_watchdog_telegram_alert(rep_crit, version="12.13.1")
            self.assertIn("SYSTEM WATCHDOG", html_alert)
            self.assertIn("DAILY_SCAN_STALE", html_alert)

            # 1c. Cooldown prevents duplicate spam immediately after alert sent
            oa.mark_watchdog_alert_sent(tmp_p, now_utc=now_u)
            rep_cd = oa.evaluate_cron_health_watchdog(tmp_p, now_utc=now_u + timedelta(minutes=30))
            self.assertTrue(rep_cd["in_cooldown"])
            self.assertFalse(rep_cd["should_alert"])

            # 2. Read-Only Telegram Command Bot offline dispatch
            for cmd, expected in (
                ("/help", "Read-Only Remote"),
                ("/status", "VIRTUAL PORTFOLIO"),
                ("/radar", "BREAKOUT RADAR"),
                ("/dca", "SMART WAR-CHEST"),
                ("/health", "SYSTEM WATCHDOG"),
                ("/tax 2026", "PMK 50/2025"),
                ("/unknown_cmd", "tidak dikenal"),
            ):
                res = tb.dispatch_command(tmp_p, cmd)
                self.assertEqual(res["type"], "html")
                self.assertIn(expected, res["text"])

            res_chart = tb.dispatch_command(tmp_p, "/chart")
            self.assertIn(res_chart["type"], ("photo", "html"))
            if res_chart["type"] == "photo":
                self.assertGreater(len(res_chart["png"]), 1000)

            self.assertEqual(tb.dispatch_command(tmp_p, "hello plain text")["type"], "ignore")

            # 3. Security whitelist check in telegram_bot & --check-health CLI in market_scanner
            src_tb = Path(tb.__file__).read_text(encoding="utf-8")
            self.assertIn("if chat_id != str(allowed_chat).strip():", src_tb)
            parsed = ms.build_parser().parse_args(["--check-health", "--dry-run"])
            self.assertTrue(parsed.check_health)


if __name__ == "__main__":
    unittest.main()
