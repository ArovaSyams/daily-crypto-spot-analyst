#!/usr/bin/env python3
"""Quant Science v12.3 — Institutional Tri-Engine Portfolio (Chandelier 3.5xATR + Carver Vol-Target Risk-Parity Sizing):
Sleeve 1 Trend-Breakout (6 slots, Donchian 20D High Breakout + Chandelier Exit 22D/3.5xATR + Carver Vol-Target 2.5% Risk Parity + Anti-Martingale Winner Pyramiding +50% + Abdi-Ranaldo CHL <250bps),
Sleeve 2 Dip-Reversion (2 slots, Isolated 3.0% Heat Cap + BTC > EMA50 Regime Gate): Pillar 1 Fundamental (DeFiLlama Parent-Protocol Aggregation, USDT+USDC Nominal Mint/Burn Flow, P/F & FDV/PF Valuation),
Sleeve 3 Sharpe-Momentum Rotation (2 slots, Carver Vol-Target 2.5% Risk Parity, Weekly Top-2 28D Return/Vol Leaders gated on BTC > EMA50, auto-cash in bear regimes),
Pillar 2 Teknikal (20D CMF Passive Limit-Bid Absorption, Campbell-Grossman-Wang Volume-Shock Reversal, Seller-Exhaustion Pinbar/CLV Reclaim, 4H Bullish BOS + Taker Flow, Distance-Decayed L2 Orderbook OBI, Abdi-Ranaldo 21D CHL Effective Spread, 1W Structure & R:R, Wyckoff SFP, TTM Squeeze),
Pillar 3 Quantitative (Garman-Klass Range Volatility & Intraday Stress Ratio, Ledoit-Wolf Shrinkage HRP & Spectral Absorption Ratio, 2-State Log-Price Kalman Filter, 30D Amihud Illiquidity, BTC Flush-Day Resilience Alpha, Cross-Sectional Fama-MacBeth Alpha, Universe Market Breadth, Composite Conviction Index, Conformal TP/SL),
Pillar 4 Statistics (Active-Regime Conditional EV Matching, Politis-Romano Circular Block Bootstrap, 4-Bucket Intra-Correlated Bayesian Aggregation, Trend-Breakout CPCV/PBO Parameter Plateau Audit, Deflated Sharpe & OU Horizon).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import html
import itertools
import json
import math
import os
import random
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config"
STATE_DIR = BASE_DIR / "state"
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
HISTORY_DIR = BASE_DIR / "history"
CONFIG_PATH = CONFIG_DIR / "scanner_config.json"
UNIVERSE_REGISTRY_PATH = CONFIG_DIR / "universe_registry.json"
WATCHLIST_PATH = STATE_DIR / "watchlist_state.json"
PAPER_WALLET_PATH = STATE_DIR / "paper_wallet.json"
MACRO_CALENDAR_PATH = CONFIG_DIR / "macro_calendar.json"
LATEST_SCAN_PATH = DATA_DIR / "latest_scan.json"
DISCOVERY_LATEST_PATH = DATA_DIR / "discovery_latest.json"
DASHBOARD_PATH = BASE_DIR / "DASHBOARD.md"
PORTFOLIO_BACKTEST_MD_PATH = REPORTS_DIR / "PORTFOLIO_BACKTEST.md"
PORTFOLIO_BACKTEST_JSON_PATH = DATA_DIR / "portfolio_backtest_latest.json"
CACHE_PATH = BASE_DIR / "cache" / "api_cache.json"
SCANS_HISTORY_PATH = HISTORY_DIR / "scans_history.jsonl"
TRADE_JOURNAL_PATH = HISTORY_DIR / "trade_journal.jsonl"

SCANNER_VERSION = "12.13.1"
USER_AGENT = f"DailyCryptoSpotAnalyst/{SCANNER_VERSION}"
_CACHE_LOCK = threading.Lock()
_CRITICAL_STATE_FILES = {"watchlist_state.json", "paper_wallet.json"}

DEFAULT_CONFIG: dict[str, Any] = {
    "version": SCANNER_VERSION,
    "auto_paper_enabled": True,
    "auto_paper_top_n": 2,
    "dca_freeze_on_macro_block": True,
    "dual_engine_enabled": True,
    "trend_sleeve_max_slots": 6,
    "dip_sleeve_max_slots": 0,
    "isolated_sleeve_heat": True,
    "dip_sleeve_max_heat_pct": 3.0,
    "dip_require_btc_above_ema50": True,
    "winner_pyramiding_enabled": True,
    "pyramid_add_pct": 0.50,
    "pyramid_min_atr_gain": 1.5,
    "mom_rotation_enabled": False,
    "mom_rotation_max_slots": 2,
    "mom_rotation_alloc_pct": 14.0,
    "mom_rotation_rebalance_days": 7,
    "mom_rotation_keep_top_n": 5,
    "mom_rotation_min_ret28_pct": 5.0,
    "mom_rotation_chandelier_mult": 3.5,
    "vol_target_sizing_enabled": True,
    "vol_target_risk_pct": 2.5,
    "vol_target_min_alloc_pct": 6.0,
    "vol_target_max_alloc_pct": 26.0,
    "compounding_profit_fraction": 0.50,
    "dynamic_compounding_enabled": True,
    "compounding_bull_fraction": 0.75,
    "compounding_bear_fraction": 0.35,
    "compounding_floor_ratio": 0.25,
    "trend_include_btc_eth": True,
    "real_money_capital_usd": 1000.0,
    "usd_to_idr_rate": 16000.0,
    "backup_retention_days": 30,
    "weekly_report_weekday": 6,
    "trend_sleeve_alloc_pct": 12.0,
    "trend_donchian_days": 16,
    "trend_chandelier_days": 22,
    "trend_chandelier_atr_mult": 3.5,
    "trend_max_initial_sl_pct": 20.0,
    "trend_min_kaufman_er20": 0.25,
    "trend_breakeven_shield_atr": 1.7,
    "trend_exit_cooldown_days": 1,
    "trend_max_breakout_pct": 20.0,
    "cap_sniper_enabled": True,
    "cap_sniper_no_overlap": True,
    "cap_sniper_targets": ["BTC"],
    "cap_sniper_dd_pct": -55.0,
    "cap_sniper_alloc_pct": 0.20,
    "cap_sniper_trail_pct": 0.22,
    "cap_sniper_tranches": 3,
    "cap_sniper_spacing_days": 30,
    "outlier_price_max_jump_pct": 35.0,
    "data_uncertainty_haircut_mult": 0.75,
    "pre_macro_h0_shield_atr": 1.0,
    "auto_portfolio_backtest_in_scan": True,
    "max_active_paper_positions": 8,
    "max_positions_per_sector": 2,
    "max_portfolio_heat_pct": 10.0,
    "paper_fee_bps": 12.5,
    "backtest_entry_slippage_bps": 10.0,
    "backtest_sl_slippage_bps": 25.0,
    "deduct_fees_from_cash": False,
    "trailing_stop_activation_progress": 0.50,
    "trailing_stop_atr_mult": 1.5,
    "drawdown_circuit_breaker_pct": -10.0,
    "drawdown_circuit_breaker_window_days": 90,
    "drawdown_alloc_multiplier": 0.50,
    "equity_curve_ema_days": 20,
    "equity_curve_below_ema_mult": 0.65,
    "turbulence_percentile_threshold": 92.0,
    "turbulence_alloc_multiplier": 0.70,
    "gk_isr_threshold": 1.30,
    "gk_isr_alloc_multiplier": 0.80,
    "absorption_ratio_threshold": 0.72,
    "absorption_ratio_z_threshold": 1.25,
    "absorption_ratio_alloc_multiplier": 0.65,
    "tail_corr_threshold": 0.85,
    "adaptive_ic_enabled": True,
    "min_ic_snapshots": 10,
    "max_orderbook_spread_bps": 35.0,
    "min_orderbook_bid_depth_usd": 25000.0,
    "max_abdi_ranaldo_spread_bps": 250.0,
    "cgw_reversal_rank_weight": 0.40,
    "max_organic_tvl_outflow_pct": -15.0,
    "max_vpin_sell_toxicity": 0.48,
    "max_cross_exchange_disp_bps": 75.0,
    "hmm_stress_haircut_threshold_pct": 55.0,
    "hrp_enabled": True,
    "auto_sell_time_stop_enabled": False,
    "stagnation_alert_days": 45,
    "daily_schedule_time_local": "08:00",
    "run_monthly_discovery_on_day": 1,
    "auto_update_universe_enabled": True,
    "auto_universe_min_score": 65.0,
    "auto_universe_max_size": 35,
    "auto_universe_prune_rank": 125,
    "tokocrypto_only_universe": True,
    "tokocrypto_excluded_symbols": ["ZEC"],
    "notifications": {
        "enabled": False,
        "telegram_bot_token": "",
        "telegram_chat_id": "",
        "discord_webhook_url": "",
        "notify_on_state_transition_only": False,
    },
    "real_money_sync": {
        "enabled": False,
        "exchange": "tokocrypto",
        "quote_currency": "USDT",
        "api_key": "",
        "api_secret": "",
        "filter_to_universe": True,
        "ignore_assets": [],
        "fee_bps": 15.0,
        "pph22_tax_bps": 21.0,
        "adaptive_small_cap": True,
        "show_nominal_in_telegram": False,
    },
}

SECTOR_GROUPS: dict[str, set[str]] = {
    "L1_HIGH_PERF": {"SOL", "AVAX", "NEAR", "SUI", "ADA", "TRX", "ETC"},
    "L1_ENTERPRISE_PAY": {"HBAR", "ALGO", "XLM", "DOT", "ATOM", "XRP", "QNT", "BCH", "LTC", "ZRO"},
    "L2_MODULAR": {"ARB", "POL", "OP", "TIA"},
    "INFRA_COMPUTE_STORAGE": {"LINK", "RENDER", "TAO", "FIL", "ICP", "UNI"},
}

UNIVERSE: list[dict[str, Any]] = [
    {
        "symbol": "BTC",
        "name": "Bitcoin",
        "coingecko_id": "bitcoin",
        "binance_symbol": "BTCUSDT",
        "category": "Layer 1 (PoW Benchmark)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Bitcoin"],
        "llama_fee_slugs": ["bitcoin"],
        "github_repo": "bitcoin/bitcoin",
        "benchmark": True,
        "shariah_note": "CoinGecko #1. Benchmark crypto aset PoW Layer-1; status kepemilikan spot komoditas digital halal.",
    },
    {
        "symbol": "ETH",
        "name": "Ethereum",
        "coingecko_id": "ethereum",
        "binance_symbol": "ETHUSDT",
        "category": "Layer 1 (Smart Contract Benchmark)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Ethereum"],
        "llama_fee_slugs": ["ethereum"],
        "github_repo": "ethereum/go-ethereum",
        "benchmark": True,
        "shariah_note": "CoinGecko #2. Infrastruktur smart contract Layer-1 utama; kepemilikan spot komoditas jaringan halal.",
    },
    {
        "symbol": "XRP",
        "name": "XRP",
        "coingecko_id": "ripple",
        "binance_symbol": "XRPUSDT",
        "category": "Payment Settlement",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["XRPL"],
        "llama_fee_slugs": ["xrpl"],
        "github_repo": "XRPLF/rippled",
        "benchmark": False,
        "shariah_note": "CoinGecko #6. Jaringan settlement & pembayaran lintas-negara XRPL; Stage-2 halal spot non-ribawi.",
    },
    {
        "symbol": "SOL",
        "name": "Solana",
        "coingecko_id": "solana",
        "binance_symbol": "SOLUSDT",
        "category": "Layer 1 (High Performance)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Solana"],
        "llama_fee_slugs": ["solana"],
        "github_repo": "anza-xyz/agave",
        "benchmark": False,
        "shariah_note": "CoinGecko #7. Infrastruktur Layer-1 throughput tinggi (PoH/PoS); Stage-2 halal spot.",
    },
    {
        "symbol": "TRX",
        "name": "TRON",
        "coingecko_id": "tron",
        "binance_symbol": "TRXUSDT",
        "category": "Layer 1 (Settlement)",
        "shariah_tier": "TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT",
        "llama_chain_names": ["Tron"],
        "llama_fee_slugs": ["tron"],
        "github_repo": "tronprotocol/java-tron",
        "benchmark": False,
        "shariah_note": "CoinGecko #8. Jaringan Layer-1 throughput tinggi; TIER_2 spot check (pantau porsi aktivitas DeFi/stablecoin).",
    },
    {
        "symbol": "LINK",
        "name": "Chainlink",
        "coingecko_id": "chainlink",
        "binance_symbol": "LINKUSDT",
        "category": "Oracle & Middleware Infra",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": [],
        "llama_fee_slugs": ["chainlink"],
        "github_repo": "smartcontractkit/chainlink",
        "benchmark": False,
        "shariah_note": "CoinGecko #16. Infrastruktur oracle terdesentralisasi & protokol pesan CCIP; Stage-2 halal.",
    },
    {
        "symbol": "ADA",
        "name": "Cardano",
        "coingecko_id": "cardano",
        "binance_symbol": "ADAUSDT",
        "category": "Layer 1 (Smart Contract)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Cardano"],
        "llama_fee_slugs": ["cardano"],
        "github_repo": "IntersectMBO/cardano-node",
        "benchmark": False,
        "shariah_note": "CoinGecko #18. Platform smart contract PoS berbasis riset peer-reviewed (Ouroboros); Stage-2 halal.",
    },
    {
        "symbol": "XLM",
        "name": "Stellar",
        "coingecko_id": "stellar",
        "binance_symbol": "XLMUSDT",
        "category": "Payment Settlement",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Stellar"],
        "llama_fee_slugs": ["stellar"],
        "github_repo": "stellar/stellar-core",
        "benchmark": False,
        "shariah_note": "CoinGecko #20. Infrastruktur remitansi & tokenisasi tersertifikasi Shariah (Shariyah Review Bureau).",
    },
    {
        "symbol": "BCH",
        "name": "Bitcoin Cash",
        "coingecko_id": "bitcoin-cash",
        "binance_symbol": "BCHUSDT",
        "category": "Layer 1 (PoW Payments)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": [],
        "llama_fee_slugs": ["bitcoin-cash"],
        "github_repo": "bitcoin-cash-node/bitcoin-cash-node",
        "benchmark": False,
        "shariah_note": "CoinGecko #22. PoW peer-to-peer digital cash fork Bitcoin; Stage-2 halal spot commodity.",
    },
    {
        "symbol": "NEAR",
        "name": "NEAR Protocol",
        "coingecko_id": "near",
        "binance_symbol": "NEARUSDT",
        "category": "Layer 1 (AI & Sharding)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Near"],
        "llama_fee_slugs": ["near"],
        "github_repo": "near/nearcore",
        "benchmark": False,
        "shariah_note": "CoinGecko #23. Layer-1 sharded berfokus AI & abstraksi rantai; Stage-2 halal spot.",
    },
    {
        "symbol": "LTC",
        "name": "Litecoin",
        "coingecko_id": "litecoin",
        "binance_symbol": "LTCUSDT",
        "category": "Layer 1 (PoW Payments)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Litecoin"],
        "llama_fee_slugs": ["litecoin"],
        "github_repo": "litecoin-project/litecoin",
        "benchmark": False,
        "shariah_note": "CoinGecko #24. Jaringan pembayaran PoW klasik (Scrypt) dengan likuiditas spot mendalam; Stage-2 halal.",
    },
    {
        "symbol": "AVAX",
        "name": "Avalanche",
        "coingecko_id": "avalanche-2",
        "binance_symbol": "AVAXUSDT",
        "category": "Layer 1 (Subnets)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Avalanche"],
        "llama_fee_slugs": ["avalanche"],
        "github_repo": "ava-labs/avalanchego",
        "benchmark": False,
        "shariah_note": "CoinGecko #26. Platform subnet Layer-1 konsensus cepat untuk aplikasi enterprise/Web3; Stage-2 halal.",
    },
    {
        "symbol": "SUI",
        "name": "Sui",
        "coingecko_id": "sui",
        "binance_symbol": "SUIUSDT",
        "category": "Layer 1 (Move High Perf)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Sui"],
        "llama_fee_slugs": ["sui"],
        "github_repo": "MystenLabs/sui",
        "benchmark": False,
        "shariah_note": "CoinGecko #31. Layer-1 berbasis bahasa Move dengan eksekusi paralel; Stage-2 halal.",
    },
    {
        "symbol": "UNI",
        "name": "Uniswap",
        "coingecko_id": "uniswap",
        "binance_symbol": "UNIUSDT",
        "category": "Spot Protocol Infra",
        "shariah_tier": "TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT",
        "llama_chain_names": [],
        "llama_fee_slugs": ["uniswap"],
        "github_repo": "Uniswap/v4-core",
        "benchmark": False,
        "shariah_note": "CoinGecko #32. Sharlife/PIF Stage-2 TIER_2 halal spot governance token saja (hindari LP berbunga/margin).",
    },
    {
        "symbol": "HBAR",
        "name": "Hedera",
        "coingecko_id": "hedera-hashgraph",
        "binance_symbol": "HBARUSDT",
        "category": "Enterprise DLT",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Hedera"],
        "llama_fee_slugs": ["hedera"],
        "github_repo": "hiero-ledger/hiero-consensus-node",
        "benchmark": False,
        "shariah_note": "CoinGecko #37. DLT Hashgraph tata kelola dewan korporasi & utilitas settlement halal.",
    },
    {
        "symbol": "TAO",
        "name": "Bittensor",
        "coingecko_id": "bittensor",
        "binance_symbol": "TAOUSDT",
        "category": "Decentralized AI Infra",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": [],
        "llama_fee_slugs": [],
        "github_repo": "RaoFoundation/subtensor",
        "benchmark": False,
        "shariah_note": "CoinGecko #40. Jaringan komputasi AI peer-to-peer terdesentralisasi; Stage-2 utilitas murni halal.",
    },
    {
        "symbol": "QNT",
        "name": "Quant",
        "coingecko_id": "quant-network",
        "binance_symbol": "QNTUSDT",
        "category": "Enterprise Interoperability",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": [],
        "llama_fee_slugs": [],
        "github_repo": "",
        "benchmark": False,
        "shariah_note": "CoinGecko #43. Token lisensi & gateway interoperabilitas enterprise Overledger; Stage-2 halal.",
    },
    {
        "symbol": "DOT",
        "name": "Polkadot",
        "coingecko_id": "polkadot",
        "binance_symbol": "DOTUSDT",
        "category": "Layer 0 (Relay Chain)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Moonbeam", "Acala", "Hydration", "Astar"],
        "llama_fee_slugs": ["polkadot"],
        "github_repo": "paritytech/polkadot-sdk",
        "benchmark": False,
        "shariah_note": "CoinGecko #61. Infrastruktur Layer-0 multichain relay & parachain; Stage-2 halal.",
    },
    {
        "symbol": "ICP",
        "name": "Internet Computer",
        "coingecko_id": "internet-computer",
        "binance_symbol": "ICPUSDT",
        "category": "Decentralized Cloud",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["ICP"],
        "llama_fee_slugs": [],
        "github_repo": "dfinity/ic",
        "benchmark": False,
        "shariah_note": "CoinGecko #62. Infrastruktur cloud compute terdesentralisasi on-chain (canisters); Stage-2 halal.",
    },
    {
        "symbol": "ETC",
        "name": "Ethereum Classic",
        "coingecko_id": "ethereum-classic",
        "binance_symbol": "ETCUSDT",
        "category": "Layer 1 (PoW EVM)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["EthereumClassic"],
        "llama_fee_slugs": [],
        "github_repo": "etclabscore/core-geth",
        "benchmark": False,
        "shariah_note": "CoinGecko #71. PoW immutable EVM Layer-1 original chain; Stage-2 halal.",
    },
    {
        "symbol": "POL",
        "name": "POL (ex-MATIC)",
        "coingecko_id": "polygon-ecosystem-token",
        "binance_symbol": "POLUSDT",
        "category": "Layer 2 / AggLayer",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Polygon"],
        "llama_fee_slugs": ["polygon"],
        "github_repo": "0xPolygon/bor",
        "benchmark": False,
        "shariah_note": "CoinGecko #74. Token gas & agregasi likuiditas AggLayer ekosistem Polygon; Stage-2 halal.",
    },
    {
        "symbol": "ARB",
        "name": "Arbitrum",
        "coingecko_id": "arbitrum",
        "binance_symbol": "ARBUSDT",
        "category": "Layer 2 (Optimistic Rollup)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Arbitrum"],
        "llama_fee_slugs": ["arbitrum"],
        "github_repo": "OffchainLabs/nitro",
        "benchmark": False,
        "shariah_note": "CoinGecko #75. Optimistic Rollup Layer-2 Ethereum berkapasitas besar; Stage-2 halal.",
    },
    {
        "symbol": "RENDER",
        "name": "Render",
        "coingecko_id": "render-token",
        "binance_symbol": "RENDERUSDT",
        "category": "Decentralized GPU AI",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": [],
        "llama_fee_slugs": [],
        "github_repo": "rndr-network/RNPs",
        "benchmark": False,
        "shariah_note": "CoinGecko #82. Jaringan GPU compute & rendering AI terdesentralisasi; Stage-2 utilitas murni halal.",
    },
    {
        "symbol": "ALGO",
        "name": "Algorand",
        "coingecko_id": "algorand",
        "binance_symbol": "ALGOUSDT",
        "category": "Layer 1 (Pure PoS)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["Algorand"],
        "llama_fee_slugs": ["algorand"],
        "github_repo": "algorand/go-algorand",
        "benchmark": False,
        "shariah_note": "CoinGecko #84. Pure PoS Layer-1 tersertifikasi Shariah untuk tokenisasi & pembayaran institusional.",
    },
    {
        "symbol": "ATOM",
        "name": "Cosmos Hub",
        "coingecko_id": "cosmos",
        "binance_symbol": "ATOMUSDT",
        "category": "Interchain Hub (IBC)",
        "shariah_tier": "TIER_1_PURE_HALAL_UTILITY",
        "llama_chain_names": ["CosmosHub"],
        "llama_fee_slugs": [],
        "github_repo": "cosmos/gaia",
        "benchmark": False,
        "shariah_note": "CoinGecko #86. Interchain Hub protokol IBC untuk komunikasi lintas blockchain; Stage-2 halal.",
    },
    {
        "symbol": "ZRO",
        "name": "LayerZero",
        "coingecko_id": "layerzero",
        "binance_symbol": "ZROUSDT",
        "category": "Omnichain Messaging",
        "shariah_tier": "TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT",
        "llama_chain_names": [],
        "llama_fee_slugs": ["layerzero"],
        "github_repo": "LayerZero-Labs/LayerZero-v2",
        "benchmark": False,
        "shariah_note": "CoinGecko #99. Sharlife/ShariaQuant (~85/100) Stage-2 halal infrastruktur messaging omnichain spot.",
    },
]

CORE_UNIVERSE: list[dict[str, Any]] = [dict(u) for u in UNIVERSE]


def atomic_write_text(path: Path, content: str) -> None:
    """Write text atomically via a process/thread-unique temporary file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except Exception:
            pass
        raise


def load_json(path: Path, default: Any) -> Any:
    """Safely load JSON file with automatic .bak corruption recovery before returning default."""
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    bak_path = path.with_suffix(path.suffix + ".bak")
    if bak_path.exists():
        try:
            return json.loads(bak_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return default


def save_json(path: Path, data: Any, backup: bool | None = None) -> None:
    """Write formatted JSON atomically, preserving a .bak snapshot for critical state files."""
    should_backup = backup if backup is not None else (path.name in _CRITICAL_STATE_FILES)
    if should_backup and path.exists():
        try:
            existing_text = path.read_text(encoding="utf-8")
            # Only update .bak if the existing primary file is valid JSON
            json.loads(existing_text)
            atomic_write_text(path.with_suffix(path.suffix + ".bak"), existing_text)
        except Exception:
            pass
    atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def save_cache_json(path: Path, data: Any) -> None:
    """Write compact cache JSON atomically without indentation whitespace."""
    atomic_write_text(path, json.dumps(data, separators=(",", ":"), ensure_ascii=False))


def reload_universe(registry_path: Path | None = None) -> list[dict[str, Any]]:
    """Reload active UNIVERSE in-place from config/universe_registry.json (always preserving BTC/ETH benchmarks)."""
    reg_path = registry_path or UNIVERSE_REGISTRY_PATH
    if not reg_path.exists():
        return UNIVERSE
    raw = load_json(reg_path, {})
    rows = raw.get("assets") if isinstance(raw, dict) else (raw if isinstance(raw, list) else None)
    if not isinstance(rows, list) or len(rows) < 2:
        return UNIVERSE

    cleaned: list[dict[str, Any]] = []
    seen_syms: set[str] = set()
    for item in rows:
        if not isinstance(item, dict):
            continue
        sym = str(item.get("symbol") or "").upper().strip()
        cid = str(item.get("coingecko_id") or "").lower().strip()
        if not sym or not cid or sym in seen_syms:
            continue
        seen_syms.add(sym)
        entry = dict(item)
        entry["symbol"] = sym
        entry["coingecko_id"] = cid
        entry["binance_symbol"] = str(entry.get("binance_symbol") or f"{sym}USDT").upper().strip()
        entry.setdefault("name", sym)
        entry.setdefault("category", "Layer 1 / Utility")
        entry.setdefault("shariah_tier", "TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT")
        entry.setdefault("llama_chain_names", [])
        entry.setdefault("llama_fee_slugs", [])
        entry.setdefault("github_repo", "")
        entry["benchmark"] = bool(entry.get("benchmark", sym in {"BTC", "ETH"}))
        entry.setdefault("shariah_note", "Auto-added via Monthly Top-100 Discovery pre-filter.")
        cleaned.append(entry)

    # Always guarantee core BTC & ETH benchmarks exist
    core_by_sym = {u["symbol"].upper(): dict(u) for u in CORE_UNIVERSE}
    for bsym in ("BTC", "ETH"):
        if bsym not in seen_syms and bsym in core_by_sym:
            cleaned.insert(0, core_by_sym[bsym])
            seen_syms.add(bsym)

    if len(cleaned) >= 2:
        UNIVERSE[:] = cleaned
    return UNIVERSE


reload_universe()


def load_scanner_config() -> dict[str, Any]:
    """Load scanner_config.json merged over DEFAULT_CONFIG."""
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    raw = load_json(CONFIG_PATH, {})
    if isinstance(raw, dict):
        for k, v in raw.items():
            if k == "notifications" and isinstance(v, dict):
                cfg["notifications"].update(v)
            else:
                cfg[k] = v
    return cfg


def append_jsonl(path: Path, record: dict[str, Any], dedupe_key: str | None = None) -> None:
    """Append a JSON line atomically, optionally deduplicating existing entries on dedupe_key."""
    rows: list[dict[str, Any]] = []
    if path.exists():
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            try:
                parsed = json.loads(line)
                if isinstance(parsed, dict):
                    rows.append(parsed)
            except json.JSONDecodeError:
                continue
    if dedupe_key and dedupe_key in record:
        target_val = record[dedupe_key]
        rows = [r for r in rows if r.get(dedupe_key) != target_val]
    rows.append(record)
    atomic_write_text(path, "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")


def http_get_json_resilient(
    url: str,
    cache_key: str | None = None,
    timeout: int = 10,
    max_retries: int = 3,
    warnings_out: list[str] | None = None,
    cache_store: dict[str, Any] | None = None,
) -> Any:
    """GET JSON with exponential backoff retry and optional disk-cache fallback."""
    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if cache_key and cache_store is not None:
                with _CACHE_LOCK:
                    cache_store[cache_key] = {
                        "timestamp": time.time(),
                        "iso": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "data": data,
                    }
            return data
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code not in (429, 500, 502, 503, 504):
                break
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            last_err = exc

        if attempt < max_retries - 1:
            time.sleep(0.5 * (2**attempt))

    if cache_key and cache_store is not None:
        with _CACHE_LOCK:
            cached = cache_store.get(cache_key)
        if isinstance(cached, dict) and "data" in cached:
            age_hrs = (time.time() - float(cached.get("timestamp", 0))) / 3600.0
            if warnings_out is not None:
                stale_tag = " [STALE CACHE WARNING >24h]" if age_hrs > 24.0 else ""
                warnings_out.append(
                    f"[CACHE FALLBACK]{stale_tag} Menggunakan cache lokal untuk `{cache_key}` (usia {age_hrs:.1f} jam; error: {last_err})"
                )
            return cached["data"]

    if warnings_out is not None and last_err is not None:
        warnings_out.append(f"[API ERROR] Gagal mengambil `{cache_key or url}`: {last_err}")
    return None


def fetch_fng(cache_store: dict[str, Any], warnings: list[str]) -> dict[str, Any]:
    """Fetch Alternative.me Crypto Fear & Greed Index."""
    data = http_get_json_resilient(
        "https://api.alternative.me/fng/?limit=7",
        cache_key="fng",
        timeout=10,
        warnings_out=warnings,
        cache_store=cache_store,
    )
    entries = data.get("data", []) if isinstance(data, dict) else []
    if not entries:
        return {"value": None, "classification": "Unavailable", "prev_value": None, "delta_1d": 0}
    latest = entries[0]
    prev = entries[1] if len(entries) > 1 else latest
    return {
        "value": int(latest["value"]),
        "classification": latest.get("value_classification", "Unknown"),
        "prev_value": int(prev["value"]),
        "delta_1d": int(latest["value"]) - int(prev["value"]),
    }


def fetch_global_macro_and_funding(
    cache_store: dict[str, Any],
    warnings: list[str],
    cg_markets: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Fetch multi-source global dominance (CoinGecko -> CoinPaprika -> MarketCap fallback) & BTC funding thermometer."""
    cg_global = http_get_json_resilient(
        "https://api.coingecko.com/api/v3/global",
        cache_key="cg_global",
        timeout=8,
        max_retries=2,
        warnings_out=None,
        cache_store=cache_store,
    )
    pct_map = (
        cg_global.get("data", {}).get("market_cap_percentage", {})
        if isinstance(cg_global, dict)
        else {}
    )
    btc_dom = round(float(pct_map["btc"]), 2) if pct_map.get("btc") is not None else None
    usdt_dom = float(pct_map.get("usdt") or 0.0)
    usdc_dom = float(pct_map.get("usdc") or 0.0)
    stable_dom = round(usdt_dom + usdc_dom, 2) if (usdt_dom > 0.0 or usdc_dom > 0.0) else None

    if btc_dom is None:
        cp_global = http_get_json_resilient(
            "https://api.coinpaprika.com/v1/global",
            cache_key="cp_global",
            timeout=6,
            max_retries=1,
            warnings_out=None,
            cache_store=cache_store,
        )
        if isinstance(cp_global, dict) and cp_global.get("bitcoin_dominance_percentage") is not None:
            try:
                btc_dom = round(float(cp_global["bitcoin_dominance_percentage"]), 2)
            except (TypeError, ValueError):
                btc_dom = None

    if isinstance(cg_markets, dict) and cg_markets and (btc_dom is None or stable_dom is None):
        total_mcap = sum(
            float(row.get("market_cap") or 0.0)
            for row in cg_markets.values()
            if isinstance(row, dict)
        )
        if total_mcap > 0.0:
            if btc_dom is None:
                btc_mcap = float((cg_markets.get("bitcoin") or {}).get("market_cap") or 0.0)
                if btc_mcap > 0.0:
                    btc_dom = round((btc_mcap / total_mcap) * 100.0, 2)
            if stable_dom is None:
                usdt_mcap = float((cg_markets.get("tether") or {}).get("market_cap") or 0.0)
                usdc_mcap = float((cg_markets.get("usd-coin") or {}).get("market_cap") or 0.0)
                if usdt_mcap > 0.0 or usdc_mcap > 0.0:
                    stable_dom = round(((usdt_mcap + usdc_mcap) / total_mcap) * 100.0, 2)

    if btc_dom is None:
        warnings.append(
            "[API FALLBACK] Gagal memuat BTC Dominance dari CoinGecko Global dan CoinPaprika — kompas dominasi tidak lengkap."
        )

    # Read-only derivatives sentiment thermometer (trading remains 100% Spot Halal)
    funding_raw = http_get_json_resilient(
        "https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT",
        cache_key="btc_funding_rate",
        timeout=5,
        max_retries=1,
        warnings_out=None,
        cache_store=cache_store,
    )
    btc_funding_pct = None
    if isinstance(funding_raw, dict) and funding_raw.get("lastFundingRate") is not None:
        try:
            btc_funding_pct = round(float(funding_raw["lastFundingRate"]) * 100.0, 4)
        except (TypeError, ValueError):
            btc_funding_pct = None

    if btc_funding_pct is None:
        crowding = "UNAVAILABLE"
    elif btc_funding_pct >= 0.05:
        crowding = "LONG_CROWDED_EUPHORIA"
    elif btc_funding_pct <= -0.02:
        crowding = "SHORT_CROWDED_SQUEEZE_SETUP"
    else:
        crowding = "NEUTRAL_FUNDING"

    # Nominal Stablecoin Fiat Flow (USDT + USDC circulating USD mint/burn via DeFiLlama)
    stable_supply_bn = None
    stable_7d_pct = None
    stable_30d_pct = None
    stable_flow_regime = "UNAVAILABLE"
    sc_resp = http_get_json_resilient(
        "https://stablecoins.llama.fi/stablecoins?includePrices=false",
        cache_key=None,
        timeout=10,
        max_retries=1,
        warnings_out=None,
        cache_store=None,
    )
    sc_assets: list[dict[str, Any]] = []
    if isinstance(sc_resp, dict) and isinstance(sc_resp.get("peggedAssets"), list):
        for pa in sc_resp["peggedAssets"]:
            if not isinstance(pa, dict):
                continue
            sym = (pa.get("symbol") or "").upper()
            if sym in {"USDT", "USDC"}:
                sc_assets.append(
                    {
                        "symbol": sym,
                        "circulating": pa.get("circulating") or {},
                        "circulatingPrevWeek": pa.get("circulatingPrevWeek") or {},
                        "circulatingPrevMonth": pa.get("circulatingPrevMonth") or {},
                    }
                )
        if sc_assets:
            with _CACHE_LOCK:
                cache_store["llama_stablecoins_filtered"] = {
                    "timestamp": time.time(),
                    "iso": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "data": sc_assets,
                }
    else:
        with _CACHE_LOCK:
            cached_sc = cache_store.get("llama_stablecoins_filtered")
        if isinstance(cached_sc, dict) and isinstance(cached_sc.get("data"), list):
            sc_assets = [x for x in cached_sc["data"] if isinstance(x, dict)]

    cur_sum = prev_w_sum = prev_m_sum = 0.0
    for pa in sc_assets:
        cur_sum += float((pa.get("circulating") or {}).get("peggedUSD") or 0.0)
        prev_w_sum += float((pa.get("circulatingPrevWeek") or {}).get("peggedUSD") or 0.0)
        prev_m_sum += float((pa.get("circulatingPrevMonth") or {}).get("peggedUSD") or 0.0)
    if cur_sum > 0.0:
        stable_supply_bn = round(cur_sum / 1e9, 2)
        if prev_w_sum > 0.0:
            stable_7d_pct = round(((cur_sum - prev_w_sum) / prev_w_sum) * 100.0, 2)
        if prev_m_sum > 0.0:
            stable_30d_pct = round(((cur_sum - prev_m_sum) / prev_m_sum) * 100.0, 2)
        if stable_30d_pct is not None:
            if stable_30d_pct >= 1.5 and (stable_7d_pct is None or stable_7d_pct >= 0.0):
                stable_flow_regime = "FIAT_INFLOW_EXPANSION"
            elif stable_30d_pct <= -1.5 and (stable_7d_pct is not None and stable_7d_pct <= -0.3):
                stable_flow_regime = "LIQUIDITY_DRAIN_BURN"
            elif stable_30d_pct < 0.0:
                stable_flow_regime = "MILD_LIQUIDITY_CONTRACTION"
            else:
                stable_flow_regime = "NEUTRAL_STABLE_FLOW"

    return {
        "btc_dominance_pct": btc_dom,
        "stable_dominance_pct": stable_dom,
        "btc_funding_rate_pct": btc_funding_pct,
        "derivatives_crowding": crowding,
        "stablecoin_supply_bn": stable_supply_bn,
        "stablecoin_supply_7d_delta_pct": stable_7d_pct,
        "stablecoin_supply_30d_delta_pct": stable_30d_pct,
        "stablecoin_flow_regime": stable_flow_regime,
    }


def fetch_coingecko_markets(
    ids: list[str], cache_store: dict[str, Any], warnings: list[str]
) -> dict[str, dict[str, Any]]:
    """Fetch CoinGecko market snapshots keyed by coingecko_id."""
    if not ids:
        return {}
    joined = urllib.parse.quote(",".join(ids))
    url = (
        "https://api.coingecko.com/api/v3/coins/markets"
        f"?vs_currency=usd&ids={joined}&order=market_cap_desc"
        "&per_page=50&page=1&sparkline=false&price_change_percentage=24h,7d,30d"
    )
    rows = http_get_json_resilient(
        url,
        cache_key="coingecko_markets",
        timeout=12,
        warnings_out=warnings,
        cache_store=cache_store,
    )
    if not isinstance(rows, list):
        return {}
    return {row["id"]: row for row in rows if isinstance(row, dict) and "id" in row}


def _fetch_binance_paginated(symbol: str, interval: str, limit: int, base_url: str) -> list[dict[str, float]]:
    """Fetch up to `limit` candles from a single Binance host via endTime pagination."""
    all_raw: list[list[Any]] = []
    seen_ts: set[int] = set()
    end_time: int | None = None
    remaining = max(1, int(limit))

    while remaining > 0:
        batch = min(remaining, 1000)
        url = f"{base_url}?symbol={symbol}&interval={interval}&limit={batch}"
        if end_time is not None:
            url += f"&endTime={end_time}"
        raw = http_get_json_resilient(url, timeout=10, max_retries=2)
        if not isinstance(raw, list) or len(raw) == 0:
            break
        added = 0
        for c in raw:
            ts = int(c[0])
            if ts not in seen_ts:
                seen_ts.add(ts)
                all_raw.append(c)
                added += 1
        if added == 0 or len(raw) < batch - 5:
            break
        remaining -= added
        end_time = int(raw[0][0]) - 1

    if not all_raw:
        return []
    all_raw.sort(key=lambda c: int(c[0]))
    return [
        {
            "open_time": float(c[0]),
            "open": float(c[1]),
            "high": float(c[2]),
            "low": float(c[3]),
            "close": float(c[4]),
            "volume": float(c[5]),
            "quote_volume": float(c[7]),
            "num_trades": float(c[8]) if len(c) > 8 else 0.0,
            "taker_buy_base": float(c[9]) if len(c) > 9 else float(c[5]) * 0.5,
            "taker_buy_quote": float(c[10]) if len(c) > 10 else float(c[7]) * 0.5,
        }
        for c in all_raw[-limit:]
    ]


def fetch_binance_klines(
    symbol: str, interval: str, limit: int, cache_store: dict[str, Any], warnings: list[str]
) -> tuple[list[dict[str, float]], str]:
    """Fetch OHLCV + taker buy candles (paginated up to `limit`) with compact <=210-bar cache."""
    binance_hosts = [
        "https://data-api.binance.vision/api/v3/klines",
        "https://api.binance.com/api/v3/klines",
    ]
    for base_url in binance_hosts:
        candles = _fetch_binance_paginated(symbol, interval, limit, base_url)
        if candles:
            compact_cache = [
                [
                    c["open_time"],
                    c["open"],
                    c["high"],
                    c["low"],
                    c["close"],
                    round(c["quote_volume"], 2),
                    round(c["taker_buy_quote"], 2),
                ]
                for c in candles[-210:]
            ]
            with _CACHE_LOCK:
                cache_store[f"klines_{symbol}_{interval}"] = {
                    "timestamp": time.time(),
                    "iso": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "data": compact_cache,
                }
            return candles, "binance_spot"

    bybit_interval = "D" if interval == "1d" else "W"
    bybit_url = (
        f"https://api.bybit.com/v5/market/kline?category=spot&symbol={symbol}"
        f"&interval={bybit_interval}&limit={min(limit, 1000)}"
    )
    bb = http_get_json_resilient(bybit_url, timeout=10, max_retries=2)
    bb_list = bb.get("result", {}).get("list", []) if isinstance(bb, dict) and bb.get("retCode") == 0 else []
    if bb_list:
        candles = [
            {
                "open_time": float(c[0]),
                "open": float(c[1]),
                "high": float(c[2]),
                "low": float(c[3]),
                "close": float(c[4]),
                "volume": float(c[5]),
                "quote_volume": float(c[6]),
                "num_trades": 0.0,
                "taker_buy_base": float(c[5]) * 0.5,
                "taker_buy_quote": float(c[6]) * 0.5,
            }
            for c in reversed(bb_list)
        ]
        warnings.append(f"[EXCHANGE FALLBACK] {symbol} ({interval}) dialihkan ke Bybit Spot API.")
        return candles, "bybit_spot"

    with _CACHE_LOCK:
        cached = cache_store.get(f"klines_{symbol}_{interval}")
    if isinstance(cached, dict) and cached.get("data"):
        cache_ts = cached.get("timestamp")
        age_hrs = ((time.time() - float(cache_ts)) / 3600.0) if cache_ts else 999.0
        unpacked: list[dict[str, float]] = []
        for r in cached["data"]:
            if isinstance(r, list) and len(r) >= 7:
                unpacked.append(
                    {
                        "open_time": float(r[0]),
                        "open": float(r[1]),
                        "high": float(r[2]),
                        "low": float(r[3]),
                        "close": float(r[4]),
                        "volume": 0.0,
                        "quote_volume": float(r[5]),
                        "num_trades": 0.0,
                        "taker_buy_base": 0.0,
                        "taker_buy_quote": float(r[6]),
                    }
                )
            elif isinstance(r, list) and len(r) >= 6:
                unpacked.append(
                    {
                        "open_time": 0.0,
                        "open": float(r[0]),
                        "high": float(r[1]),
                        "low": float(r[2]),
                        "close": float(r[3]),
                        "volume": 0.0,
                        "quote_volume": float(r[4]),
                        "num_trades": 0.0,
                        "taker_buy_base": 0.0,
                        "taker_buy_quote": float(r[5]),
                    }
                )
            elif isinstance(r, dict):
                unpacked.append(r)
        if age_hrs > 24.0:
            warnings.append(
                f"[STALE CACHE WARNING >24h] {symbol} ({interval}) memakai cache usang ({age_hrs:.1f} jam) — ditandai data_stale."
            )
            return unpacked, "local_cache_stale"
        warnings.append(f"[CACHE FALLBACK] {symbol} ({interval}) memakai cache lokal ({age_hrs:.1f} jam).")
        return unpacked, "local_cache"

    warnings.append(f"[DATA MISSING] Tidak ada data candle untuk {symbol} ({interval}).")
    return [], "unavailable"


def fetch_defillama_data(
    cache_store: dict[str, Any], warnings: list[str]
) -> tuple[dict[str, dict[str, dict[str, Any]]], dict[str, dict[str, Any]]]:
    """Fetch DeFiLlama chain TVL and protocol fee summaries."""
    chains_by_gecko: dict[str, dict[str, Any]] = {}
    chains_by_name: dict[str, dict[str, Any]] = {}
    fees_by_slug: dict[str, dict[str, Any]] = {}

    def _index_chain(c: dict[str, Any]) -> None:
        gid = (c.get("gecko_id") or "").lower()
        cname = (c.get("name") or "").lower()
        if gid and (gid not in chains_by_gecko or (c.get("tvl") or 0) > (chains_by_gecko[gid].get("tvl") or 0)):
            chains_by_gecko[gid] = c
        if cname and (cname not in chains_by_name or (c.get("tvl") or 0) > (chains_by_name[cname].get("tvl") or 0)):
            chains_by_name[cname] = c

    parent_agg: dict[str, dict[str, Any]] = {}

    def _add_fee_totals(target: dict[str, Any], src: dict[str, Any]) -> None:
        target["total24h"] = float(target.get("total24h") or 0.0) + float(src.get("total24h") or 0.0)
        target["total7d"] = float(target.get("total7d") or 0.0) + float(src.get("total7d") or 0.0)
        target["total30d"] = float(target.get("total30d") or 0.0) + float(src.get("total30d") or 0.0)

    def _index_fee(p: dict[str, Any]) -> str:
        slug = (p.get("slug") or "").lower()
        name = (p.get("name") or "").lower()
        pp = (p.get("parentProtocol") or "").lower()
        if slug:
            fees_by_slug[slug] = p
        if name and name not in fees_by_slug:
            fees_by_slug[name] = p
        pkey = ""
        if pp.startswith("parent#"):
            pkey = pp.split("#", 1)[1].strip()
            if pkey:
                agg = parent_agg.setdefault(
                    pkey,
                    {
                        "slug": pkey,
                        "name": f"{pkey.title()} (Aggregated)",
                        "total24h": 0.0,
                        "total7d": 0.0,
                        "total30d": 0.0,
                    },
                )
                _add_fee_totals(agg, p)
        return pkey

    wanted_geckos = {(u.get("coingecko_id") or "").lower() for u in UNIVERSE if u.get("coingecko_id")}
    wanted_chain_names = {n.lower() for u in UNIVERSE for n in u.get("llama_chain_names", [])}

    chains = http_get_json_resilient(
        "https://api.llama.fi/v2/chains",
        timeout=12,
        warnings_out=warnings,
    )
    if isinstance(chains, list):
        filtered_chains = []
        for c in chains:
            if not isinstance(c, dict):
                continue
            _index_chain(c)
            gid = (c.get("gecko_id") or "").lower()
            cname = (c.get("name") or "").lower()
            if gid in wanted_geckos or cname in wanted_chain_names:
                filtered_chains.append(
                    {"gecko_id": c.get("gecko_id"), "name": c.get("name"), "tvl": c.get("tvl")}
                )
        with _CACHE_LOCK:
            cache_store["llama_chains_filtered"] = {
                "timestamp": time.time(),
                "iso": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "data": filtered_chains,
            }
    else:
        with _CACHE_LOCK:
            cached_chains = cache_store.get("llama_chains_filtered")
        if isinstance(cached_chains, dict) and isinstance(cached_chains.get("data"), list):
            warnings.append("[CACHE FALLBACK] Menggunakan cache lokal terfilter untuk `llama_chains_filtered`.")
            for c in cached_chains["data"]:
                if isinstance(c, dict):
                    _index_chain(c)

    fees_resp = http_get_json_resilient(
        "https://api.llama.fi/overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true&dataType=dailyFees",
        timeout=15,
        warnings_out=warnings,
    )
    wanted_slugs = {s.lower() for u in UNIVERSE for s in u.get("llama_fee_slugs", [])}
    if isinstance(fees_resp, dict):
        filtered_protocols = []
        for p in fees_resp.get("protocols", []):
            if not isinstance(p, dict):
                continue
            pkey = _index_fee(p)
            slug = (p.get("slug") or "").lower()
            name = (p.get("name") or "").lower()
            if slug in wanted_slugs or name in wanted_slugs or (pkey and pkey in wanted_slugs):
                filtered_protocols.append(
                    {
                        "slug": p.get("slug"),
                        "name": p.get("name"),
                        "parentProtocol": p.get("parentProtocol"),
                        "total24h": p.get("total24h"),
                        "total7d": p.get("total7d"),
                        "total30d": p.get("total30d"),
                    }
                )
        with _CACHE_LOCK:
            cache_store["llama_fees_filtered"] = {
                "timestamp": time.time(),
                "iso": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "data": filtered_protocols,
            }
    else:
        with _CACHE_LOCK:
            cached_fees = cache_store.get("llama_fees_filtered")
        if isinstance(cached_fees, dict) and isinstance(cached_fees.get("data"), list):
            warnings.append("[CACHE FALLBACK] Menggunakan cache lokal terfilter untuk `llama_fees_filtered`.")
            for p in cached_fees["data"]:
                if isinstance(p, dict):
                    _index_fee(p)

    for pkey, agg in parent_agg.items():
        if pkey not in fees_by_slug:
            fees_by_slug[pkey] = agg

    return {"by_gecko": chains_by_gecko, "by_name": chains_by_name}, fees_by_slug


def calc_fundamental_valuation(
    market_cap: float | None,
    fdv: float | None,
    tvl: float,
    fees_30d: float,
    fees_7d: float = 0.0,
) -> dict[str, Any]:
    """Compute revenue-backed crypto valuation multiples (P/F, FDV/PF, Fee Yield %)."""
    fees_ann = 0.0
    if fees_30d and fees_30d > 0.0:
        fees_ann = float(fees_30d) * (365.0 / 30.0)
    elif fees_7d and fees_7d > 0.0:
        fees_ann = float(fees_7d) * (365.0 / 7.0)

    pf_ratio = None
    fdv_pf_ratio = None
    fee_yield_pct = None
    if fees_ann >= 100_000.0 and market_cap and market_cap > 0.0:
        pf_ratio = round(float(market_cap) / fees_ann, 1)
        fee_yield_pct = round((fees_ann / float(market_cap)) * 100.0, 2)
        if fdv and fdv > 0.0:
            fdv_pf_ratio = round(float(fdv) / fees_ann, 1)

    mcap_tvl_ratio = None
    if tvl and tvl >= 1_000_000.0 and market_cap and market_cap > 0.0:
        mcap_tvl_ratio = round(float(market_cap) / float(tvl), 2)

    if pf_ratio is None:
        tier = "NO_FEE_DATA"
    elif fees_30d >= 500_000.0 and pf_ratio <= 40.0 and (fdv_pf_ratio is None or fdv_pf_ratio <= 85.0):
        tier = "HIGH_CASHFLOW_VALUE"
    elif fees_30d >= 200_000.0 and pf_ratio <= 120.0 and (fdv_pf_ratio is None or fdv_pf_ratio <= 200.0):
        tier = "FAIR_REVENUE_VALUATION"
    elif pf_ratio >= 500.0 or (fdv_pf_ratio is not None and fdv_pf_ratio >= 800.0):
        tier = "OVERVALUED_HYPE_MULTIPLE"
    else:
        tier = "NEUTRAL_VALUATION"

    return {
        "fees_annualized_usd": round(fees_ann, 2) if fees_ann > 0.0 else None,
        "pf_ratio": pf_ratio,
        "fdv_pf_ratio": fdv_pf_ratio,
        "fee_yield_pct": fee_yield_pct,
        "mcap_tvl_ratio": mcap_tvl_ratio,
        "fundamental_value_tier": tier,
    }


def calc_sma(values: list[float], period: int) -> float | None:
    """Calculate Simple Moving Average over the trailing period."""
    if len(values) < period:
        return None
    return sum(values[-period:]) / period


def calc_ema_series(values: list[float], period: int) -> list[float]:
    """Calculate full Exponential Moving Average series."""
    if len(values) < period:
        return []
    k = 2.0 / (period + 1)
    sma_init = sum(values[:period]) / period
    series = [sma_init]
    for price in values[period:]:
        series.append(price * k + series[-1] * (1.0 - k))
    return series


def calc_ema(values: list[float], period: int) -> float | None:
    """Return latest EMA value."""
    series = calc_ema_series(values, period)
    return series[-1] if series else None


def calc_rsi_series(closes: list[float], period: int = 14) -> list[float | None]:
    """Calculate Wilder's smoothed RSI series aligned with closes length."""
    n = len(closes)
    result: list[float | None] = [None] * n
    if n <= period:
        return result

    gains: list[float] = []
    losses: list[float] = []
    for i in range(1, period + 1):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    def to_rsi(ag: float, al: float) -> float:
        if al == 0.0:
            return 100.0 if ag > 0.0 else 50.0
        rs = ag / al
        return 100.0 - (100.0 / (1.0 + rs))

    result[period] = to_rsi(avg_gain, avg_loss)
    for i in range(period + 1, n):
        diff = closes[i] - closes[i - 1]
        gain = max(diff, 0.0)
        loss = max(-diff, 0.0)
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
        result[i] = to_rsi(avg_gain, avg_loss)

    return result


def calc_macd(closes: list[float]) -> dict[str, float | None]:
    """Calculate MACD (12, 26, 9) latest line, signal, and histogram."""
    if len(closes) < 35:
        return {"line": None, "signal": None, "histogram": None}
    ema12 = calc_ema_series(closes, 12)
    ema26 = calc_ema_series(closes, 26)
    offset = len(ema12) - len(ema26)
    macd_line_series = [ema12[i + offset] - ema26[i] for i in range(len(ema26))]
    signal_series = calc_ema_series(macd_line_series, 9)
    if not signal_series:
        return {"line": None, "signal": None, "histogram": None}
    line = macd_line_series[-1]
    sig = signal_series[-1]
    return {"line": line, "signal": sig, "histogram": line - sig}


def calc_atr(highs: list[float], lows: list[float], closes: list[float], period: int = 14) -> float | None:
    """Calculate Wilder's Average True Range (ATR)."""
    if len(closes) <= period or len(highs) != len(closes) or len(lows) != len(closes):
        return None
    trs: list[float] = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    if len(trs) < period:
        return None
    atr = sum(trs[:period]) / period
    for tr in trs[period:]:
        atr = (atr * (period - 1) + tr) / period
    return atr


def calc_spot_cvd_metrics(closed_k1d: list[dict[str, float]]) -> dict[str, Any]:
    """Compute Spot Cumulative Volume Delta (CVD) and 7D taker buy absorption."""
    if len(closed_k1d) < 7:
        return {
            "taker_buy_ratio_7d": None,
            "taker_buy_pct_7d": None,
            "cvd_net_7d_usd": None,
            "cvd_absorption": False,
        }

    deltas: list[float] = []
    cvd_series: list[float] = []
    running = 0.0
    for c in closed_k1d:
        qv = c["quote_volume"]
        tbq = c.get("taker_buy_quote", qv * 0.5)
        delta_usd = 2.0 * tbq - qv
        deltas.append(delta_usd)
        running += delta_usd
        cvd_series.append(running)

    q7 = sum(c["quote_volume"] for c in closed_k1d[-7:])
    tb7 = sum(c.get("taker_buy_quote", c["quote_volume"] * 0.5) for c in closed_k1d[-7:])
    ratio_7d = (tb7 / q7) if q7 > 0 else 0.5
    pct_7d = round(ratio_7d * 100.0, 1)
    net_7d = round(sum(deltas[-7:]), 0)

    absorption = False
    if len(closed_k1d) >= 30:
        recent_idx = min(range(len(closed_k1d) - 10, len(closed_k1d)), key=lambda i: closed_k1d[i]["low"])
        prev_idx = min(range(len(closed_k1d) - 30, len(closed_k1d) - 10), key=lambda i: closed_k1d[i]["low"])
        min_low_last_10 = closed_k1d[recent_idx]["low"]
        min_low_prev_20 = closed_k1d[prev_idx]["low"]
        min_low_last_20 = min(c["low"] for c in closed_k1d[-20:])
        divergence_cvd = (min_low_last_10 <= min_low_prev_20 * 1.02) and (cvd_series[recent_idx] > cvd_series[prev_idx])
        passive_bid_support = (pct_7d >= 50.8) and (closed_k1d[-1]["close"] <= min_low_last_20 * 1.06)
        absorption = bool(divergence_cvd or passive_bid_support)

    return {
        "taker_buy_ratio_7d": round(ratio_7d, 4),
        "taker_buy_pct_7d": pct_7d,
        "cvd_net_7d_usd": net_7d,
        "cvd_absorption": absorption,
    }


def calc_wyckoff_sfp(closed_k1d: list[dict[str, float]]) -> dict[str, Any]:
    """Detect confirmed bullish Swing Failure Pattern / Wyckoff Spring across recent 3 closed daily bars."""
    empty = {
        "wyckoff_sfp_bullish": False,
        "sfp_wick_ratio": None,
        "sfp_vol_ratio": None,
        "sfp_sweep_level": None,
        "sfp_bars_ago": None,
    }
    if len(closed_k1d) < 35:
        return empty

    n = len(closed_k1d)
    latest_close = float(closed_k1d[-1]["close"])
    for idx in range(n - 1, n - 4, -1):
        c = closed_k1d[idx]
        prior_low_30 = min(x["low"] for x in closed_k1d[idx - 30 : idx])
        swept_below = c["low"] < prior_low_30
        reclaimed_above = c["close"] > prior_low_30
        still_holding = latest_close > prior_low_30
        if not (swept_below and reclaimed_above and still_holding):
            continue
        c_open = c.get("open", c["close"])
        body = max(abs(c["close"] - c_open), c["close"] * 0.005)
        lower_wick = max(0.0, min(c_open, c["close"]) - c["low"])
        wick_ratio = lower_wick / body if body > 0 else 0.0
        bar_range = max(c["high"] - c["low"], c["close"] * 0.005)
        close_loc = (c["close"] - c["low"]) / bar_range
        lower_wick_share = lower_wick / bar_range
        avg_vol_20 = statistics.mean(x["quote_volume"] for x in closed_k1d[idx - 20 : idx])
        vol_ratio = (c["quote_volume"] / avg_vol_20) if avg_vol_20 > 0 else 1.0
        if (
            close_loc >= 0.55
            and lower_wick_share >= 0.40
            and ((wick_ratio >= 2.0 and vol_ratio >= 1.20) or (wick_ratio >= 3.0 and vol_ratio >= 1.0))
        ):
            return {
                "wyckoff_sfp_bullish": True,
                "sfp_wick_ratio": round(wick_ratio, 2),
                "sfp_vol_ratio": round(vol_ratio, 2),
                "sfp_sweep_level": round(prior_low_30, 4),
                "sfp_bars_ago": (n - 1) - idx,
            }
    return empty


def calc_cmf_and_amihud(closed_k1d: list[dict[str, float]]) -> dict[str, Any]:
    """Compute 20D Chaikin Money Flow (passive limit absorption) & 30D Amihud Illiquidity (% move per $1M)."""
    cmf_20d: float | None = None
    cmf_passive_absorption = False
    if len(closed_k1d) >= 20:
        mfv_sum = 0.0
        vol_sum = 0.0
        for c in closed_k1d[-20:]:
            h = float(c.get("high") or 0.0)
            l = float(c.get("low") or 0.0)
            cl = float(c.get("close") or 0.0)
            qv = float(c.get("quote_volume") or 0.0)
            if qv <= 0.0:
                continue
            rng = h - l
            clv = ((cl - l) - (h - cl)) / rng if rng > 1e-12 else 0.0
            mfv_sum += clv * qv
            vol_sum += qv
        if vol_sum > 0.0:
            cmf_val = max(-1.0, min(1.0, mfv_sum / vol_sum))
            cmf_20d = round(cmf_val, 4)
            min_low_20 = min(float(x.get("low") or cl) for x in closed_k1d[-20:])
            cmf_passive_absorption = bool(cmf_val >= 0.04 and float(closed_k1d[-1]["close"]) <= min_low_20 * 1.12)

    amihud_30d: float | None = None
    if len(closed_k1d) >= 31:
        ratios: list[float] = []
        win = closed_k1d[-31:]
        for i in range(1, len(win)):
            c_prev = float(win[i - 1].get("close") or 0.0)
            c_cur = float(win[i].get("close") or 0.0)
            qv = float(win[i].get("quote_volume") or 0.0)
            if c_prev > 0.0 and c_cur > 0.0 and qv > 0.0:
                abs_ret_pct = abs((c_cur / c_prev) - 1.0) * 100.0
                vol_m = max(0.05, qv / 1_000_000.0)
                ratios.append(min(25.0, abs_ret_pct / vol_m))
        if ratios:
            amihud_30d = round(statistics.mean(ratios), 4)

    clv_1d: float | None = None
    lower_wick_ratio_1d: float | None = None
    seller_exhaustion_reclaim = False
    if len(closed_k1d) >= 2:
        last = closed_k1d[-1]
        prev = closed_k1d[-2]
        h_l = float(last.get("high") or 0.0)
        l_l = float(last.get("low") or 0.0)
        c_l = float(last.get("close") or 0.0)
        o_l = float(last.get("open", c_l) or c_l)
        prev_c = float(prev.get("close") or c_l)
        rng_l = h_l - l_l
        clv_val = ((c_l - l_l) - (h_l - c_l)) / rng_l if rng_l > 1e-12 else 0.0
        clv_1d = round(max(-1.0, min(1.0, clv_val)), 4)
        body_l = max(abs(c_l - o_l), max(c_l, 1e-9) * 0.002)
        lower_wick = max(0.0, min(o_l, c_l) - l_l)
        lw_ratio = lower_wick / body_l if body_l > 0.0 else 0.0
        lower_wick_ratio_1d = round(lw_ratio, 2)
        seller_exhaustion_reclaim = bool(
            (clv_val >= 0.05 and c_l >= prev_c) or (lw_ratio >= 1.25 and clv_val >= -0.10)
        )

    return {
        "cmf_20d": cmf_20d,
        "cmf_passive_absorption": cmf_passive_absorption,
        "amihud_illiq_30d": amihud_30d,
        "clv_1d": clv_1d,
        "lower_wick_ratio_1d": lower_wick_ratio_1d,
        "seller_exhaustion_reclaim": seller_exhaustion_reclaim,
    }


def calc_abdi_ranaldo_and_cgw(
    closed_k1d: list[dict[str, float]],
    max_spread_bps: float = 250.0,
) -> dict[str, Any]:
    """Compute Abdi & Ranaldo (2017, RFS) 21D CHL Effective Bid-Ask Spread & Campbell-Grossman-Wang (1993, QJE) Volume-Shock Reversal."""
    ar_spread_21d_bps: float | None = None
    ar_spread_illiquid_alert = False
    if len(closed_k1d) >= 22:
        win_ar = closed_k1d[-22:]
        ar_vals: list[float] = []
        for i in range(1, len(win_ar)):
            prev_b = win_ar[i - 1]
            cur_b = win_ar[i]
            hp, lp, cp = float(prev_b.get("high") or 0.0), float(prev_b.get("low") or 0.0), float(prev_b.get("close") or 0.0)
            hc, lc = float(cur_b.get("high") or 0.0), float(cur_b.get("low") or 0.0)
            if hp > 0.0 and lp > 0.0 and cp > 0.0 and hc > 0.0 and lc > 0.0:
                eta_p = 0.5 * (math.log(hp) + math.log(lp))
                eta_c = 0.5 * (math.log(hc) + math.log(lc))
                ln_cp = math.log(cp)
                prod = (ln_cp - eta_p) * (ln_cp - eta_c)
                ar_vals.append(2.0 * math.sqrt(max(0.0, prod)) * 10000.0)
        if len(ar_vals) >= 15:
            ar_mean = statistics.mean(ar_vals)
            ar_spread_21d_bps = round(ar_mean, 1)
            ar_spread_illiquid_alert = bool(ar_mean >= float(max_spread_bps))

    cgw_rvol_3d: float | None = None
    cgw_vol_reversal: float | None = None
    cgw_capitulation_reversal = False
    if len(closed_k1d) >= 31:
        win_cgw = closed_k1d[-30:]
        qvols_30 = [float(c.get("quote_volume") or 0.0) for c in win_cgw]
        v30 = statistics.mean(qvols_30)
        v3 = statistics.mean(qvols_30[-3:])
        c_start = float(closed_k1d[-4].get("close") or 0.0)
        c_end = float(closed_k1d[-1].get("close") or 0.0)
        if v30 > 0.0 and c_start > 0.0 and c_end > 0.0:
            rvol = v3 / v30
            r3_pct = math.log(c_end / c_start) * 100.0
            cgw_val = (-r3_pct) * math.log(max(0.25, rvol))
            cgw_rvol_3d = round(rvol, 2)
            cgw_vol_reversal = round(cgw_val, 3)
            cgw_capitulation_reversal = bool(cgw_val >= 2.0 and rvol >= 1.15)

    return {
        "ar_spread_21d_bps": ar_spread_21d_bps,
        "ar_spread_max_bps": round(float(max_spread_bps), 1),
        "ar_spread_illiquid_alert": ar_spread_illiquid_alert,
        "cgw_rvol_3d": cgw_rvol_3d,
        "cgw_vol_reversal": cgw_vol_reversal,
        "cgw_capitulation_reversal": cgw_capitulation_reversal,
    }


def is_outlier_price_anomaly(
    live_price: float | None,
    ref_price: float | None,
    max_jump_pct: float = 35.0,
) -> bool:
    """Detect single-tick API/flash-wick price glitches deviating > max_jump_pct from reference close (v12.9.0)."""
    if live_price is None or ref_price is None:
        return False
    lp, rp = float(live_price), float(ref_price)
    if lp <= 0.0 or rp <= 0.0:
        return True
    return abs((lp - rp) / rp) * 100.0 > float(max_jump_pct)


def calc_data_completeness_mult(
    asset: dict[str, Any],
    config: dict[str, Any] | None = None,
) -> float:
    """Apply uncertainty haircut (0.75x) when >30% key external data fields are missing due to API rate-limits (v12.9.0)."""
    cfg = config or DEFAULT_CONFIG
    keys = ("price", "atr_14", "ema50_1d", "cmf_20d", "orderbook", "circulating_supply_pct")
    present = sum(1 for k in keys if asset.get(k) is not None)
    ratio = present / float(len(keys))
    if ratio < 0.50:
        return float(cfg.get("data_uncertainty_haircut_mult", DEFAULT_CONFIG["data_uncertainty_haircut_mult"]))
    return 1.0


def _resolve_telegram_credentials(cfg: dict[str, Any] | None) -> tuple[bool, str, str]:
    """Resolve Telegram enabled flag, bot_token, and chat_id across flat config, env vars, and legacy nested dict."""
    notif = ((cfg or {}).get("notifications") or {}) if isinstance(cfg, dict) else {}
    legacy_tg = notif.get("telegram") if isinstance(notif.get("telegram"), dict) else {}
    enabled = bool(notif.get("enabled") or legacy_tg.get("enabled"))
    token = str(
        os.environ.get("TELEGRAM_BOT_TOKEN")
        or notif.get("telegram_bot_token")
        or legacy_tg.get("bot_token")
        or ""
    ).strip()
    chat_id = str(
        os.environ.get("TELEGRAM_CHAT_ID")
        or notif.get("telegram_chat_id")
        or legacy_tg.get("chat_id")
        or ""
    ).strip()
    return enabled, token, chat_id


def _dispatch_error_heartbeat(context_lbl: str, exc: Exception) -> None:
    """Send emergency failure heartbeat to Telegram when scheduled scan/monitor crashes unexpectedly (v12.9.0)."""
    try:
        import ops_analytics as _oa_err

        job_k = "monitor_3h" if "monitor" in str(context_lbl).lower() else "daily_scan"
        _oa_err.record_system_heartbeat(BASE_DIR, job=job_k, ok=False, error_msg=f"{type(exc).__name__}: {str(exc)[:200]}")
    except Exception:
        pass
    try:
        cfg = load_scanner_config()
        tg_enabled, tg_token, tg_chat = _resolve_telegram_credentials(cfg)
        if tg_enabled and tg_token and tg_chat:
            msg = (
                f"🚨 <b>EMERGENCY HEARTBEAT — Quant Science v{SCANNER_VERSION}</b>\n"
                f"<i>{context_lbl} gagal dijalankan!</i>\n\n"
                f"<code>{type(exc).__name__}: {str(exc)[:260]}</code>\n"
                f"Periksa koneksi internet / log lokal segera."
            )
            _send_telegram_message(tg_token, tg_chat, msg)
    except Exception:
        pass


def calc_equity_curve_ema(eq_values: list[float], span: int = 30) -> float | None:
    """Compute exponential moving average of portfolio equity curve for Self-Adaptive Regime Filter (v12.5.0)."""
    if not eq_values or span <= 0:
        return None
    alpha = 2.0 / (float(span) + 1.0)
    ema = float(eq_values[0])
    for v in eq_values[1:]:
        ema = alpha * float(v) + (1.0 - alpha) * ema
    return round(ema, 2)


def resolve_dynamic_compounding_fraction(
    config: dict[str, Any] | None = None,
    eq_above_ema: bool | None = None,
    btc_above_ema50: bool | None = None,
) -> float:
    """Resolve regime-adaptive profit compounding fraction (Quant Science v12.6.0): 75% Bull+HotHand / 50% Neutral / 35% Below EMA."""
    cfg = config or DEFAULT_CONFIG
    base_frac = max(0.0, min(1.0, float(cfg.get("compounding_profit_fraction", DEFAULT_CONFIG["compounding_profit_fraction"]))))
    if base_frac <= 0.0 or not bool(cfg.get("dynamic_compounding_enabled", DEFAULT_CONFIG["dynamic_compounding_enabled"])):
        return base_frac
    bull_frac = max(0.0, min(1.0, float(cfg.get("compounding_bull_fraction", DEFAULT_CONFIG["compounding_bull_fraction"]))))
    bear_frac = max(0.0, min(1.0, float(cfg.get("compounding_bear_fraction", DEFAULT_CONFIG["compounding_bear_fraction"]))))
    if eq_above_ema is False:
        return bear_frac
    if eq_above_ema is True and btc_above_ema50 is True:
        return bull_frac
    return base_frac


def calc_compounding_capital_base(
    initial_capital: float,
    current_equity: float,
    config: dict[str, Any] | None = None,
) -> float:
    """Compute Half-Kelly / Fractional Profit Compounding capital base (Quant Science v12.4.0).

    - When compounding_profit_fraction <= 0: static initial_capital (v12.3.0 behavior).
    - When current_equity >= initial_capital: initial_capital + frac * (current_equity - initial_capital),
      compounding 50% of realized/MTM gains while locking 50% as cash cushion.
    - When current_equity < initial_capital: shrinks sizing base proportionally during drawdowns,
      floored at compounding_floor_ratio * initial_capital (default 25%).
    """
    cfg = config or DEFAULT_CONFIG
    init_c = max(1.0, float(initial_capital))
    frac = max(0.0, min(1.0, float(cfg.get("compounding_profit_fraction", DEFAULT_CONFIG["compounding_profit_fraction"]))))
    if frac <= 0.0:
        return round(init_c, 2)
    eq = float(current_equity)
    floor_ratio = max(0.10, min(1.0, float(cfg.get("compounding_floor_ratio", DEFAULT_CONFIG["compounding_floor_ratio"]))))
    if eq >= init_c:
        return round(init_c + frac * (eq - init_c), 2)
    return round(max(init_c * floor_ratio, eq), 2)


def calc_real_money_compounding_base(
    net_contributed_usd: float,
    real_equity_usd: float,
    config: dict[str, Any] | None = None,
    eq_above_ema: bool | None = None,
    btc_above_ema50: bool | None = None,
    adaptive_small_cap: bool = True,
) -> float:
    """Compute deposit-aware Dynamic Compounding capital base for Real Money (Tokocrypto).

    - Stage 1/2 (adaptive_small_cap and equity <= $500): returns 100% of real_equity_usd
      so small monthly top-ups (e.g., Rp 500rb) remain fully deployable.
    - Stage 3 (equity > $500): preserves 100% of net_contributed_usd as principal and
      applies Dynamic Compounding (75% Bull / 50% Neutral / 35% Bear) only to profit.
    """
    eq = max(0.0, float(real_equity_usd))
    if eq <= 0.0:
        return 0.0
    if adaptive_small_cap and eq <= 500.0:
        return round(eq, 2)
    principal = max(1.0, float(net_contributed_usd) if float(net_contributed_usd) > 0.0 else eq)
    eff_frac = resolve_dynamic_compounding_fraction(
        config, eq_above_ema=eq_above_ema, btc_above_ema50=btc_above_ema50
    )
    return calc_compounding_capital_base(
        principal, eq, config={**(config or DEFAULT_CONFIG), "compounding_profit_fraction": eff_frac}
    )


def evaluate_macro_capitulation_sniper(
    btc_klines_1d: list[dict[str, Any]] | None,
    config: dict[str, Any] | None = None,
    btc_above_ema50: bool | None = None,
) -> dict[str, Any]:
    """Evaluate Quant Science v12.11.0 #6A Macro Capitulation Sniper (BTC/ETH Spot) & DCA Cash Guidance.

    Triggers ONLY during extreme macro-cycle crashes:
      - BTC close <= cap_sniper_dd_pct (default -55.0%) from 2-year rolling ATH (730D high), AND
      - BTC close < EMA200 (1D).
    Deploys 20% of available cash in 3 monthly tranches (50% BTC / 50% ETH Spot), trailed with -22% macro stop
    once recovered above EMA200 and >= +25% above avg entry.
    """
    cfg = config or DEFAULT_CONFIG
    enabled = bool(cfg.get("cap_sniper_enabled", DEFAULT_CONFIG["cap_sniper_enabled"]))
    dd_thresh = float(cfg.get("cap_sniper_dd_pct", DEFAULT_CONFIG["cap_sniper_dd_pct"]))
    alloc_pct = float(cfg.get("cap_sniper_alloc_pct", DEFAULT_CONFIG["cap_sniper_alloc_pct"]))
    trail_pct = float(cfg.get("cap_sniper_trail_pct", DEFAULT_CONFIG["cap_sniper_trail_pct"]))
    tranches = max(1, int(cfg.get("cap_sniper_tranches", DEFAULT_CONFIG["cap_sniper_tranches"])))
    spacing_d = max(7, int(cfg.get("cap_sniper_spacing_days", DEFAULT_CONFIG["cap_sniper_spacing_days"])))
    cap_targets_cfg = [str(s).upper() for s in (cfg.get("cap_sniper_targets") or DEFAULT_CONFIG["cap_sniper_targets"]) if str(s).strip()]
    if not cap_targets_cfg:
        cap_targets_cfg = ["BTC"]
    targets_lbl = "100% BTC Spot" if cap_targets_cfg == ["BTC"] else " + ".join(f"{int(round(100 / len(cap_targets_cfg)))}% {s}" for s in cap_targets_cfg) + " Spot"

    rows = list(btc_klines_1d or [])
    closed = rows[:-1] if len(rows) > 35 else rows
    btc_price = float(closed[-1]["close"]) if closed else 0.0
    highs_2y = [float(b.get("high") or b.get("close") or 0.0) for b in closed[-730:]]
    btc_ath_2y = max(highs_2y) if highs_2y else 0.0
    dd_pct = round(((btc_price - btc_ath_2y) / btc_ath_2y) * 100.0, 2) if (btc_ath_2y > 0.0 and btc_price > 0.0) else 0.0

    closes_all = [float(b.get("close") or 0.0) for b in closed if float(b.get("close") or 0.0) > 0.0]
    ema200_val: float | None = None
    if len(closes_all) >= 200:
        ema_series = calc_ema_series(closes_all, 200)
        if ema_series and ema_series[-1] is not None:
            ema200_val = round(float(ema_series[-1]), 2)
    btc_below_ema200 = bool(ema200_val is not None and btc_price > 0.0 and btc_price < ema200_val)

    triggered = bool(enabled and btc_price > 0.0 and btc_ath_2y > 0.0 and dd_pct <= dd_thresh and btc_below_ema200)
    dist_to_trigger = round(dd_pct - dd_thresh, 2) if btc_ath_2y > 0.0 else None

    if triggered:
        status = "TRIGGERED"
        action_label = (
            f"🎯 CAPITULATION SNIPER AKTIF: Cicil {round(alloc_pct * 100.0 / tranches, 1):.1f}% kas "
            f"(1/{tranches} dari {int(round(alloc_pct * 100))}% · {targets_lbl})"
        )
        dca_cash_guidance = f"🎯 CRASH EKSTREM ({dd_thresh:.0f}% ATH): Gunakan {int(round(alloc_pct * 100))}% kas ({tranches}× cicilan) untuk Cap Sniper {targets_lbl}; sisa kas tetap parkir."
    elif btc_above_ema50 is False:
        status = "STANDBY_BEAR"
        action_label = f"🛡️ STANDBY ({dd_pct:+.1f}% vs trigger {dd_thresh:.0f}% ATH 2Y)"
        dca_cash_guidance = "🧊 BEAR / STAND ASIDE: Parkir setoran DCA bulanan di kas (IDR/USDT) sebagai War-Chest · Siaga Cap Sniper (-55% ATH) & Bull Flip."
    else:
        status = "STANDBY_BULL"
        action_label = f"🛡️ STANDBY ({dd_pct:+.1f}% vs trigger {dd_thresh:.0f}% ATH 2Y)"
        dca_cash_guidance = "🚀 BULL REGIME: Siap tembakkan kas & War-Chest pada sinyal Breakout Rank #1–#6."

    return {
        "enabled": enabled,
        "status": status,
        "triggered": triggered,
        "btc_price": round(btc_price, 2),
        "btc_ath_2y": round(btc_ath_2y, 2),
        "btc_dd_from_ath_pct": dd_pct,
        "threshold_pct": dd_thresh,
        "distance_to_trigger_pct": dist_to_trigger,
        "btc_ema200": ema200_val,
        "btc_below_ema200": btc_below_ema200,
        "alloc_pct": round(alloc_pct * 100.0, 1),
        "tranches": tranches,
        "spacing_days": spacing_d,
        "macro_trail_pct": round(trail_pct * 100.0, 1),
        "targets": cap_targets_cfg,
        "action_label": action_label,
        "dca_cash_guidance": dca_cash_guidance,
    }


def _estimate_live_paper_equity(
    paper_wallet: dict[str, Any],
    open_positions: list[dict[str, Any]],
    assets_by_sym: dict[str, dict[str, Any]] | None = None,
) -> float:
    """Estimate current live Mark-to-Market equity (cash + open positions) for compounding sizing."""
    init_cap = float(paper_wallet.get("initial_balance_usd", 10000.0))
    cash = float(paper_wallet.get("cash_balance_usd", init_cap))
    by_sym = assets_by_sym or {}
    mtm = 0.0
    for p in open_positions:
        sym = (p.get("symbol") or "").upper()
        rem_qty = float(p.get("remaining_qty") or 0.0)
        live_px = float(
            (by_sym.get(sym) or {}).get("price")
            or p.get("avg_entry_price")
            or p.get("reference_spot_price")
            or 0.0
        )
        if rem_qty > 0.0 and live_px > 0.0:
            mtm += rem_qty * live_px
        else:
            mtm += float(p.get("cost_basis_remaining_usd") or 0.0)
    return round(max(0.0, cash + mtm), 2)


def cap_initial_stop_price(entry_price: float, stop_price: float, max_sl_pct: float = 20.0) -> float:
    """Enforce a maximum initial cut-loss distance (%) below entry without mutating trailing highs."""
    if entry_price <= 0.0 or stop_price <= 0.0 or max_sl_pct <= 0.0:
        return round(max(0.0001, stop_price), 6)
    floor_px = entry_price * (1.0 - (max_sl_pct / 100.0))
    return round(max(0.0001, max(float(stop_price), floor_px)), 6)


def calc_vol_target_alloc_pct(
    entry_price: float,
    stop_price: float,
    config: dict[str, Any] | None = None,
    fallback_alloc_pct: float = 12.0,
) -> float:
    """Compute Carver Volatility-Normalized Risk-Parity allocation (% of capital) for Trend/Rotation sleeves."""
    cfg = config or DEFAULT_CONFIG
    if not bool(cfg.get("vol_target_sizing_enabled", DEFAULT_CONFIG["vol_target_sizing_enabled"])):
        return float(fallback_alloc_pct)
    if entry_price <= 0.0 or stop_price <= 0.0 or stop_price >= entry_price:
        return float(fallback_alloc_pct)
    target_risk = float(cfg.get("vol_target_risk_pct", DEFAULT_CONFIG["vol_target_risk_pct"]))
    min_a = float(cfg.get("vol_target_min_alloc_pct", DEFAULT_CONFIG["vol_target_min_alloc_pct"]))
    max_a = float(cfg.get("vol_target_max_alloc_pct", DEFAULT_CONFIG["vol_target_max_alloc_pct"]))
    stop_dist_pct = max(3.0, ((entry_price - stop_price) / entry_price) * 100.0)
    return round(min(max_a, max(min_a, (target_risk / stop_dist_pct) * 100.0)), 2)


def calc_donchian_chandelier(
    closed_k1d: list[dict[str, float]],
    atr_14: float | None,
    cmf_20d: float | None = None,
    donchian_days: int = 20,
    chandelier_days: int = 22,
    atr_mult: float = 3.5,
) -> dict[str, Any]:
    """Compute strictly causal Donchian N-day High Breakout & Chuck LeBeau Chandelier Exit stop."""
    donchian_high: float | None = None
    donchian_breakout_pct: float | None = None
    donchian_breakout_bull = False
    chandelier_high: float | None = None
    chandelier_stop: float | None = None
    trend_score: float | None = None

    n = len(closed_k1d)
    if n >= donchian_days + 1:
        prior_highs = [float(c.get("high") or 0.0) for c in closed_k1d[-(donchian_days + 1) : -1]]
        last_close = float(closed_k1d[-1].get("close") or 0.0)
        hi_prev = max(prior_highs) if prior_highs else 0.0
        if hi_prev > 0.0 and last_close > 0.0:
            donchian_high = round(hi_prev, 6)
            bo_pct = ((last_close - hi_prev) / hi_prev) * 100.0
            donchian_breakout_pct = round(bo_pct, 2)
            donchian_breakout_bull = bool(last_close > hi_prev)
            trend_score = round(bo_pct + 4.0 * float(cmf_20d or 0.0), 3)

    if n >= chandelier_days and atr_14 is not None and float(atr_14) > 0.0:
        ch_highs = [float(c.get("high") or 0.0) for c in closed_k1d[-chandelier_days:]]
        hi_ch = max(ch_highs) if ch_highs else 0.0
        if hi_ch > 0.0:
            chandelier_high = round(hi_ch, 6)
            chandelier_stop = round(max(0.0001, hi_ch - float(atr_mult) * float(atr_14)), 6)

    high10_prev: float | None = None
    if n >= 11:
        p10 = [float(c.get("high") or 0.0) for c in closed_k1d[-11:-1]]
        if p10 and max(p10) > 0.0:
            high10_prev = round(max(p10), 6)

    ret_28d_pct: float | None = None
    sharpe_mom_28d: float | None = None
    if n >= 29:
        c_now = float(closed_k1d[-1].get("close") or 0.0)
        c_28 = float(closed_k1d[-29].get("close") or 0.0)
        if c_now > 0.0 and c_28 > 0.0:
            r28 = (c_now - c_28) / c_28
            ret_28d_pct = round(r28 * 100.0, 2)
            d_rets = [
                (float(closed_k1d[k]["close"]) - float(closed_k1d[k - 1]["close"])) / float(closed_k1d[k - 1]["close"])
                for k in range(n - 28, n)
                if float(closed_k1d[k - 1].get("close") or 0.0) > 0.0
            ]
            sd28 = statistics.stdev(d_rets) if len(d_rets) >= 10 else 0.0
            sharpe_mom_28d = round(r28 / (sd28 * math.sqrt(28.0)), 4) if sd28 > 1e-9 else 0.0

    return {
        "donchian_high_20d": donchian_high,
        "donchian_breakout_pct": donchian_breakout_pct,
        "donchian_breakout_bull": donchian_breakout_bull,
        "chandelier_high_22d": chandelier_high,
        "chandelier_stop_price": chandelier_stop,
        "trend_breakout_score": trend_score,
        "high10_prev": high10_prev,
        "ret_28d_pct": ret_28d_pct,
        "sharpe_mom_28d": sharpe_mom_28d,
    }


def calc_anchored_vwap(
    highs: list[float], lows: list[float], closes: list[float], quote_vols: list[float]
) -> dict[str, float | None]:
    """Compute Anchored VWAP from 90D High and 52W Low structural pivots."""
    n = len(closes)
    if n == 0 or len(quote_vols) != n:
        return {"avwap_90d_high": None, "avwap_52w_low": None}

    def _avwap_from(start_idx: int) -> float:
        num = 0.0
        den = 0.0
        for i in range(start_idx, n):
            tp = (highs[i] + lows[i] + closes[i]) / 3.0
            qv = quote_vols[i]
            num += tp * qv
            den += qv
        return (num / den) if den > 0 else closes[start_idx]

    start_90 = max(0, n - 90)
    idx_90_hi = max(range(start_90, n), key=lambda i: highs[i])

    start_250 = max(0, n - 250)
    idx_52w_lo = min(range(start_250, n), key=lambda i: lows[i])

    return {
        "avwap_90d_high": round(_avwap_from(idx_90_hi), 4),
        "avwap_52w_low": round(_avwap_from(idx_52w_lo), 4),
    }


def calc_poc_migration_and_avwap_band(
    highs: list[float], lows: list[float], closes: list[float], quote_vols: list[float]
) -> dict[str, Any]:
    """Measure 60D->30D Point-of-Control migration and Capitulation Anchored VWAP reclaim."""
    n = len(closes)
    if n < 60 or len(quote_vols) != n:
        return {
            "poc_prior_60d": None,
            "poc_recent_30d": None,
            "poc_migration_pct": None,
            "poc_accumulation_shift": False,
            "avwap_capitulation": None,
            "avwap_cap_reclaimed": False,
        }

    def _window_poc(win_h: list[float], win_l: list[float], win_c: list[float], win_qv: list[float]) -> float:
        tps = [(h + l + c) / 3.0 for h, l, c in zip(win_h, win_l, win_c)]
        lo_p = min(tps)
        hi_p = max(tps)
        tot_qv = sum(win_qv)
        if hi_p <= lo_p or tot_qv <= 0:
            return win_c[-1]
        n_bins = 16
        bins = [0.0] * n_bins
        step = (hi_p - lo_p) / float(n_bins)
        for tp, qv in zip(tps, win_qv):
            b = min(n_bins - 1, max(0, int((tp - lo_p) / step)))
            bins[b] += qv
        best_b = max(range(n_bins), key=lambda k: bins[k])
        return lo_p + (best_b + 0.5) * step

    p_start = max(0, n - 90)
    p_end = n - 30
    poc_prior = _window_poc(highs[p_start:p_end], lows[p_start:p_end], closes[p_start:p_end], quote_vols[p_start:p_end])
    poc_recent = _window_poc(highs[-30:], lows[-30:], closes[-30:], quote_vols[-30:])
    mig_pct = round(((poc_recent - poc_prior) / poc_prior) * 100.0, 2) if poc_prior > 0 else None
    acc_shift = bool(
        mig_pct is not None and (mig_pct >= 2.0 or (closes[-1] >= poc_recent and mig_pct >= -3.0))
    )

    cap_start = n - 60
    down_bars = [i for i in range(max(1, cap_start), n) if closes[i] <= closes[i - 1]]
    idx_cap = max(down_bars, key=lambda i: quote_vols[i]) if down_bars else max(range(cap_start, n), key=lambda i: quote_vols[i])
    num = sum(((highs[i] + lows[i] + closes[i]) / 3.0) * quote_vols[i] for i in range(idx_cap, n))
    den = sum(quote_vols[i] for i in range(idx_cap, n))
    avwap_cap = (num / den) if den > 0 else closes[idx_cap]

    return {
        "poc_prior_60d": round(poc_prior, 4),
        "poc_recent_30d": round(poc_recent, 4),
        "poc_migration_pct": mig_pct,
        "poc_accumulation_shift": acc_shift,
        "avwap_capitulation": round(avwap_cap, 4),
        "avwap_cap_reclaimed": bool(closes[-1] >= avwap_cap),
    }


def calc_adx_and_bbw(highs: list[float], lows: list[float], closes: list[float]) -> dict[str, Any]:
    """Compute Wilder ADX(14), +DI/-DI exhaustion flags, and Bollinger BandWidth Squeeze."""
    period = 14
    n = len(closes)
    adx_res: dict[str, Any] = {
        "adx_14": None,
        "plus_di": None,
        "minus_di": None,
        "bear_trend_exhausting": False,
        "falling_knife_risk": False,
        "bbw_current": None,
        "bbw_percentile": None,
        "bbw_squeeze": False,
    }

    if n >= period * 2 + 2:
        trs: list[float] = []
        plus_dms: list[float] = []
        minus_dms: list[float] = []
        for i in range(1, n):
            up_move = highs[i] - highs[i - 1]
            down_move = lows[i - 1] - lows[i]
            plus_dms.append(up_move if (up_move > down_move and up_move > 0.0) else 0.0)
            minus_dms.append(down_move if (down_move > up_move and down_move > 0.0) else 0.0)
            trs.append(
                max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
            )

        sm_tr = sum(trs[:period])
        sm_pdm = sum(plus_dms[:period])
        sm_mdm = sum(minus_dms[:period])

        dx_series: list[float] = []
        plus_di = 0.0
        minus_di = 0.0

        def _append_dx(tr_s: float, p_s: float, m_s: float) -> tuple[float, float]:
            p_di = (100.0 * p_s / tr_s) if tr_s > 0 else 0.0
            m_di = (100.0 * m_s / tr_s) if tr_s > 0 else 0.0
            denom = p_di + m_di
            dx = (100.0 * abs(p_di - m_di) / denom) if denom > 0 else 0.0
            dx_series.append(dx)
            return p_di, m_di

        plus_di, minus_di = _append_dx(sm_tr, sm_pdm, sm_mdm)
        for i in range(period, len(trs)):
            sm_tr = sm_tr - (sm_tr / period) + trs[i]
            sm_pdm = sm_pdm - (sm_pdm / period) + plus_dms[i]
            sm_mdm = sm_mdm - (sm_mdm / period) + minus_dms[i]
            plus_di, minus_di = _append_dx(sm_tr, sm_pdm, sm_mdm)

        if len(dx_series) >= period:
            adx_val = sum(dx_series[:period]) / period
            adx_series = [adx_val]
            for dx in dx_series[period:]:
                adx_val = (adx_val * (period - 1) + dx) / period
                adx_series.append(adx_val)

            adx_last = adx_series[-1]
            adx_res["adx_14"] = round(adx_last, 2)
            adx_res["plus_di"] = round(plus_di, 2)
            adx_res["minus_di"] = round(minus_di, 2)
            adx_res["bear_trend_exhausting"] = bool(
                adx_last < 25.0 or (minus_di > plus_di and len(adx_series) >= 3 and adx_series[-1] < adx_series[-3])
            )
            adx_res["falling_knife_risk"] = bool(
                adx_last >= 32.0
                and minus_di >= plus_di + 12.0
                and len(adx_series) >= 3
                and adx_series[-1] > adx_series[-3]
            )

    bb_period = 20
    lookback = 120
    if n >= bb_period + 5:
        start_idx = max(bb_period - 1, n - lookback)
        bbw_series: list[float] = []
        for i in range(start_idx, n):
            win = closes[i - bb_period + 1 : i + 1]
            mu = sum(win) / bb_period
            sd = statistics.pstdev(win)
            bbw_series.append((4.0 * sd / mu) * 100.0 if mu > 0 else 0.0)
        if bbw_series:
            curr = bbw_series[-1]
            lt_cnt = sum(1 for x in bbw_series if x < curr)
            eq_cnt = sum(1 for x in bbw_series if x == curr)
            pct = (lt_cnt + 0.5 * eq_cnt) / len(bbw_series) * 100.0
            adx_res["bbw_current"] = round(curr, 2)
            adx_res["bbw_percentile"] = round(pct, 1)
            adx_res["bbw_squeeze"] = bool(pct <= 25.0)

    return adx_res


def calc_ttm_squeeze_and_kaufman_er(
    highs: list[float], lows: list[float], closes: list[float]
) -> dict[str, Any]:
    """Compute Bollinger-inside-Keltner TTM Squeeze fire direction and 14D Kaufman Efficiency Ratio."""
    n = len(closes)
    er: float | None = None
    er20: float | None = None
    if n >= 15 and len(highs) == n and len(lows) == n:
        net = abs(closes[-1] - closes[-15])
        path = sum(abs(closes[k] - closes[k - 1]) for k in range(n - 14, n))
        er = round(net / path, 3) if path > 0 else 0.0
    if n >= 21 and len(highs) == n and len(lows) == n:
        net20 = abs(closes[-1] - closes[-21])
        path20 = sum(abs(closes[k] - closes[k - 1]) for k in range(n - 20, n))
        er20 = round(net20 / path20, 3) if path20 > 1e-12 else 0.0

    if n < 35 or len(highs) != n or len(lows) != n:
        return {
            "ttm_squeeze_on": False,
            "ttm_squeeze_fired_bull": False,
            "ttm_squeeze_state": "NEUTRAL",
            "ttm_momentum_slope": None,
            "kaufman_er_14": er,
            "kaufman_er_20": er20,
        }

    squeeze_flags: list[bool] = []
    moms: list[float] = []
    for i in range(n - 10, n):
        win_c = closes[i - 19 : i + 1]
        win_h = highs[i - 19 : i + 1]
        win_l = lows[i - 19 : i + 1]
        sma20 = sum(win_c) / 20.0
        sd20 = statistics.pstdev(win_c)
        bb_half = 2.0 * sd20
        atr20 = calc_atr(
            highs[max(0, i - 24) : i + 1],
            lows[max(0, i - 24) : i + 1],
            closes[max(0, i - 24) : i + 1],
            14,
        )
        if atr20 is None:
            atr20 = statistics.mean(h - l for h, l in zip(win_h, win_l))
        kc_half = 1.5 * atr20
        squeeze_flags.append(bool(bb_half < kc_half))
        donchian_mid = 0.5 * (max(win_h) + min(win_l))
        midline = 0.5 * (donchian_mid + sma20)
        moms.append(closes[i] - midline)

    tail_m = moms[-6:]
    k_len = len(tail_m)
    mx = (k_len - 1) / 2.0
    my = sum(tail_m) / k_len
    sxx = sum((idx - mx) ** 2 for idx in range(k_len))
    slope = (sum((idx - mx) * (tail_m[idx] - my) for idx in range(k_len)) / sxx) if sxx > 0 else 0.0
    slope_pct = round((slope / max(closes[-1], 1e-9)) * 100.0, 4)

    sq_now = squeeze_flags[-1]
    sq_recent = any(squeeze_flags[-4:-1])
    fired_bull = bool((not sq_now) and sq_recent and slope_pct > 0.0 and len(moms) >= 2 and moms[-1] > moms[-2])

    if fired_bull:
        state = "BULL_FIRE"
    elif sq_now and slope_pct > 0.0:
        state = "SQUEEZE_BULL_BUILD"
    elif sq_now:
        state = "SQUEEZE_BEAR_BUILD"
    else:
        state = "NEUTRAL"

    return {
        "ttm_squeeze_on": sq_now,
        "ttm_squeeze_fired_bull": fired_bull,
        "ttm_squeeze_state": state,
        "ttm_momentum_slope": slope_pct,
        "kaufman_er_14": er,
        "kaufman_er_20": er20,
    }


def calc_kalman_trend_filter(closes: list[float]) -> dict[str, Any]:
    """Run 2-state Local Linear Trend Kalman Filter in log-price space to separate structural slope from volatility noise."""
    empty = {
        "kalman_fair_price": None,
        "kalman_slope_pct": None,
        "kalman_innovation_z": None,
        "kalman_regime": "UNKNOWN",
    }
    valid = [math.log(p) for p in closes if p and p > 0.0]
    if len(valid) < 30:
        return empty

    diffs = [valid[i] - valid[i - 1] for i in range(1, len(valid))]
    var_r = statistics.pvariance(diffs[-60:]) if len(diffs) >= 20 else statistics.pvariance(diffs)
    r_obs = max(1e-5, var_r)
    q_mu = 0.06 * r_obs
    q_v = 0.004 * r_obs

    init_k = min(5, len(valid) - 1)
    x0 = valid[0]
    x1 = (valid[init_k] - valid[0]) / float(init_k) * 0.5
    p00, p01, p10, p11 = r_obs, 0.0, 0.0, 0.01 * r_obs

    prev_x1 = x1
    last_innov_z = 0.0
    for y in valid[1:]:
        prev_x1 = x1
        x0_pred = x0 + x1
        x1_pred = x1
        pp00 = p00 + p01 + p10 + p11 + q_mu
        pp01 = p01 + p11
        pp10 = p10 + p11
        pp11 = p11 + q_v

        innov = y - x0_pred
        s_var = max(1e-9, pp00 + r_obs)
        last_innov_z = innov / math.sqrt(s_var)
        k0 = pp00 / s_var
        k1 = pp10 / s_var

        x0 = x0_pred + k0 * innov
        x1 = x1_pred + k1 * innov
        p00 = max(1e-10, (1.0 - k0) * pp00)
        p01 = (1.0 - k0) * pp01
        p10 = pp10 - k1 * pp00
        p11 = max(1e-10, pp11 - k1 * pp01)

    slope_pct = round(x1 * 100.0, 3)
    innov_z = round(max(-6.0, min(6.0, last_innov_z)), 2)
    if slope_pct >= 0.08 and innov_z >= -1.0:
        k_regime = "STRUCTURAL_UPTREND"
    elif slope_pct <= -0.15 and innov_z <= -1.5:
        k_regime = "FALLING_KNIFE_BREAKDOWN"
    elif slope_pct < -0.05 and x1 > prev_x1 and innov_z > -0.8:
        k_regime = "DECELERATING_DOWNTREND"
    elif slope_pct <= -0.05:
        k_regime = "DOWNTREND_PRESSURE"
    else:
        k_regime = "EQUILIBRIUM_BASE"

    return {
        "kalman_fair_price": round(math.exp(x0), 4),
        "kalman_slope_pct": slope_pct,
        "kalman_innovation_z": innov_z,
        "kalman_regime": k_regime,
    }


def calc_weekly_structure_and_rr(
    k1w: list[dict[str, float]],
    live_price: float | None,
    sr: dict[str, Any],
    eff_sl: float | None,
) -> dict[str, Any]:
    """Classify 1W macro structure (EMA20 + Higher-Low check) & Technical Structural R:R toward overhead ceiling."""
    closes_w = [float(c["close"]) for c in (k1w[:-1] if len(k1w) > 25 else k1w) if c.get("close")]
    ema20_series = calc_ema_series(closes_w, 20)
    ema20_1w = ema20_series[-1] if ema20_series else None

    higher_low = False
    if len(closes_w) >= 24:
        prior_w_low = min(closes_w[-24:-8])
        recent_w_low = min(closes_w[-8:])
        higher_low = recent_w_low >= prior_w_low * 0.985

    ref_px = live_price or (closes_w[-1] if closes_w else None)
    if ema20_1w is None or ref_px is None:
        w_state = "WEEKLY_INSUFFICIENT_DATA"
    elif ref_px >= ema20_1w and higher_low:
        w_state = "WEEKLY_UPTREND_HH_HL"
    elif ref_px >= ema20_1w:
        w_state = "WEEKLY_RECLAIM_ABOVE_EMA20"
    elif higher_low:
        w_state = "WEEKLY_BASE_HIGHER_LOW"
    elif ref_px < ema20_1w * 0.85:
        w_state = "WEEKLY_MACRO_DOWNTREND"
    else:
        w_state = "WEEKLY_PULLBACK_BELOW_EMA20"

    r_ceiling: float | None = None
    struct_rr: float | None = None
    if ref_px and ref_px > 0.0:
        targets = [
            float(x)
            for x in (sr.get("r1_resistance"), sr.get("r2_major_resistance"), sr.get("vah_price"))
            if x is not None and float(x) > ref_px * 1.015
        ]
        if targets:
            r_ceiling = round(min(targets), 4)
        elif sr.get("r2_major_resistance") and float(sr["r2_major_resistance"]) > ref_px:
            r_ceiling = round(float(sr["r2_major_resistance"]), 4)

        if r_ceiling and eff_sl and ref_px > eff_sl:
            risk = ref_px - float(eff_sl)
            reward = r_ceiling - ref_px
            if risk > 0.0:
                struct_rr = round(reward / risk, 2)

    return {
        "ema20_1w": round(ema20_1w, 4) if ema20_1w is not None else None,
        "weekly_higher_low": higher_low,
        "weekly_trend_state": w_state,
        "struct_resistance_ceiling": r_ceiling,
        "struct_rr_ratio": struct_rr,
    }


def calc_zscore_and_hurst(closes: list[float]) -> dict[str, Any]:
    """Compute 50D log-price Z-score and 100D MSD structure-function Hurst Exponent."""
    res: dict[str, Any] = {
        "zscore_50d": None,
        "hurst_100d": None,
        "hurst_regime": "UNKNOWN",
    }
    if len(closes) >= 50:
        log_50 = [math.log(p) for p in closes[-50:] if p > 0]
        if len(log_50) == 50:
            sd = statistics.stdev(log_50)
            if sd > 0:
                res["zscore_50d"] = round((log_50[-1] - statistics.mean(log_50)) / sd, 2)

    window = closes[-100:]
    log_100 = [math.log(p) for p in window if p > 0]
    if len(log_100) >= 60:
        pts: list[tuple[float, float]] = []
        for tau in (2, 4, 8, 16, 25):
            if tau >= len(log_100) // 2:
                continue
            diffs = [log_100[i] - log_100[i - tau] for i in range(tau, len(log_100))]
            if len(diffs) >= 4:
                v = sum(d * d for d in diffs) / len(diffs)
                if v > 0:
                    pts.append((math.log(tau), 0.5 * math.log(v)))
        if len(pts) >= 3:
            mx = sum(x for x, _ in pts) / len(pts)
            my = sum(y for _, y in pts) / len(pts)
            den = sum((x - mx) ** 2 for x, _ in pts)
            if den > 0:
                slope = sum((x - mx) * (y - my) for x, y in pts) / den
                h = max(0.10, min(0.90, slope))
                res["hurst_100d"] = round(h, 3)
                if h < 0.46:
                    res["hurst_regime"] = "MEAN_REVERTING"
                elif h > 0.54:
                    res["hurst_regime"] = "TRENDING"
                else:
                    res["hurst_regime"] = "NEUTRAL_WALK"
    return res


def calc_ewma_vol_clustering(closes: list[float]) -> dict[str, float]:
    """Compute RiskMetrics fast/slow EWMA volatility ratio (lambda 0.82 vs 0.96) and DCA spacing multiplier."""
    if len(closes) < 21:
        return {"vol_clustering_ratio": 1.0, "dca_spacing_multiplier": 1.0}
    win = closes[-61:]
    rets = [(win[i] / win[i - 1]) - 1.0 for i in range(1, len(win)) if win[i - 1] > 0]
    if len(rets) < 20:
        return {"vol_clustering_ratio": 1.0, "dca_spacing_multiplier": 1.0}
    init_var = sum(r * r for r in rets[:10]) / 10.0
    var_fast = init_var
    var_slow = init_var
    lam_fast = 0.82
    lam_slow = 0.96
    for r in rets:
        r2 = r * r
        var_fast = lam_fast * var_fast + (1.0 - lam_fast) * r2
        var_slow = lam_slow * var_slow + (1.0 - lam_slow) * r2
    vol_fast = math.sqrt(max(0.0, var_fast))
    vol_slow = math.sqrt(max(0.0, var_slow))
    ratio = (vol_fast / vol_slow) if vol_slow > 1e-12 else 1.0
    mult = min(1.6, max(0.85, ratio))
    return {
        "vol_clustering_ratio": round(ratio, 2),
        "dca_spacing_multiplier": round(mult, 2),
    }


def calc_realized_vol_cone(closes: list[float]) -> dict[str, Any]:
    """Compute multi-horizon realized volatility term-structure cone (5D/14D/30D/90D) and 1Y percentile."""
    empty = {
        "rv_5d_pct": None,
        "rv_14d_pct": None,
        "rv_30d_pct": None,
        "rv_90d_pct": None,
        "vol_14d_percentile": None,
        "vol_term_ratio": None,
        "vol_cone_regime": "UNKNOWN",
    }
    if len(closes) < 20:
        return empty
    tail_c = closes[-380:]
    rets = [math.log(tail_c[i] / tail_c[i - 1]) for i in range(1, len(tail_c)) if tail_c[i - 1] > 0 and tail_c[i] > 0]
    if len(rets) < 15:
        return empty

    ann = math.sqrt(365.0) * 100.0
    def _rv(w: int) -> float | None:
        if len(rets) < w:
            return None
        return round(statistics.stdev(rets[-w:]) * ann, 1)

    rv5 = _rv(5)
    rv14 = _rv(14)
    rv30 = _rv(30)
    rv90 = _rv(90)

    vol14_hist: list[float] = []
    for end_i in range(14, len(rets) + 1):
        vol14_hist.append(statistics.stdev(rets[end_i - 14 : end_i]) * ann)
    pct_14 = None
    if vol14_hist and rv14 is not None:
        cur = vol14_hist[-1]
        lt_c = sum(1 for v in vol14_hist if v < cur)
        eq_c = sum(1 for v in vol14_hist if v == cur)
        pct_14 = round((lt_c + 0.5 * eq_c) / float(len(vol14_hist)) * 100.0, 1)

    term_ratio = round(rv5 / rv30, 2) if (rv5 is not None and rv30 and rv30 > 0.0) else None
    regime = "NORMAL_VOL"
    if pct_14 is not None and pct_14 <= 20.0:
        regime = "COMPRESSED_SPRING"
    elif pct_14 is not None and pct_14 >= 88.0 and (term_ratio or 1.0) >= 1.25:
        regime = "EXTREME_VOL_EXPANSION"

    return {
        "rv_5d_pct": rv5,
        "rv_14d_pct": rv14,
        "rv_30d_pct": rv30,
        "rv_90d_pct": rv90,
        "vol_14d_percentile": pct_14,
        "vol_term_ratio": term_ratio,
        "vol_cone_regime": regime,
    }


def calc_garman_klass_volatility(
    closed_k1d: list[dict[str, float]],
    window: int = 14,
    isr_threshold: float = 1.30,
) -> dict[str, Any]:
    """Compute 14D Garman-Klass range-based volatility (7.4x statistical efficiency) & Intraday Stress Ratio (ISR)."""
    empty = {
        "gk_vol_14d_pct": None,
        "cc_vol_14d_pct": None,
        "intraday_stress_ratio": None,
        "intraday_stress_high": False,
    }
    if len(closed_k1d) < window + 1:
        return empty
    tail = closed_k1d[-(window + 1) :]
    c_const = 2.0 * math.log(2.0) - 1.0
    gk_terms: list[float] = []
    cc_terms: list[float] = []
    for i in range(1, len(tail)):
        o_v = float(tail[i].get("open") or 0.0)
        h_v = float(tail[i].get("high") or 0.0)
        l_v = float(tail[i].get("low") or 0.0)
        c_v = float(tail[i].get("close") or 0.0)
        c_prev = float(tail[i - 1].get("close") or 0.0)
        if o_v > 0.0 and h_v > 0.0 and l_v > 0.0 and c_v > 0.0 and h_v >= l_v:
            hl = math.log(h_v / l_v)
            co = math.log(c_v / o_v)
            gk_terms.append(max(0.0, 0.5 * hl * hl - c_const * co * co))
        if c_prev > 0.0 and c_v > 0.0:
            lr = math.log(c_v / c_prev)
            cc_terms.append(lr * lr)

    if len(gk_terms) < max(5, window // 2) or len(cc_terms) < max(5, window // 2):
        return empty

    sigma_gk = math.sqrt(max(0.0, sum(gk_terms) / float(len(gk_terms))))
    sigma_cc = math.sqrt(max(1e-12, sum(cc_terms) / float(len(cc_terms))))
    ann = math.sqrt(365.0) * 100.0
    isr = min(3.0, sigma_gk / sigma_cc)
    return {
        "gk_vol_14d_pct": round(sigma_gk * ann, 1),
        "cc_vol_14d_pct": round(sigma_cc * ann, 1),
        "intraday_stress_ratio": round(isr, 3),
        "intraday_stress_high": bool(isr > isr_threshold),
    }


def calc_btc_hmm_regime(btc_closes: list[float], n_iter: int = 16) -> dict[str, Any]:
    """Fit 2-State Diagonal Gaussian HMM via scaled Baum-Welch EM on BTC daily return & 5D volatility."""
    neutral = {
        "hmm_stress_prob_pct": None,
        "hmm_calm_prob_pct": None,
        "hmm_regime_label": "UNAVAILABLE",
        "hmm_alloc_multiplier": 1.0,
        "hmm_obs_used": 0,
    }
    if len(btc_closes) < 55:
        return neutral

    tail = btc_closes[-375:]
    log_r = [math.log(tail[i] / tail[i - 1]) for i in range(1, len(tail)) if tail[i - 1] > 0 and tail[i] > 0]
    if len(log_r) < 50:
        return neutral

    obs: list[tuple[float, float]] = []
    for i in range(4, len(log_r)):
        v5 = sum(abs(x) for x in log_r[i - 4 : i + 1]) / 5.0
        obs.append((log_r[i], v5))
    t_len = len(obs)
    if t_len < 45:
        return neutral

    vols_sorted = sorted(o[1] for o in obs)
    low_q = vols_sorted[t_len // 4]
    high_q = vols_sorted[(3 * t_len) // 4]

    pi = [0.6, 0.4]
    a_mat = [[0.92, 0.08], [0.12, 0.88]]
    mu_r = [0.002, -0.004]
    mu_v = [max(0.003, low_q), max(0.008, high_q)]
    var_r = [max(1e-4, statistics.pvariance([o[0] for o in obs]) * 0.6), max(2e-4, statistics.pvariance([o[0] for o in obs]) * 1.6)]
    var_v = [max(1e-5, statistics.pvariance([o[1] for o in obs]) * 0.5), max(2e-5, statistics.pvariance([o[1] for o in obs]) * 1.5)]

    def _gauss_2d(xr: float, xv: float, s: int) -> float:
        vr = max(1e-5, var_r[s])
        vv = max(1e-5, var_v[s])
        zr = ((xr - mu_r[s]) ** 2) / vr
        zv = ((xv - mu_v[s]) ** 2) / vv
        expo = max(-40.0, min(0.0, -0.5 * (zr + zv)))
        return math.exp(expo) / (2.0 * math.pi * math.sqrt(vr * vv))

    gamma: list[list[float]] = [[0.5, 0.5] for _ in range(t_len)]
    for _ in range(max(4, n_iter)):
        b_prob = [[max(1e-30, _gauss_2d(obs[t][0], obs[t][1], s)) for s in (0, 1)] for t in range(t_len)]

        alpha = [[0.0, 0.0] for _ in range(t_len)]
        scales = [1.0] * t_len
        for s in (0, 1):
            alpha[0][s] = pi[s] * b_prob[0][s]
        c0 = alpha[0][0] + alpha[0][1]
        scales[0] = 1.0 / max(1e-30, c0)
        alpha[0][0] *= scales[0]
        alpha[0][1] *= scales[0]

        for t in range(1, t_len):
            for j in (0, 1):
                alpha[t][j] = (alpha[t - 1][0] * a_mat[0][j] + alpha[t - 1][1] * a_mat[1][j]) * b_prob[t][j]
            ct = alpha[t][0] + alpha[t][1]
            scales[t] = 1.0 / max(1e-30, ct)
            alpha[t][0] *= scales[t]
            alpha[t][1] *= scales[t]

        beta = [[0.0, 0.0] for _ in range(t_len)]
        beta[-1] = [scales[-1], scales[-1]]
        for t in range(t_len - 2, -1, -1):
            for i in (0, 1):
                val = (
                    a_mat[i][0] * b_prob[t + 1][0] * beta[t + 1][0]
                    + a_mat[i][1] * b_prob[t + 1][1] * beta[t + 1][1]
                ) * scales[t]
                beta[t][i] = min(1e30, val)

        for t in range(t_len):
            g0 = alpha[t][0] * beta[t][0]
            g1 = alpha[t][1] * beta[t][1]
            gs = max(1e-30, g0 + g1)
            gamma[t] = [g0 / gs, g1 / gs]

        # M-step updates
        pi = [max(0.01, min(0.99, gamma[0][0])), max(0.01, min(0.99, gamma[0][1]))]
        pi_sum = pi[0] + pi[1]
        pi = [pi[0] / pi_sum, pi[1] / pi_sum]

        xi_sum = [[0.0, 0.0], [0.0, 0.0]]
        g_sum_tr = [0.0, 0.0]
        for t in range(t_len - 1):
            g_sum_tr[0] += gamma[t][0]
            g_sum_tr[1] += gamma[t][1]
            denom_t = 0.0
            tmp = [[0.0, 0.0], [0.0, 0.0]]
            for i in (0, 1):
                for j in (0, 1):
                    val = alpha[t][i] * a_mat[i][j] * b_prob[t + 1][j] * beta[t + 1][j]
                    tmp[i][j] = val
                    denom_t += val
            if denom_t > 1e-30:
                for i in (0, 1):
                    for j in (0, 1):
                        xi_sum[i][j] += tmp[i][j] / denom_t
        for i in (0, 1):
            den_i = max(1e-6, g_sum_tr[i])
            r0 = max(0.02, xi_sum[i][0] / den_i)
            r1 = max(0.02, xi_sum[i][1] / den_i)
            rs = r0 + r1
            a_mat[i] = [r0 / rs, r1 / rs]

        for s in (0, 1):
            gs = max(1e-6, sum(gamma[t][s] for t in range(t_len)))
            mu_r[s] = sum(gamma[t][s] * obs[t][0] for t in range(t_len)) / gs
            mu_v[s] = sum(gamma[t][s] * obs[t][1] for t in range(t_len)) / gs
            var_r[s] = max(1e-5, sum(gamma[t][s] * ((obs[t][0] - mu_r[s]) ** 2) for t in range(t_len)) / gs)
            var_v[s] = max(1e-5, sum(gamma[t][s] * ((obs[t][1] - mu_v[s]) ** 2) for t in range(t_len)) / gs)

    # Identify stress state robustly: higher mean volatility (tie-break lower return)
    stress_idx = 1 if (mu_v[1] > mu_v[0] or (mu_v[1] == mu_v[0] and mu_r[1] < mu_r[0])) else 0
    stress_prob = max(0.0, min(1.0, gamma[-1][stress_idx]))
    stress_pct = round(stress_prob * 100.0, 1)
    calm_pct = round(100.0 - stress_pct, 1)
    label = "HIGH_STRESS" if stress_pct >= 70.0 else ("ELEVATED_STRESS" if stress_pct >= 45.0 else "CALM_EXPANSION")
    alloc_mult = round(max(0.55, min(1.0, 1.0 - 0.45 * max(0.0, (stress_prob - 0.35) / 0.65))), 2)
    return {
        "hmm_stress_prob_pct": stress_pct,
        "hmm_calm_prob_pct": calm_pct,
        "hmm_regime_label": label,
        "hmm_alloc_multiplier": alloc_mult,
        "hmm_obs_used": t_len,
    }


def calc_pearson_corr(xs: list[float], ys: list[float]) -> float | None:
    """Compute sample Pearson correlation coefficient across matched vectors."""
    n = min(len(xs), len(ys))
    if n < 15:
        return None
    x = xs[-n:]
    y = ys[-n:]
    mx = statistics.mean(x)
    my = statistics.mean(y)
    vx = sum((a - mx) ** 2 for a in x)
    vy = sum((b - my) ** 2 for b in y)
    if vx <= 0 or vy <= 0:
        return None
    cov = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return cov / math.sqrt(vx * vy)


def _sample_beta(alt_rets: list[float], btc_rets: list[float]) -> float | None:
    """Compute sample OLS beta between matched return series."""
    if len(alt_rets) < 5 or len(alt_rets) != len(btc_rets):
        return None
    mean_a = statistics.mean(alt_rets)
    mean_b = statistics.mean(btc_rets)
    var_b = sum((b - mean_b) ** 2 for b in btc_rets) / (len(btc_rets) - 1)
    if var_b <= 0:
        return None
    cov = sum((a - mean_a) * (b - mean_b) for a, b in zip(alt_rets, btc_rets)) / (len(btc_rets) - 1)
    return cov / var_b


def calc_relative_strength(alt_closes: list[float], btc_closes: list[float]) -> dict[str, Any]:
    """Compute ALT/BTC Relative Strength, Idiosyncratic Alpha, Asymmetric Beta, 30D R^2, and BTC Flush-Day Resilience."""
    empty = {
        "rs_7d_pct": None,
        "rs_30d_pct": None,
        "rs_above_ema50": False,
        "rs_higher_low": False,
        "btc_beta_30d": None,
        "btc_corr_30d": None,
        "btc_r2_30d": None,
        "idiosyncratic_alpha_30d_pct": None,
        "downside_beta_60d": None,
        "upside_beta_60d": None,
        "asymmetric_beta_ratio": None,
        "flush_resilience_pct": None,
        "flush_win_days_5": 0,
        "flush_resilience_bullish": False,
    }
    n = min(len(alt_closes), len(btc_closes))
    if n < 35:
        return empty

    alt_aligned = alt_closes[-n:]
    btc_aligned = btc_closes[-n:]
    ratios = [a / b for a, b in zip(alt_aligned, btc_aligned) if b > 0]
    if len(ratios) < 35:
        return empty

    rs_7d = ((ratios[-1] / ratios[-8]) - 1.0) * 100.0 if len(ratios) >= 8 else None
    rs_30d = ((ratios[-1] / ratios[-31]) - 1.0) * 100.0 if len(ratios) >= 31 else None
    rs_ema50 = calc_ema(ratios, 50)
    rs_above_ema50 = bool(rs_ema50 and ratios[-1] > rs_ema50)
    rs_higher_low = bool(len(ratios) >= 30 and min(ratios[-10:]) > min(ratios[-30:-10]))

    alt_rets_30 = [(alt_aligned[i] / alt_aligned[i - 1]) - 1.0 for i in range(-30, 0) if alt_aligned[i - 1] > 0]
    btc_rets_30 = [(btc_aligned[i] / btc_aligned[i - 1]) - 1.0 for i in range(-30, 0) if btc_aligned[i - 1] > 0]
    beta_30 = _sample_beta(alt_rets_30, btc_rets_30)
    corr_30 = calc_pearson_corr(alt_rets_30, btc_rets_30)
    r2_30 = (corr_30 ** 2) if corr_30 is not None else None

    flush_res_pct: float | None = None
    flush_wins = 0
    flush_bull = False
    if len(alt_rets_30) == len(btc_rets_30) and len(btc_rets_30) >= 10:
        worst_5 = sorted(zip(btc_rets_30, alt_rets_30), key=lambda pair: pair[0])[:5]
        flush_res_pct = round(statistics.mean((a_r - b_r) * 100.0 for b_r, a_r in worst_5), 2)
        flush_wins = sum(1 for b_r, a_r in worst_5 if a_r > b_r)
        flush_bull = bool(flush_res_pct >= 0.35 and flush_wins >= 3)

    idio_alpha = None
    if beta_30 is not None and alt_aligned[-31] > 0 and btc_aligned[-31] > 0:
        alt_ret_30_pct = ((alt_aligned[-1] / alt_aligned[-31]) - 1.0) * 100.0
        btc_ret_30_pct = ((btc_aligned[-1] / btc_aligned[-31]) - 1.0) * 100.0
        idio_alpha = alt_ret_30_pct - (beta_30 * btc_ret_30_pct)

    ret_win = min(60, n - 1)
    alt_rets_60 = [
        (alt_aligned[i] / alt_aligned[i - 1]) - 1.0
        for i in range(-ret_win, 0)
        if alt_aligned[i - 1] > 0 and btc_aligned[i - 1] > 0
    ]
    btc_rets_60 = [
        (btc_aligned[i] / btc_aligned[i - 1]) - 1.0
        for i in range(-ret_win, 0)
        if alt_aligned[i - 1] > 0 and btc_aligned[i - 1] > 0
    ]
    down_pairs = [(a, b) for a, b in zip(alt_rets_60, btc_rets_60) if b < 0]
    up_pairs = [(a, b) for a, b in zip(alt_rets_60, btc_rets_60) if b > 0]
    down_beta = _sample_beta([a for a, _ in down_pairs], [b for _, b in down_pairs])
    up_beta = _sample_beta([a for a, _ in up_pairs], [b for _, b in up_pairs])
    asym_ratio = (up_beta / max(0.2, down_beta)) if (up_beta is not None and down_beta is not None) else None

    return {
        "rs_7d_pct": round(rs_7d, 2) if rs_7d is not None else None,
        "rs_30d_pct": round(rs_30d, 2) if rs_30d is not None else None,
        "rs_above_ema50": rs_above_ema50,
        "rs_higher_low": rs_higher_low,
        "btc_beta_30d": round(beta_30, 2) if beta_30 is not None else None,
        "btc_corr_30d": round(corr_30, 3) if corr_30 is not None else None,
        "btc_r2_30d": round(r2_30, 3) if r2_30 is not None else None,
        "idiosyncratic_alpha_30d_pct": round(idio_alpha, 2) if idio_alpha is not None else None,
        "downside_beta_60d": round(down_beta, 2) if down_beta is not None else None,
        "upside_beta_60d": round(up_beta, 2) if up_beta is not None else None,
        "asymmetric_beta_ratio": round(asym_ratio, 2) if asym_ratio is not None else None,
        "flush_resilience_pct": flush_res_pct,
        "flush_win_days_5": flush_wins,
        "flush_resilience_bullish": flush_bull,
    }


def _simulate_3tranche_trade(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    t: int,
    atr_t: float,
    end_k: int,
    fee_side: float = 0.00125,
    opens: list[float] | None = None,
    entry_slip_bps: float = 10.0,
    sl_slip_bps: float = 25.0,
) -> tuple[float, int]:
    """Simulate realistic Next-Bar Open[t+1] 3-tranche DCA (40/35/25) with asymmetric slippage & pessimistic intra-bar ordering."""
    if t + 1 >= len(closes) or t + 1 > end_k:
        return 0.0, t
    entry_slip = max(0.0, float(entry_slip_bps)) / 10000.0
    sl_slip = max(0.0, float(sl_slip_bps)) / 10000.0
    raw_entry = opens[t + 1] if (opens is not None and t + 1 < len(opens) and opens[t + 1] > 0.0) else closes[t + 1]
    if raw_entry <= 0.0:
        raw_entry = closes[t]
    entry1 = raw_entry * (1.0 + entry_slip)
    dca2 = entry1 - 0.65 * atr_t
    dca3 = entry1 - 1.15 * atr_t
    tp1 = entry1 + 2.0 * atr_t
    tp2 = entry1 + 3.8 * atr_t
    active_sl = max(0.0001, entry1 - 1.8 * atr_t)

    shares = 0.40 / entry1
    cash_spent = 0.40 * (1.0 + fee_side)
    cash_received = 0.0
    t2_filled = False
    t3_filled = False
    tp1_hit = False
    exit_bar = end_k

    for k in range(t + 1, end_k + 1):
        # 1. Stop check on confirmed daily close (with adverse SL slippage)
        if closes[k] <= active_sl:
            exit_px = closes[k] * (1.0 - sl_slip)
            cash_received += shares * exit_px * (1.0 - fee_side)
            shares = 0.0
            exit_bar = k
            break

        # 2. Pessimistic Intra-Bar: check TP1 BEFORE DCA so a single bar cannot fill low DCA then sell high TP1
        tp1_just_hit = False
        if not tp1_hit and highs[k] >= tp1:
            sell_shares = shares * 0.50
            cash_received += sell_shares * tp1 * (1.0 - fee_side)
            shares -= sell_shares
            tp1_hit = True
            tp1_just_hit = True
            active_sl = cash_spent / (shares * 2.0)  # net breakeven including fees
        elif not tp1_hit:
            if not t2_filled and dca2 > active_sl and lows[k] <= dca2:
                shares += 0.35 / dca2
                cash_spent += 0.35 * (1.0 + fee_side)
                t2_filled = True
            if not t3_filled and dca3 > active_sl and lows[k] <= dca3:
                shares += 0.25 / dca3
                cash_spent += 0.25 * (1.0 + fee_side)
                t3_filled = True

        # 3. Final TP2 runner exit (disallow same-bar TP1+TP2 fill under pessimistic ordering)
        if tp1_hit and (not tp1_just_hit) and highs[k] >= tp2 and shares > 0.0:
            cash_received += shares * tp2 * (1.0 - fee_side)
            shares = 0.0
            exit_bar = k
            break

        # 4. Vertical time-stop exit (market exit with entry-grade slippage)
        if k == end_k and shares > 0.0:
            cash_received += shares * (closes[k] * (1.0 - entry_slip)) * (1.0 - fee_side)
            shares = 0.0
            exit_bar = k

    net_ret_pct = ((cash_received - cash_spent) / cash_spent) * 100.0 if cash_spent > 0 else 0.0
    return net_ret_pct, exit_bar


def _norm_cdf(z: float) -> float:
    """Standard normal cumulative distribution function."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _norm_ppf(p: float) -> float:
    """Inverse standard normal CDF via bisection (exact to ~1e-10 on (0, 1))."""
    p_c = max(1e-9, min(1.0 - 1e-9, float(p)))
    lo, hi = -8.0, 8.0
    for _ in range(42):
        mid = 0.5 * (lo + hi)
        if _norm_cdf(mid) < p_c:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _dsr_prob_from_stats(
    sr: float,
    skew: float,
    kurt: float,
    n_obs: int,
    n_trials: int,
    sr_var: float | None = None,
) -> float:
    """Compute Bailey & Lopez de Prado Deflated Sharpe Ratio probability using cross-sectional trial SR variance."""
    m = max(1, int(n_trials))
    if m <= 1:
        sr0 = 0.0
    else:
        gamma = 0.5772156649
        if sr_var is not None:
            var_sr = max(0.01, float(sr_var))
        else:
            var_sr = max(0.03, 1.0 / max(1, n_obs - 1))
        sr0 = math.sqrt(var_sr) * (
            (1.0 - gamma) * _norm_ppf(1.0 - 1.0 / float(m))
            + gamma * _norm_ppf(1.0 - 1.0 / (float(m) * math.e))
        )
    se_sq = max(1e-6, (1.0 - skew * sr + ((kurt - 1.0) / 4.0) * sr * sr) / max(1, n_obs - 1))
    return round(_norm_cdf((sr - sr0) / math.sqrt(se_sq)), 4)


def calc_deflated_sharpe_ratio(
    returns: list[float], n_trials: int = 1
) -> dict[str, float | None]:
    """Compute per-trade Sharpe, Sortino, sample skewness/kurtosis, and Deflated Sharpe Ratio."""
    if len(returns) < 3:
        return {
            "bt_trade_sharpe": None,
            "bt_trade_sortino": None,
            "bt_skew": None,
            "bt_kurtosis": None,
            "bt_dsr_prob": None,
        }
    n_obs = len(returns)
    mu = statistics.mean(returns)
    sd = statistics.stdev(returns)
    if sd <= 1e-9:
        sr = 3.0 if mu > 0.0 else (-3.0 if mu < 0.0 else 0.0)
        skew = 0.0
        kurt = 3.0
    else:
        sr = mu / sd
        skew = sum(((x - mu) / sd) ** 3 for x in returns) / float(n_obs)
        kurt = sum(((x - mu) / sd) ** 4 for x in returns) / float(n_obs)

    downside = [x for x in returns if x < 0.0]
    dd_sd = math.sqrt(sum(x * x for x in downside) / float(n_obs)) if downside else 0.0
    sortino = round(mu / dd_sd, 3) if dd_sd > 1e-9 else (9.99 if mu > 0.0 else 0.0)
    dsr_prob = _dsr_prob_from_stats(sr, skew, kurt, n_obs, n_trials=n_trials)
    return {
        "bt_trade_sharpe": round(sr, 3),
        "bt_trade_sortino": sortino,
        "bt_skew": round(skew, 3),
        "bt_kurtosis": round(kurt, 3),
        "bt_dsr_prob": dsr_prob,
    }


def run_walk_forward_backtest(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    opens: list[float] | None = None,
    entry_slip_bps: float = 10.0,
    sl_slip_bps: float = 25.0,
    fee_bps: float = 12.5,
) -> dict[str, Any]:
    """Run purged Next-Bar Open[t+1] 3-tranche walk-forward backtest with slippage, pessimistic intra-bar ordering, DSR, block bootstrap & regime split."""
    empty = {
        "bt_signals": 0,
        "bt_win_rate_pct": None,
        "bt_expectancy_pct": None,
        "bt_profit_factor": None,
        "bt_positive_edge": False,
        "bt_epoch1_ev_pct": None,
        "bt_epoch2_ev_pct": None,
        "bt_regime_stable": False,
        "bt_ci95_low_pct": None,
        "bt_ci95_high_pct": None,
        "bt_pvalue": None,
        "bt_fdr_pvalue": None,
        "bt_stat_significant": False,
        "bt_bull_signals": 0,
        "bt_bull_ev_pct": None,
        "bt_bear_signals": 0,
        "bt_bear_ev_pct": None,
        "bt_active_regime": "UNKNOWN",
        "bt_regime_signals": 0,
        "bt_regime_ev_pct": None,
        "bt_regime_edge_positive": False,
        "bt_trade_sharpe": None,
        "bt_trade_sortino": None,
        "bt_skew": None,
        "bt_kurtosis": None,
        "bt_dsr_prob": None,
        "bt_avg_hold_days": None,
    }
    n = len(closes)
    if n < 80:
        return empty

    rsi_series = calc_rsi_series(closes, 14)
    returns: list[float] = []
    bull_returns: list[float] = []
    bear_returns: list[float] = []
    trade_durations: list[int] = []
    cooldown_until = 50

    for t in range(50, n - 20):
        if t < cooldown_until:
            continue
        r = rsi_series[t]
        local_low_20 = min(lows[t - 20 : t + 1])
        primary_sig = bool(r is not None and r <= 38.0 and closes[t] <= local_low_20 * 1.06)
        secondary_sig = bool(
            n >= 200
            and r is not None
            and 38.0 < r <= 42.0
            and closes[t] <= local_low_20 * 1.035
            and closes[t] > closes[t - 1]
        )
        if not (primary_sig or secondary_sig):
            continue

        atr_t = calc_atr(
            highs[max(0, t - 20) : t + 1],
            lows[max(0, t - 20) : t + 1],
            closes[max(0, t - 20) : t + 1],
            14,
        )
        if not atr_t or atr_t <= 0 or closes[t] <= 0:
            continue

        step_h = 45 if n >= 400 else 25
        end_k = min(t + step_h, n - 1)
        trade_ret, exit_bar = _simulate_3tranche_trade(
            highs,
            lows,
            closes,
            t,
            atr_t,
            end_k,
            fee_side=float(fee_bps) / 10000.0,
            opens=opens,
            entry_slip_bps=entry_slip_bps,
            sl_slip_bps=sl_slip_bps,
        )
        returns.append(trade_ret)
        trade_durations.append(max(1, exit_bar - t))
        if n >= 200 and t >= 200:
            sma200_t = sum(closes[t - 199 : t + 1]) / 200.0
            if closes[t] >= sma200_t:
                bull_returns.append(trade_ret)
            else:
                bear_returns.append(trade_ret)
        cooldown_until = exit_bar + 5  # Purged embargo gap

    active_regime = (
        "BULL_ABOVE_SMA200"
        if (n >= 200 and closes[-1] >= (calc_sma(closes, 200) or closes[-1]))
        else "BEAR_BELOW_SMA200"
    )
    if not returns:
        empty["bt_active_regime"] = active_regime
        return empty

    signals = len(returns)
    wins = sum(1 for x in returns if x > 0.0)
    win_rate = round(wins / signals * 100.0, 1)
    expectancy = round(sum(returns) / signals, 2)
    gains = sum(x for x in returns if x > 0.0)
    losses = abs(sum(x for x in returns if x < 0.0))
    pf = round(gains / losses, 2) if losses > 0 else (9.99 if gains > 0 else 0.0)
    pos_edge = bool((signals >= 2 and expectancy > 0.0 and win_rate >= 50.0) or (signals == 1 and expectancy > 0.0))

    # Sub-epoch stability check
    if signals >= 2:
        mid = signals // 2
        epoch1 = returns[:mid]
        epoch2 = returns[mid:]
        ep1_ev = round(statistics.mean(epoch1), 2)
        ep2_ev = round(statistics.mean(epoch2), 2)
        regime_stable = bool(ep2_ev > 0.0 and ep1_ev > -2.5)
    else:
        ep1_ev = round(returns[0], 2)
        ep2_ev = round(returns[0], 2)
        regime_stable = bool(returns[0] > 0.0)

    # Deterministic Bootstrap (400 samples) for 95% CI & Empirical Null p-value
    rng = random.Random(42)
    n_boot = 400
    boot_means = sorted(sum(rng.choice(returns) for _ in range(signals)) / signals for _ in range(n_boot))
    ci_low = round(boot_means[int(0.025 * n_boot)], 2)
    ci_high = round(boot_means[min(n_boot - 1, int(0.975 * n_boot))], 2)

    def _sample_circular_block(seq: list[float], sample_len: int, block_len: int) -> list[float]:
        m_seq = len(seq)
        b_len = max(1, min(block_len, m_seq))
        out: list[float] = []
        while len(out) < sample_len:
            start = rng.randrange(m_seq)
            for off in range(b_len):
                out.append(seq[(start + off) % m_seq])
                if len(out) >= sample_len:
                    break
        return out

    avg_hold_days = round(statistics.mean(trade_durations), 1) if trade_durations else None
    step_cap = 45 if n >= 400 else 25
    if n >= 200:
        null_horizon = max(5, min(step_cap, int(round(avg_hold_days or 14.0))))
        block_len = max(3, min(10, null_horizon // 3))
        round_trip_cost_pct = (2.0 * float(fee_bps) + 2.0 * float(entry_slip_bps)) / 100.0
        all_horiz_rets = [
            ((closes[i + null_horizon] - closes[i]) / closes[i] * 100.0) - round_trip_cost_pct
            for i in range(50, n - null_horizon)
            if closes[i] > 0
        ]
        if all_horiz_rets:
            obs_sd = max(1.0, statistics.stdev(returns) if signals >= 2 else 1.0)
            obs_risk_adj = (sum(returns) / signals) / obs_sd
            exceed = 0
            for _ in range(n_boot):
                samp = _sample_circular_block(all_horiz_rets, signals, block_len)
                s_sd = max(1.0, statistics.stdev(samp) if signals >= 2 else 1.0)
                if (sum(samp) / signals) / s_sd >= obs_risk_adj:
                    exceed += 1
            pvalue = round(exceed / n_boot, 3)
        else:
            pvalue = 1.0
    else:
        null_horizon = 25 if n >= 100 else 20
        block_len = max(2, min(7, null_horizon // 3))
        all_horiz_rets = [
            (closes[i + null_horizon] - closes[i]) / closes[i] * 100.0
            for i in range(50, n - null_horizon)
            if closes[i] > 0
        ]
        if all_horiz_rets:
            null_means = [
                sum(_sample_circular_block(all_horiz_rets, signals, block_len)) / signals
                for _ in range(n_boot)
            ]
            pvalue = round(sum(1 for m in null_means if m >= expectancy) / n_boot, 3)
        else:
            pvalue = 1.0

    dsr_info = calc_deflated_sharpe_ratio(returns, n_trials=1)
    stat_sig = bool(signals >= 2 and expectancy > 0.0 and pvalue <= 0.20 and regime_stable)
    regime_rets = bull_returns if active_regime == "BULL_ABOVE_SMA200" else bear_returns
    reg_sigs = len(regime_rets)
    reg_ev = round(statistics.mean(regime_rets), 2) if regime_rets else expectancy
    reg_edge = bool(reg_ev is not None and reg_ev > 0.0) if reg_sigs >= 4 else pos_edge

    return {
        "bt_signals": signals,
        "bt_win_rate_pct": win_rate,
        "bt_expectancy_pct": expectancy,
        "bt_profit_factor": pf,
        "bt_positive_edge": pos_edge,
        "bt_epoch1_ev_pct": ep1_ev,
        "bt_epoch2_ev_pct": ep2_ev,
        "bt_regime_stable": regime_stable,
        "bt_ci95_low_pct": ci_low,
        "bt_ci95_high_pct": ci_high,
        "bt_pvalue": pvalue,
        "bt_fdr_pvalue": pvalue,
        "bt_stat_significant": stat_sig,
        "bt_bull_signals": len(bull_returns),
        "bt_bull_ev_pct": round(statistics.mean(bull_returns), 2) if bull_returns else None,
        "bt_bear_signals": len(bear_returns),
        "bt_bear_ev_pct": round(statistics.mean(bear_returns), 2) if bear_returns else None,
        "bt_active_regime": active_regime,
        "bt_regime_signals": reg_sigs,
        "bt_regime_ev_pct": reg_ev,
        "bt_regime_edge_positive": reg_edge,
        "bt_avg_hold_days": avg_hold_days,
        **dsr_info,
    }


def apply_benjamini_hochberg_fdr(assets: list[dict[str, Any]]) -> None:
    """Apply Benjamini-Hochberg FDR & multi-trial Deflated Sharpe adjustment across candidates."""
    candidates = [
        a for a in assets if a.get("bt_pvalue") is not None and (a.get("bt_signals") or 0) > 0
    ]
    m = len(candidates)
    if m == 0:
        return

    ranked = sorted(candidates, key=lambda a: float(a["bt_pvalue"]))
    raw_q = [min(1.0, float(a["bt_pvalue"]) * m / float(rank)) for rank, a in enumerate(ranked, start=1)]
    adj_q = [0.0] * m
    running_min = 1.0
    for idx in range(m - 1, -1, -1):
        running_min = min(running_min, raw_q[idx])
        adj_q[idx] = round(running_min, 3)

    all_srs = [float(a["bt_trade_sharpe"]) for a in ranked if a.get("bt_trade_sharpe") is not None]
    cross_sr_var = statistics.variance(all_srs) if len(all_srs) >= 3 else None

    for a, q_val in zip(ranked, adj_q):
        a["bt_fdr_pvalue"] = q_val
        sigs = int(a.get("bt_signals") or 0)
        if a.get("bt_trade_sharpe") is not None and sigs >= 4 and m >= 2:
            a["bt_dsr_prob"] = _dsr_prob_from_stats(
                float(a["bt_trade_sharpe"]),
                float(a.get("bt_skew") or 0.0),
                float(a.get("bt_kurtosis") or 3.0),
                sigs,
                n_trials=m,
                sr_var=cross_sr_var,
            )
        min_sigs = 4 if m >= 5 else 2
        dsr_ok = a.get("bt_dsr_prob") is not None and float(a["bt_dsr_prob"]) >= 0.75
        a["bt_stat_significant"] = bool(
            sigs >= min_sigs
            and (a.get("bt_expectancy_pct") or 0.0) > 0.0
            and a.get("bt_regime_stable")
            and (q_val <= 0.20 or dsr_ok)
        )


def apply_sector_peer_cointegration(assets: list[dict[str, Any]]) -> None:
    """Compute Beta-Adjusted Sector-Peer Spread Z-Score, Ornstein-Uhlenbeck Half-Life & ADF t-stat."""
    by_sym = {a["symbol"]: a for a in assets}
    for a in assets:
        a["sector_group"] = None
        a["peer_spread_zscore"] = None
        a["ou_half_life_days"] = None
        a["coint_tstat"] = None
        a["coint_stationary"] = False
        if a.get("benchmark"):
            continue
        sym = a["symbol"]
        grp_name = next((g for g, syms in SECTOR_GROUPS.items() if sym in syms), None)
        if not grp_name:
            continue
        a["sector_group"] = grp_name
        peer_series = [
            by_sym[p].get("_log_closes_90d") or []
            for p in SECTOR_GROUPS[grp_name]
            if p != sym and p in by_sym and len(by_sym[p].get("_log_closes_90d") or []) >= 60
        ]
        a_series = a.get("_log_closes_90d") or []
        if not peer_series or len(a_series) < 60:
            continue

        n = min([len(a_series)] + [len(ps) for ps in peer_series])
        if n < 60:
            continue
        a_aligned = a_series[-n:]
        peer_avg = [sum(ps[-n + t] for ps in peer_series) / len(peer_series) for t in range(n)]

        ma = statistics.mean(a_aligned)
        mp = statistics.mean(peer_avg)
        vp = sum((p - mp) ** 2 for p in peer_avg)
        beta_sec = 1.0
        if vp > 1e-8:
            cov_ap = sum((x - ma) * (y - mp) for x, y in zip(a_aligned, peer_avg))
            beta_sec = max(0.4, min(2.0, cov_ap / vp))

        spread = [(a_aligned[t] - ma) - beta_sec * (peer_avg[t] - mp) for t in range(n)]

        win60 = spread[-60:]
        sd60 = statistics.stdev(win60)
        a["peer_spread_zscore"] = round((spread[-1] - statistics.mean(win60)) / sd60, 2) if sd60 > 0 else 0.0

        s_lag = spread[:-1]
        delta_s = [spread[t] - spread[t - 1] for t in range(1, len(spread))]
        if len(s_lag) >= 20:
            var_s = statistics.variance(s_lag)
            if var_s > 0:
                ms = statistics.mean(s_lag)
                md = statistics.mean(delta_s)
                k_obs = len(s_lag)
                sxx = sum((x - ms) ** 2 for x in s_lag)
                sxy = sum((x - ms) * (y - md) for x, y in zip(s_lag, delta_s))
                theta = sxy / sxx if sxx > 0 else 0.0
                intercept = md - theta * ms
                residuals = [delta_s[idx] - (intercept + theta * s_lag[idx]) for idx in range(k_obs)]
                dof = max(1, k_obs - 2)
                sigma2 = sum(e * e for e in residuals) / dof
                se_theta = math.sqrt(sigma2 / sxx) if sxx > 0 else 0.0
                tstat = (theta / se_theta) if se_theta > 0 else None
                if tstat is not None:
                    a["coint_tstat"] = round(tstat, 2)
                if -0.85 < theta < -0.01 and (1.0 + theta) > 0.0:
                    hl = -math.log(2.0) / math.log(1.0 + theta)
                    a["ou_half_life_days"] = round(min(90.0, max(1.0, hl)), 1)
                    a["coint_stationary"] = bool(tstat is not None and tstat <= -2.2)


def _solve_linear_system(a_mat: list[list[float]], b_vec: list[float]) -> list[float] | None:
    """Solve dense square linear system Ax = b via Gaussian elimination with partial pivoting."""
    n = len(b_vec)
    aug = [list(map(float, a_mat[i])) + [float(b_vec[i])] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) < 1e-12:
            return None
        if piv != col:
            aug[col], aug[piv] = aug[piv], aug[col]
        div = aug[col][col]
        for j in range(col, n + 1):
            aug[col][j] /= div
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            if abs(factor) > 1e-15:
                for j in range(col, n + 1):
                    aug[r][j] -= factor * aug[col][j]
    return [aug[i][n] for i in range(n)]


def _invert_matrix(mat: list[list[float]]) -> list[list[float]] | None:
    """Invert square matrix via Gauss-Jordan elimination with partial pivoting."""
    n = len(mat)
    if n == 0:
        return None
    aug = [list(map(float, mat[i])) + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) < 1e-12:
            return None
        if piv != col:
            aug[col], aug[piv] = aug[piv], aug[col]
        div = aug[col][col]
        for j in range(2 * n):
            aug[col][j] /= div
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            if abs(factor) > 1e-15:
                for j in range(2 * n):
                    aug[r][j] -= factor * aug[col][j]
    return [row[n:] for row in aug]


def apply_crypto_3factor_alpha(assets: list[dict[str, Any]]) -> None:
    """Compute leave-one-out Fama-French 3-factor crypto regression (Market, Alt Basket, Sector) & alpha t-stat."""
    for a in assets:
        a["ff3_alpha_annual_pct"] = None
        a["ff3_alpha_tstat"] = None
        a["ff3_resid_zscore"] = None
        a["ff3_r2"] = None
        a["ff3_pure_alpha_positive"] = False

    non_bench = [a for a in assets if not a.get("benchmark") and len(a.get("_log_returns_60d") or []) >= 40]
    if len(non_bench) < 3:
        return

    btc_rec = next((a for a in assets if a.get("symbol") == "BTC"), None)
    btc_rets_full = (btc_rec.get("_log_returns_60d") or []) if btc_rec else []
    lengths = [len(a["_log_returns_60d"]) for a in non_bench]
    if len(btc_rets_full) >= 40:
        lengths.append(len(btc_rets_full))
    t_len = min(60, min(lengths))
    if t_len < 40:
        return

    by_sec: dict[str, list[dict[str, Any]]] = {}
    for a in non_bench:
        sec = a.get("sector_group") or _sector_for_symbol(a["symbol"])
        by_sec.setdefault(sec, []).append(a)

    for a in non_bench:
        y = a["_log_returns_60d"][-t_len:]
        alt_others = [p for p in non_bench if p["symbol"] != a["symbol"]]
        alt_mean = [
            sum(p["_log_returns_60d"][-t_len + t] for p in alt_others) / float(len(alt_others))
            for t in range(t_len)
        ]
        f_mkt = btc_rets_full[-t_len:] if len(btc_rets_full) >= t_len else alt_mean
        f_alt = [alt_mean[t] - f_mkt[t] for t in range(t_len)]

        sec = a.get("sector_group") or _sector_for_symbol(a["symbol"])
        peers = [p for p in by_sec.get(sec, []) if p["symbol"] != a["symbol"]]
        if peers:
            sec_mean = [
                sum(p["_log_returns_60d"][-t_len + t] for p in peers) / float(len(peers))
                for t in range(t_len)
            ]
        else:
            sec_mean = alt_mean
        f_sec = [sec_mean[t] - alt_mean[t] for t in range(t_len)]

        x_rows = [[1.0, f_mkt[t], f_alt[t], f_sec[t]] for t in range(t_len)]
        xtx = [[0.0] * 4 for _ in range(4)]
        xty = [0.0] * 4
        for row, yi in zip(x_rows, y):
            for r in range(4):
                xty[r] += row[r] * yi
                for c in range(4):
                    xtx[r][c] += row[r] * row[c]
        for d in range(1, 4):
            xtx[d][d] += 1e-6

        beta = _solve_linear_system(xtx, xty)
        if not beta:
            continue

        preds = [sum(beta[c] * row[c] for c in range(4)) for row in x_rows]
        resids = [yi - yh for yi, yh in zip(y, preds)]
        y_mean = statistics.mean(y)
        ss_tot = sum((yi - y_mean) ** 2 for yi in y)
        ss_res = sum(e * e for e in resids)
        r2 = max(0.0, min(1.0, 1.0 - (ss_res / ss_tot))) if ss_tot > 1e-12 else 0.0

        alpha_ann = round(max(-300.0, min(300.0, beta[0] * 365.0 * 100.0)), 2)
        inv_xtx = _invert_matrix(xtx)
        alpha_tstat = 0.0
        if inv_xtx and inv_xtx[0][0] > 0.0:
            sigma2 = ss_res / float(max(1, t_len - 4))
            se_alpha = math.sqrt(max(1e-12, sigma2 * inv_xtx[0][0]))
            alpha_tstat = round(beta[0] / se_alpha, 2)

        sd_e = statistics.stdev(resids) if len(resids) >= 2 else 0.0
        resid_z = (
            round(sum(resids[-14:]) / (sd_e * math.sqrt(14.0)), 2)
            if sd_e > 1e-9
            else 0.0
        )

        a["ff3_alpha_annual_pct"] = alpha_ann
        a["ff3_alpha_tstat"] = alpha_tstat
        a["ff3_resid_zscore"] = resid_z
        a["ff3_r2"] = round(r2, 3)
        a["ff3_pure_alpha_positive"] = bool((alpha_ann > 5.0 and alpha_tstat >= 1.0) or resid_z >= 0.75)


def apply_cross_sectional_residual_factors(assets: list[dict[str, Any]]) -> None:
    """Compute Fama-MacBeth cross-sectional 5D Reversal Z, 60D Vol-Adjusted Momentum Z, and Orthogonal Alpha Blend."""
    for a in assets:
        a["cs_reversal_5d_z"] = None
        a["cs_momentum_60d_z"] = None
        a["cs_orthogonal_alpha"] = None
        a["cs_alpha_bullish"] = False

    elig = [a for a in assets if not a.get("benchmark") and len(a.get("_log_returns_60d") or []) >= 40]
    if len(elig) < 5:
        return

    raw_rev5: dict[str, float] = {}
    raw_mom60: dict[str, float] = {}
    for a in elig:
        rets = a["_log_returns_60d"]
        rev5 = -sum(rets[-5:])
        sd60 = statistics.stdev(rets) if len(rets) >= 2 else 0.0
        mom60 = (sum(rets) / max(0.02, sd60 * math.sqrt(float(len(rets)))))
        raw_rev5[a["symbol"]] = rev5
        raw_mom60[a["symbol"]] = mom60

    def _cs_zmap(vals: dict[str, float]) -> dict[str, float]:
        arr = list(vals.values())
        if len(arr) < 3:
            return {k: 0.0 for k in vals}
        mu = statistics.mean(arr)
        sd = statistics.stdev(arr)
        if sd <= 1e-9:
            return {k: 0.0 for k in vals}
        return {k: max(-3.0, min(3.0, (v - mu) / sd)) for k, v in vals.items()}

    z_rev = _cs_zmap(raw_rev5)
    z_mom = _cs_zmap(raw_mom60)
    for a in elig:
        sym = a["symbol"]
        zr = round(z_rev[sym], 2)
        zm = round(z_mom[sym], 2)
        ortho = round(0.60 * z_rev[sym] + 0.40 * z_mom[sym], 2)
        a["cs_reversal_5d_z"] = zr
        a["cs_momentum_60d_z"] = zm
        a["cs_orthogonal_alpha"] = ortho
        a["cs_alpha_bullish"] = bool(ortho >= 0.75)


def calc_bayesian_calibration_adjustment(watchlist: dict[str, Any]) -> dict[str, Any]:
    """Compute bounded empirical Brier calibration shift from >=5 resolved spot outcomes."""
    resolved_statuses = {"TP1_HIT", "TP2_HIT", "STOPPED_OUT", "TIME_STOP_EXIT"}
    preds_pct: list[float] = []
    outcomes: list[float] = []
    sq_errs: list[float] = []

    for pos in watchlist.get("positions", []):
        st = pos.get("status")
        if st not in resolved_statuses:
            continue
        if st in {"TP1_HIT", "TP2_HIT"}:
            out = 1.0
        elif st == "TIME_STOP_EXIT":
            out = 1.0 if float(pos.get("realized_pnl_usd") or 0.0) > 0.0 else 0.0
        else:
            out = 0.0
        pred = pos.get("predicted_win_prob")
        prob_val = float(pred) if pred is not None else 0.60
        if prob_val > 1.0:
            prob_val /= 100.0
        prob_val = max(0.01, min(0.99, prob_val))
        preds_pct.append(prob_val * 100.0)
        outcomes.append(out)
        sq_errs.append((prob_val - out) ** 2)

    cnt = len(outcomes)
    if cnt == 0:
        return {
            "resolved_count": 0,
            "mean_pred_pct": None,
            "actual_win_rate_pct": None,
            "brier_score": None,
            "calibration_shift_pct": 0.0,
            "status": "INSUFFICIENT_SAMPLE (<5)",
        }

    mean_pred = round(statistics.mean(preds_pct), 1)
    actual_wr = round(statistics.mean(outcomes) * 100.0, 1)
    brier = round(statistics.mean(sq_errs), 4)
    if cnt >= 5:
        raw_gap = actual_wr - mean_pred
        shift = round(max(-8.0, min(8.0, 0.35 * raw_gap)), 2)
        if shift <= -1.5:
            status = "OVERCONFIDENT_SHRUNK"
        elif shift >= 1.5:
            status = "UNDERCONFIDENT_BOOSTED"
        else:
            status = "WELL_CALIBRATED"
    else:
        shift = 0.0
        status = "INSUFFICIENT_SAMPLE (<5)"

    return {
        "resolved_count": cnt,
        "mean_pred_pct": mean_pred,
        "actual_win_rate_pct": actual_wr,
        "brier_score": brier,
        "calibration_shift_pct": shift,
        "status": status,
    }


def calc_bayesian_win_probability(
    asset: dict[str, Any],
    fng_val: int | None,
    btc_adx: float | None,
    calibration_shift_pct: float = 0.0,
) -> dict[str, Any]:
    """Compute 4-Bucket Orthogonal Bayesian Posterior Win Probability with intra-bucket correlation damping (rho=0.25)."""
    fng_eff = 50 if fng_val is None else fng_val
    adx_eff = 0.0 if btc_adx is None else btc_adx

    if fng_eff >= 75:
        p0 = 0.42  # Extreme Greed / Euphoria ceiling penalty
    elif fng_eff <= 15 and adx_eff >= 35.0:
        p0 = 0.44
    elif fng_eff >= 45:
        p0 = 0.52
    else:
        p0 = 0.48

    if (asset.get("bt_signals") or 0) >= 4 and asset.get("bt_win_rate_pct") is not None:
        prior = 0.65 * p0 + 0.35 * (asset["bt_win_rate_pct"] / 100.0)
    else:
        prior = p0
    prior = max(0.25, min(0.75, prior))

    prior_log_odds = math.log(prior / (1.0 - prior))
    risk_penalties = 0.0

    # --- Bucket 1: Valuation, Volatility Compression, Fundamental Cashflow Value & Macro Structure ---
    b1_pos: list[float] = []
    z50 = asset.get("zscore_50d")
    rsi_c = asset.get("rsi_1d_closed")
    if (z50 is not None and z50 >= 1.5) or (rsi_c is not None and rsi_c >= 65.0):
        risk_penalties -= 0.55
    elif (z50 is not None and z50 >= 1.0) or (rsi_c is not None and rsi_c >= 58.0):
        risk_penalties -= 0.20
    elif (z50 is not None and z50 <= -1.8) or (rsi_c is not None and rsi_c <= 32.0):
        b1_pos.append(0.22)
    elif (z50 is not None and z50 <= -1.3) or (rsi_c is not None and rsi_c <= 36.0):
        b1_pos.append(0.10)

    k_reg = asset.get("kalman_regime")
    if asset.get("falling_knife_risk") or k_reg == "FALLING_KNIFE_BREAKDOWN":
        risk_penalties -= 0.55
    elif asset.get("bear_trend_exhausting"):
        b1_pos.append(0.14)

    if asset.get("ttm_squeeze_fired_bull"):
        b1_pos.append(0.14)
    elif asset.get("bbw_squeeze"):
        b1_pos.append(0.10)

    val_tier = asset.get("fundamental_value_tier")
    if val_tier == "HIGH_CASHFLOW_VALUE":
        b1_pos.append(0.16)
    elif val_tier == "FAIR_REVENUE_VALUATION":
        b1_pos.append(0.08)
    elif val_tier == "OVERVALUED_HYPE_MULTIPLE":
        risk_penalties -= 0.15

    w_state = asset.get("weekly_trend_state")
    if k_reg in ("DECELERATING_DOWNTREND", "STRUCTURAL_UPTREND") and w_state in (
        "WEEKLY_UPTREND_HH_HL",
        "WEEKLY_RECLAIM_ABOVE_EMA20",
        "WEEKLY_BASE_HIGHER_LOW",
    ):
        b1_pos.append(0.10)

    s_rr = asset.get("struct_rr_ratio")
    if s_rr is not None and float(s_rr) < 0.85:
        risk_penalties -= 0.18

    # --- Bucket 2: Microstructure, Passive Bid Absorption & Reclaim ---
    b2_pos: list[float] = []
    sfp_bull = bool(asset.get("wyckoff_sfp_bullish"))
    if asset.get("cvd_absorption") or asset.get("bullish_divergence"):
        b2_pos.append(0.26)
        if sfp_bull:
            b2_pos.append(0.12)
    elif sfp_bull:
        b2_pos.append(0.22)
    elif (asset.get("taker_buy_pct_7d") or 0.0) >= 50.8:
        b2_pos.append(0.10)

    if asset.get("cmf_passive_absorption") or (asset.get("cmf_20d") or 0.0) >= 0.06:
        b2_pos.append(0.14)
    if asset.get("seller_exhaustion_reclaim") and not asset.get("falling_knife_risk"):
        b2_pos.append(0.10)

    # --- Bucket 3: Quantitative Orthogonal Alpha & Cross-Sectional Factors ---
    b3_pos: list[float] = []
    has_idio = (asset.get("idiosyncratic_alpha_30d_pct") or 0.0) > 0.0
    has_ff3 = bool(asset.get("ff3_pure_alpha_positive"))
    if has_idio and has_ff3:
        b3_pos.append(0.20)
    elif has_idio:
        b3_pos.append(0.15)
    elif has_ff3:
        b3_pos.append(0.10)

    if asset.get("hurst_100d") is not None and asset["hurst_100d"] < 0.46:
        b3_pos.append(0.14)

    pz = asset.get("peer_spread_zscore")
    hl = asset.get("ou_half_life_days")
    if pz is not None and pz <= -1.5 and hl is not None and hl <= 25.0:
        b3_pos.append(0.16 if asset.get("coint_stationary", True) else 0.08)

    if asset.get("cs_alpha_bullish") or (asset.get("cs_orthogonal_alpha") or 0.0) >= 0.75:
        b3_pos.append(0.14)
    if asset.get("flush_resilience_bullish") or (asset.get("flush_resilience_pct") or 0.0) >= 0.50:
        b3_pos.append(0.12)

    # --- Bucket 4: Empirical Purged Walk-Forward Backtest & Active-Regime EV ---
    b4_pos: list[float] = []
    bt_ev = asset.get("bt_expectancy_pct")
    dsr_p = asset.get("bt_dsr_prob")
    if asset.get("bt_stat_significant"):
        b4_pos.append(0.24)
    elif dsr_p is not None and float(dsr_p) >= 0.75 and (bt_ev or 0.0) > 0.0:
        b4_pos.append(0.16)
    elif bt_ev is not None and bt_ev < -3.0:
        risk_penalties -= 0.45
    elif bt_ev is not None and bt_ev < 0.0:
        risk_penalties -= 0.35

    reg_sigs = int(asset.get("bt_regime_signals") or 0)
    reg_ev = asset.get("bt_regime_ev_pct")
    if reg_sigs >= 4 and reg_ev is not None:
        if float(reg_ev) >= 1.5 and (bt_ev or 0.0) > 0.0:
            b4_pos.append(0.08)
        elif float(reg_ev) < -2.0:
            risk_penalties -= 0.22

    def _disc_bucket(vals: list[float], rho: float = 0.25) -> float:
        m_cnt = len(vals)
        if m_cnt == 0:
            return 0.0
        return sum(vals) / math.sqrt(1.0 + rho * float(m_cnt - 1))

    bucket_scores = [_disc_bucket(b) for b in (b1_pos, b2_pos, b3_pos, b4_pos)]
    active_buckets = sum(1 for bs in bucket_scores if bs > 0.0)
    if active_buckets <= 1:
        cross_mult = 0.72
    elif active_buckets == 2:
        cross_mult = 0.80
    elif active_buckets == 3:
        cross_mult = 0.88
    else:
        cross_mult = 0.94

    pos_evidence = sum(bucket_scores) * cross_mult
    log_odds = prior_log_odds + pos_evidence + risk_penalties

    raw_post_pct = round(max(0.12, min(0.88, 1.0 / (1.0 + math.exp(-log_odds)))) * 100.0, 1)
    cal_shift = round(float(calibration_shift_pct), 2)
    cal_post_pct = round(max(12.0, min(88.0, raw_post_pct + cal_shift)), 1)
    return {
        "prior_win_prob_pct": round(prior * 100.0, 1),
        "posterior_win_prob_pct": cal_post_pct,
        "calibration_shift_pct": cal_shift,
        "bayes_independent_buckets": active_buckets,
    }


def calc_monte_carlo_cvar_and_kelly(asset: dict[str, Any]) -> dict[str, Any]:
    """Simulate vol-scaled 20D bootstrap paths for VaR/CVaR 95% and dynamic-payoff Quarter-Kelly."""
    rets = asset.get("_log_returns_180d") or asset.get("_log_returns_60d") or []
    vol_ratio = float(asset.get("vol_clustering_ratio") or 1.0)
    vol_scale = 1.0 + 0.5 * (min(1.85, max(0.75, vol_ratio)) - 1.0)
    mc_var = None
    mc_cvar = None
    if len(rets) >= 20:
        rng = random.Random(42)
        paths: list[float] = []
        max_start = len(rets) - 4
        for _ in range(400):
            s_log = 0.0
            for _blk in range(5):
                idx = rng.randint(0, max_start)
                blk_sum = rets[idx] + rets[idx + 1] + rets[idx + 2] + rets[idx + 3]
                s_log += blk_sum * vol_scale
            paths.append((math.exp(s_log) - 1.0) * 100.0)
        paths.sort()
        idx5 = max(1, int(0.05 * len(paths)))
        mc_var = round(paths[idx5], 2)
        mc_cvar = round(statistics.mean(paths[:idx5]), 2)

    p = (asset.get("posterior_win_prob_pct") or 50.0) / 100.0
    price = asset.get("price")
    tp1 = asset.get("alg_tp1_price")
    tp2 = asset.get("alg_tp2_price")
    sl = asset.get("alg_cut_loss") or asset.get("atr_macro_sl")
    exit_frac = float(asset.get("alg_tp1_exit_pct") or 50.0) / 100.0
    if price and tp1 and sl and float(price) > float(sl) and float(tp1) > float(price):
        blended_tp = exit_frac * float(tp1) + (1.0 - exit_frac) * float(tp2 or tp1)
        b = max(0.5, min(4.0, (blended_tp - float(price)) / (float(price) - float(sl))))
    else:
        b = 1.3333

    f_kelly = max(0.0, (p * b - (1.0 - p)) / b)
    kelly_q_pct = round(0.25 * f_kelly * 100.0, 1)

    atr_alloc = asset.get("max_position_size_pct") or 10.0
    sim_alloc_pct = (
        0.0
        if (f_kelly <= 0.0 or asset.get("falling_knife_risk") or p < 0.45)
        else round(min(20.0, min(atr_alloc, kelly_q_pct)), 1)
    )

    return {
        "mc_var_95_pct": mc_var,
        "mc_cvar_95_pct": mc_cvar,
        "mc_vol_scale": round(vol_scale, 2),
        "kelly_payoff_b": round(b, 2),
        "kelly_quarter_pct": kelly_q_pct,
        "max_position_size_pct": sim_alloc_pct,
    }


def detect_bullish_divergence(
    closes: list[float], lows: list[float], rsi_series: list[float | None]
) -> bool:
    """Detect daily bullish RSI or MACD-Histogram divergence across recent 30-day troughs."""
    if len(closes) < 32:
        return False

    recent_window_start = len(lows) - 10
    prior_window_start = len(lows) - 30
    prior_window_end = len(lows) - 10

    recent_idx = min(range(recent_window_start, len(lows)), key=lambda i: lows[i])
    prior_idx = min(range(prior_window_start, prior_window_end), key=lambda i: lows[i])

    recent_rsi = rsi_series[recent_idx]
    prior_rsi = rsi_series[prior_idx]
    rsi_div = bool(
        recent_rsi is not None
        and prior_rsi is not None
        and (lows[recent_idx] <= lows[prior_idx] * 1.015)
        and (recent_rsi >= prior_rsi + 2.0)
        and (recent_rsi < 48.0)
    )

    macd_div = False
    if len(closes) >= 42:
        ema12 = calc_ema_series(closes, 12)
        ema26 = calc_ema_series(closes, 26)
        off = len(ema12) - len(ema26)
        macd_line = [ema12[i + off] - ema26[i] for i in range(len(ema26))]
        sig = calc_ema_series(macd_line, 9)
        if sig:
            h_start = len(macd_line) - len(sig)
            hist_tail = [macd_line[h_start + i] - sig[i] for i in range(len(sig))]
            c_offset = len(closes) - len(hist_tail)
            r_h = recent_idx - c_offset
            p_h = prior_idx - c_offset
            if 0 <= p_h < r_h < len(hist_tail):
                macd_div = bool(
                    lows[recent_idx] <= lows[prior_idx] * 1.015
                    and hist_tail[p_h] < 0.0
                    and hist_tail[r_h] > hist_tail[p_h] * 0.70
                )

    return rsi_div or macd_div


def calc_support_resistance(
    highs: list[float], lows: list[float], closes: list[float], quote_volumes: list[float]
) -> dict[str, float | None]:
    """Compute structural horizontal S1/S2/R1/R2, 90D Typical-Price HVN, and 70% Value Area (VAL/VAH)."""
    if not closes:
        return {
            "s1_support": None,
            "s2_macro_floor": None,
            "r1_resistance": None,
            "r2_major_resistance": None,
            "high_52w": None,
            "hvn_price": None,
            "val_price": None,
            "vah_price": None,
        }

    s1 = min(lows[-20:]) if len(lows) >= 20 else min(lows)
    s2 = min(lows[-250:]) if len(lows) >= 250 else min(lows)
    r1 = max(highs[-20:]) if len(highs) >= 20 else max(highs)
    r2 = max(highs[-90:]) if len(highs) >= 90 else max(highs)
    high_52w = max(highs[-250:]) if len(highs) >= 250 else max(highs)

    win_h = highs[-90:]
    win_l = lows[-90:]
    win_c = closes[-90:]
    win_qv = quote_volumes[-90:]
    tps = [(h + l + c) / 3.0 for h, l, c in zip(win_h, win_l, win_c)]
    lo_p = min(tps)
    hi_p = max(tps)
    total_qv = sum(win_qv)
    if hi_p > lo_p and total_qv > 0:
        n_bins = 20
        bins = [0.0] * n_bins
        step = (hi_p - lo_p) / float(n_bins)
        for tp, qv in zip(tps, win_qv):
            idx = min(n_bins - 1, max(0, int((tp - lo_p) / step)))
            bins[idx] += qv
        best_bin = max(range(n_bins), key=lambda b: bins[b])
        hvn_price = lo_p + (best_bin + 0.5) * step

        # Expand outward from HVN bin until >= 70% of 90D volume is enclosed (Value Area)
        lo_bin = best_bin
        hi_bin = best_bin
        acc_vol = bins[best_bin]
        target_vol = total_qv * 0.70
        while acc_vol < target_vol and (lo_bin > 0 or hi_bin < n_bins - 1):
            v_lo = bins[lo_bin - 1] if lo_bin > 0 else -1.0
            v_hi = bins[hi_bin + 1] if hi_bin < n_bins - 1 else -1.0
            if v_hi >= v_lo and hi_bin < n_bins - 1:
                hi_bin += 1
                acc_vol += bins[hi_bin]
            elif lo_bin > 0:
                lo_bin -= 1
                acc_vol += bins[lo_bin]
        val_price = lo_p + lo_bin * step
        vah_price = lo_p + (hi_bin + 1) * step
    else:
        hvn_price = closes[-1]
        val_price = closes[-1]
        vah_price = closes[-1]

    return {
        "s1_support": s1,
        "s2_macro_floor": s2,
        "r1_resistance": r1,
        "r2_major_resistance": r2,
        "high_52w": high_52w,
        "hvn_price": hvn_price,
        "val_price": val_price,
        "vah_price": vah_price,
    }


def classify_structure(
    close: float | None,
    ema50: float | None,
    ema200: float | None,
    rsi_1d: float | None,
    change_30d: float | None,
) -> str:
    """Classify Wyckoff / technical phase cleanly."""
    if close is None or ema50 is None or ema200 is None or rsi_1d is None:
        return "Insufficient Data"
    if close > ema50 and ema50 >= ema200:
        if rsi_1d >= 68:
            return "Distribution / Overextended"
        return "Markup (Bullish Uptrend)"
    if close < ema50 and close < ema200:
        if rsi_1d <= 36:
            return "Late Markdown / Testing Support (Oversold Compression)"
        if change_30d is not None and -12.0 <= change_30d <= 8.0 and 38 <= rsi_1d <= 54:
            return "Accumulation / Base Building"
        return "Markdown (Bearish Trend)"
    if rsi_1d <= 40:
        return "Pullback into Support"
    return "Consolidation / Range-Bound"


def _average_ranks(vals: list[float]) -> list[float]:
    """Compute average tie-aware fractional ranks (1..N) for Spearman correlation."""
    n = len(vals)
    indexed = sorted(enumerate(vals), key=lambda kv: kv[1])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_r
        i = j + 1
    return ranks


def _spearman_rank_corr(xs: list[float], ys: list[float]) -> float | None:
    """Compute tie-aware Spearman rank correlation between paired numeric lists."""
    n = min(len(xs), len(ys))
    if n < 6:
        return None
    rx = _average_ranks(xs[-n:])
    ry = _average_ranks(ys[-n:])
    mx = statistics.mean(rx)
    my = statistics.mean(ry)
    vx = sum((a - mx) ** 2 for a in rx)
    vy = sum((b - my) ** 2 for b in ry)
    if vx <= 0.0 or vy <= 0.0:
        return None
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    return cov / math.sqrt(vx * vy)


def calc_spearman_rank_ic_and_weights(
    today: date,
    assets_by_sym: dict[str, dict[str, Any]],
    history_path: Path | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Audit historical Rank IC across >=7D matured scan snapshots and compute adaptive pillar weights."""
    cfg = config or DEFAULT_CONFIG
    adaptive_enabled = bool(cfg.get("adaptive_ic_enabled", True))
    min_snaps = int(cfg.get("min_ic_snapshots", 10))
    default_weights = {"technical": 1.0, "tokenomics": 1.0, "onchain": 1.0, "liquidity": 1.0}
    path = history_path or SCANS_HISTORY_PATH

    if not path.exists():
        return {
            "snapshots_evaluated": 0,
            "min_required_snapshots": min_snaps,
            "mean_total_rank_ic": None,
            "pillar_rank_ics": {"technical": None, "tokenomics": None, "onchain": None, "liquidity": None},
            "pillar_weights": dict(default_weights),
            "status": f"COLLECTING_HISTORY (<{min_snaps} matured)",
        }

    snaps: list[tuple[date, dict[str, Any]]] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
            if isinstance(rec, dict) and rec.get("date") and isinstance(rec.get("asset_scores"), dict):
                snaps.append((date.fromisoformat(rec["date"]), rec["asset_scores"]))
        except Exception:
            continue
    snaps.sort(key=lambda x: x[0])

    total_ics: list[float] = []
    pillar_ic_lists: dict[str, list[float]] = {"technical": [], "tokenomics": [], "onchain": [], "liquidity": []}

    for idx, (s_date, score_map) in enumerate(snaps):
        if (today - s_date).days < 7:
            continue
        fwd_prices: dict[str, float] = {}
        # Prefer historical snapshot ~7..14 days later when available; otherwise use today's live price
        for f_date, f_map in snaps[idx + 1 :]:
            gap = (f_date - s_date).days
            if 7 <= gap <= 21:
                fwd_prices = {sym: float(v["price"]) for sym, v in f_map.items() if v.get("price")}
                break
        if not fwd_prices:
            age_days = (today - s_date).days
            if 7 <= age_days <= 21:
                fwd_prices = {
                    sym: float(a["price"])
                    for sym, a in assets_by_sym.items()
                    if a.get("price") and float(a["price"]) > 0.0
                }
            else:
                continue

        common = [
            sym
            for sym, rec in score_map.items()
            if rec.get("price") and float(rec["price"]) > 0.0 and fwd_prices.get(sym, 0.0) > 0.0
        ]
        if len(common) < 6:
            continue

        fwd_rets = [(fwd_prices[s] / float(score_map[s]["price"])) - 1.0 for s in common]
        tot_scores = [float(score_map[s].get("total") or 0.0) for s in common]
        ic_tot = _spearman_rank_corr(tot_scores, fwd_rets)
        if ic_tot is not None:
            total_ics.append(ic_tot)
        for p_key in ("technical", "tokenomics", "onchain", "liquidity"):
            p_scores = [float(score_map[s].get(p_key) or 0.0) for s in common]
            ic_p = _spearman_rank_corr(p_scores, fwd_rets)
            if ic_p is not None:
                pillar_ic_lists[p_key].append(ic_p)

    evaluated = len(total_ics)
    mean_tot = round(statistics.mean(total_ics), 4) if total_ics else None
    mean_pillars = {
        k: (round(statistics.mean(v), 4) if v else None)
        for k, v in pillar_ic_lists.items()
    }

    weights = dict(default_weights)
    if adaptive_enabled and evaluated >= min_snaps:
        raw_w = {}
        for k in ("technical", "tokenomics", "onchain", "liquidity"):
            ic_k = mean_pillars.get(k)
            adj = 1.0 + 1.5 * float(ic_k) if ic_k is not None else 1.0
            raw_w[k] = max(0.80, min(1.20, adj))
        w_sum = sum(raw_w.values())
        if w_sum > 0.0:
            weights = {k: round(raw_w[k] * (4.0 / w_sum), 3) for k in raw_w}

    if evaluated < min_snaps or mean_tot is None:
        status = f"COLLECTING_HISTORY (<{min_snaps} matured)"
    elif mean_tot >= 0.05:
        status = "POSITIVE_ALPHA_IC"
    elif mean_tot < 0.0:
        status = "WEAK_IC_REWEIGHTED"
    else:
        status = "NEUTRAL_IC"

    return {
        "snapshots_evaluated": evaluated,
        "min_required_snapshots": min_snaps,
        "mean_total_rank_ic": mean_tot,
        "pillar_rank_ics": mean_pillars,
        "pillar_weights": weights,
        "status": status,
    }


def compute_scores(
    asset: dict[str, Any], pillar_weights: dict[str, float] | None = None
) -> dict[str, float]:
    """Compute transparent 0-100 multi-factor quantitative spot score with optional Rank IC weights."""
    rsi_1d = asset.get("rsi_1d_closed")
    if rsi_1d is None:
        rsi_1d = asset.get("rsi_1d")
    rsi_1w = asset.get("rsi_1w")
    close = asset.get("price") or 0.0
    s1 = asset.get("s1_support") or close
    high_52w = asset.get("high_52w") or close
    bull_div = asset.get("bullish_divergence", False)

    rsi_pts = 5.0
    if rsi_1d is not None:
        if 28.0 <= rsi_1d <= 40.0:
            rsi_pts = 13.0
        elif rsi_1d < 28.0 or (40.0 < rsi_1d <= 46.0):
            rsi_pts = 10.5
        elif 46.0 < rsi_1d <= 54.0:
            rsi_pts = 7.5
        elif 54.0 < rsi_1d <= 65.0:
            rsi_pts = 5.0
        else:
            rsi_pts = 2.0

    dist_s1_pct = ((close - s1) / s1 * 100.0) if s1 > 0 else 10.0
    sup_pts = 6.0 if dist_s1_pct <= 4.0 else (4.0 if dist_s1_pct <= 9.0 else (2.5 if dist_s1_pct <= 15.0 else 1.0))

    drawdown_pct = ((high_52w - close) / high_52w * 100.0) if high_52w > 0 else 0.0
    dd_pts = min(4.0, max(0.0, drawdown_pct / 14.0))

    wk_pts = (3.0 if rsi_1w <= 46.0 else (1.5 if rsi_1w <= 55.0 else 0.0)) if rsi_1w is not None else 0.0
    if bull_div:
        wk_pts += 3.0
    if asset.get("wyckoff_sfp_bullish"):
        wk_pts += 2.0
    if asset.get("seller_exhaustion_reclaim") and not asset.get("falling_knife_risk"):
        wk_pts += 1.0

    rs_pts = 0.0
    if (asset.get("rs_7d_pct") or 0.0) > 0:
        rs_pts += 1.0
    if asset.get("rs_higher_low"):
        rs_pts += 1.0
    if (asset.get("idiosyncratic_alpha_30d_pct") or 0.0) > 0:
        rs_pts += 1.5
    if asset.get("ff3_pure_alpha_positive"):
        rs_pts += 1.0
    if asset.get("flush_resilience_bullish"):
        rs_pts += 1.0
    if asset.get("cvd_absorption"):
        rs_pts += 1.5
    if asset.get("ttm_squeeze_fired_bull"):
        rs_pts += 1.5
    elif asset.get("ttm_squeeze_state") == "SQUEEZE_BULL_BUILD":
        rs_pts += 0.75
    if asset.get("avwap_cap_reclaimed") and asset.get("poc_accumulation_shift"):
        rs_pts += 1.0
    if asset.get("bt_stat_significant"):
        rs_pts += 2.0
    elif asset.get("bt_positive_edge"):
        rs_pts += 1.0
    if asset.get("falling_knife_risk"):
        rs_pts -= 3.0

    tech_score = max(0.0, min(35.0, rsi_pts + sup_pts + dd_pts + wk_pts + rs_pts))

    circ_ratio = asset.get("circ_ratio_pct")
    if circ_ratio is None:
        circ_pts = 5.0
    elif circ_ratio >= 75.0:
        circ_pts = 14.0
    elif circ_ratio >= 60.0:
        circ_pts = 10.5
    elif circ_ratio >= 45.0:
        circ_pts = 6.5
    else:
        circ_pts = 3.0

    cap_pts = 4.5 if asset.get("max_supply") else 2.0
    mcap = asset.get("market_cap") or 0.0
    fdv = asset.get("fdv") or 0.0
    mcap_fdv = (mcap / fdv) if fdv > 0 else 0.0
    fdv_pts = 5.0 if mcap_fdv >= 0.75 else (3.0 if mcap_fdv >= 0.55 else 1.0)
    shariah_pts = 1.5 if asset.get("shariah_tier") == "TIER_1_PURE_HALAL_UTILITY" else 0.0
    tokenomics_score = min(25.0, circ_pts + cap_pts + fdv_pts + shariah_pts)

    tvl = asset.get("defillama_tvl") or 0.0
    fees_30d = asset.get("fees_30d") or 0.0
    fees_7d = asset.get("fees_7d") or 0.0

    tvl_pts = min(9.0, max(0.0, (math.log10(tvl) - 6.0) * 2.5)) if tvl > 1e6 else 1.5
    fee_pts = min(9.0, max(0.0, (math.log10(fees_30d) - 3.5) * 2.5)) if fees_30d > 3000 else 1.5
    if not asset.get("llama_chain_names") and fees_30d == 0:
        tvl_pts = 4.5
        fee_pts = 4.5
    elif fees_30d == 0 and tvl < 15_000_000:
        # Fair neutral floor for PoW payment/compute/interchain hubs whose value is not EVM DeFi TVL
        tvl_pts = max(tvl_pts, 4.0)
        fee_pts = max(fee_pts, 4.0)

    mom_pts = 2.0
    if fees_30d > 0 and fees_7d > 0:
        ratio = (fees_7d / 7.0) / (fees_30d / 30.0)
        mom_pts = 7.0 if ratio >= 1.05 else (5.0 if ratio >= 0.90 else (3.0 if ratio >= 0.70 else 2.0))
    val_tier = asset.get("fundamental_value_tier")
    val_pts = (
        2.0
        if val_tier == "HIGH_CASHFLOW_VALUE"
        else (1.0 if val_tier == "FAIR_REVENUE_VALUATION" else (-1.5 if val_tier == "OVERVALUED_HYPE_MULTIPLE" else 0.0))
    )
    onchain_score = max(0.0, min(25.0, tvl_pts + fee_pts + mom_pts + val_pts))

    vol_24h = asset.get("volume_24h") or 0.0
    vol_mcap = (vol_24h / mcap * 100.0) if mcap > 0 else 0.0
    liq_pts = 8.0 if vol_mcap >= 2.0 else (5.0 if vol_mcap >= 1.0 else 2.0)

    vol_ratio = asset.get("vol_ratio_30d") or 1.0
    hvn_price = asset.get("hvn_price") or close
    hvn_dist_pct = abs(close - hvn_price) / hvn_price * 100.0 if hvn_price > 0 else 10.0
    vp_pts = 3.5 if 0.6 <= vol_ratio <= 1.6 else (2.5 if vol_ratio > 1.6 else 1.5)
    vp_pts += 3.5 if hvn_dist_pct <= 8.0 else (2.0 if hvn_dist_pct <= 15.0 else 0.0)
    liquidity_score = min(15.0, liq_pts + vp_pts)

    w = pillar_weights or {"technical": 1.0, "tokenomics": 1.0, "onchain": 1.0, "liquidity": 1.0}
    total = round(
        min(
            100.0,
            max(
                0.0,
                tech_score * float(w.get("technical", 1.0))
                + tokenomics_score * float(w.get("tokenomics", 1.0))
                + onchain_score * float(w.get("onchain", 1.0))
                + liquidity_score * float(w.get("liquidity", 1.0)),
            ),
        ),
        1,
    )
    return {
        "total": total,
        "technical": round(tech_score, 1),
        "tokenomics": round(tokenomics_score, 1),
        "onchain": round(onchain_score, 1),
        "liquidity": round(liquidity_score, 1),
    }


def _sector_for_symbol(symbol: str) -> str:
    """Resolve SECTOR_GROUPS bucket name for a ticker symbol."""
    sym = symbol.upper()
    return next((g for g, syms in SECTOR_GROUPS.items() if sym in syms), "UNCLASSIFIED")


def calc_left_tail_corr(
    xs: list[float],
    ys: list[float],
    btc_rets: list[float] | None = None,
    tail_quantile: float = 0.20,
) -> float | None:
    """Compute conditional downside correlation during worst BTC (or joint) tail drawdown days."""
    vecs = [xs, ys] + ([btc_rets] if btc_rets else [])
    m = min((len(v) for v in vecs), default=0)
    if m < 25:
        return None
    x = xs[-m:]
    y = ys[-m:]
    ref = btc_rets[-m:] if btc_rets else [(x[i] + y[i]) * 0.5 for i in range(m)]
    k_tail = max(6, min(m, int(round(m * tail_quantile))))
    worst_indices = sorted(range(m), key=lambda i: ref[i])[:k_tail]
    xt = [x[i] for i in worst_indices]
    yt = [y[i] for i in worst_indices]
    mx = statistics.mean(xt)
    my = statistics.mean(yt)
    vx = sum((a - mx) ** 2 for a in xt)
    vy = sum((b - my) ** 2 for b in yt)
    if vx <= 1e-12 or vy <= 1e-12:
        return None
    cov = sum((a - mx) * (b - my) for a, b in zip(xt, yt))
    return cov / math.sqrt(vx * vy)


def _ledoit_wolf_shrink_cov(mat_rows: list[list[float]]) -> tuple[list[list[float]], float]:
    """Analytical Ledoit-Wolf shrinkage of a T x P return matrix toward constant-correlation target F."""
    t_len = len(mat_rows)
    if t_len < 3 or not mat_rows[0]:
        return [], 0.0
    p = len(mat_rows[0])
    mu = [sum(mat_rows[t][j] for t in range(t_len)) / float(t_len) for j in range(p)]
    centered = [[mat_rows[t][j] - mu[j] for j in range(p)] for t in range(t_len)]
    denom = float(max(1, t_len - 1))

    cov = [[0.0] * p for _ in range(p)]
    for row in centered:
        for i in range(p):
            ri = row[i]
            for j in range(i, p):
                cov[i][j] += ri * row[j]
    for i in range(p):
        for j in range(i, p):
            val = cov[i][j] / denom
            cov[i][j] = val
            cov[j][i] = val
        cov[i][i] = max(1e-8, cov[i][i])

    if p < 2:
        return cov, 0.0

    sds = [math.sqrt(cov[i][i]) for i in range(p)]
    off_corr_sum = 0.0
    for i in range(p):
        for j in range(i + 1, p):
            c_ij = max(-0.999, min(0.999, cov[i][j] / max(1e-12, sds[i] * sds[j])))
            off_corr_sum += c_ij
    avg_corr = (2.0 * off_corr_sum) / float(p * (p - 1))

    # Constant-correlation target F_ij = avg_corr * sd_i * sd_j (diagonal = sample variance)
    target = [[0.0] * p for _ in range(p)]
    for i in range(p):
        target[i][i] = cov[i][i]
        for j in range(i + 1, p):
            f_ij = avg_corr * sds[i] * sds[j]
            target[i][j] = f_ij
            target[j][i] = f_ij

    # Analytical shrinkage intensity delta* = min(1, max(0, pi_off / gamma_off))
    # For constant-correlation target F_ii = S_ii, exact Ledoit-Wolf (2004) has pi_ii - rho_ii = 0 & gamma_ii = 0,
    # so only off-diagonal pairs (i != j) contribute to both numerator and denominator.
    gamma_hat = 0.0
    pi_hat = 0.0
    for i in range(p):
        for j in range(i + 1, p):
            gamma_hat += 2.0 * ((cov[i][j] - target[i][j]) ** 2)
            s_ij = cov[i][j]
            var_ij = sum(((centered[t][i] * centered[t][j]) - s_ij) ** 2 for t in range(t_len)) / float(t_len * t_len)
            pi_hat += 2.0 * var_ij
    delta = max(0.0, min(1.0, pi_hat / max(1e-12, gamma_hat)))

    shrunk = [[0.0] * p for _ in range(p)]
    for i in range(p):
        for j in range(p):
            shrunk[i][j] = (1.0 - delta) * cov[i][j] + delta * target[i][j]
        shrunk[i][i] = max(1e-6, shrunk[i][i])
    return shrunk, round(delta, 4)


def calc_spectral_absorption_ratio(
    assets: list[dict[str, Any]],
    n_components: int = 2,
    ar_threshold: float = 0.72,
    z_threshold: float = 1.25,
) -> dict[str, Any]:
    """Compute Kritzman Spectral Absorption Ratio (Top-k Eigenvalue fraction) over Ledoit-Wolf shrunk universe correlations."""
    eligible = [
        a
        for a in assets
        if not a.get("benchmark") and len(a.get("_log_returns_60d") or []) >= 45
    ]
    if len(eligible) < 5:
        return {
            "absorption_ratio": None,
            "absorption_ratio_zscore": None,
            "absorption_fragility_alert": False,
            "absorption_lw_delta": None,
            "absorption_assets_used": len(eligible),
        }

    p = len(eligible)
    t_len = min(len(a["_log_returns_60d"]) for a in eligible)
    win = min(30, max(20, t_len // 2))
    if t_len < win + 8:
        return {
            "absorption_ratio": None,
            "absorption_ratio_zscore": None,
            "absorption_fragility_alert": False,
            "absorption_lw_delta": None,
            "absorption_assets_used": p,
        }

    def _window_ar(rows: list[list[float]]) -> tuple[float, float]:
        cov_lw, lw_delta = _ledoit_wolf_shrink_cov(rows)
        if not cov_lw:
            return 0.0, 0.0
        sds = [math.sqrt(max(1e-12, cov_lw[i][i])) for i in range(p)]
        mat = [
            [1.0 if i == j else max(-0.999, min(0.999, cov_lw[i][j] / (sds[i] * sds[j]))) for j in range(p)]
            for i in range(p)
        ]
        top_eigs: list[float] = []
        for _ in range(min(n_components, p)):
            v = [1.0 / math.sqrt(float(p))] * p
            lam = 0.0
            for _it in range(14):
                w = [sum(mat[i][j] * v[j] for j in range(p)) for i in range(p)]
                norm = math.sqrt(sum(x * x for x in w))
                if norm <= 1e-12:
                    lam = 0.0
                    break
                v = [x / norm for x in w]
                lam = norm
            top_eigs.append(max(0.0, lam))
            for i in range(p):
                for j in range(p):
                    mat[i][j] -= lam * v[i] * v[j]
        return min(1.0, sum(top_eigs) / float(p)), lw_delta

    all_rows = [[a["_log_returns_60d"][-t_len + t] for a in eligible] for t in range(t_len)]
    ar_hist: list[float] = []
    latest_delta = 0.0
    for end_idx in range(win, t_len + 1):
        ar_val, d_val = _window_ar(all_rows[end_idx - win : end_idx])
        ar_hist.append(ar_val)
        latest_delta = d_val

    cur_ar = ar_hist[-1]
    prior = ar_hist[:-1]
    ar_z = 0.0
    if len(prior) >= 5:
        mu_ar = statistics.mean(prior)
        sd_ar = statistics.stdev(prior)
        ar_z = (cur_ar - mu_ar) / sd_ar if sd_ar > 1e-6 else 0.0

    fragility = bool(cur_ar >= ar_threshold and ar_z >= z_threshold)
    return {
        "absorption_ratio": round(cur_ar, 3),
        "absorption_ratio_zscore": round(ar_z, 2),
        "absorption_fragility_alert": fragility,
        "absorption_lw_delta": round(latest_delta, 3),
        "absorption_assets_used": p,
    }


def calc_mahalanobis_turbulence(
    assets: list[dict[str, Any]], threshold_pct: float = 92.0
) -> dict[str, Any]:
    """Compute multivariate Mahalanobis Financial Turbulence Index with analytical Ledoit-Wolf shrinkage."""
    eligible = [a for a in assets if len(a.get("_log_returns_60d") or []) >= 45]
    if len(eligible) < 2:
        return {
            "turbulence_index": None,
            "turbulence_percentile": None,
            "turbulence_shock": False,
            "turbulence_lw_delta": None,
            "turbulence_assets_used": len(eligible),
        }

    eligible.sort(
        key=lambda a: (
            0 if a.get("symbol") == "BTC" else (1 if a.get("symbol") == "ETH" else 2),
            -(float(a.get("market_cap") or 0.0)),
            -(float((a.get("scores") or {}).get("total") or 0.0)),
            a.get("symbol") or "",
        )
    )
    selected = eligible[:8]
    k_assets = len(selected)
    t_len = min(len(a["_log_returns_60d"]) for a in selected)
    if t_len < 45:
        return {
            "turbulence_index": None,
            "turbulence_percentile": None,
            "turbulence_shock": False,
            "turbulence_lw_delta": None,
            "turbulence_assets_used": k_assets,
        }

    mat_r = [[a["_log_returns_60d"][-t_len + t] for a in selected] for t in range(t_len)]
    hist_r = mat_r[:-1]
    now_row = mat_r[-1]
    mu = [sum(hist_r[t][j] for t in range(len(hist_r))) / float(len(hist_r)) for j in range(k_assets)]
    cov, lw_delta = _ledoit_wolf_shrink_cov(hist_r)
    for i in range(k_assets):
        cov[i][i] = max(1e-6, cov[i][i] + 1e-6)

    inv_cov = _invert_matrix(cov)
    if not inv_cov:
        return {
            "turbulence_index": None,
            "turbulence_percentile": None,
            "turbulence_shock": False,
            "turbulence_lw_delta": round(lw_delta, 3),
            "turbulence_assets_used": k_assets,
        }

    def _mahal_d2(row: list[float]) -> float:
        diffs = [row[j] - mu[j] for j in range(k_assets)]
        q = 0.0
        for i in range(k_assets):
            s_row = sum(inv_cov[i][j] * diffs[j] for j in range(k_assets))
            q += diffs[i] * s_row
        return max(0.0, q) / float(k_assets)

    d_hist = [_mahal_d2(row) for row in hist_r]
    d_now = _mahal_d2(now_row)
    d_all = d_hist + [d_now]
    lt_cnt = sum(1 for d in d_all if d <= d_now)
    pct = round((lt_cnt / float(len(d_all))) * 100.0, 1)
    shock = bool(pct >= float(threshold_pct) and d_now >= 2.2)

    return {
        "turbulence_index": round(d_now, 2),
        "turbulence_percentile": pct,
        "turbulence_shock": shock,
        "turbulence_lw_delta": round(lw_delta, 3),
        "turbulence_assets_used": k_assets,
    }


def calc_hrp_portfolio_weights(assets: list[dict[str, Any]]) -> dict[str, float]:
    """Compute Lopez de Prado Hierarchical Risk Parity (HRP) weights with Ledoit-Wolf analytical covariance shrinkage."""
    eligible = [a for a in assets if len(a.get("_log_returns_60d") or []) >= 20]
    if not eligible:
        return {}
    if len(eligible) == 1:
        return {eligible[0]["symbol"]: 100.0}

    syms = [a["symbol"] for a in eligible]
    n = len(eligible)
    t_len = min(60, min(len(a["_log_returns_60d"]) for a in eligible))
    if t_len < 20:
        eq_w = round(100.0 / float(n), 1)
        return {s: eq_w for s in syms}

    mat_rows = [[a["_log_returns_60d"][-t_len + t] for a in eligible] for t in range(t_len)]
    cov, _ = _ledoit_wolf_shrink_cov(mat_rows)

    # Distance matrix d_ij = sqrt(0.5 * (1 - rho_ij))
    dist = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            denom_sd = math.sqrt(max(1e-12, cov[i][i] * cov[j][j]))
            rho = max(-0.99, min(0.99, cov[i][j] / denom_sd))
            d_val = math.sqrt(max(0.0, 0.5 * (1.0 - rho)))
            dist[i][j] = d_val
            dist[j][i] = d_val

    # Single-linkage agglomerative clustering for quasi-diagonalization ordering
    clusters: list[list[int]] = [[i] for i in range(n)]
    while len(clusters) > 1:
        best_pair = (0, 1)
        best_dist = float("inf")
        for a_i in range(len(clusters)):
            for b_i in range(a_i + 1, len(clusters)):
                d_cl = min(dist[x][y] for x in clusters[a_i] for y in clusters[b_i])
                if d_cl < best_dist:
                    best_dist = d_cl
                    best_pair = (a_i, b_i)
        c_left = clusters[best_pair[0]]
        c_right = clusters[best_pair[1]]
        clusters = [c for idx, c in enumerate(clusters) if idx not in best_pair]
        clusters.append(c_left + c_right)

    order = clusters[0]
    weights = [1.0] * n

    def _cluster_var(indices: list[int]) -> float:
        inv_diag = [1.0 / max(1e-6, cov[idx][idx]) for idx in indices]
        s_inv = sum(inv_diag)
        w_loc = [x / s_inv for x in inv_diag]
        var_c = 0.0
        for p_a, ia in enumerate(indices):
            for p_b, ib in enumerate(indices):
                var_c += w_loc[p_a] * w_loc[p_b] * cov[ia][ib]
        return max(1e-8, var_c)

    items_queue: list[list[int]] = [order]
    while items_queue:
        next_q: list[list[int]] = []
        for sub in items_queue:
            if len(sub) <= 1:
                continue
            mid = len(sub) // 2
            left = sub[:mid]
            right = sub[mid:]
            v_left = _cluster_var(left)
            v_right = _cluster_var(right)
            alpha = 1.0 - (v_left / (v_left + v_right))
            for idx_l in left:
                weights[idx_l] *= alpha
            for idx_r in right:
                weights[idx_r] *= (1.0 - alpha)
            if len(left) > 1:
                next_q.append(left)
            if len(right) > 1:
                next_q.append(right)
        items_queue = next_q

    w_sum = sum(weights)
    if w_sum <= 0.0:
        eq_w = round(100.0 / float(n), 1)
        return {s: eq_w for s in syms}

    raw_pcts = [round((weights[i] / w_sum) * 100.0, 1) for i in range(n)]
    diff = round(100.0 - sum(raw_pcts), 1)
    if abs(diff) > 0.0 and raw_pcts:
        max_idx = max(range(n), key=lambda k: raw_pcts[k])
        raw_pcts[max_idx] = round(max(0.1, raw_pcts[max_idx] + diff), 1)
    return {syms[i]: raw_pcts[i] for i in range(n)}


def _compute_active_heat_and_sectors(
    watchlist: dict[str, Any],
    init_cap: float = 10000.0,
    max_heat: float = 10.0,
    dip_max_heat: float = 3.0,
) -> dict[str, Any]:
    """Compute live dollar-at-risk portfolio heat (total & isolated per-sleeve), sector counts, and active symbols."""
    active_positions = [
        p
        for p in watchlist.get("positions", [])
        if p.get("status") in {"ACTIVE_DCA", "WAITING_DCA", "TP1_HIT", "PAPER_TRACKED"}
        and not p.get("closed_at")
    ]
    sector_counts: dict[str, int] = {}
    heat_used = 0.0
    trend_heat_used = 0.0
    dip_heat_used = 0.0
    active_syms: list[str] = []
    for p in active_positions:
        sym = (p.get("symbol") or "").upper()
        if sym:
            active_syms.append(sym)
        sec = _sector_for_symbol(p.get("symbol") or "")
        sector_counts[sec] = sector_counts.get(sec, 0) + 1
        if p.get("status") == "TP1_HIT":
            continue
        alloc_p = p.get("sim_alloc_pct")
        if alloc_p is None and p.get("sim_budget_usd") and init_cap > 0.0:
            alloc_p = (float(p["sim_budget_usd"]) / init_cap) * 100.0
        entry_p = float(p.get("avg_entry_price") or p.get("reference_spot_price") or 0.0)
        sl_p = float(p.get("cut_loss") or 0.0)
        slv_h = str(p.get("strategy_sleeve") or "DIP_REVERSION").upper()
        if alloc_p is not None and entry_p > 0.0 and sl_p > 0.0:
            if sl_p >= entry_p:
                pos_risk = 0.0
            else:
                pos_risk = min(4.0, max(0.25, ((entry_p - sl_p) / entry_p) * float(alloc_p)))
        elif slv_h == "CAP_SNIPER":
            pos_risk = 0.0
        else:
            pos_risk = 1.5
        heat_used += pos_risk
        if slv_h in {"TREND_BREAKOUT", "MOM_ROTATION", "CAP_SNIPER"}:
            trend_heat_used += pos_risk
        else:
            dip_heat_used += pos_risk
    remaining_heat = max(0.0, max_heat - heat_used)
    dip_remaining_heat = max(0.0, dip_max_heat - dip_heat_used)
    return {
        "active_positions": active_positions,
        "active_symbols": active_syms,
        "sector_counts": sector_counts,
        "current_heat_pct": round(heat_used, 2),
        "trend_heat_pct": round(trend_heat_used, 2),
        "dip_heat_pct": round(dip_heat_used, 2),
        "max_heat_pct": round(float(max_heat), 2),
        "dip_max_heat_pct": round(float(dip_max_heat), 2),
        "remaining_heat_pct": round(remaining_heat, 2),
        "dip_remaining_heat_pct": round(dip_remaining_heat, 2),
        "heat_capped": bool(remaining_heat <= 0.0),
        "dip_heat_capped": bool(dip_remaining_heat <= 0.0),
    }


def apply_portfolio_correlation_and_heat(
    assets: list[dict[str, Any]],
    watchlist: dict[str, Any],
    paper_wallet: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    hmm_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Enforce real-life risk guards (heat, sector caps, tail corr, turbulence, HMM stress, HRP, CVaR95, DD breaker) across 100% virtual positions."""
    cfg = config or DEFAULT_CONFIG
    max_per_sec = int(cfg.get("max_positions_per_sector", cfg.get("max_paper_per_sector", cfg.get("max_owned_per_sector", 2))))
    cb_threshold = float(cfg.get("drawdown_circuit_breaker_pct", -10.0))
    cb_window_days = int(cfg.get("drawdown_circuit_breaker_window_days", 90))
    cb_mult = float(cfg.get("drawdown_alloc_multiplier", 0.50))
    tail_thresh = float(cfg.get("tail_corr_threshold", 0.85))
    turb_pct_thresh = float(cfg.get("turbulence_percentile_threshold", 92.0))
    turb_mult = float(cfg.get("turbulence_alloc_multiplier", 0.70))
    gk_isr_thresh = float(cfg.get("gk_isr_threshold", 1.30))
    gk_isr_mult = float(cfg.get("gk_isr_alloc_multiplier", 0.80))
    ar_thresh = float(cfg.get("absorption_ratio_threshold", 0.72))
    ar_z_thresh = float(cfg.get("absorption_ratio_z_threshold", 1.25))
    ar_mult = float(cfg.get("absorption_ratio_alloc_multiplier", 0.65))
    hmm_thresh = float(cfg.get("hmm_stress_haircut_threshold_pct", 55.0))
    hmm = hmm_info or {}

    init_cap = float((paper_wallet or {}).get("initial_balance_usd", 10000.0))
    max_heat = float(cfg.get("max_portfolio_heat_pct", 10.0))
    dual_on = bool(cfg.get("dual_engine_enabled", DEFAULT_CONFIG["dual_engine_enabled"]))
    isolated_heat = bool(cfg.get("isolated_sleeve_heat", DEFAULT_CONFIG["isolated_sleeve_heat"])) and dual_on
    dip_max_heat = float(cfg.get("dip_sleeve_max_heat_pct", DEFAULT_CONFIG["dip_sleeve_max_heat_pct"]))
    heat_snap = _compute_active_heat_and_sectors(
        watchlist, init_cap=init_cap, max_heat=max_heat, dip_max_heat=dip_max_heat
    )
    active_positions = heat_snap["active_positions"]
    sector_counts = heat_snap["sector_counts"]
    active_syms = heat_snap["active_symbols"]
    heat_used = heat_snap["current_heat_pct"]
    remaining_heat = heat_snap["remaining_heat_pct"]
    eff_dip_remaining_heat = heat_snap["dip_remaining_heat_pct"] if isolated_heat else remaining_heat

    by_sym = {a["symbol"]: a for a in assets}
    r2_vals = [a["btc_r2_30d"] for a in assets if not a.get("benchmark") and a.get("btc_r2_30d") is not None]
    systemic_r2 = round(statistics.mean(r2_vals), 3) if r2_vals else None
    high_systemic_coupling = bool(systemic_r2 is not None and systemic_r2 >= 0.75)

    # Multivariate Mahalanobis Financial Turbulence Index & Spectral Absorption Ratio (Ledoit-Wolf)
    turb_info = calc_mahalanobis_turbulence(assets, threshold_pct=turb_pct_thresh)
    ar_info = calc_spectral_absorption_ratio(
        assets, n_components=2, ar_threshold=ar_thresh, z_threshold=ar_z_thresh
    )
    btc_rets_60 = (by_sym.get("BTC", {}).get("_log_returns_60d") or None) if "BTC" in by_sym else None

    # Aggregate diversification-adjusted Portfolio 20D CVaR95
    cvar_items: list[tuple[str, float, float]] = []
    for p in active_positions:
        psym = (p.get("symbol") or "").upper()
        a_rec = by_sym.get(psym)
        if a_rec and a_rec.get("mc_cvar_95_pct") is not None:
            w = float(p.get("sim_alloc_pct") or a_rec.get("max_position_size_pct") or 5.0)
            cvar_items.append((psym, max(0.5, w), float(a_rec["mc_cvar_95_pct"])))

    portfolio_cvar_95_pct: float | None = None
    if len(cvar_items) == 1:
        portfolio_cvar_95_pct = round(cvar_items[0][2], 2)
    elif len(cvar_items) > 1:
        total_w = sum(w for _, w, _ in cvar_items)
        avg_cvar = sum(w * cv for _, w, cv in cvar_items) / total_w
        pair_corrs: list[float] = []
        for i in range(len(cvar_items)):
            for j in range(i + 1, len(cvar_items)):
                s1, s2 = cvar_items[i][0], cvar_items[j][0]
                r1 = by_sym.get(s1, {}).get("_log_returns_60d") or []
                r2 = by_sym.get(s2, {}).get("_log_returns_60d") or []
                c_val = calc_pearson_corr(r1, r2)
                if c_val is not None:
                    pair_corrs.append(c_val)
        rho_bar = statistics.mean(pair_corrs) if pair_corrs else (systemic_r2 or 0.65)
        n_pos = float(len(cvar_items))
        div_factor = math.sqrt((1.0 / n_pos) + ((n_pos - 1.0) / n_pos) * max(0.0, min(1.0, rho_bar)))
        portfolio_cvar_95_pct = round(avg_cvar * div_factor, 2)

    # Account Equity Risk Throttle: Self-Adaptive Equity-Curve EMA_30 (v12.5.0) or legacy Rolling-90D DD CB
    eq_ema_days = int(cfg.get("equity_curve_ema_days", DEFAULT_CONFIG["equity_curve_ema_days"]))
    eq_ema_mult = float(cfg.get("equity_curve_below_ema_mult", DEFAULT_CONFIG["equity_curve_below_ema_mult"]))
    current_dd_pct = 0.0
    eq_ema_val: float | None = None
    latest_eq: float | None = None
    if paper_wallet:
        init_bal = float(paper_wallet.get("initial_balance_usd", 10000.0))
        curve = paper_wallet.get("equity_curve") or []
        if curve:
            all_eq_vals = [float(pt.get("equity_usd", init_bal)) for pt in curve]
            if eq_ema_days > 0:
                eq_ema_val = calc_equity_curve_ema(all_eq_vals, span=eq_ema_days)
            window_pts = curve
            if cb_window_days > 0:
                latest_dt: date | None = None
                try:
                    if curve[-1].get("date"):
                        latest_dt = date.fromisoformat(str(curve[-1]["date"])[:10])
                except Exception:
                    latest_dt = None
                if latest_dt is not None:
                    cutoff_dt = latest_dt - timedelta(days=cb_window_days)
                    filtered = []
                    for pt in curve:
                        try:
                            pt_dt = date.fromisoformat(str(pt.get("date", ""))[:10])
                            if pt_dt >= cutoff_dt:
                                filtered.append(pt)
                        except Exception:
                            filtered.append(pt)
                    window_pts = filtered or curve[-cb_window_days:]
                else:
                    window_pts = curve[-cb_window_days:]
            eq_vals = [float(pt.get("equity_usd", init_bal)) for pt in window_pts]
            peak_eq = max(eq_vals)
            if cb_window_days <= 0 or len(curve) <= 1:
                peak_eq = max(init_bal, peak_eq)
            latest_eq = eq_vals[-1]
            if peak_eq > 0.0:
                current_dd_pct = min(0.0, ((latest_eq - peak_eq) / peak_eq) * 100.0)
    if eq_ema_days > 0:
        circuit_breaker_active = bool(eq_ema_val is not None and latest_eq is not None and latest_eq < eq_ema_val)
        eff_cb_mult = eq_ema_mult
    else:
        circuit_breaker_active = bool(current_dd_pct <= cb_threshold)
        eff_cb_mult = cb_mult

    for a in assets:
        corr_map: dict[str, float] = {}
        tail_corr_map: dict[str, float] = {}
        r_cand = a.get("_log_returns_60d") or []
        for asym in active_syms:
            if asym == a["symbol"] or asym not in by_sym:
                continue
            r_act = by_sym[asym].get("_log_returns_60d") or []
            c_val = calc_pearson_corr(r_cand, r_act)
            if c_val is not None:
                corr_map[asym] = round(c_val, 3)
            tc_val = calc_left_tail_corr(r_cand, r_act, btc_rets=btc_rets_60)
            if tc_val is not None:
                tail_corr_map[asym] = round(tc_val, 3)

        max_corr = max(corr_map.values()) if corr_map else 0.0
        high_corr = bool(max_corr >= 0.85)
        max_tail_corr = max(tail_corr_map.values()) if tail_corr_map else 0.0
        high_tail_corr = bool(max_tail_corr >= tail_thresh and not high_corr)

        a["corr_with_active"] = corr_map
        a["max_corr_with_active"] = round(max_corr, 3) if corr_map else None
        a["high_corr_penalty"] = high_corr
        a["tail_corr_with_active"] = tail_corr_map
        a["max_tail_corr_with_active"] = round(max_tail_corr, 3) if tail_corr_map else None
        a["high_tail_corr_penalty"] = high_tail_corr

        if high_corr:
            a["scores"]["total"] = round(max(0.0, a["scores"]["total"] - 2.5), 1)
            if a.get("max_position_size_pct") is not None:
                a["max_position_size_pct"] = round(float(a["max_position_size_pct"]) * 0.75, 1)
        elif high_tail_corr:
            a["scores"]["total"] = round(max(0.0, a["scores"]["total"] - 1.5), 1)
            if a.get("max_position_size_pct") is not None:
                a["max_position_size_pct"] = round(float(a["max_position_size_pct"]) * 0.80, 1)

        if eff_dip_remaining_heat < 1.5 and a.get("max_position_size_pct") is not None:
            a["max_position_size_pct"] = round(float(a["max_position_size_pct"]) * (eff_dip_remaining_heat / 1.5), 1)

        sec = a.get("sector_group") or _sector_for_symbol(a["symbol"])
        sec_cnt = sector_counts.get(sec, 0)
        a["sector_count"] = sec_cnt
        a["sector_cap_exceeded"] = bool(sec != "UNCLASSIFIED" and sec_cnt >= max_per_sec)

        if turb_info.get("turbulence_shock"):
            if a.get("max_position_size_pct") is not None:
                a["max_position_size_pct"] = round(float(a["max_position_size_pct"]) * turb_mult, 1)
            a["turbulence_haircut_applied"] = True
        else:
            a["turbulence_haircut_applied"] = False

        if ar_info.get("absorption_fragility_alert"):
            if a.get("max_position_size_pct") is not None:
                a["max_position_size_pct"] = round(float(a["max_position_size_pct"]) * ar_mult, 1)
            a["ar_fragility_haircut_applied"] = True
        else:
            a["ar_fragility_haircut_applied"] = False

        isr_v = a.get("intraday_stress_ratio")
        if isr_v is not None and float(isr_v) > gk_isr_thresh:
            if a.get("max_position_size_pct") is not None:
                a["max_position_size_pct"] = round(float(a["max_position_size_pct"]) * gk_isr_mult, 1)
            a["gk_stress_haircut_applied"] = True
        else:
            a["gk_stress_haircut_applied"] = False

        hmm_stress_p = hmm.get("hmm_stress_prob_pct")
        hmm_mult = float(hmm.get("hmm_alloc_multiplier") or 1.0)
        if hmm_stress_p is not None and float(hmm_stress_p) >= hmm_thresh and hmm_mult < 1.0:
            if a.get("max_position_size_pct") is not None:
                a["max_position_size_pct"] = round(float(a["max_position_size_pct"]) * hmm_mult, 1)
            a["hmm_stress_haircut_applied"] = True
        else:
            a["hmm_stress_haircut_applied"] = False

        if circuit_breaker_active:
            if a.get("max_position_size_pct") is not None:
                a["max_position_size_pct"] = round(float(a["max_position_size_pct"]) * eff_cb_mult, 1)
            a["circuit_breaker_applied"] = True
        else:
            a["circuit_breaker_applied"] = False

    hrp_pool = [
        a
        for a in sorted(
            assets,
            key=lambda x: (
                0 if not x.get("falling_knife_risk") else 1,
                0 if float(x.get("posterior_win_prob_pct") or 0.0) >= 55.0 else 1,
                -calc_conviction_index(x),
                -float((x.get("scores") or {}).get("total") or 0.0),
            ),
        )
        if not a.get("benchmark")
        and len(a.get("_log_returns_60d") or []) >= 25
        and float(a.get("max_position_size_pct") or 0.0) > 0.0
    ][:8]
    hrp_weights = (
        calc_hrp_portfolio_weights(hrp_pool)
        if (cfg.get("hrp_enabled", True) and len(hrp_pool) >= 2)
        else {}
    )
    for a in assets:
        a["hrp_weight_pct"] = hrp_weights.get(a["symbol"])

    eff_max_slots = (
        int(cfg.get("trend_sleeve_max_slots", DEFAULT_CONFIG["trend_sleeve_max_slots"]))
        + (int(cfg.get("mom_rotation_max_slots", DEFAULT_CONFIG["mom_rotation_max_slots"])) if cfg.get("mom_rotation_enabled", DEFAULT_CONFIG["mom_rotation_enabled"]) else 0)
        + int(cfg.get("dip_sleeve_max_slots", DEFAULT_CONFIG["dip_sleeve_max_slots"]))
    )
    return {
        "current_heat_pct": round(heat_used, 2),
        "trend_heat_pct": heat_snap["trend_heat_pct"],
        "dip_heat_pct": heat_snap["dip_heat_pct"],
        "max_heat_pct": max_heat,
        "dip_max_heat_pct": dip_max_heat,
        "remaining_heat_pct": round(remaining_heat, 2),
        "dip_remaining_heat_pct": heat_snap["dip_remaining_heat_pct"],
        "isolated_sleeve_heat": isolated_heat,
        "heat_capped": heat_snap["heat_capped"],
        "dip_heat_capped": heat_snap["dip_heat_capped"],
        "active_symbols": active_syms,
        "max_active_positions": max(1, eff_max_slots),
        "systemic_absorption_r2": systemic_r2,
        "high_systemic_coupling": high_systemic_coupling,
        "sector_counts": sector_counts,
        "max_per_sector": max_per_sec,
        "portfolio_cvar_95_pct": portfolio_cvar_95_pct,
        "circuit_breaker_active": circuit_breaker_active,
        "circuit_breaker_drawdown_pct": round(current_dd_pct, 2),
        "circuit_breaker_window_days": cb_window_days,
        "circuit_breaker_threshold_pct": float(cfg.get("drawdown_circuit_breaker_pct", DEFAULT_CONFIG["drawdown_circuit_breaker_pct"])),
        "equity_curve_ema_days": eq_ema_days,
        "equity_curve_ema_usd": eq_ema_val,
        "hrp_weights": hrp_weights,
        "hmm_regime": hmm,
        **turb_info,
        **ar_info,
    }


def evaluate_consensus_gate(asset: dict[str, Any]) -> dict[str, Any]:
    """Evaluate 4 independent quantitative dimensions for Confidence Tier rating."""
    rsi_c = asset.get("rsi_1d_closed")
    z50 = asset.get("zscore_50d")
    dim1_valuation = bool((rsi_c is not None and rsi_c <= 36.0) or (z50 is not None and z50 <= -1.5))

    tb7 = asset.get("taker_buy_pct_7d")
    dim2_orderflow = bool(
        asset.get("cvd_absorption")
        or asset.get("cmf_passive_absorption")
        or (asset.get("seller_exhaustion_reclaim") and not asset.get("falling_knife_risk"))
        or asset.get("bullish_divergence")
        or asset.get("wyckoff_sfp_bullish")
        or asset.get("ttm_squeeze_fired_bull")
        or (asset.get("bear_trend_exhausting") and not asset.get("falling_knife_risk"))
        or (tb7 is not None and tb7 >= 50.8)
    )

    idio = asset.get("idiosyncratic_alpha_30d_pct")
    asym = asset.get("asymmetric_beta_ratio")
    h100 = asset.get("hurst_100d")
    pz = asset.get("peer_spread_zscore")
    cs_alpha = asset.get("cs_orthogonal_alpha")
    dim3_alpha = bool(
        (idio is not None and idio > 0.0)
        or asset.get("ff3_pure_alpha_positive")
        or asset.get("cs_alpha_bullish")
        or (cs_alpha is not None and cs_alpha >= 0.75)
        or asset.get("flush_resilience_bullish")
        or asset.get("fundamental_value_tier") == "HIGH_CASHFLOW_VALUE"
        or asset.get("rs_higher_low")
        or (asym is not None and asym >= 1.05)
        or (h100 is not None and h100 < 0.48)
        or (pz is not None and pz <= -1.5)
    )

    dim4_empirical = bool(
        (asset.get("bt_stat_significant") or asset.get("bt_positive_edge") or (asset.get("bt_dsr_prob") or 0.0) >= 0.75)
        and not asset.get("high_corr_penalty")
        and (asset.get("posterior_win_prob_pct") or 0.0) >= 52.0
    )

    dims = {
        "valuation": dim1_valuation,
        "orderflow": dim2_orderflow,
        "alpha": dim3_alpha,
        "empirical": dim4_empirical,
    }
    count = sum(1 for v in dims.values() if v)

    if asset.get("falling_knife_risk"):
        tier = "WATCH_FALLING_KNIFE"
    elif count >= 3:
        tier = f"HIGH_CONVICTION ({count}/4)"
    elif count == 2:
        tier = "MEDIUM_CONVICTION (2/4)"
    elif count == 1:
        tier = "PROBE_ONLY (1/4)"
    else:
        tier = "AVOID (0/4)"

    return {"consensus_count": count, "consensus_dims": dims, "confidence_tier": tier}


def evaluate_trade_eligibility(
    asset: dict[str, Any],
    macro_status: dict[str, Any],
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Enforce Stand-Aside / No-Buy eligibility so peaks, euphoria, falling knives, bear dips, and low-edge setups stay in cash."""
    cfg = config or DEFAULT_CONFIG
    reasons: list[str] = []
    if macro_status.get("macro_blackout"):
        reasons.append("Macro Event Blackout aktif")
    if macro_status.get("btc_risk_off"):
        reasons.append("Extreme Risk-Off BTC aktif")
    if macro_status.get("market_overheated"):
        reasons.append("Overheated Bull Peak global (F&G >= 75 / BTC RSI >= 72 / Z >= +2.0)")
    if (
        bool(cfg.get("dual_engine_enabled", DEFAULT_CONFIG["dual_engine_enabled"]))
        and bool(cfg.get("dip_require_btc_above_ema50", DEFAULT_CONFIG["dip_require_btc_above_ema50"]))
        and macro_status.get("btc_above_ema50") is False
    ):
        reasons.append("BTC di bawah EMA50 (Sleeve 2 Dip-Reversion pause saat tren menengah bear)")

    rsi_c = asset.get("rsi_1d_closed")
    z50 = asset.get("zscore_50d")
    if rsi_c is not None and rsi_c >= 62.0:
        reasons.append(f"Overbought (Closed 1D RSI {rsi_c} >= 62)")
    if z50 is not None and z50 >= 1.2:
        reasons.append(f"Harga di atas fair value (Z-Score {z50:+.2f} >= +1.2)")
    if asset.get("structure") == "Distribution / Overextended":
        reasons.append("Struktur Distribution / Overextended")
    if asset.get("falling_knife_risk"):
        reasons.append("WATCH_FALLING_KNIFE (ADX kuat berlawanan)")
    if (asset.get("consensus_count") or 0) < 2:
        reasons.append(f"Konsensus lemah ({asset.get('consensus_count', 0)}/4 pilar < 2)")
    post_prob = float(asset.get("posterior_win_prob_pct") or 0.0)
    min_post_prob = 57.5 if macro_status.get("breadth_regime") == "BROAD_ALT_WATERFALL" else 55.0
    if post_prob < min_post_prob:
        reasons.append(f"Posterior Win Prob {post_prob}% < {min_post_prob}%")
    bt_sigs = int(asset.get("bt_signals") or 0)
    bt_ev = asset.get("bt_expectancy_pct")
    if bt_sigs >= 6 and bt_ev is not None and float(bt_ev) <= 0.0:
        reasons.append(f"Expectancy historis negatif ({bt_ev}% dari {bt_sigs} sinyal)")
    reg_sigs = int(asset.get("bt_regime_signals") or 0)
    reg_ev = asset.get("bt_regime_ev_pct")
    if reg_sigs >= 6 and reg_ev is not None and float(reg_ev) <= -1.0:
        reasons.append(
            f"Expectancy rezim aktif ({asset.get('bt_active_regime')}) negatif ({reg_ev}% dari {reg_sigs} sinyal)"
        )
    alloc_pct = float(asset.get("max_position_size_pct") or 0.0)
    if alloc_pct <= 0.0:
        reasons.append("Alokasi Quarter-Kelly / Sisa Heat 0.0%")
    if asset.get("data_degraded"):
        reasons.append("Data historis 1D terdegradasi (<200 candle) — blokir entry")
    if asset.get("data_stale"):
        reasons.append("Data harga dari cache usang (>24 jam) — blokir entry")
    if asset.get("sector_cap_exceeded"):
        reasons.append("Sector Cap penuh untuk sektor ini (maks 2 posisi aktif)")
    if asset.get("ar_spread_illiquid_alert"):
        ar_bps = asset.get("ar_spread_21d_bps")
        ar_cap = asset.get("ar_spread_max_bps", DEFAULT_CONFIG["max_abdi_ranaldo_spread_bps"])
        reasons.append(f"Abdi-Ranaldo 21D CHL Spread terlalu lebar ({ar_bps} bps >= {ar_cap} bps)")
    if asset.get("microstructure_gate_reject"):
        reasons.append(asset.get("microstructure_gate_reason") or "Gagal Microstructure Hard Gate")
    if asset.get("universe_freeze_entry"):
        reasons.append(f"Universe Health FREEZE_ENTRY: {asset.get('universe_freeze_reason') or 'aset dibekukan sementara'}")

    return {
        "trade_eligible": len(reasons) == 0,
        "eligibility_reject_reasons": reasons,
    }


def evaluate_trend_breakout_eligibility(
    asset: dict[str, Any],
    macro_status: dict[str, Any],
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Enforce Dual-Engine Sleeve 1 (Trend-Breakout Donchian 20D + Chandelier Exit) hard gates."""
    cfg = config or DEFAULT_CONFIG
    reasons: list[str] = []
    if asset.get("benchmark") and not bool(cfg.get("trend_include_btc_eth", DEFAULT_CONFIG["trend_include_btc_eth"])):
        reasons.append("Aset benchmark (BTC/ETH)")
    if macro_status.get("macro_blackout"):
        reasons.append("Macro Event Blackout aktif")
    if macro_status.get("btc_risk_off"):
        reasons.append("Extreme Risk-Off BTC aktif")
    if not asset.get("donchian_breakout_bull"):
        _don_d_lbl = int(cfg.get("trend_donchian_days", DEFAULT_CONFIG["trend_donchian_days"]))
        reasons.append(f"Belum menembus Donchian {_don_d_lbl}D High")
    max_bo_pct = float(cfg.get("trend_max_breakout_pct", DEFAULT_CONFIG["trend_max_breakout_pct"]))
    bo_val = asset.get("donchian_breakout_pct")
    if max_bo_pct > 0.0 and bo_val is not None and float(bo_val) > max_bo_pct:
        reasons.append(f"Anti-Climax Guard: breakout terlalu jauh (+{float(bo_val):.1f}% > +{max_bo_pct:.0f}% di atas Donchian High)")
    if bool(cfg.get("cap_sniper_no_overlap", DEFAULT_CONFIG["cap_sniper_no_overlap"])) and asset.get("cap_sniper_overlap_blocked"):
        reasons.append("Cap Sniper No-Overlap: aset sedang aktif di Macro Capitulation Sniper")
    min_er20 = float(cfg.get("trend_min_kaufman_er20", DEFAULT_CONFIG["trend_min_kaufman_er20"]))
    er20_val = asset.get("kaufman_er_20")
    if min_er20 > 0.0 and er20_val is not None and float(er20_val) < min_er20:
        reasons.append(f"Kaufman ER_20 terlalu berisik ({float(er20_val):.2f} < {min_er20:.2f})")
    if asset.get("chandelier_stop_price") is None or float(asset.get("price") or 0.0) <= float(asset.get("chandelier_stop_price") or 0.0):
        reasons.append("Chandelier Exit stop tidak valid")
    if asset.get("data_degraded"):
        reasons.append("Data historis 1D terdegradasi (<200 candle)")
    if asset.get("data_stale"):
        reasons.append("Data harga dari cache usang (>24 jam)")
    if asset.get("sector_cap_exceeded"):
        reasons.append("Sector Cap penuh untuk sektor ini (maks 2 posisi aktif)")
    if asset.get("ar_spread_illiquid_alert"):
        reasons.append(f"Abdi-Ranaldo 21D CHL Spread terlalu lebar ({asset.get('ar_spread_21d_bps')} bps)")
    if asset.get("microstructure_gate_reject"):
        reasons.append(asset.get("microstructure_gate_reason") or "Gagal Microstructure Hard Gate")
    if asset.get("universe_freeze_entry"):
        reasons.append(f"Universe Health FREEZE_ENTRY: {asset.get('universe_freeze_reason') or 'aset dibekukan sementara'}")
    return {
        "trend_eligible": len(reasons) == 0,
        "trend_reject_reasons": reasons,
    }


def evaluate_momentum_rotation_candidates(
    assets: list[dict[str, Any]],
    macro_status: dict[str, Any],
    config: dict[str, Any] | None = None,
) -> tuple[set[str], list[dict[str, Any]]]:
    """Rank Sleeve 3 (Weekly Sharpe-Momentum 28D Rotation) leaders gated on BTC > EMA50 & non-crash macro."""
    cfg = config or DEFAULT_CONFIG
    if not (
        bool(cfg.get("dual_engine_enabled", DEFAULT_CONFIG["dual_engine_enabled"]))
        and bool(cfg.get("mom_rotation_enabled", DEFAULT_CONFIG["mom_rotation_enabled"]))
    ):
        return set(), []
    if (
        macro_status.get("macro_blackout")
        or macro_status.get("btc_risk_off")
        or macro_status.get("btc_above_ema50") is False
    ):
        return set(), []
    min_ret28 = float(cfg.get("mom_rotation_min_ret28_pct", DEFAULT_CONFIG["mom_rotation_min_ret28_pct"]))
    keep_top_n = max(1, int(cfg.get("mom_rotation_keep_top_n", DEFAULT_CONFIG["mom_rotation_keep_top_n"])))
    cands: list[dict[str, Any]] = []
    for a in assets:
        if a.get("benchmark") or a.get("data_degraded") or a.get("data_stale") or a.get("ar_spread_illiquid_alert"):
            continue
        sm = a.get("sharpe_mom_28d")
        r28 = a.get("ret_28d_pct")
        px = a.get("price")
        e50 = a.get("ema50_1d")
        atr_v = a.get("atr_14")
        if sm is None or r28 is None or not px or not atr_v or float(atr_v) <= 0.0:
            continue
        if float(r28) <= min_ret28:
            continue
        if e50 is not None and float(px) <= float(e50):
            continue
        cands.append(a)
    cands.sort(key=lambda x: (float(x.get("sharpe_mom_28d") or -99.0), str(x.get("symbol") or "")), reverse=True)
    keep_syms = {str(a["symbol"]).upper() for a in cands[:keep_top_n]}
    return keep_syms, cands


def calc_conviction_index(asset: dict[str, Any]) -> float:
    """Compute Composite Conviction Index (0-100): 45% Total Score + 35% Posterior Win Prob + 20% Risk-Adj Asymmetry."""
    tot_score = float((asset.get("scores") or {}).get("total") or 0.0)
    post_win = float(asset.get("posterior_win_prob_pct") or 0.0)
    reg_sigs = int(asset.get("bt_regime_signals") or 0)
    reg_ev = asset.get("bt_regime_ev_pct")
    ev_eff = float(reg_ev) if (reg_sigs >= 4 and reg_ev is not None) else float(asset.get("bt_expectancy_pct") or 0.0)
    rr_eff = min(4.0, max(0.5, float(asset.get("struct_rr_ratio") or 1.5)))
    cvar_abs = max(8.0, abs(float(asset.get("mc_cvar_95_pct") or -25.0)))

    asym_base = ((max(0.0, ev_eff) * rr_eff) / cvar_abs) * 85.0
    if asset.get("wyckoff_sfp_bullish"):
        asym_base += 8.0
    if asset.get("flush_resilience_bullish"):
        asym_base += 6.0
    if asset.get("seller_exhaustion_reclaim"):
        asym_base += 5.0
    e4h_st = (asset.get("entry_4h") or {}).get("entry_4h_status")
    if e4h_st == "BULL_BOS_CONFIRMED":
        asym_base += 7.0
    elif e4h_st == "BULL_BOUNCE_CONFIRMED":
        asym_base += 3.5
    obi_d = (asset.get("orderbook") or {}).get("obi_decayed")
    if obi_d is not None:
        if float(obi_d) >= 0.25:
            asym_base += 3.0
        elif float(obi_d) <= -0.45:
            asym_base -= 3.0
    cgw_v = asset.get("cgw_vol_reversal")
    if cgw_v is not None:
        asym_base += max(-3.0, min(5.0, float(cgw_v) * 0.65))
    ar_bps_c = asset.get("ar_spread_21d_bps")
    if ar_bps_c is not None and float(ar_bps_c) <= 100.0:
        asym_base += 2.0

    asym_score = max(0.0, min(100.0, asym_base))
    return round(0.45 * tot_score + 0.35 * post_win + 0.20 * asym_score, 2)


def calc_conformal_price_intervals(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    hold_days: int = 16,
    alpha: float = 0.20,
) -> dict[str, Any]:
    """Compute distribution-free finite-sample split conformal MFE/MAE price intervals."""
    empty = {
        "conformal_mfe_50_pct": None,
        "conformal_mfe_75_pct": None,
        "conformal_mae_80_pct": None,
        "conformal_tp1_price": None,
        "conformal_sl_price": None,
        "conformal_samples": 0,
    }
    n = min(len(highs), len(lows), len(closes))
    h_bars = max(5, min(30, int(hold_days)))
    if n < h_bars + 30:
        return empty

    start_i = max(0, n - 365)
    end_i = n - h_bars - 1
    mfes: list[float] = []
    maes: list[float] = []
    for i in range(start_i, end_i):
        c0 = closes[i]
        if c0 <= 0.0:
            continue
        fwd_h = max(highs[i + 1 : i + 1 + h_bars])
        fwd_l = min(lows[i + 1 : i + 1 + h_bars])
        mfes.append(((fwd_h / c0) - 1.0) * 100.0)
        maes.append(((fwd_l / c0) - 1.0) * 100.0)

    m = len(mfes)
    if m < 20:
        return empty

    mfes.sort()
    maes.sort()
    idx_50 = min(m - 1, max(0, int(round(0.50 * (m - 1)))))
    idx_75 = min(m - 1, max(0, int(round(0.75 * (m - 1)))))
    cov_q = max(0.05, min(0.45, float(alpha)))
    idx_mae = min(m - 1, max(0, int(math.floor(cov_q * (m + 1))) - 1))

    mfe_50 = round(max(0.5, mfes[idx_50]), 2)
    mfe_75 = round(max(mfe_50, mfes[idx_75]), 2)
    mae_80 = round(min(-0.5, maes[idx_mae]), 2)
    cur_px = closes[-1] if closes[-1] > 0 else 0.0
    return {
        "conformal_mfe_50_pct": mfe_50,
        "conformal_mfe_75_pct": mfe_75,
        "conformal_mae_80_pct": mae_80,
        "conformal_tp1_price": round(cur_px * (1.0 + mfe_50 / 100.0), 4) if cur_px > 0 else None,
        "conformal_sl_price": round(max(0.0001, cur_px * (1.0 + mae_80 / 100.0)), 4) if cur_px > 0 else None,
        "conformal_samples": m,
    }


def calc_algorithmic_execution_plan(asset: dict[str, Any]) -> dict[str, Any]:
    """Compute adaptive 3-tranche DCA, ATR SL, algorithmic TP1/TP2 targets, and dynamic partial exit %."""
    raw_price = asset.get("price")
    if raw_price is None or float(raw_price) <= 0.0:
        return {
            "alg_tp1_price": None,
            "alg_tp1_gain_pct": None,
            "alg_tp2_price": None,
            "alg_tp2_gain_pct": None,
            "alg_tp1_exit_pct": 50.0,
            "alg_tp2_exit_pct": 50.0,
            "alg_cut_loss": None,
            "alg_blended_dca": None,
            "alg_dca1": None,
            "alg_dca2": None,
            "alg_dca3": None,
            "alg_max_hold_days": 25,
        }

    price = float(raw_price)
    spacing = float(asset.get("dca_spacing_multiplier") or 1.0)
    t1_lo = round(price * (1.0 - 0.025 * spacing), 4)
    t1_hi = round(price * 1.005, 4)
    t2_lo = round(price * (1.0 - 0.075 * spacing), 4)
    t2_hi = round(price * (1.0 - 0.040 * spacing), 4)
    t3_lo = round(price * (1.0 - 0.130 * spacing), 4)
    t3_hi = round(price * (1.0 - 0.090 * spacing), 4)
    blended_dca = round(
        0.40 * ((t1_lo + t1_hi) / 2.0)
        + 0.35 * ((t2_lo + t2_hi) / 2.0)
        + 0.25 * ((t3_lo + t3_hi) / 2.0),
        4,
    )

    atr = float(asset.get("atr_14") or (price * 0.06))
    atr_macro_sl = float(asset.get("atr_macro_sl") or (price * 0.84))
    raw_sl = min(atr_macro_sl, t3_lo * 0.96, price * 0.92)
    # Enforce tactical swing stop floor so a 52W low never pulls swing Cut-Loss below -24% / 3x ATR
    swing_sl_floor = min(t3_lo * 0.96, max(price * 0.76, price - 3.0 * atr))
    alg_cut_loss = round(max(0.0001, max(raw_sl, swing_sl_floor)), 4)

    hurst = float(asset.get("hurst_100d") or 0.50)
    vol_ratio = float(asset.get("vol_clustering_ratio") or 1.0)
    post_prob = float(asset.get("posterior_win_prob_pct") or 50.0)

    k1 = (2.0 + max(-0.4, min(0.8, (hurst - 0.50) * 4.0))) * min(1.25, max(0.85, vol_ratio))
    atr_tp1 = price + k1 * atr
    struct_tp1 = [
        float(v)
        for v in (asset.get("r1_resistance"), asset.get("hvn_price"))
        if v is not None and float(v) >= price * 1.08
    ]
    raw_tp1 = (0.5 * statistics.mean(struct_tp1) + 0.5 * atr_tp1) if struct_tp1 else atr_tp1
    conf_tp1 = asset.get("conformal_tp1_price")
    if conf_tp1 is not None and float(conf_tp1) >= price * 1.08:
        raw_tp1 = 0.70 * raw_tp1 + 0.30 * float(conf_tp1)

    risk_dist = max(price * 0.04, price - alg_cut_loss)
    min_rr_tp1 = price + 1.25 * risk_dist
    alg_tp1_price = round(min(price * 1.32, max(price * 1.10, min_rr_tp1, raw_tp1)), 4)
    alg_tp1_gain_pct = round(((alg_tp1_price - price) / price) * 100.0, 2)

    k2 = 4.2 + max(-0.6, min(1.5, (hurst - 0.50) * 6.0)) + (post_prob - 50.0) * 0.04
    atr_tp2 = price + k2 * atr
    struct_tp2 = [
        float(v)
        for v in (asset.get("r2_major_resistance"), asset.get("avwap_90d_high"))
        if v is not None and float(v) >= alg_tp1_price * 1.10
    ]
    raw_tp2 = (0.5 * statistics.mean(struct_tp2) + 0.5 * atr_tp2) if struct_tp2 else atr_tp2
    tp2_floor = price * (1.0 + max(alg_tp1_gain_pct + 12.0, 24.0) / 100.0)
    alg_tp2_price = round(min(price * 1.75, max(tp2_floor, raw_tp2)), 4)
    alg_tp2_gain_pct = round(((alg_tp2_price - price) / price) * 100.0, 2)

    exit_pct = 50.0
    if hurst <= 0.46:
        exit_pct += 10.0
    elif hurst >= 0.55:
        exit_pct -= 10.0
    if post_prob >= 58.0 and asset.get("bt_positive_edge"):
        exit_pct -= 5.0
    elif post_prob < 48.0:
        exit_pct += 5.0
    if float(asset.get("mc_cvar_95_pct") or -25.0) <= -35.0 or asset.get("falling_knife_risk"):
        exit_pct += 5.0

    alg_tp1_exit_pct = round(min(70.0, max(35.0, exit_pct)), 1)
    alg_tp2_exit_pct = round(100.0 - alg_tp1_exit_pct, 1)

    ou_hl = asset.get("ou_half_life_days")
    if ou_hl is not None and asset.get("coint_stationary"):
        alg_max_hold_days = int(max(10, min(30, round(3.0 * float(ou_hl)))))
    elif ou_hl is not None:
        alg_max_hold_days = int(max(14, min(30, round(2.0 * float(ou_hl)))))
    else:
        alg_max_hold_days = 25

    return {
        "alg_tp1_price": alg_tp1_price,
        "alg_tp1_gain_pct": alg_tp1_gain_pct,
        "alg_tp2_price": alg_tp2_price,
        "alg_tp2_gain_pct": alg_tp2_gain_pct,
        "alg_tp1_exit_pct": alg_tp1_exit_pct,
        "alg_tp2_exit_pct": alg_tp2_exit_pct,
        "alg_cut_loss": alg_cut_loss,
        "alg_blended_dca": blended_dca,
        "alg_dca1": [t1_lo, t1_hi],
        "alg_dca2": [t2_lo, t2_hi],
        "alg_dca3": [t3_lo, t3_hi],
        "alg_max_hold_days": alg_max_hold_days,
    }


def analyze_asset(
    meta: dict[str, Any],
    cg_map: dict[str, dict[str, Any]],
    llama_chains: dict[str, dict[str, dict[str, Any]]],
    llama_fees: dict[str, dict[str, Any]],
    btc_closed_closes_1d: list[float],
    cache_store: dict[str, Any],
    warnings: list[str],
    prefetched_k1d: tuple[list[dict[str, float]], str] | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fetch 1500D candles and compute full Quant Science v10.0 orthogonal 4-pillar snapshot for one asset."""
    gid = meta["coingecko_id"]
    bsym = meta["binance_symbol"]
    cg = cg_map.get(gid, {})

    if prefetched_k1d is not None:
        k1d, k1d_src = prefetched_k1d
    else:
        k1d, k1d_src = fetch_binance_klines(bsym, "1d", 1500, cache_store, warnings)
    k1w, _ = fetch_binance_klines(bsym, "1w", 80, cache_store, warnings)

    data_degraded = len(k1d) < 200
    data_stale = k1d_src == "local_cache_stale"
    if data_degraded:
        warnings.append(f"[DATA DEGRADED] {meta['symbol']} hanya memiliki {len(k1d)} candle 1D (<200).")

    closed_k1d = k1d[:-1] if len(k1d) > 35 else k1d
    opens_closed = [float(c.get("open") or c["close"]) for c in closed_k1d]
    closes_closed = [c["close"] for c in closed_k1d]
    highs_closed = [c["high"] for c in closed_k1d]
    lows_closed = [c["low"] for c in closed_k1d]
    qvols_closed = [c["quote_volume"] for c in closed_k1d]

    closes_live = [c["close"] for c in k1d]
    closes_1w = [c["close"] for c in k1w]

    rsi_closed_series = calc_rsi_series(closes_closed, 14)
    rsi_live_series = calc_rsi_series(closes_live, 14)
    rsi_1w_series = calc_rsi_series(closes_1w, 14)

    rsi_1d_closed = rsi_closed_series[-1] if rsi_closed_series else None
    rsi_1d_live = rsi_live_series[-1] if rsi_live_series else None
    rsi_1w = rsi_1w_series[-1] if rsi_1w_series else None

    ema50 = calc_ema(closes_closed, 50)
    ema200 = calc_ema(closes_closed, 200)
    sma50 = calc_sma(closes_closed, 50)
    sma200 = calc_sma(closes_closed, 200)
    macd = calc_macd(closes_closed)
    atr_14 = calc_atr(highs_closed, lows_closed, closes_closed, 14)
    bull_div = detect_bullish_divergence(closes_closed, lows_closed, rsi_closed_series)
    sr = calc_support_resistance(highs_closed, lows_closed, closes_closed, qvols_closed)

    cfg = config or DEFAULT_CONFIG
    cvd_metrics = calc_spot_cvd_metrics(closed_k1d)
    sfp_metrics = calc_wyckoff_sfp(closed_k1d)
    cmf_amihud = calc_cmf_and_amihud(closed_k1d)
    ar_cgw_metrics = calc_abdi_ranaldo_and_cgw(
        closed_k1d,
        max_spread_bps=float(cfg.get("max_abdi_ranaldo_spread_bps", DEFAULT_CONFIG["max_abdi_ranaldo_spread_bps"])),
    )
    donchian_metrics = calc_donchian_chandelier(
        closed_k1d,
        atr_14=atr_14,
        cmf_20d=cmf_amihud.get("cmf_20d"),
        donchian_days=int(cfg.get("trend_donchian_days", DEFAULT_CONFIG["trend_donchian_days"])),
        chandelier_days=int(cfg.get("trend_chandelier_days", DEFAULT_CONFIG["trend_chandelier_days"])),
        atr_mult=float(cfg.get("trend_chandelier_atr_mult", DEFAULT_CONFIG["trend_chandelier_atr_mult"])),
    )
    avwap_metrics = calc_anchored_vwap(highs_closed, lows_closed, closes_closed, qvols_closed)
    poc_metrics = calc_poc_migration_and_avwap_band(highs_closed, lows_closed, closes_closed, qvols_closed)
    adx_bbw = calc_adx_and_bbw(highs_closed, lows_closed, closes_closed)
    ttm_er_metrics = calc_ttm_squeeze_and_kaufman_er(highs_closed, lows_closed, closes_closed)
    kalman_metrics = calc_kalman_trend_filter(closes_closed)
    zh_metrics = calc_zscore_and_hurst(closes_closed)
    ewma_metrics = calc_ewma_vol_clustering(closes_closed)
    vol_cone_metrics = calc_realized_vol_cone(closes_closed)
    conformal_metrics = calc_conformal_price_intervals(highs_closed, lows_closed, closes_closed)
    bt_metrics = run_walk_forward_backtest(
        highs_closed,
        lows_closed,
        closes_closed,
        opens=opens_closed,
        entry_slip_bps=float(cfg.get("backtest_entry_slippage_bps", 10.0)),
        sl_slip_bps=float(cfg.get("backtest_sl_slippage_bps", 25.0)),
        fee_bps=float(cfg.get("paper_fee_bps", 12.5)),
    )

    live_price = closes_live[-1] if closes_live else cg.get("current_price")
    closed_1d_close = closes_closed[-1] if closes_closed else live_price
    low_24h = float(k1d[-1]["low"]) if k1d and k1d[-1].get("low") is not None else live_price
    high_24h = float(k1d[-1]["high"]) if k1d and k1d[-1].get("high") is not None else live_price

    atr_pct = (atr_14 / live_price * 100.0) if (atr_14 and live_price) else None
    atr_suggested_sl = max(0.0001, sr["s1_support"] - 1.0 * atr_14) if (atr_14 and sr["s1_support"]) else None
    atr_macro_sl = max(0.0001, sr["s2_macro_floor"] - 0.5 * atr_14) if (atr_14 and sr["s2_macro_floor"]) else None
    max_position_size_pct = None
    eff_sl_for_rr: float | None = None
    if live_price and atr_macro_sl and live_price > atr_macro_sl:
        eff_sl = max(
            atr_macro_sl,
            live_price * 0.76,
            (live_price - 3.0 * atr_14) if atr_14 else (live_price * 0.76),
        )
        eff_sl = min(eff_sl, live_price * 0.92)
        eff_sl_for_rr = eff_sl
        stop_dist_pct = max(2.0, (live_price - eff_sl) / live_price * 100.0)
        max_position_size_pct = round(min(20.0, max(3.0, (1.5 / stop_dist_pct) * 100.0)), 1)
    elif live_price and atr_14:
        eff_sl_for_rr = max(0.0001, live_price - 2.2 * atr_14)

    weekly_metrics = calc_weekly_structure_and_rr(k1w, live_price, sr, eff_sl_for_rr)
    gk_metrics = calc_garman_klass_volatility(closed_k1d, window=14)

    rs_metrics = (
        calc_relative_strength(closes_closed, btc_closed_closes_1d)
        if meta["symbol"] != "BTC" and btc_closed_closes_1d
        else {
            "rs_7d_pct": None,
            "rs_30d_pct": None,
            "rs_above_ema50": False,
            "rs_higher_low": False,
            "btc_beta_30d": None,
            "btc_corr_30d": None,
            "btc_r2_30d": None,
            "idiosyncratic_alpha_30d_pct": None,
            "downside_beta_60d": None,
            "upside_beta_60d": None,
            "asymmetric_beta_ratio": None,
            "flush_resilience_pct": None,
            "flush_win_days_5": 0,
            "flush_resilience_bullish": False,
        }
    )

    log_rets_60d: list[float] = []
    if len(closes_closed) >= 61:
        log_rets_60d = [
            math.log(closes_closed[i] / closes_closed[i - 1])
            for i in range(-60, 0)
            if closes_closed[i] > 0 and closes_closed[i - 1] > 0
        ]

    log_rets_180d: list[float] = []
    win180 = min(180, len(closes_closed) - 1)
    if win180 >= 20:
        log_rets_180d = [
            math.log(closes_closed[i] / closes_closed[i - 1])
            for i in range(-win180, 0)
            if closes_closed[i] > 0 and closes_closed[i - 1] > 0
        ]

    log_closes_90d: list[float] = []
    tail_90 = closes_closed[-90:]
    if tail_90 and tail_90[0] > 0:
        base_log = math.log(tail_90[0])
        log_closes_90d = [math.log(p) - base_log for p in tail_90 if p > 0]

    circ_supply = cg.get("circulating_supply")
    total_supply = cg.get("total_supply")
    max_supply = cg.get("max_supply")
    denom = max_supply or total_supply
    circ_ratio_pct = (circ_supply / denom * 100.0) if (circ_supply and denom and denom > 0) else None

    vol_ratio_30d = None
    if len(k1d) >= 31:
        qvols_all = [c["quote_volume"] for c in k1d]
        avg_30 = statistics.mean(qvols_all[-31:-1])
        if avg_30 > 0:
            vol_ratio_30d = qvols_all[-1] / avg_30

    tvl = 0.0
    chain_entry = llama_chains.get("by_gecko", {}).get(gid.lower())
    if not chain_entry:
        for cname in meta.get("llama_chain_names", []):
            chain_entry = llama_chains.get("by_name", {}).get(cname.lower())
            if chain_entry:
                break
    if chain_entry:
        tvl = float(chain_entry.get("tvl") or 0.0)

    fees_24h = fees_7d = fees_30d = 0.0
    matched_slugs = []
    for slug in meta.get("llama_fee_slugs", []):
        p = llama_fees.get(slug.lower())
        if p:
            matched_slugs.append(p.get("name") or slug)
            fees_24h += float(p.get("total24h") or 0.0)
            fees_7d += float(p.get("total7d") or 0.0)
            fees_30d += float(p.get("total30d") or 0.0)

    val_metrics = calc_fundamental_valuation(
        cg.get("market_cap"),
        cg.get("fully_diluted_valuation"),
        tvl,
        fees_30d,
        fees_7d,
    )

    change_24h = cg.get("price_change_percentage_24h_in_currency") or cg.get("price_change_percentage_24h")
    change_7d = cg.get("price_change_percentage_7d_in_currency")
    change_30d = cg.get("price_change_percentage_30d_in_currency")
    structure = classify_structure(closed_1d_close, ema50, ema200, rsi_1d_closed, change_30d)

    asset_record = {
        "coingecko_id": gid,
        "symbol": meta["symbol"],
        "binance_symbol": bsym,
        "name": meta["name"],
        "category": meta["category"],
        "benchmark": meta["benchmark"],
        "llama_chain_names": meta.get("llama_chain_names", []),
        "github_repo": meta.get("github_repo", ""),
        "kline_source": k1d_src,
        "data_degraded": data_degraded,
        "data_stale": data_stale,
        "price": live_price,
        "closed_1d_close": closed_1d_close,
        "low_24h": low_24h,
        "high_24h": high_24h,
        "market_cap": cg.get("market_cap"),
        "market_cap_rank": cg.get("market_cap_rank"),
        "fdv": cg.get("fully_diluted_valuation"),
        "volume_24h": cg.get("total_volume"),
        "circulating_supply": circ_supply,
        "total_supply": total_supply,
        "max_supply": max_supply,
        "circ_ratio_pct": round(circ_ratio_pct, 2) if circ_ratio_pct is not None else None,
        "change_24h_pct": round(change_24h, 2) if change_24h is not None else None,
        "change_7d_pct": round(change_7d, 2) if change_7d is not None else None,
        "change_30d_pct": round(change_30d, 2) if change_30d is not None else None,
        "rsi_1d": round(rsi_1d_closed, 2) if rsi_1d_closed is not None else None,
        "rsi_1d_closed": round(rsi_1d_closed, 2) if rsi_1d_closed is not None else None,
        "rsi_1d_live": round(rsi_1d_live, 2) if rsi_1d_live is not None else None,
        "rsi_1w": round(rsi_1w, 2) if rsi_1w is not None else None,
        "ema50_1d": round(ema50, 4) if ema50 is not None else None,
        "ema200_1d": round(ema200, 4) if ema200 is not None else None,
        "sma50_1d": round(sma50, 4) if sma50 is not None else None,
        "sma200_1d": round(sma200, 4) if sma200 is not None else None,
        "macd_line": round(macd["line"], 5) if macd["line"] is not None else None,
        "macd_signal": round(macd["signal"], 5) if macd["signal"] is not None else None,
        "macd_hist": round(macd["histogram"], 5) if macd["histogram"] is not None else None,
        "atr_14": round(atr_14, 4) if atr_14 is not None else None,
        "atr_pct": round(atr_pct, 2) if atr_pct is not None else None,
        "atr_suggested_sl": round(atr_suggested_sl, 4) if atr_suggested_sl is not None else None,
        "atr_macro_sl": round(atr_macro_sl, 4) if atr_macro_sl is not None else None,
        "max_position_size_pct": max_position_size_pct,
        "bullish_divergence": bull_div,
        "vol_ratio_30d": round(vol_ratio_30d, 2) if vol_ratio_30d is not None else None,
        "s1_support": round(sr["s1_support"], 4) if sr["s1_support"] is not None else None,
        "s2_macro_floor": round(sr["s2_macro_floor"], 4) if sr["s2_macro_floor"] is not None else None,
        "r1_resistance": round(sr["r1_resistance"], 4) if sr["r1_resistance"] is not None else None,
        "r2_major_resistance": round(sr["r2_major_resistance"], 4) if sr["r2_major_resistance"] is not None else None,
        "high_52w": round(sr["high_52w"], 4) if sr["high_52w"] is not None else None,
        "hvn_price": round(sr["hvn_price"], 4) if sr["hvn_price"] is not None else None,
        "val_price": round(sr["val_price"], 4) if sr.get("val_price") is not None else None,
        "vah_price": round(sr["vah_price"], 4) if sr.get("vah_price") is not None else None,
        "structure": structure,
        "defillama_tvl": round(tvl, 2),
        "fees_24h": round(fees_24h, 2),
        "fees_7d": round(fees_7d, 2),
        "fees_30d": round(fees_30d, 2),
        "llama_fee_sources": matched_slugs,
        "shariah_tier": meta.get("shariah_tier", "TIER_2_HALAL_INFRA_NEUTRALITY_CAVEAT"),
        "shariah_screen": meta.get("shariah_tier", "HALAL_INFRA_CANDIDATE"),
        "shariah_note": meta.get("shariah_note", ""),
        "_log_returns_60d": log_rets_60d,
        "_log_returns_180d": log_rets_180d,
        "_log_closes_90d": log_closes_90d,
        "_k1d_bars": k1d,
        **cvd_metrics,
        **sfp_metrics,
        **cmf_amihud,
        **ar_cgw_metrics,
        **donchian_metrics,
        **avwap_metrics,
        **poc_metrics,
        **adx_bbw,
        **ttm_er_metrics,
        **kalman_metrics,
        **weekly_metrics,
        **zh_metrics,
        **ewma_metrics,
        **vol_cone_metrics,
        **gk_metrics,
        **conformal_metrics,
        **bt_metrics,
        **rs_metrics,
        **val_metrics,
    }
    asset_record["scores"] = compute_scores(asset_record)
    return asset_record


def fetch_orderbook_metrics(binance_symbol: str) -> dict[str, Any]:
    """Fetch Binance Spot orderbook spread, +/-2% liquidity depth, and distance-decayed L2 OBI (anti-spoofing)."""
    data = None
    for host in ("https://data-api.binance.vision", "https://api.binance.com"):
        url = f"{host}/api/v3/depth?symbol={binance_symbol}&limit=100"
        res = http_get_json_resilient(url, timeout=8, max_retries=2)
        if isinstance(res, dict) and res.get("bids") and res.get("asks"):
            data = res
            break
    if not isinstance(data, dict) or not data.get("bids") or not data.get("asks"):
        return {
            "spread_bps": None,
            "bid_depth_2pct_usd": None,
            "ask_depth_2pct_usd": None,
            "ob_imbalance_ratio": None,
            "obi_decayed": None,
            "obi_status": "UNAVAILABLE",
        }
    best_bid = float(data["bids"][0][0])
    best_ask = float(data["asks"][0][0])
    mid = (best_bid + best_ask) / 2.0
    spread_bps = ((best_ask - best_bid) / mid * 10000.0) if mid > 0 else None

    bid_floor = mid * 0.98
    ask_ceil = mid * 1.02
    bid_depth = sum(float(p) * float(q) for p, q in data["bids"] if float(p) >= bid_floor)
    ask_depth = sum(float(p) * float(q) for p, q in data["asks"] if float(p) <= ask_ceil)
    imbalance = (bid_depth / ask_depth) if ask_depth > 0 else None

    # Exponentially distance-decayed L2 Orderbook Imbalance (kappa=100 => 0.1% dist w=0.905 vs 2.0% spoof w=0.135)
    obi_decayed: float | None = None
    obi_status = "UNAVAILABLE"
    if mid > 0.0:
        kappa = 100.0
        w_bid = 0.0
        for p_s, q_s in data["bids"]:
            p_v, q_v = float(p_s), float(q_s)
            d_i = abs(p_v - mid) / mid
            w_bid += (p_v * q_v) * math.exp(-kappa * d_i)
        w_ask = 0.0
        for p_s, q_s in data["asks"]:
            p_v, q_v = float(p_s), float(q_s)
            d_j = abs(p_v - mid) / mid
            w_ask += (p_v * q_v) * math.exp(-kappa * d_j)
        tot_w = w_bid + w_ask
        if tot_w > 0.0:
            obi_val = max(-1.0, min(1.0, (w_bid - w_ask) / tot_w))
            obi_decayed = round(obi_val, 3)
            if obi_val >= 0.25:
                obi_status = "STRONG_BID_ABSORPTION"
            elif obi_val <= -0.45:
                obi_status = "HEAVY_ASK_PRESSURE"
            else:
                obi_status = "BALANCED"

    return {
        "spread_bps": round(spread_bps, 2) if spread_bps is not None else None,
        "bid_depth_2pct_usd": round(bid_depth, 0),
        "ask_depth_2pct_usd": round(ask_depth, 0),
        "ob_imbalance_ratio": round(imbalance, 2) if imbalance is not None else None,
        "obi_decayed": obi_decayed,
        "obi_status": obi_status,
    }


def fetch_github_activity(github_repo: str) -> dict[str, Any]:
    """Fetch recent commit velocity from public GitHub API."""
    if not github_repo:
        return {"latest_commit_date": None, "commits_14d_sampled": None, "unique_authors_sampled": None, "dev_status": "UNAVAILABLE"}
    url = f"https://api.github.com/repos/{github_repo}/commits?per_page=30"
    commits = http_get_json_resilient(url, timeout=8, max_retries=2)
    if not isinstance(commits, list) or not commits:
        return {"latest_commit_date": None, "commits_14d_sampled": None, "unique_authors_sampled": None, "dev_status": "UNAVAILABLE"}

    now_utc = datetime.now(timezone.utc)
    latest_date = None
    commits_14d = 0
    authors: set[str] = set()
    for idx, c in enumerate(commits):
        c_info = c.get("commit", {})
        c_date_str = c_info.get("committer", {}).get("date")
        author_name = c_info.get("author", {}).get("name")
        if author_name:
            authors.add(author_name)
        if c_date_str:
            try:
                dt = datetime.fromisoformat(c_date_str.replace("Z", "+00:00"))
                if idx == 0:
                    latest_date = dt.date().isoformat()
                if (now_utc - dt).days <= 14:
                    commits_14d += 1
            except Exception:
                pass

    dev_status = "ACTIVE" if commits_14d >= 10 else ("MODERATE" if commits_14d >= 2 else "STALE")
    return {
        "latest_commit_date": latest_date,
        "commits_14d_sampled": commits_14d,
        "unique_authors_sampled": len(authors),
        "dev_status": dev_status,
    }


def fetch_chain_tvl_trend(chain_names: list[str], price_change_30d_pct: float | None) -> dict[str, Any]:
    """Compare 30D DeFiLlama chain TVL change against token price move."""
    if not chain_names:
        return {"tvl_change_7d_pct": None, "tvl_change_30d_pct": None, "organic_tvl_delta_30d_pct": None, "tvl_flow_verdict": "N/A_NON_CHAIN"}
    chain_slug = urllib.parse.quote(chain_names[0])
    hist = http_get_json_resilient(f"https://api.llama.fi/v2/historicalChainTvl/{chain_slug}", timeout=10, max_retries=2)
    if not isinstance(hist, list) or len(hist) < 32:
        return {"tvl_change_7d_pct": None, "tvl_change_30d_pct": None, "organic_tvl_delta_30d_pct": None, "tvl_flow_verdict": "UNAVAILABLE"}

    latest = float(hist[-1].get("tvl") or 0.0)
    prev_7d = float(hist[-8].get("tvl") or 0.0)
    prev_30d = float(hist[-31].get("tvl") or 0.0)
    chg_7d = ((latest / prev_7d) - 1.0) * 100.0 if prev_7d > 0 else None
    chg_30d = ((latest / prev_30d) - 1.0) * 100.0 if prev_30d > 0 else None
    organic_delta = (chg_30d - (price_change_30d_pct or 0.0)) if chg_30d is not None else None

    verdict = "NEUTRAL_TRACKING"
    if organic_delta is not None:
        if organic_delta >= 5.0:
            verdict = "ORGANIC_INFLOW"
        elif organic_delta <= -8.0:
            verdict = "CAPITAL_OUTFLOW"

    return {
        "tvl_change_7d_pct": round(chg_7d, 2) if chg_7d is not None else None,
        "tvl_change_30d_pct": round(chg_30d, 2) if chg_30d is not None else None,
        "organic_tvl_delta_30d_pct": round(organic_delta, 2) if organic_delta is not None else None,
        "tvl_flow_verdict": verdict,
    }


def fetch_4h_entry_confirmation(binance_symbol: str) -> dict[str, Any]:
    """Inspect closed 4H candles to detect intraday waterfall sell-offs, 4H Bullish BOS, and 4H taker-buy flow."""
    raw = None
    for host in ("https://data-api.binance.vision", "https://api.binance.com"):
        url = f"{host}/api/v3/klines?symbol={binance_symbol}&interval=4h&limit=24"
        res = http_get_json_resilient(url, timeout=8, max_retries=2)
        if isinstance(res, list) and len(res) >= 6:
            raw = res
            break
    if not isinstance(raw, list) or len(raw) < 6:
        return {
            "rsi_4h": None,
            "ret_12h_pct": None,
            "red_4h_streak": 0,
            "intraday_4h_waterfall": False,
            "bos_4h_bull": False,
            "taker_buy_4h_pct": None,
            "entry_4h_status": "UNAVAILABLE",
        }
    closed = raw[:-1] if len(raw) > 18 else raw
    opens = [float(k[1]) for k in closed]
    highs = [float(k[2]) for k in closed]
    closes = [float(k[4]) for k in closed]
    rsi_series = calc_rsi_series(closes, 14)
    rsi_4h = round(rsi_series[-1], 2) if (rsi_series and rsi_series[-1] is not None) else None

    ret_12h_pct: float | None = None
    if len(closes) >= 4 and closes[-4] > 0.0:
        ret_12h_pct = round(((closes[-1] - closes[-4]) / closes[-4]) * 100.0, 2)

    red_streak = 0
    for i in range(len(closes) - 1, max(-1, len(closes) - 4), -1):
        if closes[i] < opens[i]:
            red_streak += 1
        else:
            break

    bos_4h_bull = False
    if len(closed) >= 6:
        prior_swing_h = max(highs[-6:-1])
        bos_4h_bull = bool(closes[-1] > prior_swing_h)

    taker_buy_4h_pct: float | None = None
    try:
        q_3 = sum(float(k[7]) for k in closed[-3:] if len(k) > 10)
        tb_3 = sum(float(k[10]) for k in closed[-3:] if len(k) > 10)
        if q_3 > 0.0:
            taker_buy_4h_pct = round((tb_3 / q_3) * 100.0, 1)
    except (TypeError, ValueError, IndexError):
        taker_buy_4h_pct = None

    intraday_waterfall = bool(
        (red_streak >= 3 and ret_12h_pct is not None and ret_12h_pct <= -6.0)
        or (rsi_4h is not None and rsi_4h < 20.0 and ret_12h_pct is not None and ret_12h_pct <= -4.5)
    )
    if intraday_waterfall:
        status_4h = "WATERFALL_WAIT"
    elif bos_4h_bull and (taker_buy_4h_pct is None or taker_buy_4h_pct >= 51.0):
        status_4h = "BULL_BOS_CONFIRMED"
    elif rsi_4h is not None and rsi_4h >= 35.0 and len(closes) >= 2 and closes[-1] >= closes[-2]:
        status_4h = "BULL_BOUNCE_CONFIRMED"
    else:
        status_4h = "STABILIZING"

    return {
        "rsi_4h": rsi_4h,
        "ret_12h_pct": ret_12h_pct,
        "red_4h_streak": red_streak,
        "intraday_4h_waterfall": intraday_waterfall,
        "bos_4h_bull": bos_4h_bull,
        "taker_buy_4h_pct": taker_buy_4h_pct,
        "entry_4h_status": status_4h,
    }


def calc_vpin_toxicity(
    candles_1h: list[Any],
    n_buckets: int = 30,
    max_sell_toxicity: float = 0.48,
) -> dict[str, Any]:
    """Compute Volume-Synchronized Probability of Informed Trading (VPIN) from 1H kline taker flow.

    Uses equal-volume quote buckets over Binance taker-buy vs implied taker-sell quote volume
    so high aggressive buying stays permissible for Spot longs while concentrated sell-side
    order-flow toxicity triggers defensive rejection.
    """
    if not candles_1h or n_buckets < 5:
        return {
            "vpin_score": None,
            "vpin_sell_toxicity": None,
            "taker_buy_ratio": None,
            "n_buckets": 0,
            "vpin_status": "UNAVAILABLE",
        }

    bars: list[tuple[float, float, float]] = []
    for c in candles_1h:
        try:
            if isinstance(c, dict):
                qv = float(c.get("quote_volume", 0.0) or 0.0)
                tbq = float(c.get("taker_buy_quote", 0.0) or 0.0)
            else:
                qv = float(c[7])
                tbq = float(c[10])
        except (IndexError, KeyError, TypeError, ValueError):
            continue
        if qv <= 0:
            continue
        tbq = max(0.0, min(tbq, qv))
        tsq = max(0.0, qv - tbq)
        bars.append((qv, tbq, tsq))

    total_vol = sum(b[0] for b in bars)
    if len(bars) < 8 or total_vol <= 0:
        return {
            "vpin_score": None,
            "vpin_sell_toxicity": None,
            "taker_buy_ratio": None,
            "n_buckets": 0,
            "vpin_status": "UNAVAILABLE",
        }

    bucket_vol = total_vol / float(n_buckets)
    buckets: list[tuple[float, float, float]] = []
    cur_buy = 0.0
    cur_sell = 0.0
    cur_vol = 0.0
    for qv, tbq, tsq in bars:
        rem = qv
        while rem > 1e-12:
            need = bucket_vol - cur_vol
            take = rem if rem < need else need
            frac = take / qv
            cur_buy += tbq * frac
            cur_sell += tsq * frac
            cur_vol += take
            rem -= take
            if cur_vol >= bucket_vol - 1e-9:
                buckets.append((cur_buy, cur_sell, cur_vol))
                cur_buy = 0.0
                cur_sell = 0.0
                cur_vol = 0.0

    if not buckets:
        return {
            "vpin_score": None,
            "vpin_sell_toxicity": None,
            "taker_buy_ratio": None,
            "n_buckets": 0,
            "vpin_status": "UNAVAILABLE",
        }

    abs_imbs = [abs(b - s) / v for b, s, v in buckets if v > 0]
    vpin_score = round(sum(abs_imbs) / len(abs_imbs), 4) if abs_imbs else None

    recent = buckets[-min(10, len(buckets)) :]
    recent_vol = sum(v for _, _, v in recent)
    recent_buy = sum(b for b, _, _ in recent)
    taker_buy_ratio = round(recent_buy / recent_vol, 4) if recent_vol > 0 else None
    sell_toxs = [max(0.0, (s - b) / v) for b, s, v in recent if v > 0]
    sell_toxicity = round(sum(sell_toxs) / len(sell_toxs), 4) if sell_toxs else None

    status = "BALANCED"
    if sell_toxicity is not None and sell_toxicity > max_sell_toxicity:
        status = "TOXIC_SELL"
    elif taker_buy_ratio is not None and taker_buy_ratio >= 0.58 and (sell_toxicity is None or sell_toxicity <= 0.15):
        status = "ACCUMULATION"
    elif vpin_score is not None and vpin_score >= 0.55:
        status = "TOXIC_TWO_SIDED"

    return {
        "vpin_score": vpin_score,
        "vpin_sell_toxicity": sell_toxicity,
        "taker_buy_ratio": taker_buy_ratio,
        "n_buckets": len(buckets),
        "vpin_status": status,
    }


def fetch_vpin_metrics(
    binance_symbol: str,
    config: dict[str, Any] | None = None,
    cache_store: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fetch 96 recent 1H Binance klines (dual-host fallback) and compute VPIN order-flow toxicity."""
    cfg = config or DEFAULT_CONFIG
    max_sell_tox = float(cfg.get("max_vpin_sell_toxicity", 0.48))
    raw = None
    last_err = ""
    for host in ("https://data-api.binance.vision", "https://api.binance.com"):
        url = f"{host}/api/v3/klines?symbol={binance_symbol}&interval=1h&limit=96"
        try:
            res = http_get_json_resilient(
                url,
                cache_key=f"binance_1h_vpin_{binance_symbol}",
                timeout=10,
                max_retries=2,
                cache_store=cache_store,
            )
            if isinstance(res, list) and len(res) >= 12:
                raw = res
                break
        except Exception as exc:
            last_err = str(exc)[:100]
    if not isinstance(raw, list) or len(raw) < 12:
        out = calc_vpin_toxicity([], max_sell_toxicity=max_sell_tox)
        if last_err:
            out["error"] = last_err
        return out
    closed = raw[:-1] if len(raw) > 30 else raw
    return calc_vpin_toxicity(closed, n_buckets=30, max_sell_toxicity=max_sell_tox)


def fetch_multi_exchange_dispersion(
    binance_symbol: str,
    asset_symbol: str,
    binance_price: float | None = None,
    config: dict[str, Any] | None = None,
    cache_store: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare live Binance Spot price against Bybit & OKX Spot tickers in basis points."""
    cfg = config or DEFAULT_CONFIG
    max_disp_bps = float(cfg.get("max_cross_exchange_disp_bps", 75.0))
    bn_p = float(binance_price) if binance_price and binance_price > 0 else None
    if bn_p is None:
        for host in ("https://data-api.binance.vision", "https://api.binance.com"):
            try:
                bn_raw = http_get_json_resilient(
                    f"{host}/api/v3/ticker/price?symbol={binance_symbol}",
                    cache_key=f"bn_px_{binance_symbol}",
                    timeout=6,
                    max_retries=1,
                    cache_store=cache_store,
                )
                if isinstance(bn_raw, dict) and bn_raw.get("price"):
                    bn_p = float(bn_raw["price"])
                    break
            except Exception:
                bn_p = None

    bybit_p: float | None = None
    try:
        bybit_raw = http_get_json_resilient(
            f"https://api.bybit.com/v5/market/tickers?category=spot&symbol={asset_symbol.upper()}USDT",
            cache_key=f"bybit_px_{asset_symbol.upper()}",
            timeout=6,
            max_retries=1,
            cache_store=cache_store,
        )
        items = ((bybit_raw or {}).get("result") or {}).get("list") or []
        if items and isinstance(items[0], dict):
            last_px = items[0].get("lastPrice")
            if last_px and float(last_px) > 0:
                bybit_p = float(last_px)
    except Exception:
        bybit_p = None

    okx_p: float | None = None
    try:
        okx_raw = http_get_json_resilient(
            f"https://www.okx.com/api/v5/market/ticker?instId={asset_symbol.upper()}-USDT",
            cache_key=f"okx_px_{asset_symbol.upper()}",
            timeout=6,
            max_retries=1,
            cache_store=cache_store,
        )
        items = (okx_raw or {}).get("data") or []
        if items and isinstance(items[0], dict):
            last_px = items[0].get("last")
            if last_px and float(last_px) > 0:
                okx_p = float(last_px)
    except Exception:
        okx_p = None

    venues = ["binance"] if bn_p else []
    peer_bps: list[float] = []
    for name, px in (("bybit", bybit_p), ("okx", okx_p)):
        if px and px > 0:
            venues.append(name)
            if bn_p and bn_p > 0:
                mid = 0.5 * (bn_p + px)
                peer_bps.append(abs(bn_p - px) / mid * 10000.0)

    dispersion_bps = round(max(peer_bps), 2) if peer_bps else None
    if dispersion_bps is None:
        disp_status = "SINGLE_VENUE"
    elif dispersion_bps > max_disp_bps:
        disp_status = "WIDE_DISLOCATION"
    elif dispersion_bps > 30.0:
        disp_status = "ELEVATED"
    else:
        disp_status = "TIGHT"

    return {
        "binance_price": round(bn_p, 8) if bn_p else None,
        "bybit_price": round(bybit_p, 8) if bybit_p else None,
        "okx_price": round(okx_p, 8) if okx_p else None,
        "dispersion_bps": dispersion_bps,
        "venues_checked": venues,
        "dispersion_status": disp_status,
    }


def apply_microstructure_hard_gate(
    asset: dict[str, Any], config: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Reject finalists failing spread/depth, 4H waterfall, VPIN sell toxicity, cross-exchange dispersion, or TVL outflow."""
    cfg = config or DEFAULT_CONFIG
    max_spread = float(cfg.get("max_orderbook_spread_bps", 35.0))
    min_depth = float(cfg.get("min_orderbook_bid_depth_usd", 25000.0))
    max_outflow = float(cfg.get("max_organic_tvl_outflow_pct", -15.0))
    max_vpin_sell = float(cfg.get("max_vpin_sell_toxicity", 0.48))
    max_disp_bps = float(cfg.get("max_cross_exchange_disp_bps", 75.0))

    ob = asset.get("orderbook") or {}
    e4h = asset.get("entry_4h") or {}
    tvl_t = asset.get("tvl_trend") or {}
    vpin = asset.get("vpin") or {}
    disp = asset.get("cross_exchange") or {}

    reasons: list[str] = []
    spread = ob.get("spread_bps")
    depth = ob.get("bid_depth_2pct_usd")
    e4h_status = e4h.get("entry_4h_status")
    if spread is None and e4h_status in (None, "UNAVAILABLE"):
        reasons.append("Data mikrostruktur (Orderbook & 4H) tidak tersedia (fail-closed)")
    if spread is not None and float(spread) > max_spread:
        reasons.append(f"Orderbook spread terlalu lebar ({spread} bps > {max_spread} bps)")
    if depth is not None and float(depth) < min_depth:
        reasons.append(f"Bid depth ±2% tipis ({fmt_usd(float(depth))} < {fmt_usd(min_depth)})")
    if e4h.get("intraday_4h_waterfall"):
        reasons.append(
            f"4H Intraday Waterfall aktif (12h {e4h.get('ret_12h_pct')}%, 4H RSI {e4h.get('rsi_4h')}) — tunggu pantulan 4H"
        )
    org_delta = tvl_t.get("organic_tvl_delta_30d_pct")
    if org_delta is not None and float(org_delta) <= max_outflow:
        reasons.append(f"DeFiLlama Capital Outflow tajam ({org_delta}% <= {max_outflow}%)")
    vpin_sell = vpin.get("vpin_sell_toxicity")
    if vpin_sell is not None and float(vpin_sell) > max_vpin_sell:
        reasons.append(f"VPIN Sell Toxicity ekstrem ({vpin_sell} > {max_vpin_sell}) — informed selling aktif")
    disp_bps = disp.get("dispersion_bps")
    if disp_bps is not None and float(disp_bps) > max_disp_bps:
        reasons.append(f"Cross-Exchange Dispersion lebar ({disp_bps} bps > {max_disp_bps} bps)")

    if reasons:
        asset["microstructure_gate_reject"] = True
        asset["microstructure_gate_reason"] = "; ".join(reasons)
        asset["trade_eligible"] = False
        existing = list(asset.get("eligibility_reject_reasons") or [])
        for r in reasons:
            if r not in existing:
                existing.append(r)
        asset["eligibility_reject_reasons"] = existing
    else:
        asset["microstructure_gate_reject"] = False
        asset["microstructure_gate_reason"] = ""
    return asset


def enrich_top_finalist(
    asset: dict[str, Any], config: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Attach Orderbook, GitHub, Organic TVL, 4H Confirmation, VPIN, & Cross-Exchange Dispersion, then enforce gate."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        f_ob = pool.submit(fetch_orderbook_metrics, asset["binance_symbol"])
        f_gh = pool.submit(fetch_github_activity, asset.get("github_repo", ""))
        f_tvl = pool.submit(fetch_chain_tvl_trend, asset.get("llama_chain_names", []), asset.get("change_30d_pct"))
        f_4h = pool.submit(fetch_4h_entry_confirmation, asset["binance_symbol"])
        f_vpin = pool.submit(fetch_vpin_metrics, asset["binance_symbol"], config)
        f_disp = pool.submit(
            fetch_multi_exchange_dispersion,
            asset["binance_symbol"],
            asset["symbol"],
            asset.get("price"),
            config,
        )
        asset["orderbook"] = f_ob.result()
        asset["github"] = f_gh.result()
        asset["tvl_trend"] = f_tvl.result()
        asset["entry_4h"] = f_4h.result()
        asset["vpin"] = f_vpin.result()
        asset["cross_exchange"] = f_disp.result()
    asset["conviction_index"] = calc_conviction_index(asset)
    return apply_microstructure_hard_gate(asset, config=config)


def evaluate_macro_regime(
    today: date,
    macro_cal: dict[str, Any],
    btc: dict[str, Any] | None,
    fng: dict[str, Any],
    external_macro: dict[str, Any] | None = None,
    prev_regime: str | None = None,
) -> dict[str, Any]:
    """Compute macro blackout/warning flags, BTC risk-off, and external dominance/funding crowding filter."""
    blackout_days = int(macro_cal.get("blackout_days_before", 2))
    warning_days = int(macro_cal.get("warning_days_before", 7))

    upcoming_events = []
    macro_blackout = False
    macro_warning = False

    for ev in macro_cal.get("events", []):
        try:
            ev_date = date.fromisoformat(ev["date"])
        except Exception:
            continue
        delta = (ev_date - today).days
        if delta < 0:
            continue
        item = {**ev, "days_until": delta}
        upcoming_events.append(item)
        if 0 <= delta <= blackout_days:
            macro_blackout = True
        elif delta <= warning_days:
            macro_warning = True

    upcoming_events.sort(key=lambda x: x["days_until"])

    btc_risk_off = False
    market_overheated = False
    btc_above_ema50: bool | None = None
    btc_notes: list[str] = []
    if not btc or btc.get("price") is None:
        btc_risk_off = True
        btc_notes.append("Data benchmark BTC tidak tersedia — mode defensif Stand-Aside aktif")
    else:
        btc_chg = btc.get("change_24h_pct")
        btc_price = btc.get("price")
        btc_s1 = btc.get("s1_support")
        btc_rsi = btc.get("rsi_1d_closed")
        btc_z = btc.get("zscore_50d")
        btc_ema50 = btc.get("ema50_1d")
        if btc_price is not None and btc_ema50 is not None and float(btc_ema50) > 0.0:
            btc_above_ema50 = bool(float(btc_price) > float(btc_ema50))
        if btc_chg is not None and btc_chg <= -5.0:
            btc_risk_off = True
            btc_notes.append(f"BTC 24h turun tajam ({btc_chg}%)")
        if btc_price is not None and btc_s1 is not None and btc_price < btc_s1:
            btc_risk_off = True
            btc_notes.append(f"BTC (${btc_price:,.0f}) menembus S1 (${btc_s1:,.0f})")
        if btc_rsi is not None and btc_rsi >= 72.0:
            market_overheated = True
            btc_notes.append(f"BTC Closed 1D RSI overheated ({btc_rsi} >= 72)")
        if btc_z is not None and btc_z >= 2.0:
            market_overheated = True
            btc_notes.append(f"BTC Z-Score(50D) di puncak statistik ({btc_z:+.2f} >= +2.0)")

    fng_val = fng.get("value")
    fng_delta = fng.get("delta_1d") or 0
    if fng_val is not None and fng_val <= 15 and fng_delta <= -8:
        btc_risk_off = True
        btc_notes.append(f"Fear & Greed jatuh cepat ke {fng_val} ({fng_delta:+d})")
    if fng_val is not None and fng_val >= 75:
        market_overheated = True
        btc_notes.append(f"Fear & Greed di puncak Extreme Greed ({fng_val} >= 75)")

    ext = external_macro or {}
    if ext.get("stablecoin_flow_regime") == "LIQUIDITY_DRAIN_BURN" and ext.get("stablecoin_supply_30d_delta_pct") is not None:
        sc_bn = ext.get("stablecoin_supply_bn")
        sc_30 = ext.get("stablecoin_supply_30d_delta_pct")
        btc_notes.append(
            f"Likuiditas Fiat Stablecoin (USDT+USDC) kontraksi 30D ({sc_30:+.2f}%, Suplai ${sc_bn}B) — inflow pasar spot ketat"
        )
    btc_rsi_val = (btc.get("rsi_1d_closed") or 0.0) if btc else 0.0
    if (
        ext.get("derivatives_crowding") == "LONG_CROWDED_EUPHORIA"
        and ((fng_val is not None and fng_val >= 68) or btc_rsi_val >= 66.0)
    ):
        market_overheated = True
        btc_notes.append(
            f"Derivatives Long Crowding ekstrem (Funding Rate {ext.get('btc_funding_rate_pct')}% di area jenuh beli)"
        )

    if macro_blackout:
        regime = "MACRO_EVENT_BLACKOUT"
        verdict_rule = "DEFENSIVE / NO NEW ENTRY MODE — Fokus pantau posisi aktif dan siapkan limit order di support bawah."
    elif btc_risk_off:
        regime = "EXTREME_RISK_OFF"
        verdict_rule = "WATCHLIST ONLY — Tunggu konfirmasi Daily Close BTC sebelum eksekusi tranche beli baru."
    elif market_overheated:
        regime = "OVERHEATED_BULL_PEAK"
        verdict_rule = "NO TRADE / STAND ASIDE — Pasar euforia/jenuh beli di puncak; tahan 100% kas hingga pullback sehat."
    elif macro_warning:
        regime = "CAUTIOUS_MACRO_WATCH"
        verdict_rule = "STAGGERED DCA ONLY — Eksekusi bertahap dengan porsi awal defensif menjelang rilis makro."
    else:
        regime = "NORMAL_SPOT_SCAN"
        verdict_rule = "NORMAL SPOT DCA — Lanjutkan seleksi 5 Pilar dengan disiplin cut-loss."

    blocked_regimes = {"EXTREME_RISK_OFF", "MACRO_EVENT_BLACKOUT", "OVERHEATED_BULL_PEAK"}
    active_regimes = {"NORMAL_SPOT_SCAN", "CAUTIOUS_MACRO_WATCH"}
    macro_recovery_signal = bool(prev_regime in blocked_regimes and regime in active_regimes)
    macro_recovery_note = ""
    if macro_recovery_signal:
        b_px = fmt_price(btc.get("price")) if btc else "N/A"
        b_s1 = fmt_price(btc.get("s1_support")) if btc else "N/A"
        b_rsi = btc.get("rsi_1d_closed") if btc else "N/A"
        macro_recovery_note = (
            f"Transisi rezim dari {prev_regime} -> {regime} "
            f"(BTC {b_px} di atas S1 {b_s1}, Closed 1D RSI {b_rsi}) — "
            f"Fase Stand-Aside berakhir, kas virtual siap dikerahkan pada kandidat lolos gate."
        )

    return {
        "regime": regime,
        "previous_regime": prev_regime,
        "macro_recovery_signal": macro_recovery_signal,
        "macro_recovery_note": macro_recovery_note,
        "verdict_rule": verdict_rule,
        "macro_blackout": macro_blackout,
        "macro_warning": macro_warning,
        "btc_risk_off": btc_risk_off,
        "btc_above_ema50": btc_above_ema50,
        "market_overheated": market_overheated,
        "btc_notes": btc_notes,
        "upcoming_events": upcoming_events,
        "calendar_stale": (not upcoming_events) or (upcoming_events[-1]["days_until"] < 21),
        "btc_dominance_pct": ext.get("btc_dominance_pct"),
        "stable_dominance_pct": ext.get("stable_dominance_pct"),
        "btc_funding_rate_pct": ext.get("btc_funding_rate_pct"),
        "derivatives_crowding": ext.get("derivatives_crowding", "UNAVAILABLE"),
        "stablecoin_supply_bn": ext.get("stablecoin_supply_bn"),
        "stablecoin_supply_7d_delta_pct": ext.get("stablecoin_supply_7d_delta_pct"),
        "stablecoin_supply_30d_delta_pct": ext.get("stablecoin_supply_30d_delta_pct"),
        "stablecoin_flow_regime": ext.get("stablecoin_flow_regime", "UNAVAILABLE"),
    }


def calc_universe_market_breadth(assets: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute cross-sectional market breadth (EMA50 participation, Falling Knife ratio, and Seller-Exhaustion Reclaim Thrust)."""
    non_bench = [a for a in assets if not a.get("benchmark") and a.get("price") is not None]
    n_tot = len(non_bench)
    if n_tot == 0:
        return {
            "breadth_universe_count": 0,
            "breadth_above_ema50_pct": 0.0,
            "breadth_falling_knife_pct": 0.0,
            "breadth_reclaim_pct": 0.0,
            "breadth_regime": "UNAVAILABLE",
        }

    above_ema50 = sum(
        1 for a in non_bench if a.get("ema50_1d") and float(a["price"]) >= float(a["ema50_1d"])
    )
    knives = sum(1 for a in non_bench if a.get("falling_knife_risk"))
    reclaims = sum(
        1
        for a in non_bench
        if a.get("seller_exhaustion_reclaim")
        or a.get("wyckoff_sfp_bullish")
        or ((a.get("change_24h_pct") or 0.0) > 1.5 and (a.get("clv_1d") or 0.0) >= 0.15)
    )

    ema50_pct = round((above_ema50 / n_tot) * 100.0, 1)
    knife_pct = round((knives / n_tot) * 100.0, 1)
    reclaim_pct = round((reclaims / n_tot) * 100.0, 1)

    if knife_pct >= 65.0:
        b_regime = "BROAD_ALT_WATERFALL"
    elif reclaim_pct >= 55.0 and knife_pct < 50.0:
        b_regime = "BREADTH_THRUST_EXPANSION"
    elif ema50_pct >= 50.0:
        b_regime = "HEALTHY_BULL_BREADTH"
    else:
        b_regime = "SELECTIVE_ROTATION"

    return {
        "breadth_universe_count": n_tot,
        "breadth_above_ema50_pct": ema50_pct,
        "breadth_falling_knife_pct": knife_pct,
        "breadth_reclaim_pct": reclaim_pct,
        "breadth_regime": b_regime,
    }


def default_paper_wallet() -> dict[str, Any]:
    """Return default $10,000 uncapped virtual paper-trading wallet."""
    return {
        "initial_balance_usd": 10000.0,
        "cash_balance_usd": 10000.0,
        "overflow_capital_deployed_usd": 0.0,
        "paper_fee_bps": 12.5,
        "deduct_fees_from_cash": False,
        "total_fees_paid_usd": 0.0,
        "total_slippage_usd": 0.0,
        "realized_profit_usd": 0.0,
        "realized_loss_usd": 0.0,
        "net_realized_pnl_usd": 0.0,
        "tp1_partial_hits_count": 0,
        "tp2_full_hits_count": 0,
        "trailing_profit_exits_count": 0,
        "breakeven_exits_count": 0,
        "stopped_out_count": 0,
        "time_stop_exits_count": 0,
        "equity_curve": [],
        "trade_history": [],
    }


def _debit_virtual_cash(wallet: dict[str, Any], amount_usd: float) -> None:
    """Debit virtual USD from cash_balance_usd, spilling excess to overflow ledger so signals never block."""
    amt = max(0.0, float(amount_usd))
    cash = float(wallet.get("cash_balance_usd", 0.0))
    if cash >= amt:
        wallet["cash_balance_usd"] = round(cash - amt, 2)
    else:
        shortfall = amt - cash
        wallet["cash_balance_usd"] = 0.0
        wallet["overflow_capital_deployed_usd"] = round(
            float(wallet.get("overflow_capital_deployed_usd", 0.0)) + shortfall, 2
        )


def _credit_virtual_cash(wallet: dict[str, Any], amount_usd: float) -> None:
    """Credit virtual USD proceeds back to overflow ledger first, then cash_balance_usd."""
    amt = max(0.0, float(amount_usd))
    overflow = float(wallet.get("overflow_capital_deployed_usd", 0.0))
    if overflow > 0.0:
        repay = min(overflow, amt)
        wallet["overflow_capital_deployed_usd"] = round(overflow - repay, 2)
        amt -= repay
    wallet["cash_balance_usd"] = round(float(wallet.get("cash_balance_usd", 0.0)) + amt, 2)


def _record_realized_pnl(wallet: dict[str, Any], pnl: float) -> None:
    """Accumulate realized profit/loss in virtual paper wallet."""
    if pnl >= 0.0:
        wallet["realized_profit_usd"] = round(float(wallet.get("realized_profit_usd", 0.0)) + pnl, 2)
    else:
        wallet["realized_loss_usd"] = round(float(wallet.get("realized_loss_usd", 0.0)) + abs(pnl), 2)
    wallet["net_realized_pnl_usd"] = round(
        float(wallet.get("realized_profit_usd", 0.0)) - float(wallet.get("realized_loss_usd", 0.0)), 2
    )


def calc_orderbook_slippage_bps(
    usd_amount: float,
    orderbook: dict[str, Any] | None = None,
    is_market_order: bool = True,
) -> float:
    """Estimate real-life market order execution slippage (bps) from orderbook spread and +/-2% depth."""
    if not is_market_order or not isinstance(orderbook, dict):
        return 0.0
    spread = orderbook.get("spread_bps")
    depth = orderbook.get("ask_depth_2pct_usd") or orderbook.get("bid_depth_2pct_usd")
    if spread is None and depth is None:
        return 0.0
    half_spread = max(0.0, float(spread or 0.0)) * 0.5
    impact = (
        (max(0.0, float(usd_amount)) / max(5000.0, float(depth))) * 25.0
        if depth and float(depth) > 0
        else 0.0
    )
    return round(min(35.0, half_spread + impact), 2)


def _log_paper_trade(
    wallet: dict[str, Any],
    trade_id: str,
    trade_date: str,
    symbol: str,
    action: str,
    price: float,
    qty: float,
    usd_amount: float,
    pnl_usd: float | None = None,
    note: str = "",
    slippage_bps: float = 0.0,
) -> None:
    """Append an idempotent trade execution record (with fee and slippage accounting) to virtual paper wallet history."""
    history = wallet.setdefault("trade_history", [])
    if any(t.get("trade_id") == trade_id for t in history):
        return
    fee_bps = float(wallet.get("paper_fee_bps", 12.5))
    fee_usd = round(max(0.0, float(usd_amount)) * (fee_bps / 10000.0), 2)
    slip_bps = max(0.0, float(slippage_bps or 0.0))
    slippage_usd = round(max(0.0, float(usd_amount)) * (slip_bps / 10000.0), 2)
    wallet["total_fees_paid_usd"] = round(float(wallet.get("total_fees_paid_usd", 0.0)) + fee_usd, 2)
    wallet["total_slippage_usd"] = round(float(wallet.get("total_slippage_usd", 0.0)) + slippage_usd, 2)
    if wallet.get("deduct_fees_from_cash", False) and fee_usd > 0.0:
        _debit_virtual_cash(wallet, fee_usd)

    entry: dict[str, Any] = {
        "trade_id": trade_id,
        "date": trade_date,
        "symbol": symbol,
        "action": action,
        "price": round(float(price), 4),
        "qty": round(float(qty), 6),
        "usd_amount": round(float(usd_amount), 2),
        "fee_usd": fee_usd,
        "slippage_bps": round(slip_bps, 2),
        "slippage_usd": slippage_usd,
    }
    if pnl_usd is not None:
        entry["pnl_usd"] = round(float(pnl_usd), 2)
    if note:
        entry["note"] = note
    history.append(entry)


def _record_trade_post_mortem(
    today: date,
    pos: dict[str, Any],
    exit_action: str,
    exec_price: float,
    pnl: float,
) -> None:
    """Attach structured post-mortem review summary when a tracked position closes."""
    try:
        added = date.fromisoformat(pos["date_added"])
        hold_days = max(0, (today - added).days)
    except Exception:
        hold_days = 0
    total_realized = round(float(pos.get("realized_pnl_usd") or 0.0), 2)
    if exit_action == "SELL_TP2_FINAL":
        outcome = "FULL_WIN_TP2"
    elif exit_action == "SELL_CHANDELIER_TRAILING":
        outcome = "CHANDELIER_PROFIT_WIN"
    elif exit_action == "SELL_CAP_SNIPER_TRAIL":
        outcome = "CAP_SNIPER_PROFIT_WIN"
    elif exit_action == "SELL_TRAILING_PROFIT_RUNNER":
        outcome = "TRAILING_PROFIT_LOCK_WIN"
    elif exit_action == "SELL_BREAKEVEN_RUNNER":
        outcome = "TP1_PARTIAL_WIN_BREAKEVEN_RUNNER"
    elif exit_action == "SELL_STOP_LOSS":
        outcome = "STOPPED_OUT_LOSS"
    else:
        outcome = "TIME_STOP_ROTATION"

    pos["post_mortem"] = {
        "id": pos.get("id"),
        "symbol": (pos.get("symbol") or "").upper(),
        "mode": "VIRTUAL_SIM",
        "entry_date": pos.get("date_added"),
        "exit_date": today.isoformat(),
        "hold_days": hold_days,
        "exit_action": exit_action,
        "avg_entry_price": pos.get("avg_entry_price") or pos.get("reference_spot_price"),
        "exit_price": round(float(exec_price), 4),
        "realized_pnl_usd": total_realized,
        "predicted_win_prob": pos.get("predicted_win_prob"),
        "tranches_filled": pos.get("tranches_filled", []),
        "outcome_vs_expectation": outcome,
    }


def _init_paper_position(
    today: date,
    pos: dict[str, Any],
    live: dict[str, Any],
    wallet: dict[str, Any],
    pos_alerts: list[str],
    capital_base_usd: float | None = None,
) -> None:
    """Initialize virtual $10,000 paper allocation and execute Tranche 1 buy (100% for TREND_BREAKOUT/MOM_ROTATION, 40% T1 for DIP_REVERSION)."""
    sym = (pos.get("symbol") or "").upper()
    sleeve = str(pos.get("strategy_sleeve") or "DIP_REVERSION").upper()
    alloc_pct = float(pos.get("sim_alloc_pct") or live.get("max_position_size_pct") or 5.0)
    tp1_exit_pct = float(pos.get("tp1_exit_pct") or live.get("alg_tp1_exit_pct") or 50.0)
    base_cap = float(capital_base_usd) if (capital_base_usd is not None and float(capital_base_usd) > 0.0) else float(wallet.get("initial_balance_usd", 10000.0))
    budget_usd = round(base_cap * (alloc_pct / 100.0), 2)
    entry_t1 = float(pos.get("reference_spot_price") or live.get("price") or 1.0)
    t1_frac = 1.0 if sleeve in {"TREND_BREAKOUT", "MOM_ROTATION"} else 0.40
    t1_usd = round(budget_usd * t1_frac, 2)
    t1_qty = (t1_usd / entry_t1) if entry_t1 > 0.0 else 0.0

    _debit_virtual_cash(wallet, t1_usd)
    slip_bps = calc_orderbook_slippage_bps(t1_usd, live.get("orderbook"), is_market_order=True)
    buy_action = (
        "BUY_TREND_BREAKOUT"
        if sleeve == "TREND_BREAKOUT"
        else ("BUY_MOM_ROTATION" if sleeve == "MOM_ROTATION" else "BUY_TRANCHE_1")
    )
    _log_paper_trade(
        wallet,
        f"{pos.get('id')}:BUY_T1",
        pos.get("date_added") or today.isoformat(),
        sym,
        buy_action,
        entry_t1,
        t1_qty,
        t1_usd,
        note=(
            f"{sleeve} 100% entry ({alloc_pct:.1f}% / ${budget_usd:.2f}, Chandelier SL {fmt_price(pos.get('cut_loss'))})"
            if sleeve in {"TREND_BREAKOUT", "MOM_ROTATION"}
            else f"Alloc {alloc_pct:.1f}% (${budget_usd:.2f} budget), Alg TP1 Exit {tp1_exit_pct:.1f}%"
        ),
        slippage_bps=slip_bps,
    )

    pos["sim_initialized"] = True
    pos["sim_alloc_pct"] = round(alloc_pct, 1)
    pos["sim_budget_usd"] = budget_usd
    pos["tp1_exit_pct"] = round(tp1_exit_pct, 1)
    pos["tranches_filled"] = [1]
    pos["invested_usd"] = t1_usd
    pos["cost_basis_remaining_usd"] = t1_usd
    pos["total_qty_bought"] = round(t1_qty, 6)
    pos["remaining_qty"] = round(t1_qty, 6)
    pos["avg_entry_price"] = round(entry_t1, 4)
    pos["realized_pnl_usd"] = 0.0
    pos["tp1_partial_executed"] = False
    pos["runner_status"] = "OPEN"
    pos_alerts.append(
        f"[PAPER SIM BUY T1 - {sym}] Masuk virtual ${t1_usd:.2f} @ {fmt_price(entry_t1)} "
        f"(Budget ${budget_usd:.2f} / {alloc_pct:.1f}%, TP1 Exit {tp1_exit_pct:.1f}%)"
    )


def _maybe_fill_paper_dca(
    today: date,
    pos: dict[str, Any],
    live_price: float | None,
    wallet: dict[str, Any],
    pos_alerts: list[str],
    intraday_low: float | None = None,
    age_days: int = 0,
) -> bool:
    """Auto-execute DCA Tranche 2 (35%) and Tranche 3 (25%) using live price or safe Day-1+ intraday wick limit fill."""
    if live_price is None or live_price <= 0.0:
        return False
    sym = (pos.get("symbol") or "").upper()
    filled = list(pos.get("tranches_filled") or [1])
    budget_usd = float(pos.get("sim_budget_usd") or 500.0)
    did_fill = False

    cut_loss_val = float(pos.get("cut_loss") or 0.0)
    use_wick = (
        age_days >= 1
        and intraday_low is not None
        and float(intraday_low) > 0.0
        and float(intraday_low) > cut_loss_val
    )
    probe_price = min(float(live_price), float(intraday_low)) if use_wick else float(live_price)

    for idx, key, weight in ((2, "dca_tranche_2", 0.35), (3, "dca_tranche_3", 0.25)):
        if idx in filled:
            continue
        rng = pos.get(key)
        if not (isinstance(rng, list) and len(rng) == 2):
            continue
        lo, hi = float(rng[0]), float(rng[1])
        if probe_price <= hi:
            if float(live_price) <= hi:
                fill_px = max(lo, float(live_price)) if float(live_price) < lo else float(live_price)
                fill_mode = "live"
            else:
                fill_px = round(max(lo, min(hi, float(intraday_low))), 4)
                fill_mode = "intraday-limit"
            avail_cash = max(0.0, float(wallet.get("cash_balance_usd") or 0.0))
            t_usd = round(min(budget_usd * weight, avail_cash), 2)
            if t_usd < 25.0:
                pos_alerts.append(
                    f"[CASH GUARD - {sym}] DCA Tranche {idx} dilewati (kas tersisa ${avail_cash:.2f} < $25.00; anti-overflow Pure Spot)."
                )
                continue
            t_qty = (t_usd / fill_px) if fill_px > 0.0 else 0.0
            _debit_virtual_cash(wallet, t_usd)

            new_invested = round(float(pos.get("invested_usd") or 0.0) + t_usd, 2)
            new_cost_rem = round(float(pos.get("cost_basis_remaining_usd") or 0.0) + t_usd, 2)
            new_total_qty = round(float(pos.get("total_qty_bought") or 0.0) + t_qty, 6)
            new_rem_qty = round(float(pos.get("remaining_qty") or 0.0) + t_qty, 6)

            pos["invested_usd"] = new_invested
            pos["cost_basis_remaining_usd"] = new_cost_rem
            pos["total_qty_bought"] = new_total_qty
            pos["remaining_qty"] = new_rem_qty
            if new_rem_qty > 0.0:
                pos["avg_entry_price"] = round(new_cost_rem / new_rem_qty, 4)

            filled.append(idx)
            pos["tranches_filled"] = filled
            _log_paper_trade(
                wallet,
                f"{pos.get('id')}:BUY_T{idx}",
                today.isoformat(),
                sym,
                f"BUY_TRANCHE_{idx}",
                fill_px,
                t_qty,
                t_usd,
                note=f"Auto-DCA ({fill_mode}) zone ${lo}-${hi}; new avg {pos['avg_entry_price']}",
            )
            pos_alerts.append(
                f"[PAPER SIM DCA - {sym}] Tranche {idx} terbeli otomatis via {fill_mode} (${t_usd:.2f} @ {fmt_price(fill_px)}, Avg baru {fmt_price(pos['avg_entry_price'])})"
            )
            did_fill = True
    return did_fill


def _execute_paper_tp1_partial(
    today: date, pos: dict[str, Any], wallet: dict[str, Any], exec_price: float
) -> float:
    """Liquidate dynamic alg_tp1_exit_pct% at TP1 and move cut_loss to breakeven avg_entry_price."""
    exit_pct = float(pos.get("tp1_exit_pct") or 50.0)
    frac = min(1.0, max(0.1, exit_pct / 100.0))
    rem_qty = float(pos.get("remaining_qty") or 0.0)
    cost_rem = float(pos.get("cost_basis_remaining_usd") or 0.0)
    sell_qty = rem_qty * frac
    cost_sold = round(cost_rem * frac, 2)
    proceeds = round(sell_qty * exec_price, 2)
    pnl = round(proceeds - cost_sold, 2)

    _credit_virtual_cash(wallet, proceeds)
    _record_realized_pnl(wallet, pnl)
    wallet["tp1_partial_hits_count"] = int(wallet.get("tp1_partial_hits_count", 0)) + 1

    pos["realized_pnl_usd"] = round(float(pos.get("realized_pnl_usd") or 0.0) + pnl, 2)
    pos["remaining_qty"] = round(max(0.0, rem_qty - sell_qty), 6)
    pos["cost_basis_remaining_usd"] = round(max(0.0, cost_rem - cost_sold), 2)
    pos["tp1_partial_executed"] = True
    pos["tp1_hit_date"] = today.isoformat()
    pos["status"] = "TP1_HIT"
    pos["runner_status"] = f"RUNNER_{round(100.0 - exit_pct, 1)}PCT_ACTIVE"
    if "initial_cut_loss" not in pos and pos.get("cut_loss") is not None:
        pos["initial_cut_loss"] = pos.get("cut_loss")
    breakeven_px = float(pos.get("avg_entry_price") or pos.get("reference_spot_price") or pos.get("cut_loss") or exec_price)
    pos["cut_loss"] = round(breakeven_px, 4)

    _log_paper_trade(
        wallet,
        f"{pos.get('id')}:SELL_TP1_PARTIAL",
        today.isoformat(),
        (pos.get("symbol") or "").upper(),
        "SELL_TP1_PARTIAL",
        exec_price,
        sell_qty,
        proceeds,
        pnl_usd=pnl,
        note=f"Cairkan {exit_pct:.1f}% di TP1; geser SL ke breakeven {pos['cut_loss']}",
    )
    return pnl


def _execute_paper_exit(
    today: date,
    pos: dict[str, Any],
    wallet: dict[str, Any],
    action: str,
    exec_price: float,
    new_status: str,
    runner_status: str,
) -> float:
    """Close remaining virtual holdings cleanly and settle realized PnL into cash_balance_usd."""
    rem_qty = float(pos.get("remaining_qty") or 0.0)
    cost_rem = float(pos.get("cost_basis_remaining_usd") or 0.0)
    proceeds = round(rem_qty * exec_price, 2)
    pnl = round(proceeds - cost_rem, 2)

    _credit_virtual_cash(wallet, proceeds)
    _record_realized_pnl(wallet, pnl)

    pos["realized_pnl_usd"] = round(float(pos.get("realized_pnl_usd") or 0.0) + pnl, 2)
    pos["remaining_qty"] = 0.0
    pos["cost_basis_remaining_usd"] = 0.0
    pos["status"] = new_status
    pos["runner_status"] = runner_status
    pos["closed_at"] = today.isoformat()

    _log_paper_trade(
        wallet,
        f"{pos.get('id')}:{action}",
        today.isoformat(),
        (pos.get("symbol") or "").upper(),
        action,
        exec_price,
        rem_qty,
        proceeds,
        pnl_usd=pnl,
        note=runner_status,
    )
    _record_trade_post_mortem(today, pos, action, exec_price, pnl)
    return pnl


def evaluate_portfolio(
    today: date,
    watchlist: dict[str, Any],
    assets_by_sym: dict[str, dict[str, Any]],
    paper_wallet: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    freeze_dca: bool = False,
    freeze_reason: str = "",
    mom_top_keep_syms: set[str] | None = None,
    macro_event_h0: bool = False,
) -> tuple[list[dict[str, Any]], list[str], set[str], bool]:
    """Audit positions, run virtual $10,000 Tri-Engine DCA/Pyramid/Chandelier/Rotation simulation, and emit alerts."""
    cfg = config or DEFAULT_CONFIG
    trail_act_prog = float(cfg.get("trailing_stop_activation_progress", 0.50))
    trail_atr_mult = float(cfg.get("trailing_stop_atr_mult", 1.5))
    cd_days = int(watchlist.get("cooldown_days", watchlist.get("paper_cooldown_days", 5)))
    cooldown_symbols: set[str] = set()
    radar_alerts: list[str] = []
    audited: list[dict[str, Any]] = []
    state_changed = False

    for pos in watchlist.get("positions", []):
        sym = (pos.get("symbol") or "").upper()
        status = pos.get("status", "PAPER_TRACKED")
        try:
            added = date.fromisoformat(pos["date_added"])
            age_days = (today - added).days
        except Exception:
            age_days = 0

        cd_limit = int(pos.get("cooldown_days", cd_days))
        is_cooldown = 0 <= age_days < cd_limit
        if is_cooldown:
            cooldown_symbols.add(sym)

        live = assets_by_sym.get(sym, {})
        live_price = live.get("price")
        closed_1d = live.get("closed_1d_close")
        max_jump_pct = float(cfg.get("outlier_price_max_jump_pct", DEFAULT_CONFIG["outlier_price_max_jump_pct"]))
        if is_outlier_price_anomaly(live_price, closed_1d, max_jump_pct=max_jump_pct):
            radar_alerts.append(
                f"[PRICE SANITY GUARD - {sym}] Harga live ({fmt_price(live_price)}) menyimpang >{max_jump_pct:.0f}% dari close 1D ({fmt_price(closed_1d)}) — ditahan anti-glitch."
            )
            live_price = closed_1d
        ref_price = pos.get("reference_spot_price")
        blended = pos.get("blended_dca_target")
        cut_loss = pos.get("cut_loss")
        tp1 = pos.get("tp1")
        tp2 = pos.get("tp2")
        max_hold_days = int(pos.get("max_hold_days", 25))

        pos_alerts: list[str] = []
        if (
            paper_wallet is not None
            and not pos.get("sim_initialized")
            and not pos.get("closed_at")
            and status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED", "TP1_HIT"}
        ):
            _init_paper_position(today, pos, live, paper_wallet, pos_alerts)
            state_changed = True

        eff_high = (
            max(float(live_price), float(live["high_24h"]))
            if (live_price is not None and age_days >= 1 and live.get("high_24h") is not None)
            else live_price
        )
        sleeve = str(pos.get("strategy_sleeve") or "DIP_REVERSION").upper()
        is_runner_sleeve = sleeve in {"TREND_BREAKOUT", "MOM_ROTATION"}
        if (
            sleeve == "CAP_SNIPER"
            and age_days >= 1
            and not pos.get("closed_at")
            and status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED", "TP1_HIT"}
            and closed_1d is not None
        ):
            # #6A Macro Capitulation Sniper: activate -22% macro trail once closed > EMA200 and >= +25% above avg
            avg_cs = float(pos.get("avg_entry_price") or ref_price or 0.0)
            ema200_cs = live.get("ema200_1d")
            trail_cs = float(pos.get("macro_trail_pct") or cfg.get("cap_sniper_trail_pct", DEFAULT_CONFIG["cap_sniper_trail_pct"]))
            if avg_cs > 0.0 and ema200_cs is not None and float(closed_1d) > float(ema200_cs) and float(closed_1d) >= avg_cs * 1.25:
                if not pos.get("cap_recovered"):
                    pos["cap_recovered"] = True
                    state_changed = True
            if pos.get("cap_recovered"):
                hi_cs = max(float(pos.get("high_since_entry") or avg_cs), float(eff_high or closed_1d))
                pos["high_since_entry"] = round(hi_cs, 6)
                cand_cs_sl = round(hi_cs * (1.0 - trail_cs), 6)
                if cut_loss is None or cand_cs_sl > float(cut_loss):
                    pos["cut_loss"] = cand_cs_sl
                    cut_loss = cand_cs_sl
                    pos["trailing_stop_active"] = True
                    state_changed = True
                    pos_alerts.append(
                        f"[CAP SNIPER TRAIL - {sym}] Macro Trail -{trail_cs * 100:.0f}% dinaikkan ke {fmt_price(cut_loss)}."
                    )
        if (
            is_runner_sleeve
            and age_days >= 1
            and not pos.get("closed_at")
            and status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED", "TP1_HIT"}
        ):
            # Ratchet Chandelier Exit trailing stop upward (never lower it)
            ch_mult = float(
                cfg.get("mom_rotation_chandelier_mult", DEFAULT_CONFIG["mom_rotation_chandelier_mult"])
                if sleeve == "MOM_ROTATION"
                else cfg.get("trend_chandelier_atr_mult", DEFAULT_CONFIG["trend_chandelier_atr_mult"])
            )
            cand_ch_sl = live.get("chandelier_stop_price") if sleeve == "TREND_BREAKOUT" else None
            if cand_ch_sl is None and eff_high is not None and live.get("atr_14"):
                prev_hi = max(float(pos.get("high_since_entry") or 0.0), float(eff_high))
                pos["high_since_entry"] = round(prev_hi, 6)
                cand_ch_sl = max(0.0001, prev_hi - ch_mult * float(live["atr_14"]))
            if cand_ch_sl is not None and (cut_loss is None or float(cand_ch_sl) > float(cut_loss)):
                pos["cut_loss"] = round(float(cand_ch_sl), 6)
                cut_loss = pos["cut_loss"]
                pos["trailing_stop_active"] = True
                state_changed = True
                pos_alerts.append(
                    f"[CHANDELIER TRAIL - {sym}] Chandelier Stop dinaikkan ke {fmt_price(cut_loss)} (mengunci tren {sleeve})."
                )

            # Live Breakeven Shield for TREND_BREAKOUT (v12.8.0): lock SL >= avg_entry * 1.002 after +1.8x ATR gain
            be_shield_atr = float(cfg.get("trend_breakeven_shield_atr", DEFAULT_CONFIG["trend_breakeven_shield_atr"]))
            if sleeve == "TREND_BREAKOUT" and be_shield_atr > 0.0:
                avg_be = float(pos.get("avg_entry_price") or ref_price or 0.0)
                atr_be = float(pos.get("atr_entry") or live.get("atr_14") or 0.0)
                hi_be = max(float(pos.get("high_since_entry") or 0.0), float(eff_high or 0.0))
                if hi_be > float(pos.get("high_since_entry") or 0.0):
                    pos["high_since_entry"] = round(hi_be, 6)
                if avg_be > 0.0 and atr_be > 0.0 and hi_be >= avg_be + be_shield_atr * atr_be:
                    be_floor = round(avg_be * 1.002, 6)
                    if cut_loss is None or be_floor > float(cut_loss):
                        pos["cut_loss"] = be_floor
                        cut_loss = be_floor
                        pos["trailing_stop_active"] = True
                        state_changed = True
                        pos_alerts.append(
                            f"[BREAKEVEN SHIELD - {sym}] Profit >= +{be_shield_atr:.1f}×ATR — SL dikunci ke impas {fmt_price(cut_loss)}."
                        )

            # Pre-Macro H-0 Profit Shield (v12.9.0): on FOMC/CPI day, protect any open position >= +1.0x ATR to breakeven
            pre_macro_atr = float(cfg.get("pre_macro_h0_shield_atr", DEFAULT_CONFIG["pre_macro_h0_shield_atr"]))
            if macro_event_h0 and pre_macro_atr > 0.0 and live_price is not None:
                avg_pm = float(pos.get("avg_entry_price") or ref_price or 0.0)
                atr_pm = float(pos.get("atr_entry") or live.get("atr_14") or 0.0)
                if avg_pm > 0.0 and atr_pm > 0.0 and float(live_price) >= avg_pm + pre_macro_atr * atr_pm:
                    pm_floor = round(avg_pm * 1.002, 6)
                    if cut_loss is None or pm_floor > float(cut_loss):
                        pos["cut_loss"] = pm_floor
                        cut_loss = pm_floor
                        pos["trailing_stop_active"] = True
                        state_changed = True
                        pos_alerts.append(
                            f"[PRE-MACRO SHIELD - {sym}] H-0 FOMC/CPI & profit >= +{pre_macro_atr:.1f}×ATR — SL dikunci ke impas {fmt_price(cut_loss)}."
                        )

            # Live Anti-Martingale Winner Pyramiding (+50% add-on on proven TREND_BREAKOUT winners, max 1x)
            if (
                sleeve == "TREND_BREAKOUT"
                and bool(cfg.get("winner_pyramiding_enabled", DEFAULT_CONFIG["winner_pyramiding_enabled"]))
                and paper_wallet is not None
                and pos.get("sim_initialized")
                and not pos.get("pyramided")
                and live_price is not None
                and closed_1d is not None
            ):
                avg_p_now = float(pos.get("avg_entry_price") or ref_price or 0.0)
                atr_ref = float(pos.get("atr_entry") or live.get("atr_14") or 0.0)
                h10_p = live.get("high10_prev")
                min_atr_g = float(cfg.get("pyramid_min_atr_gain", DEFAULT_CONFIG["pyramid_min_atr_gain"]))
                add_frac = float(cfg.get("pyramid_add_pct", DEFAULT_CONFIG["pyramid_add_pct"]))
                if (
                    avg_p_now > 0.0
                    and atr_ref > 0.0
                    and float(closed_1d) >= avg_p_now + min_atr_g * atr_ref
                    and cut_loss is not None
                    and float(cut_loss) >= avg_p_now * 0.96
                    and (h10_p is not None and float(closed_1d) > float(h10_p))
                ):
                    add_usd = round(float(pos.get("sim_budget_usd") or pos.get("invested_usd") or 0.0) * add_frac, 2)
                    avail_c = float(paper_wallet.get("cash_balance_usd") or 0.0)
                    if add_usd >= 50.0 and avail_c >= add_usd:
                        exec_px_p = float(live_price)
                        add_qty = add_usd / exec_px_p
                        paper_wallet["cash_balance_usd"] = round(avail_c - add_usd, 2)
                        fee_p = round(add_usd * (float(paper_wallet.get("paper_fee_bps", 12.5)) / 10000.0), 2)
                        paper_wallet["total_fees_paid_usd"] = round(float(paper_wallet.get("total_fees_paid_usd", 0.0)) + fee_p, 2)
                        if bool(paper_wallet.get("deduct_fees_from_cash", False)):
                            paper_wallet["cash_balance_usd"] = round(max(0.0, paper_wallet["cash_balance_usd"] - fee_p), 2)
                        new_qty = float(pos.get("remaining_qty") or 0.0) + add_qty
                        new_cost = float(pos.get("cost_basis_remaining_usd") or 0.0) + add_usd
                        pos["remaining_qty"] = round(new_qty, 6)
                        pos["total_qty_bought"] = round(float(pos.get("total_qty_bought") or 0.0) + add_qty, 6)
                        pos["invested_usd"] = round(float(pos.get("invested_usd") or 0.0) + add_usd, 2)
                        pos["cost_basis_remaining_usd"] = round(new_cost, 2)
                        pos["avg_entry_price"] = round(new_cost / new_qty, 6) if new_qty > 0 else avg_p_now
                        pos["pyramided"] = True
                        pos["cut_loss"] = round(max(float(cut_loss), pos["avg_entry_price"] * 0.99), 6)
                        cut_loss = pos["cut_loss"]
                        state_changed = True
                        _log_paper_trade(
                            paper_wallet,
                            f"{pos.get('id')}:BUY_PYRAMID_ADDON",
                            today.isoformat(),
                            sym,
                            "BUY_PYRAMID_ADDON",
                            exec_px_p,
                            add_qty,
                            add_usd,
                            note=f"Anti-Martingale Winner Pyramid (+{int(add_frac*100)}%); SL dikunci di {fmt_price(cut_loss)}",
                        )
                        pos_alerts.append(
                            f"[PYRAMID ADD-ON - {sym}] Tambah +{int(add_frac*100)}% (${add_usd:,.2f} @ {fmt_price(exec_px_p)}) pada pemenang terkonfirmasi; SL dikunci di {fmt_price(cut_loss)}."
                        )

        rot_exit_now = bool(
            sleeve == "MOM_ROTATION"
            and mom_top_keep_syms is not None
            and age_days >= 1
            and not pos.get("closed_at")
            and status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED", "TP1_HIT"}
            and sym not in mom_top_keep_syms
            and live_price is not None
        )
        stop_triggered_now = bool(age_days >= 1 and cut_loss and closed_1d is not None and closed_1d < cut_loss)
        tp1_triggered_now = bool((not is_runner_sleeve) and tp1 and eff_high is not None and eff_high >= tp1)
        tp2_triggered_now = bool((not is_runner_sleeve) and tp2 and eff_high is not None and eff_high >= tp2)
        if (
            paper_wallet is not None
            and not is_runner_sleeve
            and pos.get("sim_initialized")
            and not pos.get("closed_at")
            and not pos.get("tp1_partial_executed")
            and not stop_triggered_now
            and not tp1_triggered_now
            and status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED"}
        ):
            if freeze_dca:
                filled_now = set(pos.get("tranches_filled") or [1])
                probe_px = (
                    min(float(live_price), float(live["low_24h"]))
                    if (live_price is not None and age_days >= 1 and live.get("low_24h") is not None)
                    else live_price
                )
                touched_unfilled = False
                if probe_px is not None:
                    for idx_f, key_f in ((2, "dca_tranche_2"), (3, "dca_tranche_3")):
                        rng_f = pos.get(key_f)
                        if idx_f not in filled_now and isinstance(rng_f, list) and len(rng_f) == 2 and float(probe_px) <= float(rng_f[1]):
                            touched_unfilled = True
                            break
                if touched_unfilled:
                    pos_alerts.append(
                        f"[DCA FREEZE - {sym}] Pengisian otomatis DCA Tranche 2/3 ditunda sementara ({freeze_reason or 'MACRO_BLOCK'}) — anti-catch-falling-knife."
                    )
            elif _maybe_fill_paper_dca(
                today,
                pos,
                live_price,
                paper_wallet,
                pos_alerts,
                intraday_low=live.get("low_24h"),
                age_days=age_days,
            ):
                state_changed = True

        avg_entry = pos.get("avg_entry_price") or ref_price
        ret_vs_ref = ((live_price - ref_price) / ref_price * 100.0) if (live_price and ref_price) else None
        ret_vs_blend = ((live_price - avg_entry) / avg_entry * 100.0) if (live_price and avg_entry) else None

        is_open = (
            status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED", "TP1_HIT"}
        ) and not pos.get("closed_at")

        if is_open:
            if rot_exit_now and not stop_triggered_now:
                if paper_wallet is not None and pos.get("sim_initialized") and float(pos.get("remaining_qty") or 0.0) > 0.0:
                    rot_px = float(live_price)
                    pnl_rot = _execute_paper_exit(
                        today,
                        pos,
                        paper_wallet,
                        action="SELL_MOM_ROTATION_EXIT",
                        exec_price=rot_px,
                        new_status=("TP2_HIT" if rot_px >= float(pos.get("avg_entry_price") or rot_px) else "STOPPED_OUT"),
                        runner_status="CLOSED_ROTATION_EXIT",
                    )
                    if pnl_rot >= 0.0:
                        paper_wallet["trailing_profit_exits_count"] = int(paper_wallet.get("trailing_profit_exits_count", 0)) + 1
                    else:
                        paper_wallet["stopped_out_count"] = int(paper_wallet.get("stopped_out_count", 0)) + 1
                    state_changed = True
                    status = pos["status"]
                    pos_alerts.append(
                        f"[STATE TRANSITION - {sym}] MOMENTUM ROTATION EXIT @ {fmt_price(rot_px)} (P/L ${pnl_rot:+,.2f}) — keluar dari Top-5 Sharpe-Momentum / BTC<=EMA50."
                    )
            elif stop_triggered_now:
                if paper_wallet is not None and pos.get("sim_initialized"):
                    if pos.get("tp1_partial_executed") and float(pos.get("remaining_qty") or 0.0) > 0.0:
                        avg_ep = float(pos.get("avg_entry_price") or 0.0)
                        if pos.get("trailing_stop_active") and cut_loss and float(cut_loss) > avg_ep:
                            tr_px = float(cut_loss)
                            _execute_paper_exit(
                                today,
                                pos,
                                paper_wallet,
                                action="SELL_TRAILING_PROFIT_RUNNER",
                                exec_price=tr_px,
                                new_status="TP1_HIT",
                                runner_status="CLOSED_TRAILING_PROFIT",
                            )
                            paper_wallet["trailing_profit_exits_count"] = int(
                                paper_wallet.get("trailing_profit_exits_count", 0)
                            ) + 1
                            pos_alerts.append(
                                f"[STATE TRANSITION - {sym}] RUNNER TRAILING PROFIT EXIT — Sisa posisi ditutup profit pada Trailing Stop {fmt_price(tr_px)}!"
                            )
                        else:
                            be_px = float(pos.get("avg_entry_price") or cut_loss)
                            _execute_paper_exit(
                                today,
                                pos,
                                paper_wallet,
                                action="SELL_BREAKEVEN_RUNNER",
                                exec_price=be_px,
                                new_status="TP1_HIT",
                                runner_status="CLOSED_BREAKEVEN",
                            )
                            paper_wallet["breakeven_exits_count"] = int(paper_wallet.get("breakeven_exits_count", 0)) + 1
                            pos_alerts.append(
                                f"[STATE TRANSITION - {sym}] RUNNER BREAKEVEN EXIT — Sisa posisi ditutup impas pada {fmt_price(be_px)}; profit TP1 tetap aman!"
                            )
                    else:
                        avg_ep_sl = float(pos.get("avg_entry_price") or 0.0)
                        is_cap_sniper_sleeve = (sleeve == "CAP_SNIPER")
                        is_chandelier_profit = bool(
                            (is_runner_sleeve or is_cap_sniper_sleeve)
                            and float(closed_1d) > avg_ep_sl > 0.0
                        )
                        if float(pos.get("remaining_qty") or 0.0) > 0.0:
                            exit_action = (
                                ("SELL_CAP_SNIPER_TRAIL" if is_cap_sniper_sleeve else "SELL_CHANDELIER_TRAILING")
                                if is_chandelier_profit
                                else "SELL_STOP_LOSS"
                            )
                            exit_runner_status = (
                                ("CLOSED_CAP_SNIPER_PROFIT" if is_cap_sniper_sleeve else "CLOSED_CHANDELIER_PROFIT")
                                if is_chandelier_profit
                                else "STOPPED_OUT"
                            )
                            _execute_paper_exit(
                                today,
                                pos,
                                paper_wallet,
                                action=exit_action,
                                exec_price=float(closed_1d),
                                new_status=("TP2_HIT" if is_chandelier_profit else "STOPPED_OUT"),
                                runner_status=exit_runner_status,
                            )
                            if is_chandelier_profit:
                                paper_wallet["trailing_profit_exits_count"] = int(
                                    paper_wallet.get("trailing_profit_exits_count", 0)
                                ) + 1
                            else:
                                paper_wallet["stopped_out_count"] = int(paper_wallet.get("stopped_out_count", 0)) + 1
                        else:
                            pos["status"] = "TP2_HIT" if is_chandelier_profit else "STOPPED_OUT"
                            pos["closed_at"] = today.isoformat()
                        status = pos["status"]
                        if is_chandelier_profit:
                            if is_cap_sniper_sleeve:
                                pos_alerts.append(
                                    f"[STATE TRANSITION - {sym}] CAP SNIPER PROFIT EXIT — 1D Close ({fmt_price(closed_1d)}) menutup Macro Trail #6A dalam profit di atas avg ({fmt_price(avg_ep_sl)})!"
                                )
                            else:
                                pos_alerts.append(
                                    f"[STATE TRANSITION - {sym}] CHANDELIER PROFIT EXIT — 1D Close ({fmt_price(closed_1d)}) menutup tren breakout dalam profit di atas avg ({fmt_price(avg_ep_sl)})!"
                                )
                        else:
                            pos_alerts.append(
                                f"[STATE TRANSITION - {sym}] STOPPED_OUT — Confirmed 1D Close ({fmt_price(closed_1d)}) ditutup di bawah Cut-Loss ({fmt_price(cut_loss)})!"
                            )
                    state_changed = True
                else:
                    pos["status"] = "STOPPED_OUT"
                    pos["closed_at"] = today.isoformat()
                    status = "STOPPED_OUT"
                    state_changed = True
                    pos_alerts.append(
                        f"[STATE TRANSITION - {sym}] STOPPED_OUT — Confirmed 1D Close ({fmt_price(closed_1d)}) ditutup di bawah Cut-Loss ({fmt_price(cut_loss)})!"
                    )
            elif cut_loss and live_price is not None and live_price <= cut_loss:
                pos_alerts.append(
                    f"[WICK WARNING - {sym}] Harga intraday ({fmt_price(live_price)}) menyentuh bawah Cut-Loss ({fmt_price(cut_loss)}), tetapi 1D Close terakhir ({fmt_price(closed_1d)}) masih aman — tunggu konfirmasi penutupan harian!"
                )
            elif cut_loss and live_price is not None and abs(live_price - cut_loss) / cut_loss <= 0.03:
                pos_alerts.append(
                    f"[PRICE ALERT - {sym}] Mendekati batas CUT-LOSS ({fmt_price(cut_loss)}), spot saat ini {fmt_price(live_price)}"
                )

            if status != "STOPPED_OUT" and not pos.get("closed_at"):
                if paper_wallet is not None:
                    if (
                        tp1_triggered_now
                        and not pos.get("tp1_partial_executed")
                        and status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED", "WATCHLIST_ONLY"}
                    ):
                        exit_pct = float(pos.get("tp1_exit_pct") or 50.0)
                        if pos.get("sim_initialized") and float(pos.get("remaining_qty") or 0.0) > 0.0:
                            exec_tp1 = (
                                float(tp1)
                                if ((tp2 and eff_high is not None and eff_high >= tp2) or (live_price is not None and float(live_price) < float(tp1)))
                                else float(live_price)
                            )
                            pnl_tp1 = _execute_paper_tp1_partial(today, pos, paper_wallet, exec_tp1)
                            pnl_note = f"+${pnl_tp1:.2f}" if pnl_tp1 >= 0 else f"-${abs(pnl_tp1):.2f}"
                            pos_alerts.append(
                                f"[STATE TRANSITION - {sym}] TARGET TP1 ({fmt_price(tp1)}) TERCAPAI — Cairkan {exit_pct:.1f}% posisi ({pnl_note}) & geser stop-loss ke breakeven ({fmt_price(pos.get('cut_loss'))})!"
                            )
                        else:
                            pos["status"] = "TP1_HIT"
                            pos["tp1_hit_date"] = today.isoformat()
                            pos["tp1_partial_executed"] = True
                            pos_alerts.append(
                                f"[STATE TRANSITION - {sym}] TARGET TP1 ({fmt_price(tp1)}) TERCAPAI — Geser stop-loss ke breakeven!"
                            )
                        status = "TP1_HIT"
                        cut_loss = pos.get("cut_loss")
                        state_changed = True

                    if tp2_triggered_now and not pos.get("closed_at"):
                        exec_tp2 = (
                            float(tp2)
                            if (live_price is None or float(live_price) < float(tp2))
                            else float(live_price)
                        )
                        if pos.get("sim_initialized") and float(pos.get("remaining_qty") or 0.0) > 0.0:
                            _execute_paper_exit(
                                today,
                                pos,
                                paper_wallet,
                                action="SELL_TP2_FINAL",
                                exec_price=exec_tp2,
                                new_status="TP2_HIT",
                                runner_status="CLOSED_TP2_FULL",
                            )
                            paper_wallet["tp2_full_hits_count"] = int(paper_wallet.get("tp2_full_hits_count", 0)) + 1
                        else:
                            pos["status"] = "TP2_HIT"
                            pos["closed_at"] = today.isoformat()
                        status = "TP2_HIT"
                        state_changed = True
                        pos_alerts.append(
                            f"[STATE TRANSITION - {sym}] TARGET TP2 ({fmt_price(tp2)}) TERCAPAI ({fmt_price(exec_tp2)}) — Sisa posisi dicairkan penuh!"
                        )
                    elif status != "TP2_HIT" and tp1 and live_price is not None and not pos.get("tp1_partial_executed") and abs(tp1 - live_price) / tp1 <= 0.03:
                        pos_alerts.append(
                            f"[PRICE ALERT - {sym}] Dalam ±3% menuju TP1 ({fmt_price(tp1)}), spot {fmt_price(live_price)}"
                        )
                else:
                    if tp2_triggered_now:
                        pos["status"] = "TP2_HIT"
                        pos["closed_at"] = today.isoformat()
                        status = "TP2_HIT"
                        state_changed = True
                        pos_alerts.append(
                            f"[STATE TRANSITION - {sym}] TARGET TP2 ({fmt_price(tp2)}) TERCAPAI ({fmt_price(eff_high)})!"
                        )
                    elif status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED"} and tp1_triggered_now:
                        pos["status"] = "TP1_HIT"
                        pos["tp1_hit_date"] = today.isoformat()
                        status = "TP1_HIT"
                        state_changed = True
                        pos_alerts.append(
                            f"[STATE TRANSITION - {sym}] TARGET TP1 ({fmt_price(tp1)}) TERCAPAI — Geser stop-loss ke breakeven!"
                        )
                    elif tp1 and live_price is not None and abs(tp1 - live_price) / tp1 <= 0.03:
                        pos_alerts.append(
                            f"[PRICE ALERT - {sym}] Dalam ±3% menuju TP1 ({fmt_price(tp1)}), spot {fmt_price(live_price)}"
                        )

            # ATR Profit-Lock Trailing Stop after TP1_HIT when runner rallies >= 50% toward TP2
            if (
                not pos.get("closed_at")
                and (status == "TP1_HIT" or pos.get("tp1_partial_executed"))
                and live_price is not None
                and tp1
                and tp2
                and float(tp2) > float(tp1)
            ):
                prev_high = float(pos.get("highest_price_since_tp1") or tp1 or live_price)
                high_since_tp1 = max(prev_high, float(eff_high if eff_high is not None else live_price))
                if round(high_since_tp1, 4) != pos.get("highest_price_since_tp1"):
                    pos["highest_price_since_tp1"] = round(high_since_tp1, 4)
                    state_changed = True
                trigger_px = float(tp1) + trail_act_prog * (float(tp2) - float(tp1))
                if high_since_tp1 >= trigger_px:
                    atr_val = float(live.get("atr_14") or ((float(tp2) - float(tp1)) * 0.35))
                    profit_lock_floor = float(tp1) + 0.15 * (high_since_tp1 - float(tp1))
                    trail_candidate = round(max(profit_lock_floor, high_since_tp1 - trail_atr_mult * atr_val), 4)
                    if cut_loss is None or trail_candidate > float(cut_loss):
                        pos["cut_loss"] = trail_candidate
                        cut_loss = trail_candidate
                        pos["trailing_stop_active"] = True
                        pos["runner_status"] = "RUNNER_TRAILING_PROFIT_LOCKED"
                        state_changed = True
                        pos_alerts.append(
                            f"[TRAILING STOP LOCK - {sym}] Harga mencapai {fmt_price(high_since_tp1)} "
                            f"(>=50% menuju TP2) — Stop Runner dinaikkan ke {fmt_price(trail_candidate)} (profit di atas TP1 terkunci)!"
                        )

            if live_price is not None and status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED"} and not pos.get("closed_at"):
                filled_tranches = set(pos.get("tranches_filled") or [])
                for idx, key in enumerate(("dca_tranche_1", "dca_tranche_2", "dca_tranche_3"), start=1):
                    if idx in filled_tranches:
                        continue
                    rng = pos.get(key)
                    if isinstance(rng, list) and len(rng) == 2:
                        lo, hi = float(rng[0]), float(rng[1])
                        if lo <= live_price <= hi:
                            pos_alerts.append(f"[PRICE ALERT - {sym}] Berada di zona DCA Tranche {idx} (${lo}–${hi})")
                        elif lo > 0 and (abs(live_price - hi) / hi <= 0.03 or abs(live_price - lo) / lo <= 0.03):
                            pos_alerts.append(f"[PRICE ALERT - {sym}] Mendekati (±3%) zona DCA Tranche {idx} (${lo}–${hi})")

            auto_time_stop = bool(cfg.get("auto_sell_time_stop_enabled", False))
            stagnation_days = int(cfg.get("stagnation_alert_days", 45))
            if (
                status in {"ACTIVE_DCA", "WAITING_DCA", "PAPER_TRACKED", "WATCHLIST_ONLY"}
                and not pos.get("tp1_partial_executed")
                and not pos.get("closed_at")
            ):
                if auto_time_stop and age_days >= max_hold_days:
                    if paper_wallet is not None and pos.get("sim_initialized") and float(pos.get("remaining_qty") or 0.0) > 0.0 and live_price is not None:
                        _execute_paper_exit(
                            today,
                            pos,
                            paper_wallet,
                            action="SELL_TIME_STOP",
                            exec_price=float(live_price),
                            new_status="TIME_STOP_EXIT",
                            runner_status="CLOSED_TIME_STOP",
                        )
                        paper_wallet["time_stop_exits_count"] = int(paper_wallet.get("time_stop_exits_count", 0)) + 1
                        status = "TIME_STOP_EXIT"
                        state_changed = True
                        pos_alerts.append(
                            f"[STATE TRANSITION - {sym}] TIME-STOP EXIT ({age_days}/{max_hold_days} hari) — Posisi ditutup di {fmt_price(live_price)} untuk rotasi modal!"
                        )
                    else:
                        pos_alerts.append(
                            f"[TIME-STOP ALERT - {sym}] Posisi melewati batas vertikal {age_days}/{max_hold_days} hari tanpa TP1 — Evaluasi rotasi modal!"
                        )
                elif paper_wallet is None and age_days >= max_hold_days:
                    pos_alerts.append(
                        f"[TIME-STOP ALERT - {sym}] Posisi melewati estimasi siklus {age_days}/{max_hold_days} hari tanpa TP1 — Evaluasi mandiri (Auto-Sell Time-Stop OFF)."
                    )
                elif age_days >= stagnation_days:
                    pos_alerts.append(
                        f"[TIME-STAGNATION INFO - {sym}] Posisi sudah {age_days} hari (>={stagnation_days}d) tanpa TP1 — Tetap HOLD (Time-Stop auto-sell OFF; exit hanya via SL/TP1/TP2/Trailing)."
                    )

        unlock_str = pos.get("next_unlock_date")
        if unlock_str:
            try:
                udate = date.fromisoformat(unlock_str)
                udays = (udate - today).days
                if 0 <= udays <= 7:
                    pos_alerts.append(
                        f"[UNLOCK ALERT - {sym}] H-{udays} menuju potensi unlock ({unlock_str}): {pos.get('next_unlock_note', '')}"
                    )
            except Exception:
                pass

        if live.get("bullish_divergence"):
            pos_alerts.append(f"[DIVERGENCE ALERT - {sym}] Terdeteksi Bullish 1D RSI Divergence pada candle tertutup!")

        rem_qty = float(pos.get("remaining_qty") or 0.0)
        cost_rem = float(pos.get("cost_basis_remaining_usd") or 0.0)
        invested_usd = float(pos.get("invested_usd") or 0.0)
        realized_pnl = float(pos.get("realized_pnl_usd") or 0.0)
        mark_px = live_price if live_price is not None else avg_entry
        unrealized_val = round(rem_qty * float(mark_px), 2) if (mark_px is not None and rem_qty > 0.0) else 0.0
        unrealized_pnl = round(unrealized_val - cost_rem, 2) if rem_qty > 0.0 else 0.0
        total_pnl = round(realized_pnl + unrealized_pnl, 2)
        total_pnl_pct = round((total_pnl / invested_usd) * 100.0, 2) if invested_usd > 0.0 else 0.0
        floating_pnl_pct = round((unrealized_pnl / cost_rem) * 100.0, 2) if cost_rem > 0.0 else 0.0

        radar_alerts.extend(pos_alerts)
        audited.append(
            {
                "id": pos.get("id"),
                "date_added": pos.get("date_added"),
                "strategy_sleeve": sleeve,
                "symbol": sym,
                "name": pos.get("name"),
                "mode": "VIRTUAL_SIM",
                "status": status,
                "runner_status": pos.get("runner_status", "OPEN"),
                "closed_at": pos.get("closed_at"),
                "cooldown_limit_days": cd_limit,
                "reference_spot_price": ref_price,
                "avg_entry_price": avg_entry,
                "live_price": round(live_price, 4) if live_price is not None else None,
                "closed_1d_close": round(closed_1d, 4) if closed_1d is not None else None,
                "return_vs_ref_pct": round(ret_vs_ref, 2) if ret_vs_ref is not None else None,
                "return_vs_blended_pct": round(ret_vs_blend, 2) if ret_vs_blend is not None else None,
                "cut_loss": pos.get("cut_loss"),
                "tp1": tp1,
                "tp2": tp2,
                "tp1_exit_pct": pos.get("tp1_exit_pct", 50.0),
                "sim_alloc_pct": pos.get("sim_alloc_pct"),
                "tranches_filled": pos.get("tranches_filled", []),
                "invested_usd": round(invested_usd, 2),
                "remaining_qty": rem_qty,
                "cost_basis_remaining_usd": round(cost_rem, 2),
                "unrealized_value_usd": unrealized_val,
                "realized_pnl_usd": round(realized_pnl, 2),
                "unrealized_pnl_usd": unrealized_pnl,
                "floating_pnl_pct": floating_pnl_pct,
                "total_pnl_usd": total_pnl,
                "total_pnl_pct": total_pnl_pct,
                "predicted_win_prob": pos.get("predicted_win_prob"),
                "max_hold_days": max_hold_days,
                "cooldown_active": is_cooldown,
                "days_since_added": age_days,
                "alerts": pos_alerts,
                "report_path": pos.get("report_path"),
            }
        )

    return audited, radar_alerts, cooldown_symbols, state_changed


def compute_portfolio_telemetry(audited_positions: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute win-rate, average return, drawdown, and Brier Score calibration."""
    total = len(audited_positions)
    active = sum(
        1
        for p in audited_positions
        if p["status"] in {"ACTIVE_DCA", "WAITING_DCA", "TP1_HIT", "PAPER_TRACKED"}
        and not p.get("closed_at")
    )
    tp_hits = sum(1 for p in audited_positions if p["status"] in {"TP1_HIT", "TP2_HIT"})
    stopped = sum(1 for p in audited_positions if p["status"] == "STOPPED_OUT")

    resolved_list = [p for p in audited_positions if p["status"] in {"TP1_HIT", "TP2_HIT", "STOPPED_OUT"}]
    win_rate = round((tp_hits / len(resolved_list)) * 100.0, 1) if resolved_list else None

    brier_score = None
    if resolved_list:
        sq_errs = []
        for p in resolved_list:
            pred = p.get("predicted_win_prob")
            prob_val = float(pred) if pred is not None else 0.60
            if prob_val > 1.0:
                prob_val /= 100.0
            outcome = 1.0 if p["status"] in {"TP1_HIT", "TP2_HIT"} else 0.0
            sq_errs.append((prob_val - outcome) ** 2)
        brier_score = round(statistics.mean(sq_errs), 4)

    rets_ref = [p["return_vs_ref_pct"] for p in audited_positions if p.get("return_vs_ref_pct") is not None]
    rets_blend = [p["return_vs_blended_pct"] for p in audited_positions if p.get("return_vs_blended_pct") is not None]
    avg_ref = round(statistics.mean(rets_ref), 2) if rets_ref else None
    avg_blend = round(statistics.mean(rets_blend), 2) if rets_blend else None
    max_dd = round(min(min(rets_ref), 0.0), 2) if rets_ref else None

    return {
        "total_count": total,
        "active_count": active,
        "tp_hit_count": tp_hits,
        "stopped_count": stopped,
        "win_rate_pct": win_rate,
        "brier_score": brier_score,
        "avg_return_vs_ref_pct": avg_ref,
        "avg_return_vs_blended_pct": avg_blend,
        "max_drawdown_pct": max_dd,
    }


def summarize_paper_wallet(
    today: date, wallet: dict[str, Any], audited_positions: list[dict[str, Any]]
) -> dict[str, Any]:
    """Compute mark-to-market virtual equity, ROI, profit factor, and equity curve drawdown."""
    init_bal = float(wallet.get("initial_balance_usd", 10000.0))
    cash = float(wallet.get("cash_balance_usd", init_bal))
    overflow = float(wallet.get("overflow_capital_deployed_usd", 0.0))
    realized_profit = float(wallet.get("realized_profit_usd", 0.0))
    realized_loss = float(wallet.get("realized_loss_usd", 0.0))
    net_realized = round(realized_profit - realized_loss, 2)

    invested_cost_basis = round(sum(float(p.get("cost_basis_remaining_usd") or 0.0) for p in audited_positions), 2)
    unrealized_value = round(sum(float(p.get("unrealized_value_usd") or 0.0) for p in audited_positions), 2)
    unrealized_pnl = round(unrealized_value - invested_cost_basis, 2)

    total_equity = round(cash + unrealized_value - overflow, 2)
    total_roi_pct = round(((total_equity - init_bal) / init_bal) * 100.0, 2) if init_bal > 0.0 else 0.0
    profit_factor = round(realized_profit / realized_loss, 2) if realized_loss > 0.0 else None

    today_iso = today.isoformat()
    curve = list(wallet.get("equity_curve") or [])
    snap = {"date": today_iso, "equity_usd": total_equity, "roi_pct": total_roi_pct}
    if curve and curve[-1].get("date") == today_iso:
        curve[-1] = snap
    else:
        curve.append(snap)
    wallet["equity_curve"] = curve

    peak = init_bal
    max_eq_dd_pct = 0.0
    for pt in curve:
        eq = float(pt.get("equity_usd", init_bal))
        if eq > peak:
            peak = eq
        if peak > 0.0:
            dd = ((eq - peak) / peak) * 100.0
            if dd < max_eq_dd_pct:
                max_eq_dd_pct = dd

    total_fees_paid = round(float(wallet.get("total_fees_paid_usd", 0.0)), 2)
    total_slippage_usd = round(float(wallet.get("total_slippage_usd", 0.0)), 2)
    deducted = bool(wallet.get("deduct_fees_from_cash", False))
    fee_adj = 0.0 if deducted else total_fees_paid
    net_after_fees_pnl = round(net_realized - total_fees_paid, 2)
    net_after_fees_equity = round(total_equity - fee_adj, 2)
    net_after_fees_roi_pct = round(((net_after_fees_equity - init_bal) / init_bal) * 100.0, 2) if init_bal > 0.0 else 0.0

    # Daily & cycle mark-to-market equity delta (down to exact cent)
    prev_day_gross_eq = init_bal
    for pt in reversed(curve):
        if str(pt.get("date") or "") < today_iso:
            prev_day_gross_eq = float(pt.get("equity_usd", init_bal))
            break
    prev_day_net_eq = round(prev_day_gross_eq - fee_adj, 2) if prev_day_gross_eq != init_bal else init_bal
    daily_pnl_delta_usd = round(net_after_fees_equity - prev_day_net_eq, 2)
    daily_pnl_delta_pct = round((daily_pnl_delta_usd / prev_day_net_eq) * 100.0, 2) if prev_day_net_eq > 0.0 else 0.0

    prev_notif_raw = wallet.get("last_notified_net_equity_usd")
    prev_check_net_eq = float(prev_notif_raw) if prev_notif_raw is not None else prev_day_net_eq
    cycle_pnl_delta_usd = round(net_after_fees_equity - prev_check_net_eq, 2)
    cycle_pnl_delta_pct = round((cycle_pnl_delta_usd / prev_check_net_eq) * 100.0, 2) if prev_check_net_eq > 0.0 else 0.0

    wallet["last_updated"] = today_iso
    return {
        "initial_balance_usd": round(init_bal, 2),
        "cash_balance_usd": round(cash, 2),
        "overflow_capital_deployed_usd": round(overflow, 2),
        "invested_cost_basis_usd": invested_cost_basis,
        "unrealized_value_usd": unrealized_value,
        "unrealized_pnl_usd": unrealized_pnl,
        "realized_profit_usd": round(realized_profit, 2),
        "realized_loss_usd": round(realized_loss, 2),
        "net_realized_pnl_usd": net_realized,
        "total_fees_paid_usd": total_fees_paid,
        "total_slippage_usd": total_slippage_usd,
        "net_after_fees_pnl_usd": net_after_fees_pnl,
        "total_equity_usd": total_equity,
        "total_roi_pct": total_roi_pct,
        "net_after_fees_equity_usd": net_after_fees_equity,
        "net_after_fees_roi_pct": net_after_fees_roi_pct,
        "daily_pnl_delta_usd": daily_pnl_delta_usd,
        "daily_pnl_delta_pct": daily_pnl_delta_pct,
        "cycle_pnl_delta_usd": cycle_pnl_delta_usd,
        "cycle_pnl_delta_pct": cycle_pnl_delta_pct,
        "profit_factor": profit_factor,
        "equity_max_drawdown_pct": round(max_eq_dd_pct, 2),
        "tp1_partial_hits_count": int(wallet.get("tp1_partial_hits_count", 0)),
        "tp2_full_hits_count": int(wallet.get("tp2_full_hits_count", 0)),
        "trailing_profit_exits_count": int(wallet.get("trailing_profit_exits_count", 0)),
        "breakeven_exits_count": int(wallet.get("breakeven_exits_count", 0)),
        "stopped_out_count": int(wallet.get("stopped_out_count", 0)),
        "time_stop_exits_count": int(wallet.get("time_stop_exits_count", 0)),
        "total_trades_logged": len(wallet.get("trade_history", [])),
    }


def fmt_usd(val: float | None) -> str:
    """Format large USD numbers compactly."""
    if val is None or val == 0:
        return "N/A"
    sign = "-" if val < 0 else ""
    aval = abs(val)
    if aval >= 1e9:
        return f"{sign}${aval / 1e9:.2f}B"
    if aval >= 1e6:
        return f"{sign}${aval / 1e6:.2f}M"
    if aval >= 1e3:
        return f"{sign}${aval / 1e3:.1f}K"
    return f"{sign}${aval:.2f}"


def fmt_price(val: float | None) -> str:
    """Format token prices cleanly across price magnitudes."""
    if val is None:
        return "N/A"
    if val >= 1000:
        return f"${val:,.0f}"
    if val >= 10:
        return f"${val:,.2f}"
    if val >= 1:
        return f"${val:,.3f}"
    return f"${val:,.4f}"


def _progress_bar(ratio_pct: float, width: int = 10) -> str:
    """Render compact ASCII/Unicode bar for Markdown dashboards."""
    clamped = max(0.0, min(100.0, float(ratio_pct)))
    filled = int(round((clamped / 100.0) * width))
    return f"`{'█' * filled}{'░' * (width - filled)}` {clamped:.1f}%"


def _fmt_sector_badges(counts: dict[str, int], max_cap: int) -> str:
    """Format sector allocation dictionary cleanly for Markdown UI."""
    if not counts:
        return "Belum ada posisi aktif (`0`)"
    parts: list[str] = []
    for sec, cnt in sorted(counts.items()):
        tag = "Penuh" if cnt >= max_cap else "Aman"
        parts.append(f"`{sec}` **{cnt}/{max_cap}** ({tag})")
    return " • ".join(parts)


def _count_nonempty_lines(path: Path) -> int:
    """Count non-empty lines in a text/JSONL file safely."""
    if not path.exists():
        return 0
    try:
        return sum(1 for raw in path.read_text(encoding="utf-8").splitlines() if raw.strip())
    except Exception:
        return 0


def audit_universe_drift(
    top100: list[dict[str, Any]],
    universe: list[dict[str, Any]] | None = None,
    top_candidates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compare non-benchmark UNIVERSE assets against CoinGecko Top-100 ranks and replacement candidates."""
    univ = UNIVERSE if universe is None else universe
    by_sym: dict[str, dict[str, Any]] = {}
    by_id: dict[str, dict[str, Any]] = {}
    for row in top100 or []:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("symbol") or "").upper()
        cid = str(row.get("id") or row.get("coingecko_id") or "").lower()
        if sym and sym not in by_sym:
            by_sym[sym] = row
        if cid:
            by_id[cid] = row

    dropped_from_top100: list[dict[str, Any]] = []
    weak_rank_warning: list[dict[str, Any]] = []
    for u in univ:
        if u.get("benchmark"):
            continue
        sym = str(u.get("symbol") or "").upper()
        cid = str(u.get("coingecko_id") or "").lower()
        match = by_id.get(cid) or by_sym.get(sym)
        rank = match.get("market_cap_rank") if isinstance(match, dict) else None
        if match is None or rank is None or int(rank) > 100:
            dropped_from_top100.append(
                {
                    "symbol": sym,
                    "name": u.get("name", sym),
                    "coingecko_id": u.get("coingecko_id", ""),
                    "status": "OUTSIDE_TOP_100",
                    "market_cap_rank": int(rank) if rank is not None else None,
                }
            )
        elif 85 <= int(rank) <= 100:
            weak_rank_warning.append(
                {
                    "symbol": sym,
                    "name": u.get("name", sym),
                    "market_cap_rank": int(rank),
                }
            )

    replacements = [
        {
            "symbol": c.get("symbol"),
            "name": c.get("name"),
            "market_cap_rank": c.get("market_cap_rank"),
            "discovery_score": c.get("discovery_score"),
            "bt_expectancy_pct": c.get("bt_expectancy_pct"),
            "bt_pvalue": c.get("bt_pvalue"),
        }
        for c in (top_candidates or [])
        if float(c.get("discovery_score") or 0.0) >= 70.0
    ][:5]

    return {
        "dropped_from_top100": dropped_from_top100,
        "weak_rank_warning": weak_rank_warning,
        "replacement_candidates": replacements,
    }


def needs_bootstrap_discovery(
    today: date,
    watchlist: dict[str, Any],
    config: dict[str, Any],
    universe: list[dict[str, Any]] | None = None,
    history_path: Path | None = None,
    journal_path: Path | None = None,
    discovery_path: Path | None = None,
    force: bool = False,
) -> tuple[bool, str]:
    """Determine whether Monthly Discovery Radar must run (empty universe, 0-reset, missing baseline, or monthly day)."""
    univ = UNIVERSE if universe is None else universe
    h_path = history_path or SCANS_HISTORY_PATH
    j_path = journal_path or TRADE_JOURNAL_PATH
    d_path = discovery_path or DISCOVERY_LATEST_PATH

    if force:
        return True, "Dipicu manual melalui --trigger-discovery"

    tradable_count = sum(1 for u in univ if not u.get("benchmark"))
    if len(univ) == 0 or tradable_count == 0:
        return (
            True,
            f"UNIVERSE kosong/hanya benchmark ({len(univ)} total, {tradable_count} non-benchmark) — perlu screening Top-100 & kurasi Syariah Stage-2",
        )

    pos_cnt = len(watchlist.get("positions") or [])
    hist_cnt = _count_nonempty_lines(h_path)
    jrn_cnt = _count_nonempty_lines(j_path)
    if pos_cnt == 0 and hist_cnt == 0 and jrn_cnt == 0:
        if d_path.exists():
            existing_disc = load_json(d_path, {})
            gen_at = str(existing_disc.get("generated_at") or "")
            if gen_at[:10] == today.isoformat() and int(existing_disc.get("evaluated_count") or 0) > 0:
                return False, ""
        return (
            True,
            "Reset total dari 0 terdeteksi (watchlist, scans_history, dan trade_journal kosong)",
        )

    if not d_path.exists():
        return True, "discovery_latest.json belum tersedia — membangun baseline kandidat Top-100"

    sched_day = int(config.get("run_monthly_discovery_on_day", 1))
    if today.day >= sched_day:
        existing_disc = load_json(d_path, {})
        gen_at = str(existing_disc.get("generated_at") or "")
        if gen_at[:7] != today.strftime("%Y-%m"):
            return True, f"Jadwal screening bulanan rutin ({today.strftime('%Y-%m')}, auto catch-up >= tgl {sched_day})"

    return False, ""


def maybe_run_bootstrap_discovery(
    today: date,
    watchlist: dict[str, Any],
    config: dict[str, Any],
    dry_run: bool = False,
    auto_discovery_override: bool | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Run discover_candidates.py automatically when bootstrap/reset/monthly discovery condition holds."""
    enabled = True if auto_discovery_override is None else bool(auto_discovery_override)
    needed, reason = needs_bootstrap_discovery(today, watchlist, config, force=force)
    if not needed:
        return {"triggered": False, "status": "NOT_NEEDED", "reason": "", "evaluated_count": 0, "top_candidates": []}
    if not enabled:
        return {"triggered": False, "status": "DISABLED_BY_FLAG", "reason": reason, "evaluated_count": 0, "top_candidates": []}
    if dry_run and not force:
        return {"triggered": False, "status": "SKIPPED_DRY_RUN", "reason": reason, "evaluated_count": 0, "top_candidates": []}

    script_path = BASE_DIR / "discover_candidates.py"
    if not script_path.exists():
        return {"triggered": True, "status": "SCRIPT_MISSING", "reason": reason, "evaluated_count": 0, "top_candidates": []}

    try:
        proc = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        disc_data = load_json(DISCOVERY_LATEST_PATH, {})
        top_cands = [
            {
                "symbol": c.get("symbol"),
                "name": c.get("name"),
                "rank": c.get("market_cap_rank"),
                "price": c.get("price"),
                "score": c.get("discovery_score"),
                "bt_signals": c.get("bt_signals"),
                "bt_expectancy_pct": c.get("bt_expectancy_pct"),
                "bt_pvalue": c.get("bt_pvalue"),
            }
            for c in (disc_data.get("top_candidates") or [])[:5]
        ]
        status_tag = "OK" if proc.returncode == 0 else f"EXIT_{proc.returncode}"
        err_snip = (proc.stderr or "").strip()[:240]
        return {
            "triggered": True,
            "status": status_tag,
            "reason": reason,
            "evaluated_count": int(disc_data.get("evaluated_count") or 0),
            "excluded_count": int(disc_data.get("excluded_count") or 0),
            "top_candidates": top_cands,
            "universe_drift": disc_data.get("universe_drift") or {},
            "universe_update": disc_data.get("universe_update") or {},
            "error": err_snip if proc.returncode != 0 else "",
        }
    except Exception as exc:
        return {
            "triggered": True,
            "status": "ERROR",
            "reason": reason,
            "evaluated_count": 0,
            "top_candidates": [],
            "error": str(exc)[:240],
        }


def build_decision_audit(
    assets: list[dict[str, Any]],
    non_cooldown: list[dict[str, Any]],
    qualified_candidates: list[dict[str, Any]],
    top3: list[dict[str, Any]],
    cooldown_symbols: set[str],
    macro_status: dict[str, Any],
    portfolio_heat: dict[str, Any],
    ic_audit: dict[str, Any],
    stand_aside_info: dict[str, Any],
    discovery_status: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build deterministic step-by-step Decision Pipeline audit across all quant, tech & statistical gates."""
    reject_counts: dict[str, int] = {}
    for a in non_cooldown:
        if not a.get("trade_eligible"):
            for r in a.get("eligibility_reject_reasons") or ["Tidak lolos gate"]:
                if r.startswith("Posterior Win Prob"):
                    key = "Posterior Win Prob < 55%"
                elif r.startswith("Overbought"):
                    key = "Overbought (RSI >= 62)"
                elif r.startswith("Harga di atas fair value"):
                    key = "Overvalued (Z >= +1.2)"
                elif r.startswith("Konsensus lemah"):
                    key = "Konsensus lemah (< 2/4)"
                elif "Quarter-Kelly" in r:
                    key = "Quarter-Kelly / Heat 0%"
                else:
                    key = r.split(" (")[0].strip()
                reject_counts[key] = reject_counts.get(key, 0) + 1

    tradable = [a for a in assets if a.get("price") is not None]
    preview_pool = [a for a in non_cooldown if not a.get("benchmark")] or tradable
    macro_blocked = bool(
        macro_status.get("macro_blackout")
        or macro_status.get("market_overheated")
        or macro_status.get("btc_risk_off")
    )
    return {
        "universe_total": len(UNIVERSE),
        "analyzed_total": len(tradable),
        "cooldown_count": len(cooldown_symbols),
        "non_cooldown_count": len(non_cooldown),
        "macro_gate": {
            "status": "BLOCKED" if macro_blocked else "PASS",
            "regime": macro_status.get("regime"),
            "notes": macro_status.get("btc_notes", []),
            "turbulence_index": portfolio_heat.get("turbulence_index"),
            "turbulence_percentile": portfolio_heat.get("turbulence_percentile"),
            "turbulence_shock": bool(portfolio_heat.get("turbulence_shock")),
            "circuit_breaker_active": bool(portfolio_heat.get("circuit_breaker_active")),
            "systemic_r2": portfolio_heat.get("systemic_absorption_r2"),
        },
        "signal_counts": {
            "wyckoff_sfp": sum(1 for a in tradable if a.get("wyckoff_sfp_bullish")),
            "ttm_squeeze_fire": sum(1 for a in tradable if a.get("ttm_squeeze_fired_bull")),
            "rsi_bull_div": sum(1 for a in tradable if a.get("bullish_divergence")),
            "cvd_absorption": sum(1 for a in tradable if a.get("cvd_absorption")),
            "poc_cap_reclaim": sum(1 for a in tradable if a.get("poc_accumulation_shift") and a.get("avwap_cap_reclaimed")),
            "ff3_pure_alpha": sum(1 for a in tradable if a.get("ff3_pure_alpha_positive")),
            "bt_stat_significant": sum(1 for a in tradable if a.get("bt_stat_significant")),
            "dsr_ge_75": sum(1 for a in tradable if (a.get("bt_dsr_prob") or 0.0) >= 0.75),
            "coint_stationary": sum(1 for a in tradable if a.get("coint_stationary")),
            "consensus_ge_2": sum(1 for a in tradable if (a.get("consensus_count") or 0) >= 2),
            "posterior_ge_55": sum(1 for a in tradable if (a.get("posterior_win_prob_pct") or 0.0) >= 55.0),
        },
        "ic_audit": {
            "status": ic_audit.get("status"),
            "snapshots_evaluated": ic_audit.get("snapshots_evaluated"),
            "min_required_snapshots": ic_audit.get("min_required_snapshots"),
            "mean_total_rank_ic": ic_audit.get("mean_total_rank_ic"),
            "pillar_weights": ic_audit.get("pillar_weights"),
        },
        "eligibility_funnel": {
            "qualified_count": len(qualified_candidates),
            "final_top3_count": len(top3),
            "reject_reasons_breakdown": reject_counts,
        },
        "verdict": "NO_TRADE / STAY_IN_CASH" if stand_aside_info.get("active") else "QUALIFIED_SPOT_CANDIDATES",
        "verdict_reason": stand_aside_info.get("reason", ""),
        "top_preview_symbols": [a["symbol"] for a in preview_pool[:3]],
        "bootstrap_discovery": discovery_status or {"triggered": False},
    }


def _build_quant_details_lines(items: list[dict[str, Any]], summary_label: str) -> list[str]:
    """Build collapsible deep technical, quant & statistical Markdown table for candidate assets."""
    out: list[str] = [
        "",
        "<details>",
        f"<summary>{summary_label}</summary>",
        "",
        "| Rank | Aset | Skor / Conviction / HRP | Teknikal, Kalman, 1W & Vol Cone | POC / CMF / Amihud / CLV | Backtest 1500D (45D) & Regime EV | p (Block) / FDR-q / Stable | FF3 / CS-Alpha / FlushRes / P/F | TailRisk, Bayes & Conformal | 4H BOS / OB / VPIN / Disp / Dev / TVL |",
        "| :---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |",
    ]
    def _opt(val: Any, suffix: str = "", prefix: str = "") -> str:
        return f"{prefix}{val}{suffix}" if val is not None else "N/A"

    for idx, c in enumerate(items, start=1):
        q_val = c.get("bt_fdr_pvalue") if c.get("bt_fdr_pvalue") is not None else c.get("bt_pvalue")
        sc_tot = (c.get("scores") or {}).get("total")
        conv_idx = c.get("conviction_index")
        hrp_w = c.get("hrp_weight_pct")
        hrp_str = f"HRP `{hrp_w}%`" if hrp_w is not None else "HRP `-`"
        sfp_tag = "SFP✅" if c.get("wyckoff_sfp_bullish") else "SFP-"
        vc_reg = c.get("vol_cone_regime", "UNAVAILABLE")
        k_reg = c.get("kalman_regime", "N/A")
        w_st = c.get("weekly_trend_state", "N/A")
        tech_str = (
            f"RSI `{_opt(c.get('rsi_1d_closed'))}` • Z `{_opt(c.get('zscore_50d'))}` • H `{_opt(c.get('hurst_100d'))}`<br>"
            f"`{sfp_tag}` • Sqz `{c.get('ttm_squeeze_state', 'NEUTRAL')}` • ER `{_opt(c.get('kaufman_er_14'))}`<br>"
            f"Kalman `{_opt(c.get('kalman_slope_pct'), '%/d')}` (`{k_reg}`) • `1W` `{w_st}` (R:R `{_opt(c.get('struct_rr_ratio'), 'x')}`)<br>"
            f"VolCone: 30D `{_opt(c.get('rv_30d_pct'), '%')}` (`{_opt(c.get('vol_14d_percentile'), '%', 'P')}`, `{vc_reg}`) • GK ISR `{_opt(c.get('intraday_stress_ratio'))}`"
        )
        poc_str = (
            f"POC `{_opt(c.get('poc_migration_pct'), '%')}` (`{c.get('poc_accumulation_shift')}`)<br>"
            f"CapAVWAP `{c.get('avwap_cap_reclaimed')}` • CMF20 `{_opt(c.get('cmf_20d'))}`<br>"
            f"Amihud30 `{_opt(c.get('amihud_illiq_30d'))}` • CLV `{_opt(c.get('clv_1d'))}` (Exh `{c.get('seller_exhaustion_reclaim')}`)<br>"
            f"AR-CHL `{_opt(c.get('ar_spread_21d_bps'), ' bps')}` • CGW `{_opt(c.get('cgw_vol_reversal'))}` (rVol3 `{_opt(c.get('cgw_rvol_3d'), 'x')}`)"
        )
        bt_str = (
            f"`{_opt(c.get('bt_signals'))}` sigs, EV `{_opt(c.get('bt_expectancy_pct'), '%')}` "
            f"(B `{_opt(c.get('bt_bull_ev_pct'), '%')}` / S `{_opt(c.get('bt_bear_ev_pct'), '%')}` • RegEV `{_opt(c.get('bt_regime_ev_pct'), '%')}`)<br>"
            f"Sharpe `{_opt(c.get('bt_trade_sharpe'))}` • DSR `{_opt(c.get('bt_dsr_prob'))}` • Hold `{_opt(c.get('bt_avg_hold_days'), 'd')}`"
        )
        val_t = c.get("fundamental_value_tier", "NO_FEE_DATA")
        ff3_str = (
            f"FF3 `{_opt(c.get('ff3_alpha_annual_pct'), '%/yr')}` (R² `{_opt(c.get('ff3_r2'))}`) • CS-Z `{_opt(c.get('cs_orthogonal_alpha'))}`<br>"
            f"FlushRes `{_opt(c.get('flush_resilience_pct'), '%')}` (`{_opt(c.get('flush_win_days_5'), '/5d')}`) • Peer Z `{_opt(c.get('peer_spread_zscore'))}` • HL `{_opt(c.get('ou_half_life_days'), 'd')}`<br>"
            f"P/F `{_opt(c.get('pf_ratio'), 'x')}` • Yield `{_opt(c.get('fee_yield_pct'), '%')}` (`{val_t}`)"
        )
        conf_tp1 = fmt_price(c.get("conformal_tp1_price")) if c.get("conformal_tp1_price") is not None else "N/A"
        conf_sl = fmt_price(c.get("conformal_sl_price")) if c.get("conformal_sl_price") is not None else "N/A"
        b_bkt = c.get("bayes_independent_buckets")
        tail_str = (
            f"Win `{_opt(c.get('posterior_win_prob_pct'), '%')}` (Bkt `{_opt(b_bkt, '/4')}`) • CVaR `{_opt(c.get('mc_cvar_95_pct'), '%')}`<br>"
            f"Q-Kelly `{_opt(c.get('kelly_quarter_pct'), '%')}` • TailCorr `{_opt(c.get('max_tail_corr_with_active'))}`<br>"
            f"Conf TP1 `{conf_tp1}` • SL `{conf_sl}`"
        )
        e4h = c.get("entry_4h") or {}
        ob = c.get("orderbook") or {}
        gh = c.get("github") or {}
        tvl_t = c.get("tvl_trend") or {}
        vpin = c.get("vpin") or {}
        disp = c.get("cross_exchange") or {}
        bid_d = ob.get("bid_depth_2pct_usd")
        bid_str = fmt_usd(bid_d) if bid_d is not None else "N/A"
        micro_str = (
            f"4H: `{e4h.get('entry_4h_status', 'N/A')}` (RSI `{_opt(e4h.get('rsi_4h'))}`, BOS `{e4h.get('bos_4h_bull')}`, TB `{_opt(e4h.get('taker_buy_4h_pct'), '%')}`)<br>"
            f"OB: `{_opt(ob.get('spread_bps'))}` bps • Bid `{bid_str}` • OBI `{_opt(ob.get('obi_decayed'))}` (`{ob.get('obi_status', 'N/A')}`)<br>"
            f"VPIN: `{_opt(vpin.get('vpin_score'))}` (Sell `{_opt(vpin.get('vpin_sell_toxicity'))}`, `{vpin.get('vpin_status', 'N/A')}`) • Disp `{_opt(disp.get('dispersion_bps'))}` bps<br>"
            f"Dev: `{gh.get('dev_status', 'N/A')}` (`{_opt(gh.get('commits_14d_sampled'), 'c')}`) • TVL Δ `{_opt(tvl_t.get('organic_tvl_delta_30d_pct'), '%')}`"
        )
        out.append(
            f"| #{idx} | **{c['symbol']}** | **{sc_tot}/100** (Conv `{conv_idx}`)<br>`{c.get('confidence_tier')}`<br>{hrp_str} | {tech_str} | "
            f"{poc_str} | {bt_str} | `{c.get('bt_pvalue')}` / `{q_val}` / `{c.get('bt_regime_stable')}` | "
            f"{ff3_str} | {tail_str} | {micro_str} |"
        )
    out.extend(["", "</details>"])
    return out


def write_dashboard(
    now_str: str,
    fng: dict[str, Any],
    macro_status: dict[str, Any],
    btc: dict[str, Any] | None,
    eth: dict[str, Any] | None,
    audited_positions: list[dict[str, Any]],
    telemetry: dict[str, Any],
    portfolio_heat: dict[str, Any],
    radar_alerts: list[str],
    top3: list[dict[str, Any]],
    warnings: list[str],
    paper_summary: dict[str, Any] | None = None,
    stand_aside_info: dict[str, Any] | None = None,
    calibration_info: dict[str, Any] | None = None,
    ic_audit: dict[str, Any] | None = None,
    decision_audit: dict[str, Any] | None = None,
    ranked_pool: list[dict[str, Any]] | None = None,
    discovery_status: dict[str, Any] | None = None,
    portfolio_bt_summary: dict[str, Any] | None = None,
    trend_top3: list[dict[str, Any]] | None = None,
) -> None:
    """Generate rich, beginner-friendly Quant Science DASHBOARD.md atomically."""
    regime = macro_status.get("regime", "UNKNOWN")
    is_stand_aside = bool(stand_aside_info and stand_aside_info.get("active"))
    if regime in {"MACRO_EVENT_BLACKOUT", "OVERHEATED_BULL_PEAK", "EXTREME_RISK_OFF"} or is_stand_aside:
        alert_type = "WARNING" if regime != "EXTREME_RISK_OFF" else "CAUTION"
        status_badge = "🔴 TAHAN KAS (STAND ASIDE)"
    elif regime == "CAUTIOUS_MACRO_WATCH":
        alert_type = "IMPORTANT"
        status_badge = "🟡 WASPADA MAKRO (DCA BERTAHAP)"
    else:
        alert_type = "TIP"
        status_badge = "🟢 SIAP PANTAU & DCA SPOT"

    lines: list[str] = [
        f"# 📊 Daily Crypto Spot Analyst — Quant Science v{SCANNER_VERSION}",
        "",
        f"**Update Terakhir:** `{now_str}` &nbsp;|&nbsp; **Status Hari Ini:** {status_badge}",
        "",
        f"> [!{alert_type}]",
        f"> **Mode Pasar `{regime}`:** {macro_status.get('verdict_rule', '')}",
        "",
    ]

    # 1. Market Pulse Table
    fng_val = fng.get("value")
    fng_cls = fng.get("classification", "N/A")
    fng_delta = fng.get("delta_1d", 0)
    btc_dom = f"{macro_status.get('btc_dominance_pct')}%" if macro_status.get("btc_dominance_pct") is not None else "N/A"
    stable_dom = f"{macro_status.get('stable_dominance_pct')}%" if macro_status.get("stable_dominance_pct") is not None else "N/A"
    fund_pct = f"{macro_status.get('btc_funding_rate_pct')}%" if macro_status.get("btc_funding_rate_pct") is not None else "N/A"
    crowding = macro_status.get("derivatives_crowding", "UNAVAILABLE")

    upcoming = macro_status.get("upcoming_events") or []
    next_ev_str = (
        f"**H-{upcoming[0]['days_until']}** ({upcoming[0]['date']}) — {upcoming[0]['name']}"
        if upcoming
        else "Tidak ada jadwal dekat (<21 hari — perlu refresh)"
    )

    lines.extend([
        "## 🌐 Kondisi Pasar & Kompas Makro",
        "",
        "| Indikator | Nilai Saat Ini | Catatan Singkat |",
        "| :--- | :--- | :--- |",
        f"| **Fear & Greed Index** | **{fng_val} ({fng_cls})** (`{fng_delta:+d}` 1d) | Sentimen pasar kripto global |",
    ])
    if btc:
        lines.append(
            f"| **Bitcoin (BTC)** | **{fmt_price(btc.get('price'))}** | 1D RSI `{btc.get('rsi_1d_closed')}` • Z-Score `{btc.get('zscore_50d')}` • ADX `{btc.get('adx_14')}` |"
        )
    if eth:
        lines.append(
            f"| **Ethereum (ETH)** | **{fmt_price(eth.get('price'))}** | 1D RSI `{eth.get('rsi_1d_closed')}` • Z-Score `{eth.get('zscore_50d')}` |"
        )
    hmm_r = macro_status.get("hmm_regime") or portfolio_heat.get("hmm_regime") or {}
    hmm_p = hmm_r.get("hmm_stress_prob_pct")
    hmm_st = hmm_r.get("hmm_regime_label", "UNAVAILABLE")
    hmm_mult = hmm_r.get("hmm_alloc_multiplier", 1.0)
    hmm_badge = (
        f"🔴 `{hmm_st}` (P(Stress) `{hmm_p}%`, mult `{hmm_mult}x`)"
        if hmm_p is not None and float(hmm_p) >= 55.0
        else (f"🟢 `{hmm_st}` (P(Stress) `{hmm_p}%`, mult `{hmm_mult}x`)" if hmm_p is not None else "Standby")
    )

    sc_bn = macro_status.get("stablecoin_supply_bn")
    sc_7d = macro_status.get("stablecoin_supply_7d_delta_pct")
    sc_30d = macro_status.get("stablecoin_supply_30d_delta_pct")
    sc_reg = macro_status.get("stablecoin_flow_regime", "UNAVAILABLE")
    sc_flow_str = (
        f"`${sc_bn}B` (7D `{sc_7d:+.2f}%` • 30D `{sc_30d:+.2f}%` • `{sc_reg}`)"
        if sc_bn is not None and sc_7d is not None and sc_30d is not None
        else "N/A"
    )
    b_reg = macro_status.get("breadth_regime", "UNAVAILABLE")
    b_ema = macro_status.get("breadth_above_ema50_pct", 0.0)
    b_knf = macro_status.get("breadth_falling_knife_pct", 0.0)
    b_rec = macro_status.get("breadth_reclaim_pct", 0.0)
    b_str = f"`{b_reg}` (EMA50 `{b_ema}%` • Knife `{b_knf}%` • Reclaim `{b_rec}%`)"
    lines.extend([
        f"| **Dominasi & Likuiditas** | BTC.D `{btc_dom}` • Stablecoin.D `{stable_dom}` | Kompas rotasi modal BTC vs Altcoin |",
        f"| **Arus Fiat Stablecoin (Nominal)** | {sc_flow_str} | Mint vs Burn riil `USDT+USDC` lintas-chain (bebas bias harga BTC) |",
        f"| **Market Breadth (25 Altcoin)** | {b_str} | Partisipasi tren vs rasio *Falling Knife* & *Seller-Exhaustion Reclaim* |",
        f"| **Regime HMM (BTC 2-State)** | {hmm_badge} | Hidden Markov 2-state transmisi tenang vs stres volatilitas |",
        f"| **Sentimen Leverage (Info)** | Funding `{fund_pct}` (`{crowding}`) | Termometer crowding saja (trading tetap 100% Spot Halal) |",
        f"| **Event Makro Terdekat** | {next_ev_str} | Blackout otomatis aktif pada H-2 |",
    ])

    # 2. Virtual $10,000 Paper Wallet & Risk Guards
    lines.extend([
        "",
        "## 💼 Simulasi Portofolio Virtual `$10,000` & Sabuk Pengaman Risiko",
        "",
    ])

    if paper_summary:
        init_b = float(paper_summary.get("initial_balance_usd", 10000.0))
        cash_b = float(paper_summary.get("cash_balance_usd", init_b))
        cash_pct = (cash_b / init_b * 100.0) if init_b > 0 else 100.0
        eq_gross = float(paper_summary.get("total_equity_usd", init_b))
        roi_gross = float(paper_summary.get("total_roi_pct", 0.0))
        eq_net = float(paper_summary.get("net_after_fees_equity_usd", eq_gross))
        roi_net = float(paper_summary.get("net_after_fees_roi_pct", roi_gross))
        roi_icon = "🟢" if roi_net >= 0.0 else "🔴"
        pf_val = f"{paper_summary['profit_factor']:.2f}" if paper_summary.get("profit_factor") is not None else "Pending"
        ovf_val = float(paper_summary.get("overflow_capital_deployed_usd", 0.0))
        ovf_str = f" • Overflow `${ovf_val:,.2f}`" if ovf_val > 0.0 else ""

        lines.extend([
            "| Metrik Simulasi Virtual (`$10,000`) | Nilai | Keterangan |",
            "| :--- | :--- | :--- |",
            f"| **Total Ekuitas (Gross / Net)** | {roi_icon} **`${eq_gross:,.2f}` (`{roi_gross:+.2f}%`)** | Setelah biaya fee: **`${eq_net:,.2f}` (`{roi_net:+.2f}%`)** |",
            f"| **Sisa Kas Menganggur** | **`${cash_b:,.2f}`** | {_progress_bar(cash_pct)}{ovf_str} |",
            f"| **Modal Aktif di Koin** | Cost `${paper_summary['invested_cost_basis_usd']:,.2f}` → Nilai `${paper_summary['unrealized_value_usd']:,.2f}` | Unrealized PnL `${paper_summary['unrealized_pnl_usd']:+,.2f}` • Fee tercatat `${paper_summary.get('total_fees_paid_usd', 0.0):,.2f}` |",
            f"| **Profit / Loss Terealisasi** | **`${paper_summary['net_realized_pnl_usd']:+,.2f}`** (`+${paper_summary['realized_profit_usd']:,.2f}` / `-${paper_summary['realized_loss_usd']:,.2f}`) | Net After-Fee `${paper_summary.get('net_after_fees_pnl_usd', paper_summary['net_realized_pnl_usd']):+,.2f}` • Profit Factor `{pf_val}` • MaxDD `{paper_summary['equity_max_drawdown_pct']:.2f}%` |",
            f"| **Riwayat Exit Algoritmik** | `{paper_summary['total_trades_logged']}` eksekusi tercatat | TP1 Parsial `{paper_summary['tp1_partial_hits_count']}` • Trailing `{paper_summary.get('trailing_profit_exits_count', 0)}` • TP2 `{paper_summary['tp2_full_hits_count']}` • Breakeven `{paper_summary['breakeven_exits_count']}` • SL `{paper_summary['stopped_out_count']}` • Time-Stop `{paper_summary['time_stop_exits_count']}` |",
            "",
        ])

    wr = f"{telemetry['win_rate_pct']}%" if telemetry["win_rate_pct"] is not None else "Pending"
    bs = f"{telemetry['brier_score']}" if telemetry["brier_score"] is not None else "Pending"
    heat_used = float(portfolio_heat.get("current_heat_pct", 0.0))
    heat_max = float(portfolio_heat.get("max_heat_pct", 10.0))
    heat_pct_bar = (heat_used / heat_max * 100.0) if heat_max > 0 else 0.0
    cb_flag = "🔴 AKTIF (Alokasi 50%)" if portfolio_heat.get("circuit_breaker_active") else "🟢 Normal"
    cal_str = (
        f"`{calibration_info.get('status')}` (Shift `{calibration_info.get('calibration_shift_pct', 0.0):+.2f}%`)"
        if calibration_info
        else "Standby"
    )
    max_sec = int(portfolio_heat.get("max_per_sector", 2))

    turb_idx = portfolio_heat.get("turbulence_index")
    turb_pct = portfolio_heat.get("turbulence_percentile")
    turb_badge = "🚨 SHOCK (Alloc 70%)" if portfolio_heat.get("turbulence_shock") else "🟢 Normal"
    turb_str = f"{turb_badge} `D²={turb_idx}` (`P{turb_pct}%`)" if turb_idx is not None else "Standby"
    ar_val = portfolio_heat.get("absorption_ratio")
    ar_z_v = portfolio_heat.get("absorption_ratio_zscore")
    ar_badge = "🚨 FRAGILE (Alloc 65%)" if portfolio_heat.get("absorption_fragility_alert") else "🟢 Normal"
    ar_str = f"`AR={ar_val}` (`z={ar_z_v}`, LW `δ={portfolio_heat.get('absorption_lw_delta')}`)" if ar_val is not None else "Standby"
    ic_status = (ic_audit or {}).get("status", "Standby")
    ic_mean = (ic_audit or {}).get("mean_total_rank_ic")
    ic_eval = (ic_audit or {}).get("snapshots_evaluated", 0)
    ic_req = (ic_audit or {}).get("min_required_snapshots", 10)
    ic_w = (ic_audit or {}).get("pillar_weights") or {}
    ic_w_str = (
        f"W: T `{ic_w.get('technical', 1.0)}` • Tok `{ic_w.get('tokenomics', 1.0)}` • OC `{ic_w.get('onchain', 1.0)}` • Liq `{ic_w.get('liquidity', 1.0)}`"
        if ic_w
        else ""
    )

    hrp_w_map = portfolio_heat.get("hrp_weights") or {}
    hrp_top_str = ", ".join(f"{s} `{w}%`" for s, w in list(hrp_w_map.items())[:5]) if hrp_w_map else "Standby"

    cb_dd_val = float(portfolio_heat.get("circuit_breaker_drawdown_pct") or 0.0)
    if abs(cb_dd_val) < 0.005:
        cb_dd_val = 0.0
    rem_heat = portfolio_heat.get("remaining_heat_pct")
    if rem_heat is None:
        rem_heat = round(max(0.0, heat_max - heat_used), 2)
    max_slots = int(portfolio_heat.get("max_active_positions", DEFAULT_CONFIG["max_active_paper_positions"]))
    cb_win = int(portfolio_heat.get("circuit_breaker_window_days", DEFAULT_CONFIG["drawdown_circuit_breaker_window_days"]))
    cb_thr = float(portfolio_heat.get("circuit_breaker_threshold_pct", DEFAULT_CONFIG["drawdown_circuit_breaker_pct"]))
    lines.extend([
        "| Sabuk Pengaman Risiko (Real-Life Virtual) | Status | Detail |",
        "| :--- | :--- | :--- |",
        f"| **Portfolio Heat ($10,000 Virtual)** | **`{heat_used}%` / `{heat_max}%` max** | {_progress_bar(heat_pct_bar)} • Sisa kapasitas `{rem_heat}%` |",
        f"| **Posisi Simulasi Terpantau** | Total **{telemetry['total_count']}** (**{telemetry.get('active_count', 0)} / {max_slots}** Aktif) | Win Rate `{wr}` • Brier Score `{bs}` • Kalibrasi {cal_str} |",
        f"| **Batas Sektor Aktif** | Cap maks `{max_sec}` per sektor | {_fmt_sector_badges(portfolio_heat.get('sector_counts', {}), max_sec)} |",
        f"| **Risiko Ekor & Circuit Breaker** | {cb_flag} ({cb_win}D DD `{cb_dd_val:.2f}%` / `{cb_thr:.0f}%`) | CVaR95 `{portfolio_heat.get('portfolio_cvar_95_pct')}%` • BTC R² `{portfolio_heat.get('systemic_absorption_r2')}` • Turb {turb_str} |",
        f"| **Spectral Absorption (Ledoit–Wolf)** | {ar_badge} | {ar_str} (`{portfolio_heat.get('absorption_assets_used', 0)}` altcoin PCA) |",
        f"| **Bobot HRP & Regime HMM** | HMM `{hmm_st}` (`{hmm_p}%`) | Top HRP: {hrp_top_str} |",
        f"| **Audit Faktor (Spearman Rank IC)** | `{ic_status}` (`{ic_eval}/{ic_req}` snap) | Mean IC `{ic_mean}` • {ic_w_str} |",
    ])
    if portfolio_bt_summary and portfolio_bt_summary.get("net_roi_pct") is not None:
        bt_roi = float(portfolio_bt_summary["net_roi_pct"])
        bt_dd = float(portfolio_bt_summary.get("max_drawdown_pct") or 0.0)
        bt_sh = portfolio_bt_summary.get("sharpe_ratio")
        bt_psr = portfolio_bt_summary.get("probabilistic_sharpe_pct")
        bt_pbo = portfolio_bt_summary.get("pbo_pct")
        bt_verd = portfolio_bt_summary.get("overfit_verdict", "N/A")
        lines.append(
            f"| **Backtest Portofolio 1500D** | Net ROI **`{bt_roi:+.2f}%`** (MaxDD `{bt_dd:.2f}%`) | "
            f"Sharpe `{bt_sh}` (PSR `{bt_psr}%`) • CPCV PBO `{bt_pbo}%` (`{bt_verd}`) • [📄 Audit](reports/PORTFOLIO_BACKTEST.md) |"
        )

    if discovery_status and discovery_status.get("triggered"):
        disc_cands = discovery_status.get("top_candidates") or []
        lines.extend([
            "",
            "> [!IMPORTANT]",
            f"> **🔍 Monthly Discovery Radar Terpicu Otomatis:** {discovery_status.get('reason')} (Status: `{discovery_status.get('status')}`, Teruji: `{discovery_status.get('evaluated_count', 0)}` aset Top-100 CoinGecko).",
            "",
        ])
        if disc_cands:
            lines.extend([
                "| Rank Discovery | Aset (MCap#) | Skor Discovery | 1500D Backtest EV | Raw p-value | Tindak Lanjut |",
                "| :---: | :--- | :---: | :---: | :---: | :--- |",
            ])
            for d_idx, dc_item in enumerate(disc_cands, start=1):
                lines.append(
                    f"| #{d_idx} | **{dc_item.get('symbol')}** ({dc_item.get('name')}, #{dc_item.get('rank')}) | **{dc_item.get('score')}/100** | `{dc_item.get('bt_expectancy_pct')}%` ({dc_item.get('bt_signals')} sigs) | `{dc_item.get('bt_pvalue')}` | Verifikasi Syariah Stage-2 → `/watch-asset add` |"
                )

    if decision_audit:
        mg = decision_audit.get("macro_gate") or {}
        sc_cnt = decision_audit.get("signal_counts") or {}
        ef = decision_audit.get("eligibility_funnel") or {}
        macro_icon = "🔴 BLOKIR" if mg.get("status") == "BLOCKED" else "🟢 LOLOS"
        gate2_ok = decision_audit.get("non_cooldown_count", 0) > 0
        stat_icon = "🟢 ADA" if sc_cnt.get("bt_stat_significant", 0) > 0 or sc_cnt.get("ff3_pure_alpha", 0) > 0 else "🟡 MINIM"
        gate5_ok = ef.get("qualified_count", 0) > 0
        rej_map = ef.get("reject_reasons_breakdown") or {}
        rej_top = ", ".join(f"{k}: `{v}`" for k, v in list(rej_map.items())[:4]) or "Tidak ada penolakan"
        lines.extend([
            "",
            "## 🧭 Alur Pengambilan Keputusan (Gate-by-Gate Pipeline)",
            "",
            "| Tahap Pipeline | Status | Ringkasan Bukti Kuantitatif | Pengaruh ke Keputusan Hari Ini |",
            "| :--- | :---: | :--- | :--- |",
            f"| **1. Kompas Makro & Turbulence** | {macro_icon} | Regime `{mg.get('regime')}` • Turb `D²={mg.get('turbulence_index')}` (`P{mg.get('turbulence_percentile')}%`, Shock: `{mg.get('turbulence_shock')}`) • CB `{mg.get('circuit_breaker_active')}` | {'Menghentikan entri beli baru (`STAND ASIDE / 100% KAS`)' if mg.get('status') == 'BLOCKED' else 'Kondisi makro aman untuk mencari entri spot selektif'} |",
            f"| **2. Teknikal, Orderflow & SFP/Squeeze** | {'🟢 AKTIF' if gate2_ok else '🔴 KOSONG'} | Diuji `{decision_audit.get('analyzed_total')}` aset • SFP `{sc_cnt.get('wyckoff_sfp', 0)}` • TTM BullFire `{sc_cnt.get('ttm_squeeze_fire', 0)}` • BullDiv `{sc_cnt.get('rsi_bull_div', 0)}` • POC+AVWAP `{sc_cnt.get('poc_cap_reclaim', 0)}` | Memberi skor pilar Teknikal (`0–35`) & sinyal *timing* beli |",
            f"| **3. Uji Statistik 1500D, DSR & FF3 Alpha** | {stat_icon} | Stat-Sig (FDR/DSR): `{sc_cnt.get('bt_stat_significant', 0)}` • `DSR >= 0.75`: `{sc_cnt.get('dsr_ge_75', 0)}` • FF3 Pure Alpha+: `{sc_cnt.get('ff3_pure_alpha', 0)}` • Stationary OU: `{sc_cnt.get('coint_stationary', 0)}` | Menyaring *false positive* & menentukan horizon `Hold Max` (`alg_max_hold_days`) |",
            f"| **4. Bayes Win Prob, Kelly & Tail-Corr** | `IC {decision_audit.get('ic_audit', {}).get('snapshots_evaluated', 0)}/{decision_audit.get('ic_audit', {}).get('min_required_snapshots', 10)}` | `Consensus >= 2/4`: `{sc_cnt.get('consensus_ge_2', 0)}` • `PostWin >= 55%`: `{sc_cnt.get('posterior_ge_55', 0)}` | Menggabungkan seluruh sinyal ke peluang menang & ukuran posisi aman (`Quarter-Kelly`) |",
            f"| **5. Eligibility, 4H & Microstructure Gate** | {'🟢 LOLOS' if gate5_ok else '⛔ TERTAHAN'} | Lolos: **`{ef.get('qualified_count', 0)}`** (`Top3: {ef.get('final_top3_count', 0)}`) dari `{decision_audit.get('non_cooldown_count', 0)}` non-cooldown | **Penolakan:** {rej_top} → Verdict: **`{decision_audit.get('verdict')}`** |",
        ])

    # 3. Qualified Finalists (Easy Action Table + Collapsible Deep Quant)
    lines.extend([
        "",
        "## 🎯 Peluang Beli Terbaik Hari Ini (Lolos Seluruh Gate)",
        "",
    ])
    cooldown_active_syms = {str(p.get("symbol") or "").upper() for p in audited_positions if p.get("cooldown_active")}
    preview_pool = [
        a
        for a in (ranked_pool or [])
        if not a.get("benchmark") and a.get("price") is not None and str(a.get("symbol") or "").upper() not in cooldown_active_syms
    ][:3] or [
        a for a in (ranked_pool or []) if not a.get("benchmark") and a.get("price") is not None
    ][:3]
    if is_stand_aside:
        lines.extend([
            "> [!WARNING]",
            f"> **KEPUTUSAN HARI INI: `NO TRADE / TAHAN 100% KAS`** — {stand_aside_info.get('reason', '')}",
            "",
        ])
        rejected = stand_aside_info.get("rejected_preview") or []
        if rejected:
            lines.append("| Kandidat Teratas (Ditolak Gate) | Skor | Peluang Menang | Alasan Penolakan |")
            lines.append("| :--- | :---: | :---: | :--- |")
            for rc in rejected:
                lines.append(
                    f"| **{rc['symbol']}** | {rc['score']}/100 | {rc['posterior_win_prob_pct']}% | {'; '.join(rc['reasons'])} |"
                )
        if preview_pool:
            lines.extend(
                _build_quant_details_lines(
                    preview_pool,
                    "🔬 Lihat Hasil Lengkap Metode Teknikal, Quant & Statistik (Top-3 Kandidat Hari Ini — Status Ditolak Gate)",
                )
            )
    elif top3:
        lines.extend([
            "| Rank | Aset | Skor, Conviction & Peluang | Syariah, 4H & Sinyal v11 | Alokasi Modal Virtual & HRP | Zona Beli DCA (T1 / T2 / T3) | Cut-Loss & Estimasi OU | Target Profit (`TP1` / `TP2`) |",
            "| :---: | :--- | :---: | :--- | :---: | :--- | :---: | :--- |",
        ])
        for idx, c in enumerate(top3, start=1):
            sc = c["scores"]["total"]
            conv_v = c.get("conviction_index")
            tier_short = "Tier-1 Pure" if c["shariah_tier"] == "TIER_1_PURE_HALAL_UTILITY" else "Tier-2 Neutral"
            e4h = c.get("entry_4h") or {}
            st_4h = e4h.get("entry_4h_status", "N/A")
            sfp_badge = "SFP✅" if c.get("wyckoff_sfp_bullish") else "SFP-"
            sqz_state = c.get("ttm_squeeze_state", "NEUTRAL")
            p_win = f"{c.get('posterior_win_prob_pct')}%"
            dca1 = c.get("alg_dca1") or []
            dca2 = c.get("alg_dca2") or []
            dca3 = c.get("alg_dca3") or []
            dca_str = (
                f"T1: `{dca1[0]}–{dca1[1]}`<br>T2: `{dca2[0]}–{dca2[1]}`<br>T3: `{dca3[0]}–{dca3[1]}`"
                if (len(dca1) == 2 and len(dca2) == 2 and len(dca3) == 2)
                else "-"
            )
            tp_str = (
                f"**TP1:** {fmt_price(c.get('alg_tp1_price'))} (`+{c.get('alg_tp1_gain_pct')}%`, cair `{c.get('alg_tp1_exit_pct')}%`)<br>"
                f"**TP2:** {fmt_price(c.get('alg_tp2_price'))} (`+{c.get('alg_tp2_gain_pct')}%`, sisa `{c.get('alg_tp2_exit_pct')}%`)"
            )
            max_hold = c.get("alg_max_hold_days") or 25
            alloc_pct_v = float(c.get("max_position_size_pct") or 0.0)
            hrp_v = c.get("hrp_weight_pct")
            hrp_tag = f"<br>HRP `{hrp_v}%`" if hrp_v is not None else ""
            lines.append(
                f"| **#{idx}** | **{c['symbol']}** ({c['name']}) | **{sc}/100** (Conv `{conv_v}`)<br>Win `{p_win}` | `{tier_short}`<br>4H: `{st_4h}` • `{sfp_badge}` • Sqz `{sqz_state}` | "
                f"**`{alloc_pct_v}%`** (`${alloc_pct_v * 100.0:,.0f}`){hrp_tag} | "
                f"{dca_str} | **{fmt_price(c.get('alg_cut_loss'))}**<br>OU ~`{max_hold}d` (No Auto-TS) | {tp_str} |"
            )

        lines.extend(
            _build_quant_details_lines(
                top3,
                f"🔬 Lihat Metrik Kuantitatif Lanjutan Finalis v{SCANNER_VERSION} (Abdi-Ranaldo CHL, CGW VolRev, GK ISR, Spectral AR, L2 OBI, Conviction, Regime EV, FlushRes, CLV, 4H BOS, P/F, CMF20, Amihud30D, Kalman, 1W R:R, CS-Alpha, HMM, Vol Cone, Conformal, HRP, VPIN, DSR, FF3)",
            )
        )
    else:
        lines.append("- Tidak ada kandidat memenuhi syarat beli pada sesi ini (`NO_TRADE / STAY IN CASH`).")

    if trend_top3:
        lines.extend([
            "",
            "## 🚀 Peluang Trend-Breakout Hari Ini (Sleeve 1: Donchian 16D + Chandelier Exit)",
            "",
            "| Rank | Aset | Breakout 16D & CMF20 | Syariah & AR-CHL | Alokasi Trend | Chandelier Trailing Stop (22D / 3.5×ATR) |",
            "| :---: | :--- | :---: | :--- | :---: | :--- |",
        ])
        for tidx, tc in enumerate(trend_top3, start=1):
            t_tier = "Tier-1 Pure" if tc.get("shariah_tier") == "TIER_1_PURE_HALAL_UTILITY" else "Tier-2 Neutral"
            t_alloc = float(DEFAULT_CONFIG.get("trend_sleeve_alloc_pct", 12.0))
            if tc.get("gk_stress_haircut_applied"):
                t_alloc *= float(DEFAULT_CONFIG.get("gk_isr_alloc_multiplier", 0.80))
            if tc.get("circuit_breaker_applied"):
                t_alloc *= float(DEFAULT_CONFIG.get("drawdown_alloc_multiplier", 0.50))
            t_alloc = round(max(2.0, min(20.0, t_alloc)), 1)
            lines.append(
                f"| **#{tidx}** | **{tc['symbol']}** ({tc['name']}) | `+{tc.get('donchian_breakout_pct')}%` > 16D High `{fmt_price(tc.get('donchian_high_20d'))}`<br>CMF20 `{tc.get('cmf_20d')}` | "
                f"`{t_tier}`<br>AR-CHL `{tc.get('ar_spread_21d_bps')} bps` | **`{t_alloc}%`** (`${t_alloc * 100.0:,.0f}`) | "
                f"**{fmt_price(tc.get('chandelier_stop_price'))}** (No Fixed TP — Trail Naik Otomatis) |"
            )

    # 4. Tracked Positions (Self-Audit)
    lines.extend([
        "",
        "## 📌 Posisi Aktif & Riwayat Pantauan (Self-Audit)",
        "",
    ])
    if not audited_positions:
        lines.append("- Belum ada posisi yang tercatat di `watchlist_state.json`.")
    else:
        lines.extend([
            "| Tgl Masuk | Aset (Simulasi Virtual) | Status / Runner | Modal (Tranche) | Harga Avg → Live | Batas SL / TP1 / TP2 | Total PnL | Cooldown | Laporan |",
            "| :--- | :--- | :--- | ---: | ---: | :--- | ---: | :--- | :--- |",
        ])
        for p in audited_positions:
            cd_lim = int(p.get("cooldown_limit_days", 5))
            cd = f"⏳ {cd_lim - p['days_since_added']} hr" if p["cooldown_active"] else "✅ Siap"
            rpt = f"[📄 Buka]({p['report_path']})" if p.get("report_path") else "-"
            tr_list = p.get("tranches_filled") or []
            tr_str = "+".join(f"T{t}" for t in tr_list) if tr_list else "-"
            inv_col = f"${p.get('invested_usd', 0.0):,.2f} ({tr_str})"
            avg_px = fmt_price(p.get("avg_entry_price") or p["reference_spot_price"])
            live_px = fmt_price(p["live_price"])
            lvl_col = (
                f"Chandelier SL {fmt_price(p['cut_loss'])}<br>No Fixed TP (Trail)"
                if str(p.get("strategy_sleeve") or "DIP_REVERSION").upper() == "TREND_BREAKOUT"
                else (
                    f"SL {fmt_price(p['cut_loss'])}<br>"
                    f"TP1 {fmt_price(p['tp1'])} ({float(p.get('tp1_exit_pct', 50.0)):.0f}%) • TP2 {fmt_price(p['tp2'])}"
                )
            )
            pnl_usd = float(p.get("total_pnl_usd", 0.0))
            pnl_pct = float(p.get("total_pnl_pct", 0.0))
            pnl_icon = "🟢" if pnl_usd >= 0.0 else "🔴"
            pnl_signed = f"+${pnl_usd:,.2f}" if pnl_usd >= 0.0 else f"-${abs(pnl_usd):,.2f}"
            pnl_col = f"{pnl_icon} **{pnl_signed}** (`{pnl_pct:+.2f}%`)"
            slv_tag = "🚀 TREND" if str(p.get("strategy_sleeve") or "DIP_REVERSION").upper() == "TREND_BREAKOUT" else "🧪 DIP"
            st_col = f"`{p['status']}`<br>`{p.get('runner_status', 'OPEN')}`"
            lines.append(
                f"| {p['date_added']} | **{p['symbol']}** ({p['name']})<br>{slv_tag} H+{p['days_since_added']}d (Spot Pure) | {st_col} | "
                f"{inv_col} | {avg_px} → **{live_px}** | {lvl_col} | {pnl_col} | {cd} | {rpt} |"
            )

    # 5. Categorized Radar Alerts
    critical_alerts: list[str] = []
    price_alerts: list[str] = []
    div_alerts: list[str] = []
    other_alerts: list[str] = []
    for a in radar_alerts:
        if "[DIVERGENCE ALERT" in a:
            div_alerts.append(a)
        elif "[PRICE ALERT" in a:
            price_alerts.append(a)
        elif any(
            tag in a
            for tag in (
                "[STAND ASIDE",
                "[OVERHEATED",
                "[CIRCUIT BREAKER",
                "[STATE TRANSITION",
                "[TIME-STAGNATION INFO",
                "[TRAILING STOP LOCK",
                "[CHANDELIER TRAIL",
                "[UNLOCK ALERT",
                "[WICK WARNING",
                "[TIME-STOP",
                "[TIME-STAGNATION INFO",
                "[AUTO-PAPER",
                "[PAPER SIM",
                "[DCA FREEZE",
                "[MACRO ALERT",
                "[MACRO CALENDAR STALE",
                "[SYSTEMIC COUPLING",
                "[TURBULENCE SHOCK",
                "[HMM STRESS REGIME",
                "[SFP SPRING ALERT",
                "[BOOTSTRAP DISCOVERY",
                "[UNIVERSE KOSONG",
                "[MACRO RECOVERY SIGNAL",
                "[UNIVERSE DRIFT AUDIT",
            )
        ):
            critical_alerts.append(a)
        else:
            other_alerts.append(a)

    lines.extend([
        "",
        "## 🔔 Peringatan & Sinyal Radar",
        "",
    ])
    if critical_alerts:
        lines.append("### ⚡ Aksi & Peringatan Penting")
        for a in critical_alerts:
            lines.append(f"- {a}")
        lines.append("")
    if price_alerts:
        lines.append("### 💰 Posisi Dekat Zona Beli / Target")
        for a in price_alerts:
            lines.append(f"- {a}")
        lines.append("")
    if other_alerts or warnings:
        lines.append("### 🛠️ Kesehatan Sistem & Info Lainnya")
        for a in other_alerts:
            lines.append(f"- {a}")
        for w in warnings:
            lines.append(f"- {w}")
        lines.append("")
    if div_alerts:
        seen_divs: list[str] = []
        for d in div_alerts:
            if d not in seen_divs:
                seen_divs.append(d)
        lines.extend([
            "<details>",
            f"<summary>📈 Deteksi Bullish 1D RSI Divergence ({len(seen_divs)} sinyal terpantau)</summary>",
            "",
        ])
        for d in seen_divs:
            lines.append(f"- {d}")
        lines.extend(["", "</details>"])

    if not radar_alerts and not warnings:
        lines.append("- ✅ Tidak ada alert darurat atau degradasi data pada sesi ini.")

    # 6. Beginner Glossary
    lines.extend([
        "",
        "---",
        "<details>",
        "<summary>📖 Panduan Singkat Membaca Istilah Dashboard (Untuk Pemula)</summary>",
        "",
        "- **`DCA T1 / T2 / T3`:** Beli bertahap menjadi 3 cicilan (`40%` / `35%` / `25%` budget) agar rata-rata harga beli lebih aman saat pasar bergejolak.",
        "- **`Cut-Loss (1D Close)`:** Batas rugi maksimal. Sistem menunggu penutupan candle harian (`00:00 UTC`), bukan *wick* sesaat, agar tidak mudah terkena jebakan turun sebentar.",
        "- **`TP1` & `Trailing Stop`:** Begitu harga menyentuh `TP1`, sebagian posisi dicairkan otomatis dan stop-loss sisanya naik ke **impas (breakeven)**. Jika harga naik lagi ≥50% menuju `TP2`, **ATR Trailing Stop** aktif mengunci profit di atas `TP1`.",
        f"- **`Portfolio Heat` & `Sector Cap`:** Rem risiko real-life pada **dompet simulasi virtual `$10,000`** — maksimal `{heat_max:.1f}%` risiko paralel, batas `{max_slots}` posisi aktif, dan maksimal `{max_sec}` koin aktif di sektor yang sama.",
        "- **`Tier-1 Pure` vs `Tier-2 Neutral`:** Klasifikasi pra-screening Syariah — `Tier-1` utilitas murni halal, `Tier-2` infrastruktur netral (wajib *hold spot murni*, tanpa staking/lending ribawi).",
        "- **`Wyckoff SFP & TTM Squeeze`:** `SFP` mendeteksi sapuan stop-loss di bawah low 30 hari yang langsung direbut kembali oleh pembeli; `TTM Squeeze` menandai ledakan volatilitas naik setelah fase kompresi sempit (`BB < KC`).",
        "- **`FF3 Alpha, CS-Alpha & DSR`:** `FF3 Alpha` dan `CS-Alpha` mengukur kelebihan performa lintas-koin bebas bias korelasi BTC; `DSR` mencegah overfitting; `Politis-Romano Block Bootstrap` & `Bayes 4-Bucket` meredam inflasi sinyal kembar; `Estimasi OU` (`No Auto-TS`) memandu durasi pantulan tanpa jual paksa otomatis.",
        "- **`Fundamental P/F, CMF20, Amihud & Kalman:`** `P/F` menilai kewajaran valuasi terhadap agregat fee nyata (`parentProtocol`); `CMF20` menangkap absorpsi order *limit bid* pasif; `Amihud30D` mengukur dampak harga per `$1M`; `Kalman Slope` melacak kecepatan tren log-harga adaptif + struktur `1W` EMA20.",
        "- **`Abdi-Ranaldo CHL & CGW VolRev`:** `AR-CHL` (Abdi & Ranaldo, *RFS* 2017) mengestimasi spread efektif harian dari harga Close-High-Low untuk memblokir aset berlikuiditas ekstrem (`>=250 bps`); `CGW` (Campbell–Grossman–Wang, *QJE* 1993) mengidentifikasi koreksi bervolume tinggi (kapitulasi likuidasi) yang cenderung memantul lebih kuat.",
        "- **`Trend-Breakout (Donchian 16D + Chandelier Exit 3.5×ATR)`:** Menangkap breakout 16D High tanpa batas TP tetap dengan *trailing stop* Chandelier (`HighestHigh_22 - 3.5×ATR`), Breakeven Shield `+1.7×ATR`, dan `#6A Cap Sniper` (`100% BTC Spot` saat crash ≤ `-55%` ATH 2Y).",
        "- **`Turbulence Index & Tail Corr`:** Mengukur guncangan korelasi lintas aset saat pasar panik; jika memuncak, sistem memangkas porsi beli baru otomatis.",
        "",
        "</details>",
    ])

    atomic_write_text(DASHBOARD_PATH, "\n".join(lines) + "\n")


def print_digest(
    now_str: str,
    fng: dict[str, Any],
    macro_status: dict[str, Any],
    btc: dict[str, Any] | None,
    eth: dict[str, Any] | None,
    audited_positions: list[dict[str, Any]],
    telemetry: dict[str, Any],
    portfolio_heat: dict[str, Any],
    radar_alerts: list[str],
    warnings: list[str],
    ranked_pool: list[dict[str, Any]],
    top3: list[dict[str, Any]],
    cooldown_symbols: set[str],
    paper_summary: dict[str, Any] | None = None,
    stand_aside_info: dict[str, Any] | None = None,
    calibration_info: dict[str, Any] | None = None,
    ic_audit: dict[str, Any] | None = None,
    decision_audit: dict[str, Any] | None = None,
    discovery_status: dict[str, Any] | None = None,
    portfolio_bt_summary: dict[str, Any] | None = None,
) -> None:
    """Print deterministic Quant Science Digest to stdout."""
    print(f"# QUANT SCIENCE MARKET DIGEST v{SCANNER_VERSION} ({now_str})")
    print(f"- **Regime:** `{macro_status['regime']}` — {macro_status['verdict_rule']}")
    print(
        f"- **Market Breadth (Universe):** `{macro_status.get('breadth_regime', 'UNAVAILABLE')}` | "
        f"Above EMA50 `{macro_status.get('breadth_above_ema50_pct', 0.0)}%` | "
        f"Falling Knife `{macro_status.get('breadth_falling_knife_pct', 0.0)}%` | "
        f"Reclaim Thrust `{macro_status.get('breadth_reclaim_pct', 0.0)}%`"
    )
    hmm_r = macro_status.get("hmm_regime") or portfolio_heat.get("hmm_regime") or {}
    if hmm_r:
        print(
            f"- **BTC 2-State HMM Regime:** State `{hmm_r.get('hmm_regime_label')}` | "
            f"P(Stress) `{hmm_r.get('hmm_stress_prob_pct')}%` | Alloc Mult `{hmm_r.get('hmm_alloc_multiplier', 1.0)}x` | "
            f"Obs `{hmm_r.get('hmm_obs_used')}d`"
        )
    print(f"- **Fear & Greed Index:** {fng.get('value')} ({fng.get('classification')}) | 1d Delta: {fng.get('delta_1d', 0):+d}")
    if (
        macro_status.get("btc_dominance_pct") is not None
        or macro_status.get("btc_funding_rate_pct") is not None
        or macro_status.get("stablecoin_supply_bn") is not None
    ):
        print(
            f"- **Macro & Crowding Compass:** BTC.D `{macro_status.get('btc_dominance_pct')}%` | "
            f"USDT+USDC.D `{macro_status.get('stable_dominance_pct')}%` | "
            f"Stablecoin Fiat Flow `${macro_status.get('stablecoin_supply_bn')}B` "
            f"(7D `{macro_status.get('stablecoin_supply_7d_delta_pct')}%`, 30D `{macro_status.get('stablecoin_supply_30d_delta_pct')}%`, `{macro_status.get('stablecoin_flow_regime')}`) | "
            f"BTC Perp Funding `{macro_status.get('btc_funding_rate_pct')}%` (`{macro_status.get('derivatives_crowding')}`)"
        )
    if btc:
        print(
            f"- **BTC Benchmark:** Live {fmt_price(btc.get('price'))} (Closed 1D: {fmt_price(btc.get('closed_1d_close'))}) | "
            f"24h: {btc.get('change_24h_pct')}% | Closed 1D RSI: {btc.get('rsi_1d_closed')} | Z-50D: {btc.get('zscore_50d')} | "
            f"ADX(14): {btc.get('adx_14')} | 7D Taker Buy: {btc.get('taker_buy_pct_7d')}% | S1: {fmt_price(btc.get('s1_support'))}"
        )
    if eth:
        print(
            f"- **ETH Benchmark:** Live {fmt_price(eth.get('price'))} | 24h: {eth.get('change_24h_pct')}% | "
            f"Closed 1D RSI: {eth.get('rsi_1d_closed')} | Z-50D: {eth.get('zscore_50d')} | S1: {fmt_price(eth.get('s1_support'))}"
        )

    if warnings:
        print("\n## DATA INTEGRITY & FALLBACK WARNINGS")
        for w in warnings:
            print(f"- {w}")

    print("\n## UPCOMING MACRO EVENTS")
    for ev in macro_status["upcoming_events"][:3]:
        print(f"- **H-{ev['days_until']} ({ev['date']}):** {ev['name']} — {ev.get('notes', '')}")

    print("\n## PORTFOLIO RADAR, CALIBRATION & SYSTEMIC COUPLING")
    wr = f"{telemetry['win_rate_pct']}%" if telemetry["win_rate_pct"] is not None else "Pending"
    bs = f"{telemetry['brier_score']}" if telemetry["brier_score"] is not None else "Pending"
    avg_r = f"{telemetry['avg_return_vs_ref_pct']:+.2f}%" if telemetry["avg_return_vs_ref_pct"] is not None else "N/A"
    print(
        f"- **Telemetry:** Total {telemetry['total_count']} | Active {telemetry.get('active_count', 0)} | "
        f"TP Hits {telemetry['tp_hit_count']} | "
        f"Stopped {telemetry['stopped_count']} | Win Rate {wr} | Brier Score {bs} | Avg Return {avg_r}"
    )
    cb_state = "ACTIVE (Alloc 50%)" if portfolio_heat.get("circuit_breaker_active") else "Normal"
    print(
        f"- **Portfolio Heat, CVaR & Guards (100% Virtual Real-Life Rules):** Heat `{portfolio_heat['current_heat_pct']}%` / `{portfolio_heat['max_heat_pct']}%` "
        f"(Remaining: `{portfolio_heat['remaining_heat_pct']}%`) | Systemic BTC R²: `{portfolio_heat.get('systemic_absorption_r2')}` "
        f"| Portfolio CVaR95: `{portfolio_heat.get('portfolio_cvar_95_pct')}%` | Circuit Breaker: `{cb_state}` "
        f"| Active Sectors: `{portfolio_heat.get('sector_counts', {})}`"
    )
    print(
        f"- **Mahalanobis Turbulence Index:** D² `{portfolio_heat.get('turbulence_index')}` "
        f"(Pct: `{portfolio_heat.get('turbulence_percentile')}%`, Shock: `{portfolio_heat.get('turbulence_shock')}`, "
        f"LW δ: `{portfolio_heat.get('turbulence_lw_delta')}`, Assets: `{portfolio_heat.get('turbulence_assets_used')}`)"
    )
    print(
        f"- **Spectral Absorption Ratio (Ledoit-Wolf PCA):** AR `{portfolio_heat.get('absorption_ratio')}` "
        f"(Z: `{portfolio_heat.get('absorption_ratio_zscore')}`, Fragility: `{portfolio_heat.get('absorption_fragility_alert')}`, "
        f"LW δ: `{portfolio_heat.get('absorption_lw_delta')}`, Assets: `{portfolio_heat.get('absorption_assets_used')}`)"
    )
    if portfolio_bt_summary:
        print(
            f"- **1500D Portfolio Backtest (Auto-Synced, Open[t+1]+Slip):** "
            f"ROI `{portfolio_bt_summary.get('net_roi_pct'):+.2f}%` (CAGR `{portfolio_bt_summary.get('cagr_pct'):+.2f}%`) | "
            f"MaxDD `{portfolio_bt_summary.get('max_drawdown_pct'):+.2f}%` | Calmar `{portfolio_bt_summary.get('calmar_ratio')}` | "
            f"Sharpe `{portfolio_bt_summary.get('sharpe_ratio')}` (PSR `{portfolio_bt_summary.get('probabilistic_sharpe_pct')}%`) | "
            f"CPCV PBO `{portfolio_bt_summary.get('pbo_pct')}%` (`{portfolio_bt_summary.get('overfit_verdict')}`)"
        )
    if portfolio_heat.get("hrp_weights"):
        hrp_items = ", ".join(f"{s} `{w}%`" for s, w in list((portfolio_heat.get("hrp_weights") or {}).items())[:8])
        print(f"- **HRP Risk-Parity Portfolio Weights (Top Pool):** {hrp_items}")
    if ic_audit:
        print(
            f"- **Spearman Rank IC Audit:** Status `{ic_audit.get('status')}` | "
            f"Evaluated `{ic_audit.get('snapshots_evaluated')}/{ic_audit.get('min_required_snapshots')}` | "
            f"Mean Total IC `{ic_audit.get('mean_total_rank_ic')}` | "
            f"Weights `{ic_audit.get('pillar_weights')}`"
        )
    if calibration_info:
        print(
            f"- **Bayesian Self-Calibration:** Status `{calibration_info.get('status')}` | "
            f"Resolved `{calibration_info.get('resolved_count', 0)}` | "
            f"Shift `{calibration_info.get('calibration_shift_pct', 0.0):+.2f}%`"
        )
    if paper_summary:
        pf_val = f"{paper_summary['profit_factor']:.2f}" if paper_summary.get("profit_factor") is not None else "Pending"
        print(
            f"- **Virtual $10,000 Paper Wallet:** Gross Equity `${paper_summary['total_equity_usd']:,.2f}` (`{paper_summary['total_roi_pct']:+.2f}%`) | "
            f"Net After-Fee `${paper_summary.get('net_after_fees_equity_usd', paper_summary['total_equity_usd']):,.2f}` (`{paper_summary.get('net_after_fees_roi_pct', paper_summary['total_roi_pct']):+.2f}%`) | "
            f"Cash `${paper_summary['cash_balance_usd']:,.2f}` | Fees Paid `${paper_summary.get('total_fees_paid_usd', 0.0):,.2f}` | "
            f"Active Value `${paper_summary['unrealized_value_usd']:,.2f}` (Unrealized `${paper_summary['unrealized_pnl_usd']:+,.2f}`) | "
            f"Net Realized `${paper_summary['net_realized_pnl_usd']:+,.2f}` (PF `{pf_val}`) | "
            f"Equity MaxDD `{paper_summary['equity_max_drawdown_pct']:.2f}%`"
        )
        print(
            f"- **Simulation Exits:** TP1 Partial `{paper_summary['tp1_partial_hits_count']}` | "
            f"Trailing Profit `{paper_summary.get('trailing_profit_exits_count', 0)}` | "
            f"TP2 Full `{paper_summary['tp2_full_hits_count']}` | Breakeven Runner `{paper_summary['breakeven_exits_count']}` | "
            f"Stopped `{paper_summary['stopped_out_count']}` | Time-Stop `{paper_summary['time_stop_exits_count']}` | "
            f"Trades Logged `{paper_summary['total_trades_logged']}`"
        )
    if radar_alerts:
        for a in radar_alerts:
            print(f"- {a}")
    else:
        print("- Tidak ada `[PRICE ALERT]` / `[UNLOCK ALERT]` / `[TIME-STAGNATION INFO]` pada watchlist aktif.")
    print(f"- **Cooldown Symbols:** {', '.join(sorted(cooldown_symbols)) if cooldown_symbols else 'None'}")

    for p in audited_positions:
        tr_list = p.get("tranches_filled") or []
        tr_str = "+".join(f"T{t}" for t in tr_list) if tr_list else "-"
        avg_px = fmt_price(p.get("avg_entry_price") or p["reference_spot_price"])
        fl_usd = float(p.get("unrealized_pnl_usd", 0.0))
        fl_pct = float(p.get("floating_pnl_pct", 0.0))
        print(
            f"- Pos `{p['id']}` ({p['symbol']} | `VIRTUAL_SIM` | `{p['status']}` / `{p.get('runner_status', 'OPEN')}` | "
            f"Alloc `{p.get('sim_alloc_pct') or 0:.1f}%` | H+{p['days_since_added']}d, No Auto-TS): Avg {avg_px} -> Live {fmt_price(p['live_price'])} | "
            f"Inv `${p.get('invested_usd', 0.0):,.2f}` ({tr_str}) -> Val `${p.get('unrealized_value_usd', 0.0):,.2f}` | "
            f"FloatPnL `${fl_usd:+,.2f}` (`{fl_pct:+.2f}%`) | TotalPnL `${p.get('total_pnl_usd', 0.0):+,.2f}` (`{p.get('total_pnl_pct', 0.0):+.2f}%`) | "
            f"SL {fmt_price(p['cut_loss'])} | TP1 {fmt_price(p['tp1'])} ({float(p.get('tp1_exit_pct', 50.0)):.0f}%) | TP2 {fmt_price(p['tp2'])}"
        )

    if discovery_status and discovery_status.get("triggered"):
        print("\n## BOOTSTRAP MONTHLY DISCOVERY RADAR (AUTO-TRIGGERED)")
        print(f"- **Alasan Trigger:** {discovery_status.get('reason')} | Status: `{discovery_status.get('status')}` | Evaluated: `{discovery_status.get('evaluated_count', 0)}`")
        for idx_d, dc_item in enumerate(discovery_status.get("top_candidates") or [], start=1):
            print(
                f"  - Disc #{idx_d} `{dc_item.get('symbol')}` ({dc_item.get('name')}, #{dc_item.get('rank')}): "
                f"Score {dc_item.get('score')}/100 | EV {dc_item.get('bt_expectancy_pct')}% ({dc_item.get('bt_signals')} sigs) | p={dc_item.get('bt_pvalue')}"
            )

    if decision_audit:
        mg = decision_audit.get("macro_gate") or {}
        sc_cnt = decision_audit.get("signal_counts") or {}
        ef = decision_audit.get("eligibility_funnel") or {}
        print("\n## DECISION PIPELINE AUDIT (ALL METHODS & GATES)")
        print(
            f"- **Stage 1 Makro & Turbulence:** `{mg.get('status')}` | Regime `{mg.get('regime')}` | "
            f"Turb D²=`{mg.get('turbulence_index')}` (P`{mg.get('turbulence_percentile')}%`, Shock `{mg.get('turbulence_shock')}`) | "
            f"Circuit Breaker `{mg.get('circuit_breaker_active')}` | Systemic R² `{mg.get('systemic_r2')}`"
        )
        print(
            f"- **Stage 2-3 Signal Coverage ({decision_audit.get('analyzed_total')}/{decision_audit.get('universe_total')} assets):** "
            f"SFP={sc_cnt.get('wyckoff_sfp', 0)} | TTM BullFire={sc_cnt.get('ttm_squeeze_fire', 0)} | "
            f"BullDiv={sc_cnt.get('rsi_bull_div', 0)} | CVD Abs={sc_cnt.get('cvd_absorption', 0)} | "
            f"POC+AVWAP={sc_cnt.get('poc_cap_reclaim', 0)} | FF3 Pure+={sc_cnt.get('ff3_pure_alpha', 0)} | "
            f"StatSig={sc_cnt.get('bt_stat_significant', 0)} | DSR>=0.75={sc_cnt.get('dsr_ge_75', 0)} | "
            f"OU Stationary={sc_cnt.get('coint_stationary', 0)} | Cons>=2/4={sc_cnt.get('consensus_ge_2', 0)} | PostWin>=55%={sc_cnt.get('posterior_ge_55', 0)}"
        )
        print(
            f"- **Stage 4-5 Eligibility Funnel & Verdict:** Qualified `{ef.get('qualified_count', 0)}` / Non-Cooldown `{decision_audit.get('non_cooldown_count', 0)}` | "
            f"Reject Breakdown `{ef.get('reject_reasons_breakdown', {})}` | Final Verdict: **`{decision_audit.get('verdict')}`** — {decision_audit.get('verdict_reason')}"
        )

    if stand_aside_info and stand_aside_info.get("active"):
        print("\n## DAILY SIGNAL VERDICT: `NO_TRADE / STAY IN CASH (STAND ASIDE)`")
        print(f"- **Alasan Utama:** {stand_aside_info.get('reason')}")
        print(f"- **Qualified Candidates:** `0` dari `{stand_aside_info.get('non_cooldown_count', 0)}` kandidat non-cooldown")
        for rc in stand_aside_info.get("rejected_preview") or []:
            print(
                f"  - Rejected `{rc['symbol']}` (Score {rc['score']}/100, PostWin {rc['posterior_win_prob_pct']}%): "
                f"{'; '.join(rc['reasons'])}"
            )

    detail_items = top3
    if top3:
        print("\n## QUALIFIED QUANT SCIENCE FINALISTS (STAGE 1 FUNNEL)")
    else:
        print("\n## QUALIFIED QUANT SCIENCE FINALISTS (STAGE 1 FUNNEL)")
        print("- Tidak ada kandidat yang lolos Trade Eligibility Gate hari ini (`NO_TRADE / HOLD 100% CASH`).")
        detail_items = [
            a
            for a in ranked_pool
            if not a.get("benchmark") and a.get("price") is not None and a["symbol"] not in cooldown_symbols
        ][:3] or [a for a in ranked_pool if not a.get("benchmark") and a.get("price") is not None][:3]
        if detail_items:
            print("\n## TOP CANDIDATES FULL QUANT & STATISTICAL AUDIT (BLOCKED BY GATE)")

    for idx, c in enumerate(detail_items, start=1):
        sc = c["scores"]
        div_tag = " | **[DIVERGENCE ALERT: Bullish 1D RSI Divergence]**" if c["bullish_divergence"] else ""
        print(
            f"### Finalist #{idx}: {c['name']} (`{c['symbol']}`) — Score {sc['total']}/100 (Conviction `{c.get('conviction_index')}`) | "
            f"Posterior Win Prob: **`{c.get('posterior_win_prob_pct')}%`** (Prior {c.get('prior_win_prob_pct')}%, Bayes Buckets {c.get('bayes_independent_buckets')}/4) | "
            f"Consensus: `{c['confidence_tier']}`{div_tag}"
        )
        dims = c.get("consensus_dims", {})
        print(
            f"- **Consensus ({c.get('consensus_count')}/4):** Valuation={dims.get('valuation')} | "
            f"Orderflow={dims.get('orderflow')} | Alpha={dims.get('alpha')} | Empirical={dims.get('empirical')}"
        )
        print(
            f"- **Breakdown:** Tech/Quant {sc['technical']}/35 | Tokenomics/Syariah {sc['tokenomics']}/25 | "
            f"On-Chain/Fees {sc['onchain']}/25 | Liquidity {sc['liquidity']}/15"
        )
        print(
            f"- **Market:** Live {fmt_price(c['price'])} (Closed 1D: {fmt_price(c['closed_1d_close'])}, Src: `{c['kline_source']}`) | "
            f"MCap {fmt_usd(c['market_cap'])} (Rank #{c.get('market_cap_rank')}) | FDV {fmt_usd(c['fdv'])} | 24h Vol {fmt_usd(c['volume_24h'])}"
        )
        print(
            f"- **Supply:** Circ {c.get('circulating_supply') or 0:,.0f} / Max {c.get('max_supply') or 'Uncapped'} "
            f"(Circ Ratio: {c.get('circ_ratio_pct')}%)"
        )
        print(
            f"- **Technicals (Confirmed 1D Close):** 1D RSI `{c['rsi_1d_closed']}` (Live: `{c['rsi_1d_live']}`) | "
            f"1W RSI `{c['rsi_1w']}` | EMA50 `{fmt_price(c['ema50_1d'])}` | EMA200 `{fmt_price(c['ema200_1d'])}` | "
            f"MACD Hist `{c['macd_hist']}` | Structure: `{c['structure']}`"
        )
        print(
            f"- **Econometric Regime, Kalman & 1W Structure:** Z-Score(50D) `{c.get('zscore_50d')}` | Hurst(100D) `{c.get('hurst_100d')}` (`{c.get('hurst_regime')}`) | "
            f"Kalman `{c.get('kalman_slope_pct')}%/d` (InnovZ `{c.get('kalman_innovation_z')}`, `{c.get('kalman_regime')}`) | "
            f"1W Structure `{c.get('weekly_trend_state')}` (EMA20 `{fmt_price(c.get('ema20_1w'))}`, HL `{c.get('weekly_higher_low')}`, Struct R:R `{c.get('struct_rr_ratio')}x`) | "
            f"ADX(14) `{c.get('adx_14')}` (+DI `{c.get('plus_di')}` / -DI `{c.get('minus_di')}`, Exhausting: `{c.get('bear_trend_exhausting')}`, "
            f"FallingKnife: `{c.get('falling_knife_risk')}`) | BBW Squeeze: `{c.get('bbw_squeeze')}` | "
            f"TTM Squeeze: `{c.get('ttm_squeeze_state')}` (Slope `{c.get('ttm_momentum_slope')}%`) | Kaufman ER(14): `{c.get('kaufman_er_14')}` | "
            f"EWMA Vol Ratio `{c.get('vol_clustering_ratio')}` (DCA Spacing Mult: `{c.get('dca_spacing_multiplier')}x`) | "
            f"VolCone 30D `{c.get('rv_30d_pct')}%` (14D 1Y `P{c.get('vol_14d_percentile')}%`, `{c.get('vol_cone_regime')}`)"
        )
        print(
            f"- **Spot Orderflow, CMF, Amihud, CLV & Wyckoff SFP:** 7D Taker Buy `{c.get('taker_buy_pct_7d')}%` | 7D Net CVD `{fmt_usd(c.get('cvd_net_7d_usd'))}` | "
            f"CVD Absorption: `{c.get('cvd_absorption')}` | CMF(20D) `{c.get('cmf_20d')}` (PassiveAbs `{c.get('cmf_passive_absorption')}`) | Amihud(30D) `{c.get('amihud_illiq_30d')}` %/$1M | "
            f"CLV(1D) `{c.get('clv_1d')}` (Wick `{c.get('lower_wick_ratio_1d')}x`, ExhaustionReclaim `{c.get('seller_exhaustion_reclaim')}`) | "
            f"Wyckoff SFP: `{c.get('wyckoff_sfp_bullish')}` (Wick `{c.get('sfp_wick_ratio')}x`, Sweep `{fmt_price(c.get('sfp_sweep_level'))}`) | "
            f"POC Mig: `{c.get('poc_migration_pct')}%` (Shift: `{c.get('poc_accumulation_shift')}`) | Cap AVWAP: `{fmt_price(c.get('avwap_capitulation'))}` (Reclaimed: `{c.get('avwap_cap_reclaimed')}`) | "
            f"AVWAP(90D High) `{fmt_price(c.get('avwap_90d_high'))}` | AVWAP(52W Low) `{fmt_price(c.get('avwap_52w_low'))}`"
        )
        print(
            f"- **Alpha, Crypto 3-Factor, Cross-Sectional, Flush Resilience & Sector Cointegration:** Idio Alpha 30D `{c.get('idiosyncratic_alpha_30d_pct')}%` | "
            f"FF3 Alpha `{c.get('ff3_alpha_annual_pct')}%/yr` (Resid Z `{c.get('ff3_resid_zscore')}`, R² `{c.get('ff3_r2')}`, Pure+ `{c.get('ff3_pure_alpha_positive')}`) | "
            f"CS-Factors: Rev5D Z `{c.get('cs_reversal_5d_z')}`, Mom60D Z `{c.get('cs_momentum_60d_z')}`, OrthoAlpha `{c.get('cs_orthogonal_alpha')}` (`{c.get('cs_alpha_bullish')}`) | "
            f"BTC Flush Resilience: `{c.get('flush_resilience_pct')}%/d` (`{c.get('flush_win_days_5')}/5` worst BTC days, Bull `{c.get('flush_resilience_bullish')}`) | "
            f"BTC R² `{c.get('btc_r2_30d')}` | Asym Beta `{c.get('asymmetric_beta_ratio')}` (Down `{c.get('downside_beta_60d')}` / Up `{c.get('upside_beta_60d')}`) | "
            f"Sector `{c.get('sector_group')}` Spread Z: `{c.get('peer_spread_zscore')}` | OU HL: `{c.get('ou_half_life_days')}d` "
            f"(ADF t: `{c.get('coint_tstat')}`, Stationary: `{c.get('coint_stationary')}`)"
        )
        print(
            f"- **1500D Purged Backtest, Active-Regime EV, DSR & FDR:** Signals `{c.get('bt_signals')}` | Win Rate `{c.get('bt_win_rate_pct')}%` | "
            f"EV `{c.get('bt_expectancy_pct')}%` (95% CI: `[{c.get('bt_ci95_low_pct')}%, {c.get('bt_ci95_high_pct')}%]`) | "
            f"Active Regime `{c.get('bt_active_regime')}` EV `{c.get('bt_regime_ev_pct')}%` (`{c.get('bt_regime_signals')}` sigs) | "
            f"Sharpe `{c.get('bt_trade_sharpe')}` | Sortino `{c.get('bt_trade_sortino')}` | DSR Prob `{c.get('bt_dsr_prob')}` | AvgHold `{c.get('bt_avg_hold_days')}d` | "
            f"Bull `{c.get('bt_bull_signals')}`/`{c.get('bt_bull_ev_pct')}%` | Bear `{c.get('bt_bear_signals')}`/`{c.get('bt_bear_ev_pct')}%` | "
            f"raw p `{c.get('bt_pvalue')}` | BH q `{c.get('bt_fdr_pvalue')}` | Epochs `{c.get('bt_epoch1_ev_pct')}%`/`{c.get('bt_epoch2_ev_pct')}%` "
            f"(Stable: `{c.get('bt_regime_stable')}`, Stat-Sig: `{c.get('bt_stat_significant')}`)"
        )
        print(
            f"- **Vol-Scaled Monte Carlo & Dynamic Kelly Sizing:** 20D VaR 95% `{c.get('mc_var_95_pct')}%` | CVaR 95% `{c.get('mc_cvar_95_pct')}%` "
            f"(VolScale `{c.get('mc_vol_scale')}x`) | Payoff b `{c.get('kelly_payoff_b')}` | Quarter-Kelly `{c.get('kelly_quarter_pct')}%` | "
            f"Max Corr `{c.get('max_corr_with_active')}` (Pen `{c.get('high_corr_penalty')}`) | Max Tail Corr `{c.get('max_tail_corr_with_active')}` (TailPen `{c.get('high_tail_corr_penalty')}`) | "
            f"Turb Haircut `{c.get('turbulence_haircut_applied')}` | HMM Haircut `{c.get('hmm_stress_haircut_applied')}` | "
            f"HRP Weight `{c.get('hrp_weight_pct')}%` | ATR `{fmt_price(c['atr_14'])}` (`{c['atr_pct']}%`) | ATR SL `{fmt_price(c['atr_macro_sl'])}` | "
            f"Virtual Sim Alloc: **`{c['max_position_size_pct']}%`**"
        )
        print(
            f"- **Algorithmic Execution Plan (Dynamic TP, Conformal & OU Hold):** Alloc `{c.get('max_position_size_pct')}%` | "
            f"Max Hold `{c.get('alg_max_hold_days') or 25}d` | DCA1 `{c.get('alg_dca1')}` | DCA2 `{c.get('alg_dca2')}` | DCA3 `{c.get('alg_dca3')}` | "
            f"Blended `{fmt_price(c.get('alg_blended_dca'))}` | SL `{fmt_price(c.get('alg_cut_loss'))}` | "
            f"Conformal 1Y Bounds (n=`{c.get('conformal_samples')}`): TP1 `{fmt_price(c.get('conformal_tp1_price'))}` / SL `{fmt_price(c.get('conformal_sl_price'))}` | "
            f"Alg TP1 `{fmt_price(c.get('alg_tp1_price'))}` (`+{c.get('alg_tp1_gain_pct')}%`, Exit **`{c.get('alg_tp1_exit_pct')}%`**) | "
            f"Alg TP2 `{fmt_price(c.get('alg_tp2_price'))}` (`+{c.get('alg_tp2_gain_pct')}%`, Runner **`{c.get('alg_tp2_exit_pct')}%`**)"
        )
        print(
            f"- **Key Levels & 90D Volume Profile:** S1 `{fmt_price(c['s1_support'])}` | S2 (52W Low) `{fmt_price(c['s2_macro_floor'])}` | "
            f"R1 `{fmt_price(c['r1_resistance'])}` | R2 (90D High) `{fmt_price(c['r2_major_resistance'])}` | "
            f"VAL/HVN/VAH `{fmt_price(c.get('val_price'))}` / `{fmt_price(c['hvn_price'])}` / `{fmt_price(c.get('vah_price'))}`"
        )
        ob = c.get("orderbook", {})
        e4h = c.get("entry_4h", {})
        vp = c.get("vpin") or {}
        ce = c.get("cross_exchange") or {}
        print(
            f"- **Orderbook, VPIN, Cross-Exchange & 4H Confirmation:** Spread `{ob.get('spread_bps')} bps` | "
            f"Bid Depth ±2%: `{fmt_usd(ob.get('bid_depth_2pct_usd'))}` | Ask Depth ±2%: `{fmt_usd(ob.get('ask_depth_2pct_usd'))}` | Ratio: `{ob.get('ob_imbalance_ratio')}` | "
            f"VPIN `{vp.get('vpin_score')}` (SellTox `{vp.get('vpin_sell_toxicity')}`, `{vp.get('vpin_status')}`) | "
            f"Dispersion `{ce.get('dispersion_bps')} bps` (`{ce.get('dispersion_status')}`) | "
            f"4H Entry: `{e4h.get('entry_4h_status')}` (4H RSI `{e4h.get('rsi_4h')}`, BOS `{e4h.get('bos_4h_bull')}`, TakerBuy `{e4h.get('taker_buy_4h_pct')}%`, 12h `{e4h.get('ret_12h_pct')}%`)"
        )
        gh = c.get("github", {})
        print(
            f"- **GitHub Dev Velocity (`{c.get('github_repo')}`):** Status `{gh.get('dev_status')}` | "
            f"Latest Commit `{gh.get('latest_commit_date')}` | Commits (14d): `{gh.get('commits_14d_sampled')}` | Authors: `{gh.get('unique_authors_sampled')}`"
        )
        tvl_t = c.get("tvl_trend", {})
        print(
            f"- **DeFiLlama TVL, Fees & P/F Valuation:** Chain TVL `{fmt_usd(c['defillama_tvl'])}` | "
            f"30D TVL `{tvl_t.get('tvl_change_30d_pct')}%` | Organic Delta: `{tvl_t.get('organic_tvl_delta_30d_pct')}%` (`{tvl_t.get('tvl_flow_verdict')}`) | "
            f"Fees 30d `{fmt_usd(c['fees_30d'])}` | P/F `{c.get('pf_ratio')}x` | FDV/PF `{c.get('fdv_pf_ratio')}x` | Fee Yield `{c.get('fee_yield_pct')}%` (`{c.get('fundamental_value_tier')}`)"
        )
        print(f"- **Shariah Pre-Screen:** `{c['shariah_tier']}` — {c['shariah_note']}")

    print("\n## FULL SCREENER LEADERBOARD (ALL CANDIDATES)")
    for idx, c in enumerate(ranked_pool, start=1):
        cd_mark = " *(COOLDOWN)*" if c["symbol"] in cooldown_symbols else ""
        t_tag = "T1" if c["shariah_tier"] == "TIER_1_PURE_HALAL_UTILITY" else "T2"
        if eligible_note := ("PASS" if c.get("trade_eligible") else "REJECT"):
            print(
                f"{idx}. **{c['symbol']}** [{t_tag}]{cd_mark}: Conv {c.get('conviction_index')} | Score {c['scores']['total']}/100 | "
                f"PostWin {c.get('posterior_win_prob_pct')}% | p={c.get('bt_pvalue')} q={c.get('bt_fdr_pvalue')} | CVaR95 {c.get('mc_cvar_95_pct')}% | `{c['confidence_tier']}` | Gate:{eligible_note}"
            )
    dash_html_uri = (REPORTS_DIR / "dashboard.html").resolve().as_uri()
    print(f"\n## INTERACTIVE WEB DASHBOARD\n- **Dashboard HTML Terupdate:** [Buka Dashboard Interaktif (dashboard.html)]({dash_html_uri})")


def parse_range(spec: str) -> list[float]:
    """Parse 'low-high' numeric range argument."""
    parts = [p.strip() for p in spec.replace(",", "").split("-") if p.strip()]
    if len(parts) != 2:
        raise ValueError(f"Range must be formatted as 'low-high', got: {spec}")
    return [float(parts[0]), float(parts[1])]


def register_pick(args: argparse.Namespace) -> None:
    """Append or update a spot pick in watchlist_state.json, initialize virtual simulation, and refresh DASHBOARD.md."""
    watchlist = load_json(WATCHLIST_PATH, {"cooldown_days": 14, "paper_cooldown_days": 5, "positions": []})
    paper_wallet = load_json(PAPER_WALLET_PATH, default_paper_wallet())
    today_dt = datetime.now(timezone.utc).astimezone().date()
    today_str = today_dt.isoformat()
    sym = args.symbol.upper()
    meta = next((u for u in UNIVERSE if u["symbol"] == sym), None)

    latest = load_json(LATEST_SCAN_PATH, {})
    assets_by_sym = {a["symbol"]: a for a in latest.get("assets", [])} if latest else {}
    alg_asset = assets_by_sym.get(sym, {})

    ref_price = args.price if args.price is not None else alg_asset.get("price")
    blended_dca = args.blended_dca if args.blended_dca is not None else alg_asset.get("alg_blended_dca")
    dca1 = parse_range(args.dca1) if args.dca1 else alg_asset.get("alg_dca1")
    dca2 = parse_range(args.dca2) if args.dca2 else alg_asset.get("alg_dca2")
    dca3 = parse_range(args.dca3) if args.dca3 else alg_asset.get("alg_dca3")
    cut_loss = args.cut_loss if args.cut_loss is not None else alg_asset.get("alg_cut_loss")
    tp1 = args.tp1 if args.tp1 is not None else alg_asset.get("alg_tp1_price")
    tp2 = args.tp2 if args.tp2 is not None else alg_asset.get("alg_tp2_price")
    tp1_exit_pct = args.tp1_exit_pct if args.tp1_exit_pct is not None else (alg_asset.get("alg_tp1_exit_pct") or 50.0)
    alloc_pct = args.alloc_pct if args.alloc_pct is not None else (alg_asset.get("max_position_size_pct") or 5.0)
    pred_prob = (
        args.pred_prob
        if args.pred_prob is not None
        else ((float(alg_asset["posterior_win_prob_pct"]) / 100.0) if alg_asset.get("posterior_win_prob_pct") is not None else 0.60)
    )

    missing_fields = [
        name
        for name, val in (
            ("price", ref_price),
            ("blended_dca", blended_dca),
            ("dca1", dca1),
            ("dca2", dca2),
            ("dca3", dca3),
            ("cut_loss", cut_loss),
            ("tp1", tp1),
            ("tp2", tp2),
        )
        if val is None
    ]
    if missing_fields:
        raise ValueError(
            f"--register-pick missing fields not found in CLI args or latest_scan.json: {', '.join(missing_fields)}"
        )

    pos_id = f"{today_str}-{sym}"
    existing_pos = next((p for p in watchlist.get("positions", []) if p.get("id") == pos_id), None)
    new_pos = {
        "id": pos_id,
        "date_added": today_str,
        "coingecko_id": meta["coingecko_id"] if meta else sym.lower(),
        "symbol": sym,
        "binance_symbol": meta["binance_symbol"] if meta else f"{sym}USDT",
        "name": meta["name"] if meta else sym,
        "status": args.status,
        "reference_spot_price": float(ref_price),
        "blended_dca_target": float(blended_dca),
        "dca_tranche_1": dca1,
        "dca_tranche_2": dca2,
        "dca_tranche_3": dca3,
        "cut_loss": float(cut_loss),
        "tp1": float(tp1),
        "tp2": float(tp2),
        "tp1_exit_pct": float(tp1_exit_pct),
        "sim_alloc_pct": float(alloc_pct),
        "predicted_win_prob": float(pred_prob),
        "max_hold_days": int(args.max_hold_days if args.max_hold_days is not None else (alg_asset.get("alg_max_hold_days") or 25)),
        "next_unlock_date": args.unlock_date,
        "next_unlock_note": args.unlock_note,
        "thesis_summary": args.thesis,
        "report_path": args.report,
    }
    # Preserve existing virtual accounting state on same-day metadata updates to prevent double-debiting cash
    if isinstance(existing_pos, dict) and existing_pos.get("sim_initialized"):
        for sim_key in (
            "auto_registered",
            "sim_initialized",
            "sim_budget_usd",
            "tranches_filled",
            "invested_usd",
            "cost_basis_remaining_usd",
            "total_qty_bought",
            "remaining_qty",
            "avg_entry_price",
            "realized_pnl_usd",
            "tp1_partial_executed",
            "tp1_hit_date",
            "highest_price_since_tp1",
            "trailing_stop_active",
            "runner_status",
            "closed_at",
        ):
            if sim_key in existing_pos:
                new_pos[sim_key] = existing_pos[sim_key]
        if existing_pos.get("status") in {"TP1_HIT", "TP2_HIT", "STOPPED_OUT"}:
            new_pos["status"] = existing_pos["status"]

    positions = [p for p in watchlist.get("positions", []) if p.get("id") != pos_id]
    positions.insert(0, new_pos)
    watchlist["positions"] = positions
    watchlist["last_updated"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

    audited, radar_alerts, _, _ = evaluate_portfolio(
        today_dt, watchlist, assets_by_sym, paper_wallet=paper_wallet
    )
    paper_summary = summarize_paper_wallet(today_dt, paper_wallet, audited)
    save_json(WATCHLIST_PATH, watchlist)
    save_json(PAPER_WALLET_PATH, paper_wallet)
    print(f"Registered position {pos_id} in {WATCHLIST_PATH} & updated {PAPER_WALLET_PATH}")

    if latest:
        telemetry = compute_portfolio_telemetry(audited)
        heat = latest.get("portfolio_heat", {"current_heat_pct": 0.0, "max_heat_pct": 10.0, "remaining_heat_pct": 10.0})
        write_dashboard(
            watchlist["last_updated"],
            latest.get("fng", {}),
            latest.get("macro_status", {"regime": "UNKNOWN", "verdict_rule": "", "upcoming_events": []}),
            assets_by_sym.get("BTC"),
            assets_by_sym.get("ETH"),
            audited,
            telemetry,
            heat,
            radar_alerts,
            latest.get("top3", []),
            latest.get("warnings", []),
            paper_summary=paper_summary,
            stand_aside_info=latest.get("stand_aside"),
            calibration_info=latest.get("calibration_info"),
            ic_audit=latest.get("ic_audit"),
            decision_audit=latest.get("decision_audit"),
            ranked_pool=latest.get("assets"),
            discovery_status=latest.get("discovery_status"),
            portfolio_bt_summary=latest.get("portfolio_backtest_summary"),
        )
        print(f"Updated {DASHBOARD_PATH}")


def auto_populate_unlock_metadata(asset: dict[str, Any], today: date) -> tuple[str, str]:
    """Generate deterministic unlock-monitoring metadata from circulating supply ratio."""
    circ = asset.get("circ_ratio_pct")
    if circ is not None and float(circ) < 85.0:
        next_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
        return (
            next_month.isoformat(),
            f"Supply beredar {float(circ):.1f}% (<85%) — pantau jadwal emisi/vesting bulanan",
        )
    if circ is not None:
        return ("", f"Circulating supply {float(circ):.1f}% (>=85%, risiko dilusi unlock rendah)")
    return ("", "Supply beredar tidak terbatas/belum terukur — pantau rilis token berkala")


def auto_register_cap_sniper_paper_pick(
    today: date,
    cap_sniper: dict[str, Any] | None,
    watchlist: dict[str, Any],
    paper_wallet: dict[str, Any],
    assets_by_sym: dict[str, dict[str, Any]],
    config: dict[str, Any],
    radar_alerts: list[str],
) -> int:
    """Auto-execute #6A Macro Capitulation Sniper tranche into Virtual $10,000 Paper Wallet when triggered."""
    if not (isinstance(cap_sniper, dict) and cap_sniper.get("triggered")) or not config.get("auto_paper_enabled", True):
        return 0
    targets = [str(s).upper().strip() for s in (cap_sniper.get("targets") or ["BTC"]) if str(s).strip()]
    max_tranches = max(1, int(cap_sniper.get("tranches") or config.get("cap_sniper_tranches", 3)))
    spacing_d = max(7, int(cap_sniper.get("spacing_days") or config.get("cap_sniper_spacing_days", 30)))
    alloc_frac = max(0.0, min(0.50, float(config.get("cap_sniper_alloc_pct", DEFAULT_CONFIG["cap_sniper_alloc_pct"]))))
    trail_pct = float(config.get("cap_sniper_trail_pct", DEFAULT_CONFIG["cap_sniper_trail_pct"]))
    fee_mult = 1.0 + max(0.0, float(config.get("paper_fee_bps", DEFAULT_CONFIG["paper_fee_bps"]))) / 10000.0
    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    positions = watchlist.setdefault("positions", [])
    today_str = today.isoformat()
    added = 0

    for sym in targets:
        px = float((assets_by_sym.get(sym) or {}).get("price") or (cap_sniper.get("btc_price") if sym == "BTC" else 0.0) or 0.0)
        if px <= 0.0:
            continue
        existing = next(
            (
                p for p in positions
                if str(p.get("symbol") or "").upper() == sym
                and str(p.get("strategy_sleeve") or "").upper() == "CAP_SNIPER"
                and p.get("status") in open_statuses
                and not p.get("closed_at")
            ),
            None,
        )
        if existing is not None:
            tr_done = int(existing.get("cap_tranches_filled") or 1)
            if tr_done >= max_tranches:
                continue
            last_dt_s = str(existing.get("cap_last_tranche_date") or existing.get("date_added") or "")[:10]
            try:
                if last_dt_s and (today - date.fromisoformat(last_dt_s)).days < spacing_d:
                    continue
            except Exception:
                pass
            avail_cash = max(0.0, float(paper_wallet.get("cash_balance_usd") or 0.0))
            req_usd = round(avail_cash * (alloc_frac / float(max_tranches)) / float(max(1, len(targets))), 2)
            if req_usd < 25.0 or avail_cash < req_usd * fee_mult:
                continue
            tr_idx = tr_done + 1
            qty_add = req_usd / px
            _debit_virtual_cash(paper_wallet, req_usd)
            _log_paper_trade(
                paper_wallet,
                f"{existing['id']}:CAP_T{tr_idx}",
                today_str,
                sym,
                f"BUY_CAP_SNIPER_T{tr_idx}",
                px,
                qty_add,
                req_usd,
                note=f"#6A Cap Sniper Cicilan {tr_idx}/{max_tranches} (BTC {cap_sniper.get('btc_dd_from_ath_pct')}% ATH)",
            )
            new_qty = float(existing.get("remaining_qty") or 0.0) + qty_add
            new_cost = float(existing.get("cost_basis_remaining_usd") or existing.get("invested_usd") or 0.0) + req_usd
            existing["remaining_qty"] = round(new_qty, 8)
            existing["total_qty_bought"] = round(float(existing.get("total_qty_bought") or 0.0) + qty_add, 8)
            existing["cost_basis_remaining_usd"] = round(new_cost, 2)
            existing["invested_usd"] = round(float(existing.get("invested_usd") or 0.0) + req_usd, 2)
            existing["avg_entry_price"] = round(new_cost / max(1e-12, new_qty), 6)
            existing["cap_tranches_filled"] = tr_idx
            existing["cap_last_tranche_date"] = today_str
            existing["tranches_filled"] = list(range(1, tr_idx + 1))
            radar_alerts.append(
                f"[AUTO-PAPER CAP SNIPER - {sym}] Cicilan {tr_idx}/{max_tranches} (${req_usd:,.2f}) @ {fmt_price(px)} | Avg {fmt_price(existing['avg_entry_price'])}."
            )
            added += 1
        else:
            avail_cash = max(0.0, float(paper_wallet.get("cash_balance_usd") or 0.0))
            req_usd = round(avail_cash * (alloc_frac / float(max_tranches)) / float(max(1, len(targets))), 2)
            if req_usd < 25.0 or avail_cash < req_usd * fee_mult:
                continue
            pos_id = f"{today_str}-{sym}-CAP"
            qty_t1 = req_usd / px
            _debit_virtual_cash(paper_wallet, req_usd)
            _log_paper_trade(
                paper_wallet,
                f"{pos_id}:CAP_T1",
                today_str,
                sym,
                "BUY_CAP_SNIPER_T1",
                px,
                qty_t1,
                req_usd,
                note=f"#6A Cap Sniper Cicilan 1/{max_tranches} (BTC {cap_sniper.get('btc_dd_from_ath_pct')}% ATH)",
            )
            positions.append(
                {
                    "id": pos_id,
                    "symbol": sym,
                    "date_added": today_str,
                    "status": "PAPER_TRACKED",
                    "sim_initialized": True,
                    "strategy_sleeve": "CAP_SNIPER",
                    "reference_spot_price": round(px, 6),
                    "avg_entry_price": round(px, 6),
                    "high_since_entry": round(px, 6),
                    "total_qty_bought": round(qty_t1, 8),
                    "remaining_qty": round(qty_t1, 8),
                    "invested_usd": round(req_usd, 2),
                    "cost_basis_remaining_usd": round(req_usd, 2),
                    "sim_budget_usd": round(req_usd * max_tranches, 2),
                    "sim_alloc_pct": round((alloc_frac / float(max_tranches)) * 100.0, 1),
                    "cut_loss": None,
                    "tp1": None,
                    "tp2": None,
                    "realized_pnl_usd": 0.0,
                    "runner_status": "OPEN",
                    "macro_trail_pct": trail_pct,
                    "cap_recovered": False,
                    "cap_tranches_filled": 1,
                    "cap_last_tranche_date": today_str,
                    "tranches_filled": [1],
                    "pyramided": False,
                    "thesis": f"#6A Macro Capitulation Sniper 1/{max_tranches} @ {fmt_price(px)} (BTC {cap_sniper.get('btc_dd_from_ath_pct')}% ATH, Macro Trail -{trail_pct*100:.0f}%).",
                }
            )
            radar_alerts.append(
                f"[AUTO-PAPER CAP SNIPER - {sym}] Terbuka otomatis Cicilan 1/{max_tranches} (${req_usd:,.2f}) @ {fmt_price(px)} (Macro Trail -{trail_pct*100:.0f}%)."
            )
            added += 1
    return added


def auto_register_daily_paper_picks(
    today: date,
    top3: list[dict[str, Any]],
    watchlist: dict[str, Any],
    paper_wallet: dict[str, Any],
    assets_by_sym: dict[str, dict[str, Any]],
    config: dict[str, Any],
    radar_alerts: list[str],
    cooldown_symbols: set[str] | None = None,
    trend_candidates: list[dict[str, Any]] | None = None,
    mom_candidates: list[dict[str, Any]] | None = None,
) -> int:
    """Automatically register top-N qualified finalists into Virtual $10,000 Tri-Engine Simulation respecting sleeve/slot/sector caps."""
    if (not top3 and not trend_candidates and not mom_candidates) or not config.get("auto_paper_enabled", True):
        return 0

    top_n = max(1, int(config.get("auto_paper_top_n", 1)))
    max_active_pos = max(1, int(config.get("max_active_paper_positions", 8)))
    max_per_sec = max(1, int(config.get("max_positions_per_sector", config.get("max_paper_per_sector", 2))))
    dual_on = bool(config.get("dual_engine_enabled", True))
    mom_on = dual_on and bool(config.get("mom_rotation_enabled", DEFAULT_CONFIG["mom_rotation_enabled"]))
    max_trend_slots = int(config.get("trend_sleeve_max_slots", 6)) if dual_on else 0
    max_dip_slots = int(config.get("dip_sleeve_max_slots", 2)) if dual_on else max_active_pos
    max_mom_slots = int(config.get("mom_rotation_max_slots", 2)) if mom_on else 0
    trend_alloc_base = float(config.get("trend_sleeve_alloc_pct", 12.0))
    mom_alloc_base = float(config.get("mom_rotation_alloc_pct", 14.0))
    mom_ch_mult = float(config.get("mom_rotation_chandelier_mult", 2.8))
    cooldown_set = {s.upper() for s in (cooldown_symbols or set())}

    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    positions = watchlist.get("positions", [])
    open_positions = [
        p
        for p in positions
        if p.get("status") in open_statuses and not p.get("closed_at")
    ]
    open_syms = {
        (p.get("symbol") or "").upper()
        for p in open_positions
    }
    sec_counts: dict[str, int] = {}
    trend_active = 0
    dip_active = 0
    mom_active = 0
    for p in open_positions:
        sec = _sector_for_symbol(p.get("symbol") or "")
        sec_counts[sec] = sec_counts.get(sec, 0) + 1
        slv_o = str(p.get("strategy_sleeve") or "DIP_REVERSION").upper()
        if slv_o == "TREND_BREAKOUT":
            trend_active += 1
        elif slv_o == "MOM_ROTATION":
            mom_active += 1
        else:
            dip_active += 1

    active_count = len(open_positions)
    added_count = 0
    today_str = today.isoformat()
    init_cap = float(paper_wallet.get("initial_balance_usd", 10000.0))
    live_eq_est = _estimate_live_paper_equity(paper_wallet, open_positions, assets_by_sym)
    eq_ema_days_live = int(config.get("equity_curve_ema_days", DEFAULT_CONFIG["equity_curve_ema_days"]))
    eq_curve_live = paper_wallet.get("equity_curve") or []
    eq_above_ema_live: bool | None = None
    if eq_ema_days_live > 0 and eq_curve_live:
        eq_ema_v = calc_equity_curve_ema(
            [float(pt.get("equity_usd", init_cap)) for pt in eq_curve_live], span=eq_ema_days_live
        )
        if eq_ema_v is not None:
            eq_above_ema_live = bool(live_eq_est >= eq_ema_v)
    btc_live_rec = assets_by_sym.get("BTC") or {}
    btc_px_l = btc_live_rec.get("closed_1d_close") or btc_live_rec.get("price")
    btc_e50_l = btc_live_rec.get("ema50") or btc_live_rec.get("ema50_1d")
    btc_above_ema50_live: bool | None = (
        bool(float(btc_px_l) > float(btc_e50_l))
        if (btc_px_l is not None and btc_e50_l is not None)
        else None
    )
    eff_comp_frac_live = resolve_dynamic_compounding_fraction(
        config, eq_above_ema=eq_above_ema_live, btc_above_ema50=btc_above_ema50_live
    )
    comp_base_cap = calc_compounding_capital_base(
        init_cap, live_eq_est, config={**config, "compounding_profit_fraction": eff_comp_frac_live}
    )
    fee_mult = 1.0 + max(0.0, float(config.get("paper_fee_bps", DEFAULT_CONFIG["paper_fee_bps"]))) / 10000.0

    # Sleeve 1: TREND_BREAKOUT (Donchian 20D + Chandelier Exit)
    trend_added = 0
    for cand in (trend_candidates or []):
        if not dual_on or trend_added >= top_n or trend_active >= max_trend_slots or active_count >= max_active_pos:
            break
        sym = (cand.get("symbol") or "").upper()
        if not sym or sym in open_syms or sym in cooldown_set:
            continue
        sec = cand.get("sector_group") or _sector_for_symbol(sym)
        if sec != "UNCLASSIFIED" and sec_counts.get(sec, 0) >= max_per_sec:
            continue
        price = cand.get("price")
        ch_sl = cand.get("chandelier_stop_price")
        if not price or float(price) <= 0.0 or not ch_sl or float(ch_sl) >= float(price):
            continue
        trend_max_sl_pct = float(config.get("trend_max_initial_sl_pct", DEFAULT_CONFIG["trend_max_initial_sl_pct"]))
        ch_sl = cap_initial_stop_price(float(price), float(ch_sl), trend_max_sl_pct)

        alloc_pct = calc_vol_target_alloc_pct(float(price), float(ch_sl), config=config, fallback_alloc_pct=trend_alloc_base)
        if cand.get("gk_stress_haircut_applied"):
            alloc_pct *= float(config.get("gk_isr_alloc_multiplier", 0.80))
        alloc_pct *= calc_data_completeness_mult(cand, config=config)
        if cand.get("circuit_breaker_applied"):
            cb_live_mult = (
                float(config.get("equity_curve_below_ema_mult", DEFAULT_CONFIG["equity_curve_below_ema_mult"]))
                if int(config.get("equity_curve_ema_days", DEFAULT_CONFIG["equity_curve_ema_days"])) > 0
                else float(config.get("drawdown_alloc_multiplier", 0.50))
            )
            alloc_pct *= cb_live_mult
        max_vt = float(config.get("vol_target_max_alloc_pct", DEFAULT_CONFIG["vol_target_max_alloc_pct"]))
        alloc_pct = round(max(2.0, min(max_vt, alloc_pct)), 1)
        base_cap = comp_base_cap
        req_usd = round(base_cap * (alloc_pct / 100.0), 2)
        avail_cash = max(0.0, float(paper_wallet.get("cash_balance_usd") or 0.0))
        if avail_cash < max(25.0, req_usd * fee_mult):
            radar_alerts.append(
                f"[CASH GUARD - {sym}] Auto-Paper Trend dilewati (kas ${avail_cash:.2f} < butuh ${req_usd:.2f}; Pure Spot)."
            )
            continue

        pos_id = f"{today_str}-{sym}"
        unlock_date, unlock_note = auto_populate_unlock_metadata(cand, today)
        rel_report = f"reports/{today_str}_{sym}_TREND_AUTO.md"
        thesis = (
            f"Auto-Sim Quant Science v{SCANNER_VERSION} TREND_BREAKOUT: Donchian16D +{cand.get('donchian_breakout_pct')}% | "
            f"Chandelier SL {fmt_price(ch_sl)} | CMF20 {cand.get('cmf_20d')} | AR-CHL {cand.get('ar_spread_21d_bps')}bps | "
            f"{cand.get('shariah_tier')}"
        )
        new_pos: dict[str, Any] = {
            "id": pos_id,
            "date_added": today_str,
            "strategy_sleeve": "TREND_BREAKOUT",
            "cooldown_days": max(0, int(config.get("trend_exit_cooldown_days", DEFAULT_CONFIG["trend_exit_cooldown_days"]))),
            "coingecko_id": cand.get("coingecko_id", sym.lower()),
            "symbol": sym,
            "binance_symbol": cand.get("binance_symbol", f"{sym}USDT"),
            "name": cand.get("name", sym),
            "status": "PAPER_TRACKED",
            "auto_registered": True,
            "reference_spot_price": round(float(price), 4),
            "blended_dca_target": round(float(price), 4),
            "dca_tranche_1": [round(float(price), 4), round(float(price), 4)],
            "dca_tranche_2": [],
            "dca_tranche_3": [],
            "cut_loss": round(float(ch_sl), 6),
            "atr_entry": round(float(cand.get("atr_14") or 0.0), 6) if cand.get("atr_14") else None,
            "high_since_entry": round(float(price), 6),
            "pyramided": False,
            "tp1": None,
            "tp2": None,
            "tp1_exit_pct": 0.0,
            "sim_alloc_pct": alloc_pct,
            "predicted_win_prob": 0.40,
            "max_hold_days": 60,
            "next_unlock_date": unlock_date,
            "next_unlock_note": unlock_note,
            "thesis_summary": thesis,
            "report_path": rel_report,
        }
        ch_mult_lbl = float(config.get("trend_chandelier_atr_mult", DEFAULT_CONFIG["trend_chandelier_atr_mult"]))
        report_md = "\n".join([
            f"# Auto-Paper Trend-Breakout Note — {cand.get('name', sym)} ({sym})",
            "",
            f"- **Tanggal:** `{today_str}` | **Sleeve:** `TREND_BREAKOUT` (Quant Science v{SCANNER_VERSION})",
            f"- **Breakout Signal:** Close `{fmt_price(price)}` > Donchian 16D High `{fmt_price(cand.get('donchian_high_20d'))}` (`+{cand.get('donchian_breakout_pct')}%`) | CMF20 `{cand.get('cmf_20d')}` | AR-CHL `{cand.get('ar_spread_21d_bps')} bps`",
            f"- **Exit Engine:** Chuck LeBeau Chandelier Trailing Stop (`HighestHigh_22 - {ch_mult_lbl:.1f}×ATR`) awal di `{fmt_price(ch_sl)}` (No Fixed TP — biarkan pemenang berlari; keluar hanya saat 1D Close < Chandelier Stop).",
            f"- **Syariah Pre-Screen:** `{cand.get('shariah_tier')}` — {cand.get('shariah_note', '')}",
        ]) + "\n"
        atomic_write_text(BASE_DIR / rel_report, report_md)

        positions = [p for p in positions if p.get("id") != pos_id]
        positions.insert(0, new_pos)
        watchlist["positions"] = positions
        _init_paper_position(today, new_pos, assets_by_sym.get(sym, cand), paper_wallet, radar_alerts, capital_base_usd=base_cap)
        radar_alerts.append(
            f"[AUTO-PAPER TREND - {sym}] Breakout Donchian 16D dicatat ke Virtual $10,000 Paper Wallet ({alloc_pct:.1f}% budget, Chandelier SL {fmt_price(ch_sl)})."
        )
        open_syms.add(sym)
        if sec != "UNCLASSIFIED":
            sec_counts[sec] = sec_counts.get(sec, 0) + 1
        trend_active += 1
        active_count += 1
        trend_added += 1
        added_count += 1

    # Sleeve 3: MOM_ROTATION (Weekly Sharpe-Momentum 28D Leaders gated on BTC > EMA50)
    for cand in (mom_candidates or []):
        if not mom_on or mom_active >= max_mom_slots:
            break
        sym = (cand.get("symbol") or "").upper()
        if not sym or sym in open_syms or sym in cooldown_set:
            continue
        price = cand.get("price")
        atr_m = cand.get("atr_14")
        if not price or float(price) <= 0.0 or not atr_m or float(atr_m) <= 0.0:
            continue
        ch_sl_m = round(max(0.0001, float(price) - mom_ch_mult * float(atr_m)), 6)
        alloc_m = calc_vol_target_alloc_pct(float(price), float(ch_sl_m), config=config, fallback_alloc_pct=mom_alloc_base)
        if cand.get("gk_stress_haircut_applied"):
            alloc_m *= float(config.get("gk_isr_alloc_multiplier", 0.80))
        alloc_m *= calc_data_completeness_mult(cand, config=config)
        if cand.get("circuit_breaker_applied"):
            cb_live_mult_m = (
                float(config.get("equity_curve_below_ema_mult", DEFAULT_CONFIG["equity_curve_below_ema_mult"]))
                if int(config.get("equity_curve_ema_days", DEFAULT_CONFIG["equity_curve_ema_days"])) > 0
                else float(config.get("drawdown_alloc_multiplier", 0.50))
            )
            alloc_m *= cb_live_mult_m
        max_vt_m = float(config.get("vol_target_max_alloc_pct", DEFAULT_CONFIG["vol_target_max_alloc_pct"]))
        alloc_m = round(max(2.0, min(max_vt_m, alloc_m)), 1)
        base_cap = comp_base_cap
        req_usd = round(base_cap * (alloc_m / 100.0), 2)
        avail_cash = max(0.0, float(paper_wallet.get("cash_balance_usd") or 0.0))
        if avail_cash < max(25.0, req_usd * fee_mult):
            continue
        pos_id = f"{today_str}-{sym}"
        unlock_date, unlock_note = auto_populate_unlock_metadata(cand, today)
        rel_report = f"reports/{today_str}_{sym}_MOM_AUTO.md"
        thesis = (
            f"Auto-Sim Tri-Engine v{SCANNER_VERSION} MOM_ROTATION: SharpeMom28D {cand.get('sharpe_mom_28d')} | "
            f"Ret28D +{cand.get('ret_28d_pct')}% | Chandelier SL {fmt_price(ch_sl_m)} | {cand.get('shariah_tier')}"
        )
        new_pos_m: dict[str, Any] = {
            "id": pos_id,
            "date_added": today_str,
            "strategy_sleeve": "MOM_ROTATION",
            "coingecko_id": cand.get("coingecko_id", sym.lower()),
            "symbol": sym,
            "binance_symbol": cand.get("binance_symbol", f"{sym}USDT"),
            "name": cand.get("name", sym),
            "status": "PAPER_TRACKED",
            "auto_registered": True,
            "reference_spot_price": round(float(price), 4),
            "blended_dca_target": round(float(price), 4),
            "dca_tranche_1": [round(float(price), 4), round(float(price), 4)],
            "dca_tranche_2": [],
            "dca_tranche_3": [],
            "cut_loss": ch_sl_m,
            "atr_entry": round(float(atr_m), 6),
            "high_since_entry": round(float(price), 6),
            "tp1": None,
            "tp2": None,
            "tp1_exit_pct": 0.0,
            "sim_alloc_pct": alloc_m,
            "predicted_win_prob": 0.45,
            "max_hold_days": 60,
            "next_unlock_date": unlock_date,
            "next_unlock_note": unlock_note,
            "thesis_summary": thesis,
            "report_path": rel_report,
        }
        positions = [p for p in positions if p.get("id") != pos_id]
        positions.insert(0, new_pos_m)
        watchlist["positions"] = positions
        _init_paper_position(today, new_pos_m, assets_by_sym.get(sym, cand), paper_wallet, radar_alerts, capital_base_usd=base_cap)
        radar_alerts.append(
            f"[AUTO-PAPER ROTATION - {sym}] Pemimpin Sharpe-Momentum 28D ({cand.get('sharpe_mom_28d')}) dicatat ke Paper Wallet ({alloc_m:.1f}% budget, SL {fmt_price(ch_sl_m)})."
        )
        open_syms.add(sym)
        mom_active += 1
        active_count += 1
        added_count += 1

    # Sleeve 2: DIP_REVERSION (Quant Science Orthogonal Pullback)
    dip_added = 0
    for cand in (top3 or []):
        if dip_added >= top_n or dip_active >= max_dip_slots or active_count >= max_active_pos:
            break
        sym = (cand.get("symbol") or "").upper()
        if not sym or sym in open_syms or sym in cooldown_set:
            continue
        sec = cand.get("sector_group") or _sector_for_symbol(sym)
        if sec != "UNCLASSIFIED" and sec_counts.get(sec, 0) >= max_per_sec:
            continue
        price = cand.get("price")
        if not price or float(price) <= 0.0:
            continue
        if not cand.get("alg_tp1_price") or not cand.get("alg_cut_loss"):
            continue

        alloc_pct = float(cand.get("max_position_size_pct") or 5.0)
        base_cap = comp_base_cap
        req_t1_usd = round(base_cap * (alloc_pct / 100.0) * 0.40, 2)
        avail_cash = max(0.0, float(paper_wallet.get("cash_balance_usd") or 0.0))
        if avail_cash < max(25.0, req_t1_usd * fee_mult):
            radar_alerts.append(
                f"[CASH GUARD - {sym}] Auto-Paper dilewati (kas ${avail_cash:.2f} < T1 dibutuhkan ${req_t1_usd:.2f}; anti-margin Pure Spot)."
            )
            continue

        pos_id = f"{today_str}-{sym}"
        unlock_date, unlock_note = auto_populate_unlock_metadata(cand, today)
        rel_report = f"reports/{today_str}_{sym}_AUTO.md"
        thesis = (
            f"Auto-Sim Quant Science v{SCANNER_VERSION} pick: {cand.get('confidence_tier')} | "
            f"Conv {cand.get('conviction_index')} | Score {cand.get('scores', {}).get('total')}/100 | PostWin {cand.get('posterior_win_prob_pct')}% | "
            f"FF3 {cand.get('ff3_alpha_annual_pct')}% | DSR {cand.get('bt_dsr_prob')} | "
            f"{cand.get('shariah_tier')}"
        )
        alg_hold = int(cand.get("alg_max_hold_days") or 25)
        new_pos: dict[str, Any] = {
            "id": pos_id,
            "date_added": today_str,
            "coingecko_id": cand.get("coingecko_id", sym.lower()),
            "symbol": sym,
            "binance_symbol": cand.get("binance_symbol", f"{sym}USDT"),
            "name": cand.get("name", sym),
            "status": "PAPER_TRACKED",
            "auto_registered": True,
            "reference_spot_price": round(float(price), 4),
            "blended_dca_target": cand.get("alg_blended_dca"),
            "dca_tranche_1": cand.get("alg_dca1"),
            "dca_tranche_2": cand.get("alg_dca2"),
            "dca_tranche_3": cand.get("alg_dca3"),
            "cut_loss": float(cand["alg_cut_loss"]),
            "tp1": float(cand["alg_tp1_price"]),
            "tp2": float(cand["alg_tp2_price"]),
            "tp1_exit_pct": float(cand.get("alg_tp1_exit_pct") or 50.0),
            "sim_alloc_pct": float(cand.get("max_position_size_pct") or 5.0),
            "predicted_win_prob": round(float(cand.get("posterior_win_prob_pct") or 60.0) / 100.0, 4),
            "max_hold_days": alg_hold,
            "next_unlock_date": unlock_date,
            "next_unlock_note": unlock_note,
            "thesis_summary": thesis,
            "report_path": rel_report,
        }

        report_md = "\n".join([
            f"# Auto-Paper Spot Note — {cand.get('name', sym)} ({sym})",
            "",
            f"- **Tanggal:** `{today_str}` | **Mode:** `PAPER_TRACKED` (Auto-Log Quant Science v{SCANNER_VERSION})",
            f"- **Skor & Consensus:** `{cand.get('scores', {}).get('total')}/100` | `{cand.get('confidence_tier')}` | PostWin `{cand.get('posterior_win_prob_pct')}%` | DSR `{cand.get('bt_dsr_prob')}` | FF3 `{cand.get('ff3_alpha_annual_pct')}%/yr`",
            f"- **Syariah Pre-Screen:** `{cand.get('shariah_tier')}` — {cand.get('shariah_note', '')}",
            f"- **Execution Plan:** Entry `{fmt_price(price)}` | DCA1 `{cand.get('alg_dca1')}` | DCA2 `{cand.get('alg_dca2')}` | DCA3 `{cand.get('alg_dca3')}` | SL `{fmt_price(cand.get('alg_cut_loss'))}` | Estimasi OU ~`{alg_hold}d` (Time-Stop Auto-Sell OFF; exit via SL/TP1/TP2/Trailing) | TP1 `{fmt_price(cand.get('alg_tp1_price'))}` ({new_pos['tp1_exit_pct']:.0f}%) | TP2 `{fmt_price(cand.get('alg_tp2_price'))}`",
            f"- **4H & Microstructure:** 4H `{cand.get('entry_4h', {}).get('entry_4h_status')}` | Spread `{cand.get('orderbook', {}).get('spread_bps')} bps` | Bid Depth `{fmt_usd(cand.get('orderbook', {}).get('bid_depth_2pct_usd'))}`",
            f"- **Unlock Watch:** `{unlock_date or 'Low Dilution Risk'}` — {unlock_note}",
        ]) + "\n"
        atomic_write_text(BASE_DIR / rel_report, report_md)

        positions = [p for p in positions if p.get("id") != pos_id]
        positions.insert(0, new_pos)
        watchlist["positions"] = positions
        _init_paper_position(today, new_pos, assets_by_sym.get(sym, cand), paper_wallet, radar_alerts, capital_base_usd=base_cap)
        radar_alerts.append(
            f"[AUTO-PAPER REGISTER - {sym}] Finalis lolos Gate otomatis dicatat ke Virtual $10,000 Paper Wallet ({new_pos['sim_alloc_pct']:.1f}% budget)."
        )

        open_syms.add(sym)
        if sec != "UNCLASSIFIED":
            sec_counts[sec] = sec_counts.get(sec, 0) + 1
        dip_active += 1
        active_count += 1
        dip_added += 1
        added_count += 1

    return added_count


def filter_new_entry_candidates(
    pool_candidates: list[dict[str, Any]],
    cooldown_symbols: set[str],
    active_symbols: set[str] | list[str] | None = None,
) -> list[dict[str, Any]]:
    """Exclude symbols still on cooldown or currently held as active open positions."""
    cd_upper = {str(s).upper() for s in (cooldown_symbols or set())}
    open_upper = {str(s).upper() for s in (active_symbols or ())}
    blocked = cd_upper | open_upper
    return [a for a in pool_candidates if str(a.get("symbol") or "").upper() not in blocked]


def _tg_sparkline(values: list[float], width: int = 14) -> str:
    """Render compact Unicode sparkline (▁▂▃▄▅▆▇█) for equity curve visualization."""
    if not values:
        return ""
    pts = [float(v) for v in values[-width:]]
    if len(pts) == 1:
        return "▄"
    lo, hi = min(pts), max(pts)
    bars = "▁▂▃▄▅▆▇█"
    if hi - lo <= 1e-9:
        return "▄" * len(pts)
    return "".join(bars[min(7, max(0, int(round(((v - lo) / (hi - lo)) * 7.0))))] for v in pts)


def _tg_gauge_bar(pct: float, width: int = 10) -> str:
    """Render compact Unicode gauge bar [████████░░]."""
    clamped = max(0.0, min(100.0, float(pct)))
    filled = int(round((clamped / 100.0) * width))
    return f"[{'█' * filled}{'░' * (width - filled)}]"


def _tg_sl_tp_bar(
    live_px: float | None,
    sl_px: float | None,
    tp_px: float | None,
    is_trend: bool = False,
    fl_pct: float = 0.0,
    width: int = 10,
) -> str:
    """Render visual price position bar between SL and TP1/Runner: SL [▓▓▓▓●░░░░░] TP1."""
    if not live_px or not sl_px:
        return ""
    if (not is_trend) and tp_px and float(tp_px) > float(sl_px):
        ratio = max(0.0, min(1.0, (float(live_px) - float(sl_px)) / (float(tp_px) - float(sl_px))))
        r_lbl = "TP1"
    else:
        ratio = max(0.05, min(0.95, 0.45 + (float(fl_pct) / 40.0)))
        r_lbl = "RUN" if is_trend else "TP"
    idx = min(width - 1, max(0, int(round(ratio * (width - 1)))))
    bar = ("▓" * idx) + "●" + ("░" * (width - 1 - idx))
    l_lbl = "CH" if is_trend else "SL"
    return f"{l_lbl} <code>[{bar}]</code> {r_lbl}"


def _format_telegram_html(
    now_str: str,
    macro_status: dict[str, Any],
    stand_aside_info: dict[str, Any],
    top3: list[dict[str, Any]],
    radar_alerts: list[str],
    paper_summary: dict[str, Any],
    audited_positions: list[dict[str, Any]] | None = None,
    portfolio_heat: dict[str, Any] | None = None,
    fng: dict[str, Any] | None = None,
    btc: dict[str, Any] | None = None,
    ic_audit: dict[str, Any] | None = None,
    ranked_pool: list[dict[str, Any]] | None = None,
    discovery_status: dict[str, Any] | None = None,
    trend_top3: list[dict[str, Any]] | None = None,
    equity_curve: list[dict[str, Any]] | None = None,
    near_breakout_radar: list[dict[str, Any]] | None = None,
    macro_countdown: list[dict[str, Any]] | None = None,
    real_money_line: str = "",
    unsupported_symbols: set[str] | None = None,
    macro_cap_sniper: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Build visual Rich-Card HTML (blockquotes, sparkline, gauges, SL->TP1 bars) & plain-text Telegram briefing."""
    e = html.escape
    short_ts = now_str[:16].replace("T", " ")
    regime = str((macro_status or {}).get("regime") or "NORMAL_SPOT_SCAN")
    is_intraday_monitor = regime == "INTRADAY_POSITION_MONITOR"

    def _s_usd(val: float) -> str:
        v = round(float(val), 2)
        if abs(v) < 0.005:
            return "+$0.00"
        return f"+${v:,.2f}" if v > 0.0 else f"-${abs(v):,.2f}"

    def _s_pct(val: float) -> str:
        v = round(float(val), 2)
        if abs(v) < 0.005:
            return "+0.00%"
        return f"+{v:.2f}%" if v > 0.0 else f"-{abs(v):.2f}%"

    init_bal = float(paper_summary.get("initial_balance_usd", 10000.0))
    cash_bal = float(paper_summary.get("cash_balance_usd", init_bal))
    cash_pct = (cash_bal / init_bal * 100.0) if init_bal > 0.0 else 0.0
    cost_basis = float(paper_summary.get("invested_cost_basis_usd", 0.0))
    unr_val = float(paper_summary.get("unrealized_value_usd", cost_basis))
    if "unrealized_pnl_usd" in paper_summary:
        unr_pnl = float(paper_summary.get("unrealized_pnl_usd") or 0.0)
        if "unrealized_value_usd" not in paper_summary:
            unr_val = cost_basis + unr_pnl
    else:
        unr_pnl = unr_val - cost_basis
    float_pct_tot = (unr_pnl / cost_basis * 100.0) if cost_basis > 0.0 else 0.0
    eq_gross = float(paper_summary.get("total_equity_usd", cash_bal + unr_val))
    roi_gross = float(paper_summary.get("total_roi_pct", ((eq_gross - init_bal) / init_bal * 100.0) if init_bal > 0 else 0.0))
    eq_net = float(paper_summary.get("net_after_fees_equity_usd", eq_gross))
    roi_net = float(paper_summary.get("net_after_fees_roi_pct", roi_gross))
    cum_pnl_usd = eq_net - init_bal
    realized_net = float(paper_summary.get("net_realized_pnl_usd", 0.0))
    fees_paid = float(paper_summary.get("total_fees_paid_usd", 0.0))
    day_d_usd = float(paper_summary.get("daily_pnl_delta_usd", 0.0))
    day_d_pct = float(paper_summary.get("daily_pnl_delta_pct", 0.0))
    cyc_d_usd = float(paper_summary.get("cycle_pnl_delta_usd", 0.0))
    cyc_d_pct = float(paper_summary.get("cycle_pnl_delta_pct", 0.0))

    act_ico = "🟢" if round(unr_pnl, 2) >= 0.0 else "🔴"
    cum_ico = "🟢" if round(cum_pnl_usd, 2) >= 0.0 else "🔴"
    day_ico = "🟢" if round(day_d_usd, 2) >= 0.0 else "🔴"

    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    active_pos = [
        p
        for p in (audited_positions or [])
        if p.get("status") in open_statuses and not p.get("closed_at")
    ]

    hdr_title = "⏱️ <b>MONITOR POSISI SPOT (3H)</b>" if is_intraday_monitor else f"🧭 <b>QUANT SCIENCE v{e(SCANNER_VERSION)} — BRIEF HARIAN</b>"
    plain_hdr = f"MONITOR POSISI SPOT ({short_ts})" if is_intraday_monitor else f"QUANT SCIENCE v{SCANNER_VERSION} — BRIEF HARIAN ({short_ts})"

    eq_vals = [float(pt.get("equity_usd", init_bal)) for pt in (equity_curve or []) if pt.get("equity_usd") is not None]
    if eq_vals:
        eq_vals[-1] = eq_net
    spark_s = f"  <code>{_tg_sparkline(eq_vals, 14)}</code>" if len(eq_vals) >= 2 else ""

    wallet_card: list[str] = [
        f"💎 <b>Ekuitas Net Live:</b> <b>${eq_net:,.2f}</b> ({cum_ico} <b>{_s_pct(roi_net)}</b> / <code>{e(_s_usd(cum_pnl_usd))}</code>){spark_s}",
    ]
    plain_lines: list[str] = [
        plain_hdr,
        f"Ekuitas Net Live: ${eq_net:,.2f} ({_s_pct(roi_net)} / {_s_usd(cum_pnl_usd)})",
    ]

    if "daily_pnl_delta_usd" in paper_summary or "cycle_pnl_delta_usd" in paper_summary:
        wallet_card.append(
            f"📊 <b>Gerak P/L:</b> Hari Ini {day_ico} <code>{e(_s_usd(day_d_usd))}</code> (<code>{_s_pct(day_d_pct)}</code>) • Δ Cek <code>{e(_s_usd(cyc_d_usd))}</code> (<code>{_s_pct(cyc_d_pct)}</code>)"
        )
        plain_lines.append(
            f"Gerak P/L: Hari Ini {_s_usd(day_d_usd)} ({_s_pct(day_d_pct)}) | Delta Cek {_s_usd(cyc_d_usd)} ({_s_pct(cyc_d_pct)})"
        )

    wallet_card.extend([
        f"💵 <b>Cash:</b> ${cash_bal:,.2f} <code>{_tg_gauge_bar(cash_pct, 8)}</code> <code>{cash_pct:.1f}%</code> • <b>Realized:</b> <code>{e(_s_usd(realized_net))}</code>",
        f"📦 <b>Di Aset (Live MTM):</b> Modal ${cost_basis:,.2f} → Kini <b>${unr_val:,.2f}</b> ({act_ico} <b>{e(_s_usd(unr_pnl))}</b> / <code>{_s_pct(float_pct_tot)}</code>)",
    ])
    plain_lines.extend([
        f"Cash: ${cash_bal:,.2f} ({cash_pct:.1f}%) | Realized: {_s_usd(realized_net)} (Fee ${fees_paid:,.2f})",
        f"Di Aset (Live MTM): Modal ${cost_basis:,.2f} -> Kini ${unr_val:,.2f} ({_s_usd(unr_pnl)} / {_s_pct(float_pct_tot)})",
    ])

    heat = portfolio_heat or {}
    if heat.get("current_heat_pct") is not None:
        h_cur = float(heat.get("current_heat_pct") or 0.0)
        h_max = float(heat.get("max_heat_pct") or 10.0)
        h_ratio = (h_cur / h_max * 100.0) if h_max > 0.0 else 0.0
        max_slots = int(heat.get("max_active_positions") or 6)
        iso_str = ""
        if heat.get("isolated_sleeve_heat") and float(heat.get("dip_heat_pct") or 0.0) > 0.0:
            iso_str = f" (Dip Iso <code>{float(heat['dip_heat_pct']):.2f}%/{float(heat.get('dip_max_heat_pct') or 3.0):.1f}%</code>)"
        cb_str = " • ⚠️ <b>EqCurve EMA20 0.65×</b>" if heat.get("circuit_breaker_active") else ""
        wallet_card.append(
            f"🛡️ <b>Risiko:</b> Heat <code>{_tg_gauge_bar(h_ratio, 6)}</code> <code>{h_cur:.2f}%/{h_max:.1f}%</code>{iso_str} • Slot <code>{len(active_pos)}/{max_slots}</code>{cb_str}"
        )

    tg_lines: list[str] = [
        f"{hdr_title} • <code>{e(short_ts)}</code>",
        "<blockquote>" + "\n".join(wallet_card) + "</blockquote>",
    ]

    # Section 2: Market Compass (BTC, EMA50 gate, Sentiment, Liquidity)
    if isinstance(btc, dict) and btc.get("price") is not None:
        b_px = float(btc["price"])
        b_chg = btc.get("change_24h_pct")
        if b_chg is None and btc.get("ret1d") is not None:
            b_chg = float(btc["ret1d"]) * 100.0
        b_chg_s = f" ({_s_pct(float(b_chg))} 24h)" if b_chg is not None else ""
        b_rsi = btc.get("rsi_1d_closed")
        b_rsi_s = f" • RSI <code>{float(b_rsi):.1f}</code>" if b_rsi is not None else ""
        b_ema_s = ""
        if (macro_status or {}).get("btc_above_ema50") is True:
            b_ema_s = " • <code>BTC &gt; EMA50</code> ✅"
        elif (macro_status or {}).get("btc_above_ema50") is False:
            b_ema_s = " • <code>BTC &lt; EMA50</code> ⚠️ (War-Chest Bear)"
        fng_s = ""
        if isinstance(fng, dict) and fng.get("value") is not None:
            fng_s = f" • F&amp;G <code>{e(str(fng['value']))}</code> (<i>{e(str(fng.get('classification') or ''))}</i>)"
        tg_lines.extend(["", f"🌍 <b>Kompas Pasar:</b> BTC <b>{e(fmt_price(b_px))}</b>{e(b_chg_s)}{b_ema_s}{b_rsi_s}{fng_s}"])
        plain_lines.append(f"Kompas Pasar: BTC {fmt_price(b_px)}{b_chg_s}")

    if not is_intraday_monitor:
        reg_labels = {
            "NORMAL_SPOT_SCAN": "🟢 NORMAL SPOT — Pasar sehat, Trend Breakout 6-Slot aktif",
            "CAUTIOUS_MACRO_WATCH": "🟡 WASPADA MAKRO — Rilis FOMC/CPI dekat, entry selektif",
            "OVERHEATED_BULL_PEAK": "🟠 PUNCAK EUFORIA — Seleksi ketat Trend Breakout valid",
            "EXTREME_RISK_OFF": "🔴 EXTREME RISK-OFF — Proteksi modal, tahan entry baru",
            "MACRO_EVENT_BLACKOUT": "🔴 BLACKOUT FOMC/CPI (H-2) — Parkir kas, tunggu volatilitas reda",
        }
        reg_desc = reg_labels.get(regime, f"<code>{e(regime)}</code>")
        br_pct = (macro_status or {}).get("breadth_above_ema50_pct")
        hmm_p = ((macro_status or {}).get("hmm_regime") or {}).get("hmm_stress_prob_pct")
        extra_m: list[str] = []
        if br_pct is not None:
            extra_m.append(f"Breadth &gt;EMA50 <code>{float(br_pct):.0f}%</code>")
        if hmm_p is not None:
            extra_m.append(f"HMM Stress <code>{float(hmm_p):.0f}%</code>")
        sc_d30 = (macro_status or {}).get("stablecoin_supply_30d_delta_pct")
        if sc_d30 is not None:
            extra_m.append(f"Stablecoin 30D <code>{_s_pct(float(sc_d30))}</code>")
        extra_s = (" • " + " • ".join(extra_m)) if extra_m else ""
        tg_lines.append(f"🧭 <b>Rezim:</b> {reg_desc}{extra_s}")

        # Section 3: Daily Trade Decision & Actionable Reasoning
        tr_picks = list(trend_top3 or [])
        dp_picks = list(top3 or [])
        unsupp_set = {str(x).upper() for x in unsupported_symbols} if unsupported_symbols is not None else {"ZEC"}
        sa_active = bool((stand_aside_info or {}).get("active", not (tr_picks or dp_picks)))
        sa_reason = str((stand_aside_info or {}).get("reason") or "").strip()

        cap_trig_tg = bool((macro_cap_sniper or {}).get("triggered"))
        cap_tgts_tg = [str(s).upper() for s in ((macro_cap_sniper or {}).get("targets") or ["BTC"]) if s]
        tg_lines.append("")
        if cap_trig_tg or (not sa_active and (tr_picks or dp_picks)):
            hdr_dec = "🎯 <b>KEPUTUSAN TRADE HARIAN: #6A CAP SNIPER AKTIF</b>" if (cap_trig_tg and not (tr_picks or dp_picks)) else "🎯 <b>KEPUTUSAN TRADE HARIAN: SINYAL ENTRY LOLOS GATE</b>"
            tg_lines.append(hdr_dec)
            plain_lines.append("KEPUTUSAN HARIAN: #6A CAP SNIPER AKTIF" if (cap_trig_tg and not (tr_picks or dp_picks)) else "KEPUTUSAN HARIAN: SINYAL ENTRY LOLOS GATE")
            if cap_trig_tg:
                c_dd = (macro_cap_sniper or {}).get("btc_dd_from_ath_pct")
                c_px = (macro_cap_sniper or {}).get("btc_price")
                c_dd_s = f" (BTC {float(c_dd):+.1f}% dari ATH 2Y)" if c_dd is not None else ""
                tg_lines.append(
                    f"• 🎯 <b>{'+'.join(cap_tgts_tg)}</b> <code>[CAP SNIPER #6A]</code> @ <b>{e(fmt_price(c_px))}</b>\n"
                    f"  └ Alasan: Kapitulasi Makro{e(c_dd_s)} | Cicilan 1/3 dari 20% kas · Macro Trail <code>-22%</code> (aktif &gt; EMA200 &amp; ≥+25%)"
                )
                plain_lines.append(f"- [CAP SNIPER] {'+'.join(cap_tgts_tg)} @ {fmt_price(c_px)}{c_dd_s} | Macro Trail -22%")
            displayed_tr_syms: set[str] = set()
            tr_has_unsupp = False
            for c in tr_picks[:2]:
                csym = str(c.get("symbol") or "?")
                displayed_tr_syms.add(csym.upper())
                is_u = csym.upper() in unsupp_set
                if is_u:
                    tr_has_unsupp = True
                cpx = c.get("price")
                csl = c.get("chandelier_stop_price")
                cbo = c.get("donchian_breakout_pct")
                ccmf = c.get("cmf_20d")
                sl_pct_s = f" ({((float(csl) - float(cpx)) / float(cpx) * 100.0):.1f}%)" if (cpx and csl) else ""
                bo_s = f"+{float(cbo):.2f}% di atas High 16D" if cbo is not None else "Donchian 16D Breakout"
                cmf_s = f" • CMF {float(ccmf):+.2f}" if ccmf is not None else ""
                u_tag = " ⚠️ <i>(Non-Tokocrypto _USDT)</i>" if is_u else ""
                tg_lines.append(
                    f"• 🚀 <b>{e(csym)}</b> <code>[TREND BREAKOUT]</code>{u_tag} @ <b>{e(fmt_price(cpx))}</b>\n"
                    f"  └ Alasan: {e(bo_s)}{e(cmf_s)} | Chandelier SL <code>{e(fmt_price(csl))}</code>{e(sl_pct_s)} (Runner tanpa batas TP)"
                )
                plain_lines.append(f"- [TREND] {csym}{' [Non-Tokocrypto]' if is_u else ''} @ {fmt_price(cpx)} | Chandelier SL {fmt_price(csl)}")
            if tr_has_unsupp:
                tr_subs = [x for x in tr_picks if str(x.get("symbol") or "").upper() not in unsupp_set][:2]
                if tr_subs:
                    for sub in tr_subs:
                        ssym = str(sub.get("symbol") or "?")
                        if ssym.upper() not in displayed_tr_syms:
                            spx = sub.get("price")
                            ssl = sub.get("chandelier_stop_price")
                            tg_lines.append(
                                f"  └ 🔄 <b>Pengganti Tokocrypto _USDT:</b> 🚀 <b>{e(ssym)}</b> @ <b>{e(fmt_price(spx))}</b> "
                                f"| Chandelier SL <code>{e(fmt_price(ssl))}</code>"
                            )
                            plain_lines.append(f"  * Pengganti Tokocrypto: {ssym} @ {fmt_price(spx)} | Chandelier SL {fmt_price(ssl)}")
                else:
                    tg_lines.append("  └ ⚠️ <i>Belum ada pengganti Tokocrypto _USDT yang lolos hari ini — tahan kas.</i>")
                    plain_lines.append("  * Belum ada pengganti Tokocrypto _USDT hari ini.")
            for c in dp_picks[:2]:
                csym = str(c.get("symbol") or "?")
                cpx = c.get("price")
                calloc = c.get("max_position_size_pct")
                csl = c.get("alg_cut_loss")
                ctp1 = c.get("alg_tp1_price")
                ctp2 = c.get("alg_tp2_price")
                cconv = c.get("conviction_index")
                cscore = (c.get("scores") or {}).get("total")
                cpw = c.get("posterior_win_prob_pct")
                u_tag = " ⚠️ <i>(Non-Tokocrypto _USDT)</i>" if csym.upper() in unsupp_set else ""
                tg_lines.append(
                    f"• 🎯 <b>{e(csym)}</b> <code>[DIP REVERSION]</code>{u_tag} @ <b>{e(fmt_price(cpx))}</b> (Alokasi <code>{calloc}%</code>)\n"
                    f"  └ Kualitas: Conv <code>{cconv}</code> • Skor <code>{cscore}/100</code> • WinProb <code>{cpw}%</code>\n"
                    f"  └ Rencana: SL <code>{e(fmt_price(csl))}</code> • TP1 <code>{e(fmt_price(ctp1))}</code> • TP2 <code>{e(fmt_price(ctp2))}</code>"
                )
                plain_lines.append(f"- [DIP] {csym} @ {fmt_price(cpx)} (Alloc {calloc}% | SL {fmt_price(csl)} | TP1 {fmt_price(ctp1)})")
        else:
            why_txt = sa_reason or "Belum ada koin yang lolos seluruh filter kualitas & mikrostruktur hari ini."
            tg_lines.append("⏸️ <b>KEPUTUSAN TRADE HARIAN: TAHAN KAS (STAND ASIDE)</b>")
            tg_lines.append(f"• <b>Mengapa tidak beli:</b> {e(why_txt)}")
            plain_lines.append(f"KEPUTUSAN HARIAN: TAHAN KAS — {why_txt}")
            open_sym_set = {str(p.get("symbol") or "").upper() for p in active_pos}
            watch_pool = [
                a for a in (ranked_pool or [])
                if not a.get("benchmark") and str(a.get("symbol") or "").upper() not in open_sym_set
            ][:2]
            if watch_pool:
                w_parts: list[str] = []
                for wa in watch_pool:
                    wsym = str(wa.get("symbol") or "?")
                    wpx = fmt_price(wa.get("price"))
                    wsc = (wa.get("scores") or {}).get("total")
                    wpw = wa.get("posterior_win_prob_pct")
                    wrej = (wa.get("eligibility_reject_reasons") or ["Menunggu konfirmasi sinyal"])[0]
                    w_parts.append(f"<b>{e(wsym)}</b> ({e(wpx)}, Skor <code>{wsc}</code>, Win <code>{wpw}%</code> — <i>{e(str(wrej))}</i>)")
                tg_lines.append("• 👀 <b>Pantauan Terdekat:</b> " + " | ".join(w_parts))

    # Section 4: Key Execution Events & Intraday Alerts (auto-paper buy, TP, SL, DCA, Chandelier ratchet, DCA freeze)
    notable_tags = (
        "[AUTO-PAPER REGISTER",
        "[AUTO-PAPER TREND",
        "[AUTO-PAPER ROTATION",
        "[PYRAMID ADD-ON",
        "[STATE TRANSITION",
        "[CHANDELIER TRAIL",
        "[TRAILING STOP LOCK",
        "[PAPER SIM DCA",
        "[DCA FREEZE",
        "[WICK WARNING",
        "[MACRO RECOVERY SIGNAL",
        "[UNIVERSE HEALTH FREEZE",
    )
    action_events = [a for a in (radar_alerts or []) if any(t in a for t in notable_tags)]
    if action_events:
        tg_lines.extend(["", f"⚡ <b>Aksi &amp; Event Siklus Ini ({len(action_events)}):</b>"])
        plain_lines.append(f"Aksi & Event ({len(action_events)}):")
        for ev in action_events[:4]:
            tg_lines.append(f"• {e(ev)}")
            plain_lines.append(f"- {ev}")

    # Section 5: Active Positions with full Live MTM $ Value, $ PnL, Price Path & SL/TP Distances
    tg_lines.extend(["", f"📌 <b>Aset Aktif ({len(active_pos)}):</b>"])
    plain_lines.append(f"Aset Aktif ({len(active_pos)}):")

    if not active_pos:
        tg_lines.append("• Belum ada aset aktif — 100% modal aman di Cash menunggu sinyal berikutnya.")
        plain_lines.append("- Belum ada aset aktif.")
    else:
        for idx_p, pos in enumerate(active_pos, start=1):
            sym = str(pos.get("symbol", "?"))
            pos_cost = float(pos.get("cost_basis_remaining_usd") or pos.get("invested_usd") or 0.0)
            fl_usd = float(pos.get("unrealized_pnl_usd") or 0.0)
            pos_val = float(pos.get("unrealized_value_usd") if pos.get("unrealized_value_usd") is not None else (pos_cost + fl_usd))
            if pos.get("floating_pnl_pct") is not None:
                fl_pct = float(pos["floating_pnl_pct"])
            elif pos_cost > 0.0:
                fl_pct = (fl_usd / pos_cost) * 100.0
            else:
                fl_pct = 0.0
            fl_ico = "🟢" if round(fl_pct, 2) >= 0.0 else "🔴"

            slv_raw = str(pos.get("strategy_sleeve") or "DIP_REVERSION").upper()
            is_trend_p = slv_raw in {"TREND_BREAKOUT", "MOM_ROTATION", "CAP_SNIPER"}
            tranches = pos.get("tranches_filled") or [1]
            if slv_raw == "TREND_BREAKOUT":
                tr_tag = "TREND•PYR" if pos.get("pyramided") else "TREND"
            elif slv_raw == "MOM_ROTATION":
                tr_tag = "MOM-ROT"
            elif slv_raw == "CAP_SNIPER":
                tr_tag = f"CAP {len(tranches)}/3"
            else:
                tr_tag = f"DIP T{len(tranches)}/3"
            if pos.get("tp1_partial_executed") or pos.get("status") == "TP1_HIT":
                tr_tag += "•TP1✅"
            age_d = pos.get("days_since_added")
            age_s = f" • H+{int(age_d)}d" if age_d is not None else ""

            avg_p = pos.get("avg_entry_price") or pos.get("reference_spot_price")
            live_p = pos.get("live_price")
            sl_p = pos.get("cut_loss")
            tp1_p = pos.get("tp1")
            tp2_p = pos.get("tp2")

            tg_lines.append(
                f"{idx_p}. {fl_ico} <b>{e(sym)}</b> <code>[{e(tr_tag)}{e(age_s)}]</code> — "
                f"Modal ${pos_cost:,.2f} → <b>${pos_val:,.2f}</b> (<b>{e(_s_usd(fl_usd))}</b> / <b>{_s_pct(fl_pct)}</b>)"
            )
            plain_lines.append(
                f"{idx_p}. {sym} [{tr_tag}] — Modal ${pos_cost:,.2f} -> ${pos_val:,.2f} ({_s_usd(fl_usd)} / {_s_pct(fl_pct)})"
            )

            detail_parts: list[str] = []
            if avg_p and live_p:
                detail_parts.append(f"Harga <code>{e(fmt_price(float(avg_p)))}</code>→<b>{e(fmt_price(float(live_p)))}</b>")
            if sl_p:
                sl_f = float(sl_p)
                sl_lbl = "Macro Trail" if slv_raw == "CAP_SNIPER" else ("Chandelier" if is_trend_p else "SL")
                sl_d = f" ({((sl_f - float(live_p)) / float(live_p) * 100.0):+.1f}%)" if live_p else ""
                detail_parts.append(f"{sl_lbl} <code>{e(fmt_price(sl_f))}</code>{e(sl_d)}")
            elif slv_raw == "CAP_SNIPER":
                detail_parts.append("Macro Trail <code>-22%</code> (<i>Aktif &gt; EMA200</i>)")
            if is_trend_p:
                detail_parts.append("Runner <i>Uncapped</i>")
            elif tp1_p and not pos.get("tp1_partial_executed"):
                tp1_f = float(tp1_p)
                tp1_d = f" ({((tp1_f - float(live_p)) / float(live_p) * 100.0):+.1f}%)" if live_p else ""
                detail_parts.append(f"TP1 <code>{e(fmt_price(tp1_f))}</code>{e(tp1_d)}")
            elif tp2_p:
                tp2_f = float(tp2_p)
                tp2_d = f" ({((tp2_f - float(live_p)) / float(live_p) * 100.0):+.1f}%)" if live_p else ""
                detail_parts.append(f"TP2 <code>{e(fmt_price(tp2_f))}</code>{e(tp2_d)}")
            if detail_parts:
                tg_lines.append("   └ " + " • ".join(detail_parts))
            prog_bar = _tg_sl_tp_bar(
                float(live_p) if live_p else None,
                float(sl_p) if sl_p else None,
                float(tp1_p or tp2_p) if (tp1_p or tp2_p) else None,
                is_trend=is_trend_p,
                fl_pct=fl_pct,
                width=10,
            )
            if prog_bar:
                tg_lines.append(f"   └ {prog_bar}")

    if not is_intraday_monitor:
        if near_breakout_radar:
            nb_items = []
            for nb in near_breakout_radar[:3]:
                t_ic = "🔥" if nb.get("tier") == "IMMINENT" else ("⚡" if nb.get("tier") == "HOT" else "👀")
                nb_items.append(f"{t_ic}<b>{e(str(nb.get('symbol')))}</b> (<code>-{nb.get('dist_to_dc20_pct')}%</code>, ER <code>{nb.get('kaufman_er')}</code>)")
            tg_lines.append(f"\n🔭 <b>Near-Breakout Radar (≤5% DC16):</b> " + " · ".join(nb_items))
        if macro_countdown:
            mc0 = macro_countdown[0]
            mc_ic = "⛔" if mc0.get("status") == "BLACKOUT" else ("⚠️" if mc0.get("status") == "WARNING" else "📅")
            tg_lines.append(
                f"{mc_ic} <b>Next Macro:</b> <code>{e(str(mc0.get('countdown_label')))}</code> — "
                f"{e(str(mc0.get('name')))} ({e(str(mc0.get('date')))})"
            )
        if real_money_line:
            tg_lines.append(real_money_line)

    tg_html = "\n".join(tg_lines)
    plain_text = "\n".join(plain_lines)
    return tg_html, plain_text


def _split_telegram_chunks(text: str, max_len: int = 3800) -> list[str]:
    """Split long Telegram HTML/plain messages cleanly along newline boundaries with Part labels."""
    if not text or len(text) <= max_len:
        return [text] if text else []

    body_budget = max(400, max_len - 40)
    raw_chunks: list[str] = []
    cur_lines: list[str] = []
    cur_len = 0

    for line in text.split("\n"):
        if len(line) > body_budget:
            if cur_lines:
                raw_chunks.append("\n".join(cur_lines))
                cur_lines = []
                cur_len = 0
            words = line.split(" ")
            part = ""
            for w in words:
                sep = " " if part else ""
                if len(part) + len(sep) + len(w) <= body_budget:
                    part += sep + w
                else:
                    if part:
                        raw_chunks.append(part)
                    if len(w) > body_budget:
                        for idx_c in range(0, len(w), body_budget):
                            raw_chunks.append(w[idx_c : idx_c + body_budget])
                        part = ""
                    else:
                        part = w
            if part:
                cur_lines = [part]
                cur_len = len(part)
            continue

        add_len = len(line) + (1 if cur_lines else 0)
        if cur_len + add_len <= body_budget:
            cur_lines.append(line)
            cur_len += add_len
        else:
            if cur_lines:
                raw_chunks.append("\n".join(cur_lines))
            cur_lines = [line]
            cur_len = len(line)

    if cur_lines:
        raw_chunks.append("\n".join(cur_lines))

    total = len(raw_chunks)
    if total <= 1:
        return raw_chunks
    return [f"<b>[Part {idx}/{total}]</b>\n{chunk}" for idx, chunk in enumerate(raw_chunks, start=1)]


def _send_telegram_photo(tg_token: str, tg_chat: str, png_bytes: bytes, caption: str = "") -> None:
    """Upload a PNG image to Telegram Bot API sendPhoto using pure stdlib multipart/form-data."""
    boundary = "----AntigravityQuantDashboardBoundary"
    parts: list[bytes] = []
    for name, val in (("chat_id", tg_chat), ("parse_mode", "HTML"), ("caption", caption[:950])):
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode("utf-8")
        )
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"dashboard.png\"\r\n"
        f"Content-Type: image/png\r\n\r\n".encode("utf-8")
        + png_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{tg_token}/sendPhoto",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=12):
        pass


def format_monthly_discovery_telegram(
    discovery_status: dict[str, Any],
    version: str = SCANNER_VERSION,
) -> str:
    """Format rich Telegram HTML briefing summarizing Monthly Top-100 Discovery & Auto-Universe Rebalance."""
    e = html.escape
    upd = discovery_status.get("universe_update") or {}
    added = upd.get("added") or []
    pruned = upd.get("pruned") or []
    protected = upd.get("kept_protected_open") or []
    before_n = int(upd.get("universe_count_before") or len(UNIVERSE))
    after_n = int(upd.get("universe_count_after") or len(UNIVERSE))
    eval_n = int(discovery_status.get("evaluated_count") or 0)
    excl_n = int(discovery_status.get("excluded_count") or 0)
    reason = str(discovery_status.get("reason") or "Monthly Top-100 Discovery")

    lines = [
        f"🔄 <b>MONTHLY TOP-100 DISCOVERY &amp; AUTO-UNIVERSE — v{e(version)}</b>",
        f"<i>{e(reason)}</i>",
        "",
        "<blockquote>",
        f"📊 <b>Ringkasan Scan Top-100:</b> <code>{eval_n}</code> lolos evaluasi • <code>{excl_n}</code> tersaring (stablecoin/meme/ribawi/non-spot)",
        f"🌐 <b>Total UNIVERSE:</b> <code>{before_n}</code> → <b>{after_n}</b> koin (<code>+{len(added)}</code> masuk / <code>-{len(pruned)}</code> keluar)",
    ]
    if added:
        lines.append("")
        lines.append(f"✅ <b>Koin Baru Masuk UNIVERSE ({len(added)}):</b>")
        for a in added[:6]:
            tko_s = "✅ TKO" if a.get("tokocrypto_supported") else "⚠️ Non-TKO"
            ev_v = a.get("bt_expectancy_pct")
            ev_s = f" · EV {float(ev_v):+.1f}%" if ev_v is not None else ""
            lines.append(
                f"   • <b>{e(str(a.get('symbol')))}</b> (#{a.get('rank')}) — Skor <code>{a.get('discovery_score')}/100</code>{e(ev_s)} · {tko_s}"
            )
    else:
        lines.append("✅ <b>Koin Baru Masuk:</b> 0 (belum ada kandidat baru yang melampaui ambang kualitas bulan ini)")

    if pruned:
        lines.append("")
        lines.append(f"🧹 <b>Koin Keluar / Pruned ({len(pruned)}):</b>")
        for p in pruned[:6]:
            lines.append(f"   • <b>{e(str(p.get('symbol')))}</b> — {e(str(p.get('reason') or 'Jatuh di luar Top-125'))}")

    if protected:
        lines.append(f"🛡️ <b>Dilindungi (Posisi Masih Terbuka):</b> <code>{e(', '.join(protected))}</code>")

    top_cands = discovery_status.get("top_candidates") or []
    added_syms = {str(a.get("symbol") or "").upper() for a in added}
    runners_up = [c for c in top_cands if str(c.get("symbol") or "").upper() not in added_syms][:3]
    if runners_up:
        ru_str = " | ".join(f"{c.get('symbol')}(#{c.get('rank')}, {c.get('score')}/100)" for c in runners_up)
        lines.append(f"👀 <b>Cadangan Teratas:</b> {e(ru_str)}")

    lines.append("</blockquote>")
    lines.append("<i>Detail lengkap tersimpan di reports/DISCOVERY_RADAR.md &amp; config/universe_registry.json.</i>")
    return "\n".join(lines)


def dispatch_notifications(
    config: dict[str, Any],
    now_str: str,
    macro_status: dict[str, Any],
    stand_aside_info: dict[str, Any],
    top3: list[dict[str, Any]],
    radar_alerts: list[str],
    paper_summary: dict[str, Any],
    warnings: list[str],
    audited_positions: list[dict[str, Any]] | None = None,
    portfolio_heat: dict[str, Any] | None = None,
    fng: dict[str, Any] | None = None,
    btc: dict[str, Any] | None = None,
    ic_audit: dict[str, Any] | None = None,
    ranked_pool: list[dict[str, Any]] | None = None,
    discovery_status: dict[str, Any] | None = None,
    trend_top3: list[dict[str, Any]] | None = None,
    equity_curve: list[dict[str, Any]] | None = None,
    near_breakout_radar: list[dict[str, Any]] | None = None,
    macro_countdown: list[dict[str, Any]] | None = None,
    real_money_line: str = "",
    unsupported_symbols: set[str] | None = None,
    macro_cap_sniper: dict[str, Any] | None = None,
) -> None:
    """Optionally push cleanly formatted daily scan summary & virtual allocation alerts to Telegram/Discord."""
    notif = config.get("notifications") or {}
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN") or notif.get("telegram_bot_token") or ""
    tg_chat = os.environ.get("TELEGRAM_CHAT_ID") or notif.get("telegram_chat_id") or ""
    dc_url = os.environ.get("DISCORD_WEBHOOK_URL") or notif.get("discord_webhook_url") or ""
    enabled = bool(notif.get("enabled") or (tg_token and tg_chat) or dc_url)
    if not enabled or not ((tg_token and tg_chat) or dc_url):
        return

    transitions = [
        a
        for a in radar_alerts
        if "[STATE TRANSITION" in a
        or "[CHANDELIER TRAIL" in a
        or "[CAP SNIPER TRAIL" in a
        or "[AUTO-PAPER CAP SNIPER" in a
        or "[TRAILING STOP LOCK" in a
        or "[AUTO-PAPER REGISTER" in a
        or "[PAPER SIM DCA" in a
        or "[DCA FREEZE" in a
        or "[WICK WARNING" in a
        or "[TIME-STOP" in a
        or "[TURBULENCE SHOCK" in a
        or "[BOOTSTRAP DISCOVERY" in a
        or "[MACRO RECOVERY SIGNAL" in a
        or "[UNIVERSE DRIFT AUDIT" in a
        or "[UNIVERSE HEALTH FREEZE" in a
    ]
    if notif.get("notify_on_state_transition_only") and not transitions:
        return

    tg_html, plain_text = _format_telegram_html(
        now_str,
        macro_status,
        stand_aside_info,
        top3,
        radar_alerts,
        paper_summary,
        audited_positions=audited_positions,
        portfolio_heat=portfolio_heat,
        fng=fng,
        btc=btc,
        ic_audit=ic_audit,
        ranked_pool=ranked_pool,
        discovery_status=discovery_status,
        trend_top3=trend_top3,
        equity_curve=equity_curve,
        near_breakout_radar=near_breakout_radar,
        macro_countdown=macro_countdown,
        real_money_line=real_money_line,
        unsupported_symbols=unsupported_symbols,
        macro_cap_sniper=macro_cap_sniper,
    )

    if tg_token and tg_chat:
        # Optional Visual Dark-Mode PNG Dashboard (sendPhoto) before rich-card HTML briefing
        if bool(notif.get("send_dashboard_image", True)):
            try:
                import telegram_visuals as _tg_vis

                png_bytes = _tg_vis.render_dashboard_png(
                    now_str=now_str,
                    version=SCANNER_VERSION,
                    macro_status=macro_status,
                    stand_aside_info=stand_aside_info,
                    paper_summary=paper_summary,
                    audited_positions=audited_positions,
                    portfolio_heat=portfolio_heat,
                    fng=fng,
                    btc=btc,
                    equity_curve=equity_curve,
                    top3=top3,
                    trend_top3=trend_top3,
                    macro_cap_sniper=macro_cap_sniper,
                    ema_span=int(config.get("equity_curve_ema_days", DEFAULT_CONFIG["equity_curve_ema_days"])),
                    max_slots=int(config.get("trend_sleeve_max_slots", DEFAULT_CONFIG["trend_sleeve_max_slots"])),
                )
                if png_bytes:
                    try:
                        (REPORTS_DIR / "telegram_dashboard_latest.png").write_bytes(png_bytes)
                    except Exception:
                        pass
                    eq_n = float(paper_summary.get("net_after_fees_equity_usd", paper_summary.get("total_equity_usd", 10000.0)))
                    roi_n = float(paper_summary.get("net_after_fees_roi_pct", paper_summary.get("total_roi_pct", 0.0)))
                    day_d = float(paper_summary.get("daily_pnl_delta_usd", 0.0))
                    cap = (
                        f"📊 <b>Quant Science v{SCANNER_VERSION} Dashboard</b> • "
                        f"Ekuitas Net <b>${eq_n:,.2f}</b> (<code>{roi_n:+.2f}%</code>) • Hari Ini <code>{day_d:+,.2f}$</code>"
                    )
                    _send_telegram_photo(tg_token, tg_chat, png_bytes, caption=cap)
            except Exception:
                pass

        html_chunks = _split_telegram_chunks(tg_html, max_len=3800)
        try:
            for chunk in html_chunks:
                payload = json.dumps(
                    {
                        "chat_id": tg_chat,
                        "text": chunk,
                        "parse_mode": "HTML",
                        "disable_web_page_preview": True,
                    }
                ).encode("utf-8")
                req = urllib.request.Request(
                    f"https://api.telegram.org/bot{tg_token}/sendMessage",
                    data=payload,
                    headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=8):
                    pass
        except Exception as exc:
            try:
                for pchunk in _split_telegram_chunks(plain_text, max_len=3800):
                    clean_p = pchunk.replace("<b>", "").replace("</b>", "")
                    fallback_payload = json.dumps({"chat_id": tg_chat, "text": clean_p}).encode("utf-8")
                    req_fb = urllib.request.Request(
                        f"https://api.telegram.org/bot{tg_token}/sendMessage",
                        data=fallback_payload,
                        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
                        method="POST",
                    )
                    with urllib.request.urlopen(req_fb, timeout=8):
                        pass
            except Exception:
                warnings.append(f"[WEBHOOK WARNING] Gagal kirim notifikasi Telegram: {exc}")

    if dc_url:
        try:
            payload = json.dumps({"content": plain_text[:1900]}).encode("utf-8")
            req = urllib.request.Request(
                dc_url,
                data=payload,
                headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8):
                pass
        except Exception as exc:
            warnings.append(f"[WEBHOOK WARNING] Gagal kirim notifikasi Discord: {exc}")


def run_scan(
    dry_run: bool = False,
    auto_paper_override: bool | None = None,
    trigger_discovery: bool = False,
    auto_discovery_override: bool | None = None,
    portfolio_backtest_override: bool | None = None,
) -> None:
    """Execute Quant Science v11.4 scan, synchronized 1500D backtest/CPCV, calibration, guards, auto-paper logging, and archiver."""
    if not dry_run:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).astimezone()
    today = now.date()

    config = load_scanner_config()
    watchlist = load_json(WATCHLIST_PATH, {"cooldown_days": 14, "paper_cooldown_days": 5, "positions": []})
    paper_wallet = load_json(PAPER_WALLET_PATH, default_paper_wallet())
    paper_wallet["paper_fee_bps"] = float(config.get("paper_fee_bps", 12.5))
    paper_wallet["deduct_fees_from_cash"] = bool(config.get("deduct_fees_from_cash", False))
    macro_cal = load_json(MACRO_CALENDAR_PATH, {"blackout_days_before": 2, "warning_days_before": 7, "events": []})
    cache_store = load_json(CACHE_PATH, {})
    cache_store.pop("llama_fees", None)  # Purge legacy uncompressed 13MB DeFiLlama blob
    cache_store.pop("llama_chains", None)  # Purge legacy unfiltered chains list
    warnings: list[str] = []

    discovery_status = maybe_run_bootstrap_discovery(
        today,
        watchlist,
        config,
        dry_run=dry_run,
        auto_discovery_override=auto_discovery_override,
        force=trigger_discovery,
    )
    if discovery_status.get("triggered") and discovery_status.get("status") == "OK":
        reload_universe()

    all_ids = [u["coingecko_id"] for u in UNIVERSE]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        f_fng = pool.submit(fetch_fng, cache_store, warnings)
        f_cg = pool.submit(fetch_coingecko_markets, all_ids, cache_store, warnings)
        f_llama = pool.submit(fetch_defillama_data, cache_store, warnings)
        f_btc_k = pool.submit(fetch_binance_klines, "BTCUSDT", "1d", 1500, cache_store, warnings)
        fng = f_fng.result()
        cg_map = f_cg.result()
        llama_chains, llama_fees = f_llama.result()
        btc_k1d, btc_src = f_btc_k.result()

    ext_macro = fetch_global_macro_and_funding(cache_store, warnings, cg_markets=cg_map)

    btc_closed_k1d = btc_k1d[:-1] if len(btc_k1d) > 35 else btc_k1d
    btc_closed_closes_1d = [c["close"] for c in btc_closed_k1d]
    hmm_info = calc_btc_hmm_regime(btc_closed_closes_1d)

    assets: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = []
        for meta in UNIVERSE:
            prefetched = (btc_k1d, btc_src) if meta["symbol"] == "BTC" else None
            futures.append(
                pool.submit(
                    analyze_asset,
                    meta,
                    cg_map,
                    llama_chains,
                    llama_fees,
                    btc_closed_closes_1d,
                    cache_store,
                    warnings,
                    prefetched,
                    config,
                )
            )
        for fut in concurrent.futures.as_completed(futures):
            assets.append(fut.result())

    klines_map_bt = {
        a["symbol"]: a["_k1d_bars"]
        for a in assets
        if a.get("symbol") and isinstance(a.get("_k1d_bars"), list) and a.get("_k1d_bars")
    }
    for a in assets:
        a.pop("_k1d_bars", None)

    # Cross-asset Benjamini-Hochberg FDR, Sector Cointegration, Crypto 3-Factor Alpha, Spearman Rank IC, Self-Calibrated Bayes, Vol-Scaled MC & Kelly
    apply_benjamini_hochberg_fdr(assets)
    apply_sector_peer_cointegration(assets)
    apply_crypto_3factor_alpha(assets)
    apply_cross_sectional_residual_factors(assets)
    assets_by_sym_pre = {a["symbol"]: a for a in assets}
    btc_pre = assets_by_sym_pre.get("BTC")
    fng_val = fng.get("value")
    btc_adx = btc_pre.get("adx_14") if btc_pre else None
    calibration_info = calc_bayesian_calibration_adjustment(watchlist)
    ic_audit = calc_spearman_rank_ic_and_weights(today, assets_by_sym_pre, config=config)

    for a in assets:
        if a.get("price") is not None and isinstance(a.get("scores"), dict):
            a["scores"] = compute_scores(a, pillar_weights=ic_audit["pillar_weights"])
        bayes = calc_bayesian_win_probability(
            a,
            fng_val,
            btc_adx,
            calibration_shift_pct=calibration_info["calibration_shift_pct"],
        )
        a.update(bayes)
        interim_plan = calc_algorithmic_execution_plan(a)
        a.update(interim_plan)
        mc_kelly = calc_monte_carlo_cvar_and_kelly(a)
        a.update(mc_kelly)

    portfolio_heat = apply_portfolio_correlation_and_heat(
        assets, watchlist, paper_wallet=paper_wallet, config=config, hmm_info=hmm_info
    )
    for a in assets:
        consensus = evaluate_consensus_gate(a)
        a.update(consensus)
        exec_plan = calc_algorithmic_execution_plan(a)
        a.update(exec_plan)
        a["conviction_index"] = calc_conviction_index(a)
        a.pop("_log_returns_60d", None)
        a.pop("_log_returns_180d", None)
        a.pop("_log_closes_90d", None)

    assets_by_sym = {a["symbol"]: a for a in assets}
    btc = assets_by_sym.get("BTC")
    eth = assets_by_sym.get("ETH")

    prev_scan = load_json(LATEST_SCAN_PATH, {})
    prev_regime = (prev_scan.get("macro_status") or {}).get("regime") if isinstance(prev_scan, dict) else None
    macro_status = evaluate_macro_regime(
        today, macro_cal, btc, fng, external_macro=ext_macro, prev_regime=prev_regime
    )
    macro_status["hmm_regime"] = hmm_info
    macro_status.update(calc_universe_market_breadth(assets))
    universe_health: dict[str, Any] = {}
    try:
        import ops_analytics

        spot_statuses = (
            ops_analytics.fetch_binance_spot_status([u["binance_symbol"] for u in UNIVERSE if not u.get("benchmark")])
            if not dry_run
            else {}
        )
        universe_health = ops_analytics.audit_universe_health(
            assets, spot_statuses=spot_statuses, config=config, today=today
        )
        if not dry_run:
            save_json(DATA_DIR / "universe_health_latest.json", universe_health)
    except Exception as exc:
        warnings.append(f"[UNIVERSE HEALTH AUDIT WARNING] {exc}")

    for a in assets:
        a.update(evaluate_trade_eligibility(a, macro_status, config=config))
        a.update(evaluate_trend_breakout_eligibility(a, macro_status, config=config))

    macro_blocked_now = bool(
        macro_status.get("macro_blackout")
        or macro_status.get("market_overheated")
        or macro_status.get("btc_risk_off")
    )
    dca_freeze_active = bool(config.get("dca_freeze_on_macro_block", True) and macro_blocked_now)
    mom_keep_syms, mom_ranked_all = evaluate_momentum_rotation_candidates(assets, macro_status, config=config)
    mom_rebal_due = bool(today.weekday() == 0 or macro_status.get("btc_above_ema50") is False or macro_status.get("btc_risk_off"))
    has_h0_macro = any(int(ev.get("days_until", 99)) == 0 for ev in (macro_status.get("upcoming_events") or []))
    # Ensure any legacy open position whose symbol left UNIVERSE (e.g. ZEC) still gets live 1D price/SL/Chandelier evaluation
    _open_st_chk = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    for _p_leg in watchlist.get("positions", []):
        if _p_leg.get("status") not in _open_st_chk or _p_leg.get("closed_at"):
            continue
        _s_leg = str(_p_leg.get("symbol") or "").upper().strip()
        if not _s_leg or _s_leg in assets_by_sym:
            continue
        try:
            _k_leg, _ = fetch_binance_klines(f"{_s_leg}USDT", "1d", 40, cache_store, warnings)
            if _k_leg:
                _cl_leg = _k_leg[:-1] if len(_k_leg) > 20 else _k_leg
                _hi_l = [float(c["high"]) for c in _cl_leg]
                _lo_l = [float(c["low"]) for c in _cl_leg]
                _c_l = [float(c["close"]) for c in _cl_leg]
                _atr_l = calc_atr(_hi_l[-20:], _lo_l[-20:], _c_l[-20:], 14)
                _dc_l = calc_donchian_chandelier(
                    _cl_leg,
                    atr_14=_atr_l,
                    donchian_days=int(config.get("trend_donchian_days", DEFAULT_CONFIG["trend_donchian_days"])),
                    chandelier_days=int(config.get("trend_chandelier_days", DEFAULT_CONFIG["trend_chandelier_days"])),
                    atr_mult=float(config.get("trend_chandelier_atr_mult", DEFAULT_CONFIG["trend_chandelier_atr_mult"])),
                )
                assets_by_sym[_s_leg] = {
                    "symbol": _s_leg,
                    "price": float(_k_leg[-1]["close"]),
                    "closed_1d_close": float(_cl_leg[-1]["close"]),
                    "low_24h": float(_k_leg[-1]["low"]),
                    "high_24h": float(_k_leg[-1]["high"]),
                    "atr_14": round(_atr_l, 4) if _atr_l is not None else None,
                    "chandelier_stop_price": _dc_l.get("chandelier_stop_price"),
                    "bullish_divergence": False,
                }
        except Exception:
            pass

    audited_positions, radar_alerts, cooldown_symbols, state_changed = evaluate_portfolio(
        today,
        watchlist,
        assets_by_sym,
        paper_wallet=paper_wallet,
        config=config,
        freeze_dca=dca_freeze_active,
        freeze_reason=str(macro_status.get("regime") or "MACRO_BLOCK"),
        mom_top_keep_syms=(mom_keep_syms if mom_rebal_due else None),
        macro_event_h0=has_h0_macro,
    )
    telemetry = compute_portfolio_telemetry(audited_positions)
    paper_summary = summarize_paper_wallet(today, paper_wallet, audited_positions)

    if macro_status.get("macro_recovery_signal"):
        radar_alerts.insert(0, f"[MACRO RECOVERY SIGNAL] {macro_status.get('macro_recovery_note')}")

    drift_info = discovery_status.get("universe_drift") if isinstance(discovery_status, dict) else {}
    dropped_drift = list((drift_info or {}).get("dropped_from_top100") or [])
    if not dropped_drift and isinstance(cg_map, dict) and len(cg_map) >= 10:
        for u in UNIVERSE:
            if u.get("benchmark"):
                continue
            row = cg_map.get(u["coingecko_id"])
            rk = row.get("market_cap_rank") if isinstance(row, dict) else None
            if rk is not None and int(rk) > 100:
                dropped_drift.append({"symbol": u["symbol"], "market_cap_rank": int(rk)})
    if dropped_drift:
        dr_str = ", ".join(f"{d.get('symbol')}(#{d.get('market_cap_rank') or 'Out'})" for d in dropped_drift)
        radar_alerts.insert(
            0,
            f"[UNIVERSE DRIFT AUDIT] {len(dropped_drift)} aset UNIVERSE keluar dari Top-100 CoinGecko: {dr_str} — tinjau reports/DISCOVERY_RADAR.md untuk rotasi pengganti.",
        )

    if universe_health.get("frozen_symbols"):
        fr_rows = [r for r in (universe_health.get("assets") or []) if r.get("status") == "FREEZE_ENTRY"]
        fr_desc = "; ".join(f"{r['symbol']} ({', '.join(r.get('reasons') or [])})" for r in fr_rows)
        radar_alerts.insert(
            0,
            f"[UNIVERSE HEALTH FREEZE] {len(fr_rows)} koin dibekukan entry baru (posisi lama tetap dikawal): {fr_desc}",
        )

    if portfolio_heat.get("circuit_breaker_active"):
        radar_alerts.insert(
            0,
            f"[CIRCUIT BREAKER ACTIVE] Drawdown ekuitas ({portfolio_heat.get('circuit_breaker_drawdown_pct')}%) menyentuh batas <= {config.get('drawdown_circuit_breaker_pct', -5.0)}% — Alokasi posisi baru dipangkas 50% otomatis!",
        )

    if macro_status.get("calendar_stale"):
        radar_alerts.insert(
            0,
            "[MACRO CALENDAR STALE] Jadwal di config/macro_calendar.json tersisa <21 hari — Perbarui via web search untuk FOMC & CPI terbaru!",
        )

    if macro_status.get("market_overheated"):
        radar_alerts.insert(
            0,
            f"[OVERHEATED MARKET — STAND ASIDE] {', '.join(macro_status.get('btc_notes', []))}",
        )

    if portfolio_heat.get("high_systemic_coupling"):
        radar_alerts.insert(
            0,
            f"[SYSTEMIC COUPLING WARNING] Rata-rata 30D R² terhadap BTC = {portfolio_heat['systemic_absorption_r2']} (>=0.75) — Risiko korelasi makro tinggi!",
        )

    if discovery_status.get("triggered"):
        top_disc_syms = ", ".join(str(x.get("symbol")) for x in (discovery_status.get("top_candidates") or [])[:5])
        upd_d = discovery_status.get("universe_update") or {}
        upd_tag = ""
        if upd_d:
            add_n = len(upd_d.get("added") or [])
            prn_n = len(upd_d.get("pruned") or [])
            upd_tag = f" | Auto-Universe: +{add_n} masuk / -{prn_n} keluar (Total {upd_d.get('universe_count_after', len(UNIVERSE))} koin)"
        radar_alerts.insert(
            0,
            f"[BOOTSTRAP DISCOVERY TRIGGERED] {discovery_status.get('reason')} | Status: `{discovery_status.get('status')}`{upd_tag} | Top Candidates: `{top_disc_syms or 'None'}` (Lihat reports/DISCOVERY_RADAR.md).",
        )

    tradable_univ_count = sum(1 for u in UNIVERSE if not u.get("benchmark"))
    if len(UNIVERSE) == 0 or tradable_univ_count == 0:
        radar_alerts.insert(
            0,
            "[UNIVERSE KOSONG] Tidak ada aset non-benchmark di UNIVERSE — lakukan verifikasi Syariah Stage-2 dari reports/DISCOVERY_RADAR.md untuk mengisi UNIVERSE.",
        )

    dual_on = bool(config.get("dual_engine_enabled", DEFAULT_CONFIG["dual_engine_enabled"]))
    dip_slots_cfg = (
        int(config.get("dip_sleeve_max_slots", DEFAULT_CONFIG["dip_sleeve_max_slots"]))
        if dual_on
        else int(config.get("max_active_paper_positions", DEFAULT_CONFIG["max_active_paper_positions"]))
    )

    if portfolio_heat.get("turbulence_shock"):
        turb_cut_pct = (1.0 - float(config.get("turbulence_alloc_multiplier", 0.70))) * 100.0
        turb_note = (
            f"Alokasi Dip dipangkas {turb_cut_pct:.0f}% otomatis!"
            if dip_slots_cfg > 0
            else "Monitoring stres sistemik (alokasi Trend dikawal Vol-Target & EqCurve EMA20)."
        )
        radar_alerts.insert(
            0,
            f"[TURBULENCE SHOCK ALERT] Mahalanobis Turbulence Index = {portfolio_heat.get('turbulence_index')} ({portfolio_heat.get('turbulence_percentile')}th pct) — {turb_note}",
        )

    if portfolio_heat.get("absorption_fragility_alert"):
        ar_cut_pct = (1.0 - float(config.get("absorption_ratio_alloc_multiplier", 0.65))) * 100.0
        ar_note = (
            f"Kerapuhan korelasi sistemik tinggi, alokasi Dip dipangkas {ar_cut_pct:.0f}% otomatis!"
            if dip_slots_cfg > 0
            else "Monitoring kerapuhan korelasi sistemik (alokasi Trend dikawal Vol-Target & EqCurve EMA20)."
        )
        radar_alerts.insert(
            0,
            f"[SPECTRAL ABSORPTION ALERT] Ledoit-Wolf PCA Absorption Ratio = {portfolio_heat.get('absorption_ratio')} (z={portfolio_heat.get('absorption_ratio_zscore')}) — {ar_note}",
        )

    hmm_thresh = float(config.get("hmm_stress_haircut_threshold_pct", 55.0))
    hmm_p = hmm_info.get("hmm_stress_prob_pct")
    if hmm_p is not None and float(hmm_p) >= hmm_thresh:
        hmm_mult = float(hmm_info.get("hmm_alloc_multiplier") or 1.0)
        hmm_cut = (1.0 - hmm_mult) * 100.0
        hmm_note = (
            f"Alokasi Dip dipangkas {hmm_cut:.0f}% otomatis!"
            if dip_slots_cfg > 0
            else "Monitoring rezim stres BTC (alokasi Trend dikawal Vol-Target & EqCurve EMA20)."
        )
        radar_alerts.insert(
            0,
            f"[HMM STRESS REGIME] BTC Hidden Markov P(Stress) = {hmm_p}% (>= {hmm_thresh:.0f}%, state `{hmm_info.get('hmm_regime_label')}`) — {hmm_note}",
        )

    existing_div_syms = {
        al.split("[DIVERGENCE ALERT - ", 1)[1].split("]", 1)[0].strip().upper()
        for al in radar_alerts
        if "[DIVERGENCE ALERT - " in al and "]" in al
    }
    for a in assets:
        if a.get("wyckoff_sfp_bullish"):
            bars_ago = a.get("sfp_bars_ago")
            ago_txt = f", H-{bars_ago}d" if bars_ago else ""
            radar_alerts.append(
                f"[SFP SPRING ALERT - {a['symbol']}] Wyckoff Spring / Bullish Swing Failure Pattern terkonfirmasi (Wick {a.get('sfp_wick_ratio')}x, Sweep {fmt_price(a.get('sfp_sweep_level'))}{ago_txt})."
            )
        if a["bullish_divergence"] and a["symbol"].upper() not in existing_div_syms:
            existing_div_syms.add(a["symbol"].upper())
            radar_alerts.append(
                f"[DIVERGENCE ALERT - {a['symbol']}] Bullish 1D RSI divergence terdeteksi (Closed 1D RSI {a['rsi_1d_closed']})."
            )

    for ev in macro_status["upcoming_events"]:
        if ev["days_until"] <= 7:
            radar_alerts.insert(0, f"[MACRO ALERT] H-{ev['days_until']} ({ev['date']}): {ev['name']}")

    pool_candidates = [a for a in assets if a.get("price") is not None]
    pool_candidates.sort(
        key=lambda a: (
            a.get("conviction_index", 0.0),
            a["scores"]["total"],
            a.get("posterior_win_prob_pct", 0.0),
            a.get("consensus_count", 0),
        ),
        reverse=True,
    )

    non_cooldown = filter_new_entry_candidates(
        pool_candidates,
        cooldown_symbols,
        portfolio_heat.get("active_symbols") or [],
    )
    tko_only_live = bool(config.get("tokocrypto_only_universe", DEFAULT_CONFIG["tokocrypto_only_universe"]))
    tko_excl_live = {str(s).upper() for s in (config.get("tokocrypto_excluded_symbols") or DEFAULT_CONFIG["tokocrypto_excluded_symbols"])}
    if tko_only_live:
        if not dry_run:
            try:
                import tokocrypto_sync as _ts_gate

                live_unsupp = _ts_gate.compute_tokocrypto_unsupported_symbols([str(a.get("symbol") or "").upper() for a in non_cooldown])
                if live_unsupp:
                    tko_excl_live |= {str(s).upper() for s in live_unsupp}
            except Exception:
                pass
        non_cooldown = [a for a in non_cooldown if str(a.get("symbol") or "").upper() not in tko_excl_live]
        mom_ranked_all = [a for a in mom_ranked_all if str(a.get("symbol") or "").upper() not in tko_excl_live]
    qualified_candidates = [a for a in non_cooldown if a.get("trade_eligible")]

    macro_blocked = bool(
        macro_status.get("macro_blackout")
        or macro_status.get("market_overheated")
        or macro_status.get("btc_risk_off")
    )
    top3: list[dict[str, Any]] = []
    if dip_slots_cfg > 0 and not macro_blocked and qualified_candidates:
        shortlist = qualified_candidates[:5]
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(shortlist)) as pool:
            enriched_shortlist = list(pool.map(lambda item: enrich_top_finalist(item, config), shortlist))
        enriched_eligible = [c for c in enriched_shortlist if c.get("trade_eligible")]
        enriched_eligible.sort(
            key=lambda a: (
                a.get("conviction_index", 0.0),
                a["scores"]["total"],
                a.get("posterior_win_prob_pct", 0.0),
                a.get("consensus_count", 0),
            ),
            reverse=True,
        )
        top3 = enriched_eligible[:3]
        qualified_candidates = [a for a in non_cooldown if a.get("trade_eligible")]

    cap_sniper_overlap_syms: set[str] = set()
    if bool(config.get("cap_sniper_no_overlap", DEFAULT_CONFIG["cap_sniper_no_overlap"])):
        try:
            for _p_cs in (watchlist.get("positions") or []):
                if str(_p_cs.get("strategy_sleeve") or "").upper() == "CAP_SNIPER" and str(_p_cs.get("status") or "").upper() in {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}:
                    cap_sniper_overlap_syms.add(str(_p_cs.get("symbol") or "").upper())
            _btc_kl_pre = (klines_map_bt or {}).get("BTC") if "klines_map_bt" in locals() else None
            if not _btc_kl_pre and btc and btc.get("price") and btc.get("ema200_1d"):
                pass
            elif _btc_kl_pre:
                _pre_cap = evaluate_macro_capitulation_sniper(
                    _btc_kl_pre,
                    config=config,
                    btc_above_ema50=(bool(float(btc["price"]) > float(btc["ema50"])) if (btc and btc.get("price") and btc.get("ema50")) else None),
                )
                if _pre_cap.get("triggered"):
                    cap_sniper_overlap_syms |= {str(s).upper() for s in (_pre_cap.get("targets") or ["BTC"])}
        except Exception:
            pass
    if cap_sniper_overlap_syms:
        for _a_ov in non_cooldown:
            if str(_a_ov.get("symbol") or "").upper() in cap_sniper_overlap_syms:
                _a_ov["cap_sniper_overlap_blocked"] = True
                _a_ov.update(evaluate_trend_breakout_eligibility(_a_ov, macro_status, config=config))

    trend_blocked = bool(macro_status.get("macro_blackout") or macro_status.get("btc_risk_off"))
    trend_qualified = [a for a in non_cooldown if a.get("trend_eligible")]
    trend_qualified.sort(key=lambda a: float(a.get("trend_breakout_score") or -99.0), reverse=True)
    trend_top3: list[dict[str, Any]] = []
    if dual_on and not trend_blocked and trend_qualified:
        t_short = trend_qualified[:4]
        to_enr_t = [item for item in t_short if "orderbook" not in item]
        if to_enr_t:
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(to_enr_t)) as pool:
                list(pool.map(lambda item: enrich_top_finalist(item, config), to_enr_t))
        for item in t_short:
            item.update(evaluate_trend_breakout_eligibility(item, macro_status, config=config))
        trend_top3 = [c for c in t_short if c.get("trend_eligible")][:3]

    mom_slots_cfg = int(config.get("mom_rotation_max_slots", DEFAULT_CONFIG["mom_rotation_max_slots"]))
    mom_open_syms = {str(s).upper() for s in (portfolio_heat.get("active_symbols") or [])}
    mom_top2: list[dict[str, Any]] = [
        a for a in mom_ranked_all
        if str(a.get("symbol") or "").upper() not in mom_open_syms
        and str(a.get("symbol") or "").upper() not in cooldown_symbols
    ][:mom_slots_cfg]

    if not top3 and not trend_top3 and not mom_top2:
        preview_shortlist = [a for a in non_cooldown if not a.get("benchmark")][:3]
        to_enrich = [a for a in preview_shortlist if "orderbook" not in a]
        if to_enrich:
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(to_enrich)) as pool:
                list(pool.map(lambda item: enrich_top_finalist(item, config), to_enrich))

    stand_aside_active = bool(
        (len(top3) == 0 and len(trend_top3) == 0 and len(mom_top2) == 0)
        or trend_blocked
        or (macro_status.get("market_overheated") and len(trend_top3) == 0 and len(mom_top2) == 0)
    )

    if len(UNIVERSE) == 0 or sum(1 for u in UNIVERSE if not u.get("benchmark")) == 0:
        stand_reason = "UNIVERSE kosong/hanya benchmark — Monthly Discovery Radar dipicu otomatis; lakukan kurasi Syariah Stage-2 sebelum entry."
    elif macro_status.get("market_overheated"):
        stand_reason = "Pasar berada di puncak bull / euforia jenuh beli (OVERHEATED_BULL_PEAK) — tahan 100% kas."
    elif macro_status.get("macro_blackout"):
        stand_reason = "Macro Event Blackout aktif (FOMC/CPI H-2) — defensif, tidak ada entry baru."
    elif macro_status.get("btc_risk_off"):
        stand_reason = f"Extreme Risk-Off BTC ({'; '.join(macro_status.get('btc_notes', []))}) — tunggu konfirmasi."
    elif len(trend_top3) == 0 and len(top3) == 0 and len(mom_top2) == 0:
        if dual_on and dip_slots_cfg == 0:
            stand_reason = (
                f"0 dari {len(non_cooldown)} kandidat siap-beli lolos gerbang TREND_BREAKOUT "
                f"(Donchian 16D + ER20 >= {float(config.get('trend_min_kaufman_er20', DEFAULT_CONFIG['trend_min_kaufman_er20'])):.2f} + Microstructure Hard Gate) — tahan 100% kas."
            )
        else:
            stand_reason = f"0 dari {len(non_cooldown)} kandidat siap-beli (non-cooldown & belum open) lolos Eligibility & Microstructure Hard Gate — tahan 100% kas."
    else:
        total_pass = len(trend_top3) + len(top3) + len(mom_top2)
        stand_reason = f"{total_pass} kandidat lolos Trade Eligibility & Microstructure Gate."

    rejected_preview = [
        {
            "symbol": a["symbol"],
            "score": a["scores"]["total"],
            "posterior_win_prob_pct": a.get("posterior_win_prob_pct"),
            "reasons": a.get("eligibility_reject_reasons", []),
        }
        for a in non_cooldown
        if not a.get("trade_eligible")
    ][:3]

    stand_aside_info = {
        "active": stand_aside_active,
        "reason": stand_reason,
        "qualified_count": len(qualified_candidates),
        "non_cooldown_count": len(non_cooldown),
        "rejected_preview": rejected_preview,
    }
    if stand_aside_active:
        radar_alerts.insert(0, f"[STAND ASIDE — NO TRADE] {stand_reason}")

    use_auto_paper = bool(config.get("auto_paper_enabled", True)) if auto_paper_override is None else auto_paper_override
    if not dry_run and use_auto_paper and not stand_aside_active and (top3 or trend_top3 or mom_top2):
        added_auto = auto_register_daily_paper_picks(
            today,
            top3,
            watchlist,
            paper_wallet,
            assets_by_sym,
            config,
            radar_alerts,
            cooldown_symbols=cooldown_symbols,
            trend_candidates=trend_top3,
            mom_candidates=mom_top2,
        )
        if added_auto > 0:
            state_changed = True
            post_heat = _compute_active_heat_and_sectors(
                watchlist,
                init_cap=float(paper_wallet.get("initial_balance_usd", 10000.0)),
                max_heat=float(portfolio_heat.get("max_heat_pct", config.get("max_portfolio_heat_pct", 10.0))),
            )
            portfolio_heat["sector_counts"] = post_heat["sector_counts"]
            portfolio_heat["current_heat_pct"] = post_heat["current_heat_pct"]
            portfolio_heat["trend_heat_pct"] = post_heat["trend_heat_pct"]
            portfolio_heat["dip_heat_pct"] = post_heat["dip_heat_pct"]
            portfolio_heat["remaining_heat_pct"] = post_heat["remaining_heat_pct"]
            portfolio_heat["dip_remaining_heat_pct"] = post_heat["dip_remaining_heat_pct"]
            portfolio_heat["active_symbols"] = post_heat["active_symbols"]
            portfolio_heat["heat_capped"] = post_heat["heat_capped"]
            portfolio_heat["dip_heat_capped"] = post_heat["dip_heat_capped"]
            audited_positions, post_alerts, cooldown_symbols, _ = evaluate_portfolio(
                today, watchlist, assets_by_sym, paper_wallet=paper_wallet, config=config
            )
            for al in post_alerts:
                if al not in radar_alerts:
                    radar_alerts.append(al)
            telemetry = compute_portfolio_telemetry(audited_positions)
            paper_summary = summarize_paper_wallet(today, paper_wallet, audited_positions)

    decision_audit = build_decision_audit(
        assets,
        non_cooldown,
        qualified_candidates,
        top3,
        cooldown_symbols,
        macro_status,
        portfolio_heat,
        ic_audit,
        stand_aside_info,
        discovery_status=discovery_status,
    )

    use_port_bt = (
        bool(config.get("auto_portfolio_backtest_in_scan", True))
        if portfolio_backtest_override is None
        else portfolio_backtest_override
    )
    portfolio_bt_summary: dict[str, Any] | None = None
    if use_port_bt and len(klines_map_bt) >= 2:
        try:
            bt_port = generate_portfolio_backtest_artifacts(
                klines_map_bt, config=config, dry_run=dry_run, quiet=True
            )
            cpcv_p = bt_port.get("cpcv_pbo_audit") or {}
            if bt_port.get("net_roi_pct") is not None:
                portfolio_bt_summary = {
                    "period_start": bt_port.get("period_start"),
                    "period_end": bt_port.get("period_end"),
                    "net_roi_pct": bt_port.get("net_roi_pct"),
                    "cagr_pct": bt_port.get("cagr_pct"),
                    "max_drawdown_pct": bt_port.get("max_drawdown_pct"),
                    "calmar_ratio": bt_port.get("calmar_ratio"),
                    "sharpe_ratio": bt_port.get("sharpe_ratio"),
                    "sortino_ratio": bt_port.get("sortino_ratio"),
                    "probabilistic_sharpe_pct": bt_port.get("probabilistic_sharpe_pct"),
                    "profit_factor": bt_port.get("profit_factor"),
                    "win_rate_pct": bt_port.get("win_rate_pct"),
                    "total_trades": bt_port.get("total_trades"),
                    "pbo_pct": cpcv_p.get("pbo_pct"),
                    "overfit_verdict": cpcv_p.get("overfit_verdict"),
                }
        except Exception as exc:
            warnings.append(f"[PORTFOLIO BACKTEST WARNING] Gagal sinkronisasi backtest portofolio harian: {exc}")

    now_str = now.isoformat(timespec="seconds")
    if not dry_run:
        watchlist["last_updated"] = now_str
        save_json(WATCHLIST_PATH, watchlist)
        save_json(PAPER_WALLET_PATH, paper_wallet)
        save_cache_json(CACHE_PATH, cache_store)

        # Quant Science v12.7.0+: Tokocrypto Read-Only Sync, Auto-Backup 30D, Drift, Adaptive Real-Money Tickets, Near-BO Radar & Macro Countdown
        state_backup_info: dict[str, Any] = {}
        drift_scorecard: dict[str, Any] = {}
        real_money_tickets: list[dict[str, Any]] = []
        near_breakout_radar: list[dict[str, Any]] = []
        macro_countdown: list[dict[str, Any]] = []
        real_money_tg_line = ""
        rm_rec: dict[str, Any] = {}
        show_nom_tg = bool((config.get("real_money_sync") or {}).get("show_nominal_in_telegram", False))
        try:
            import tokocrypto_sync

            live_px_scan = {str(a["symbol"]).upper(): float(a["price"]) for a in assets if a.get("symbol") and a.get("price")}
            univ_syms_scan = {str(u["symbol"]).upper() for u in UNIVERSE}
            rm_sync_res = tokocrypto_sync.sync_real_money_portfolio(
                BASE_DIR,
                config=config,
                live_prices=live_px_scan,
                universe_symbols=univ_syms_scan,
                latest_scan={"assets": assets},
                paper_wallet=paper_wallet,
                dry_run=dry_run,
            )
            rm_rec = tokocrypto_sync.reconcile_real_vs_paper(
                rm_sync_res.get("wallet"), paper_wallet, live_prices=live_px_scan, config=config
            )
            real_money_tg_line = tokocrypto_sync.format_real_money_telegram_line(rm_rec, show_nominal=show_nom_tg)
        except Exception as exc:
            warnings.append(f"[REAL-MONEY SYNC WARNING] {exc}")

        tko_unsupp_syms: set[str] | None = None
        tko_supp_idr_syms: set[str] | None = None
        if not dry_run:
            try:
                import tokocrypto_sync

                tko_unsupp_syms, tko_supp_idr_syms = tokocrypto_sync.compute_tokocrypto_pair_availability(
                    [u["symbol"] for u in UNIVERSE]
                )
            except Exception:
                tko_unsupp_syms, tko_supp_idr_syms = None, None

        try:
            import ops_analytics  # local stdlib module

            state_backup_info = ops_analytics.backup_critical_state(
                BASE_DIR, today=today, keep_days=int(config.get("backup_retention_days", DEFAULT_CONFIG["backup_retention_days"]))
            )
            bt_ref = portfolio_bt_summary or load_json(PORTFOLIO_BACKTEST_JSON_PATH, {})
            stress_ref = load_json(DATA_DIR / "stress_test_latest.json", {})
            drift_scorecard = ops_analytics.compute_live_vs_backtest_drift(
                paper_wallet, bt_ref, config=config, stress_summary=stress_ref
            )
            cfg_rm_cap = float(config.get("real_money_capital_usd", DEFAULT_CONFIG["real_money_capital_usd"]))
            adaptive_sc = bool((config.get("real_money_sync") or {}).get("adaptive_small_cap", True))
            if rm_rec.get("configured") and float(rm_rec.get("real_equity_usd") or 0.0) > 0.0:
                rm_eq_live = float(rm_rec["real_equity_usd"])
                rm_contrib_live = float(rm_rec.get("net_contributed_usd") if rm_rec.get("net_contributed_usd") is not None else rm_eq_live)
                eff_rm_cap = calc_real_money_compounding_base(
                    rm_contrib_live,
                    rm_eq_live,
                    config=config,
                    eq_above_ema=drift_scorecard.get("equity_above_ema"),
                    btc_above_ema50=macro_status.get("btc_above_ema50"),
                    adaptive_small_cap=adaptive_sc,
                )
            else:
                eff_rm_cap = cfg_rm_cap
            btc_kl_cap = None
            try:
                btc_kl_cap = (klines_map_bt or {}).get("BTC")
            except Exception:
                btc_kl_cap = None
            if not btc_kl_cap:
                try:
                    btc_kl_cap, _ = fetch_binance_klines("BTCUSDT", "1d", 760, cache_store, warnings)
                except Exception:
                    btc_kl_cap = []
            macro_cap_sniper = evaluate_macro_capitulation_sniper(
                btc_kl_cap,
                config=config,
                btc_above_ema50=(
                    bool(float(btc["price"]) > float(btc["ema50"]))
                    if (btc and btc.get("price") and btc.get("ema50"))
                    else None
                ),
            )
            if (not dry_run) and use_auto_paper and macro_cap_sniper.get("triggered"):
                cap_added = auto_register_cap_sniper_paper_pick(
                    today,
                    macro_cap_sniper,
                    watchlist,
                    paper_wallet,
                    assets_by_sym,
                    config,
                    radar_alerts,
                )
                if cap_added > 0:
                    state_changed = True
                    watchlist["last_updated"] = now_str
                    audited_positions, _, _, _ = evaluate_portfolio(
                        today, watchlist, assets_by_sym, paper_wallet=paper_wallet, config=config
                    )
                    paper_summary = summarize_paper_wallet(today, paper_wallet, audited_positions)
                    save_json(WATCHLIST_PATH, watchlist)
                    save_json(PAPER_WALLET_PATH, paper_wallet)

            eff_fx_idr = float(rm_rec.get("usd_to_idr") or config.get("usd_to_idr_rate", DEFAULT_CONFIG["usd_to_idr_rate"]))
            rm_w_now = (rm_sync_res.get("wallet") if isinstance(rm_sync_res, dict) else None) or {}
            rm_free_cash_usd: float | None = None
            rm_held_syms: set[str] | None = None
            if rm_rec.get("configured") and isinstance(rm_w_now, dict):
                rm_free_cash_usd = round(
                    float(rm_w_now.get("usdt_free") or 0.0) + (float(rm_w_now.get("idr_free") or 0.0) / max(1.0, eff_fx_idr)),
                    2,
                )
                rm_held_syms = {
                    str(h.get("symbol") or "").upper()
                    for h in (rm_w_now.get("holdings") or [])
                    if h.get("symbol") and float(h.get("value_usd") or 0.0) >= 1.0
                }
            real_money_tickets = ops_analytics.build_real_money_order_tickets(
                trend_candidates=trend_top3,
                mom_candidates=mom_top2,
                dip_candidates=top3,
                capital_usd=eff_rm_cap,
                usd_to_idr=eff_fx_idr,
                config=config,
                adaptive_small_cap=adaptive_sc,
                unsupported_symbols=tko_unsupp_syms,
                supported_idr_symbols=tko_supp_idr_syms,
                cap_sniper=macro_cap_sniper,
                available_cash_usd=rm_free_cash_usd,
                held_symbols=rm_held_syms,
            )
            if real_money_tickets and rm_rec.get("configured"):
                buyable_tks = [t for t in real_money_tickets if t.get("tokocrypto_status") != "UNSUPPORTED_USDT"]
                unsupp_tks = [t for t in real_money_tickets if t.get("tokocrypto_status") == "UNSUPPORTED_USDT"]
                if buyable_tks:
                    t0 = buyable_tks[0]
                    tko_lines = []
                    for tk in buyable_tks[:2]:
                        sub_tag = f" [Ganti {tk['substituted_from']}]" if tk.get("substituted_from") else ""
                        pair_txt = str(tk.get("recommended_pair") or tk["pair"])
                        if tk.get("has_idr_pair"):
                            pair_txt += " (IDR✅/USDT)"
                        nom_s = (
                            f" (${tk['buy_now_usd']:.2f}/Rp {tk['buy_now_idr']:,})"
                            if (show_nom_tg and float(tk.get("buy_now_usd") or 0.0) > 0.0)
                            else ""
                        )
                        ent_s = f"{fmt_price(tk.get('entry_limit_price'))} (Rp {int(tk.get('entry_limit_price_idr') or 0):,})"
                        sl_part = ""
                        if tk.get("stop_loss_1d_close"):
                            sl_part = f" · SL 1D {fmt_price(tk['stop_loss_1d_close'])} (Rp {int(tk.get('stop_loss_1d_close_idr') or 0):,})"
                            if tk.get("emergency_sl_price"):
                                sl_part += f" · App SL {fmt_price(tk['emergency_sl_price'])} (Rp {int(tk.get('emergency_sl_price_idr') or 0):,})"
                        elif tk.get("sleeve") == "CAP_SNIPER":
                            sl_part = " · Macro Trail -22%"
                        tp_part = " · No Fixed TP" if not tk.get("tp1_price") else f" · TP1 {fmt_price(tk['tp1_price'])}"
                        tko_lines.append(
                            f"• <b>{pair_txt}</b>{sub_tag} {tk['alloc_pct']}%{nom_s} · Entry {ent_s}{sl_part}{tp_part} [{tk['tokocrypto_status']}]"
                        )
                    ticket_note = f"\n🎫 <b>Order Ticket ({t0.get('adaptive_stage_label')}):</b>\n" + "\n".join(tko_lines)
                else:
                    u_syms = ", ".join(t.get("symbol") or "?" for t in unsupp_tks)
                    ticket_note = f"\n🎫 <b>Order Ticket:</b> ⚠️ {u_syms} tidak listing di Tokocrypto _USDT &amp; belum ada pengganti hari ini — tahan kas."
                real_money_tg_line = (real_money_tg_line + ticket_note).strip()
            held_syms = {str(p.get("symbol") or "").upper() for p in audited_positions if p.get("symbol")}
            near_breakout_radar = ops_analytics.compute_near_breakout_radar(
                assets, held_symbols=held_syms, max_dist_pct=5.0, min_er=0.25, top_n=5
            )
            macro_countdown = ops_analytics.get_upcoming_macro_countdown(BASE_DIR, today=today, limit=3)
            cap_tg_line = f"\n🎯 <b>Cap Sniper (-55% ATH):</b> {macro_cap_sniper['action_label']}\n💼 <b>Panduan Kas DCA:</b> {macro_cap_sniper['dca_cash_guidance']}"
            real_money_tg_line = (real_money_tg_line + cap_tg_line).strip()
        except Exception as exc:
            macro_cap_sniper = evaluate_macro_capitulation_sniper([], config=config)
            warnings.append(f"[OPS ANALYTICS WARNING] {exc}")

        scan_payload = {
            "version": SCANNER_VERSION,
            "generated_at": now_str,
            "fng": fng,
            "macro_status": macro_status,
            "macro_capitulation_sniper": macro_cap_sniper,
            "calibration_info": calibration_info,
            "ic_audit": ic_audit,
            "discovery_status": discovery_status,
            "decision_audit": decision_audit,
            "portfolio_backtest_summary": portfolio_bt_summary,
            "state_backup": state_backup_info,
            "live_vs_backtest_drift": drift_scorecard,
            "universe_health": universe_health,
            "real_money_order_tickets": real_money_tickets,
            "tokocrypto_unsupported_symbols": sorted(tko_unsupp_syms) if tko_unsupp_syms is not None else ["ZEC"],
            "tokocrypto_supported_idr_symbols": sorted(tko_supp_idr_syms) if tko_supp_idr_syms is not None else [],
            "near_breakout_radar": near_breakout_radar,
            "macro_countdown": macro_countdown,
            "stand_aside": stand_aside_info,
            "telemetry": telemetry,
            "paper_summary": paper_summary,
            "portfolio_heat": portfolio_heat,
            "state_changed": state_changed,
            "audited_positions": audited_positions,
            "radar_alerts": radar_alerts,
            "warnings": warnings,
            "cooldown_symbols": sorted(cooldown_symbols),
            "trend_top3": trend_top3,
            "mom_top2": mom_top2,
            "top3": top3,
            "assets": assets,
        }
        save_json(LATEST_SCAN_PATH, scan_payload)

        try:
            import web_dashboard  # local stdlib HTML generator

            web_dashboard.generate_web_dashboard(
                base_dir=BASE_DIR,
                order_tickets=real_money_tickets,
                drift_info=drift_scorecard,
                backup_info=state_backup_info,
            )
        except Exception as exc:
            warnings.append(f"[WEB DASHBOARD WARNING] {exc}")

        if discovery_status.get("triggered") and discovery_status.get("status") == "OK":
            try:
                notif_d = config.get("notifications") or {}
                tg_tok_d = os.environ.get("TELEGRAM_BOT_TOKEN") or notif_d.get("telegram_bot_token") or ""
                tg_cid_d = os.environ.get("TELEGRAM_CHAT_ID") or notif_d.get("telegram_chat_id") or ""
                if (notif_d.get("enabled") or (tg_tok_d and tg_cid_d)) and tg_tok_d and tg_cid_d:
                    disc_tg_msg = format_monthly_discovery_telegram(discovery_status, version=SCANNER_VERSION)
                    _send_telegram_message(str(tg_tok_d), str(tg_cid_d), disc_tg_msg)
            except Exception as exc:
                warnings.append(f"[MONTHLY DISCOVERY TELEGRAM WARNING] {exc}")

        if today.weekday() == int(config.get("weekly_report_weekday", DEFAULT_CONFIG["weekly_report_weekday"])):
            try:
                import ops_analytics

                stress_ref = load_json(DATA_DIR / "stress_test_latest.json", {})
                wk_msg = ops_analytics.format_weekly_telegram_summary(
                    today=today,
                    drift=drift_scorecard,
                    backup_info=state_backup_info,
                    stress_summary=stress_ref,
                    active_count=len(audited_positions),
                    version=SCANNER_VERSION,
                    universe_health=universe_health,
                )
                tg_en_w, tg_tok_w, tg_cid_w = _resolve_telegram_credentials(config)
                if tg_en_w and tg_tok_w and tg_cid_w:
                    _send_telegram_message(tg_tok_w, tg_cid_w, wk_msg)
            except Exception as exc:
                warnings.append(f"[WEEKLY REPORT WARNING] {exc}")

        history_record = {
            "date": today.isoformat(),
            "generated_at": now_str,
            "regime": macro_status.get("regime"),
            "fng_value": fng.get("value"),
            "btc_price": btc.get("price") if btc else None,
            "btc_rsi_1d": btc.get("rsi_1d_closed") if btc else None,
            "btc_dominance_pct": macro_status.get("btc_dominance_pct"),
            "btc_funding_rate_pct": macro_status.get("btc_funding_rate_pct"),
            "derivatives_crowding": macro_status.get("derivatives_crowding"),
            "stablecoin_supply_bn": macro_status.get("stablecoin_supply_bn"),
            "stablecoin_supply_30d_delta_pct": macro_status.get("stablecoin_supply_30d_delta_pct"),
            "stand_aside_active": stand_aside_active,
            "portfolio_heat_pct": portfolio_heat.get("current_heat_pct"),
            "portfolio_cvar_95_pct": portfolio_heat.get("portfolio_cvar_95_pct"),
            "turbulence_index": portfolio_heat.get("turbulence_index"),
            "turbulence_shock": portfolio_heat.get("turbulence_shock"),
            "mean_total_rank_ic": ic_audit.get("mean_total_rank_ic"),
            "circuit_breaker_active": portfolio_heat.get("circuit_breaker_active"),
            "paper_equity_usd": paper_summary.get("total_equity_usd"),
            "paper_net_after_fees_equity_usd": paper_summary.get("net_after_fees_equity_usd"),
            "paper_roi_pct": paper_summary.get("total_roi_pct"),
            "brier_score": telemetry.get("brier_score"),
            "top3_symbols": [c["symbol"] for c in top3],
            "asset_scores": {
                a["symbol"]: {
                    "price": a["price"],
                    "total": a["scores"]["total"],
                    "technical": a["scores"]["technical"],
                    "tokenomics": a["scores"]["tokenomics"],
                    "onchain": a["scores"]["onchain"],
                    "liquidity": a["scores"]["liquidity"],
                }
                for a in assets
                if a.get("price") is not None and isinstance(a.get("scores"), dict)
            },
        }
        append_jsonl(SCANS_HISTORY_PATH, history_record, dedupe_key="date")

        for pos in watchlist.get("positions", []):
            if isinstance(pos.get("post_mortem"), dict):
                append_jsonl(TRADE_JOURNAL_PATH, pos["post_mortem"], dedupe_key="id")

        dispatch_notifications(
            config,
            now_str,
            macro_status,
            stand_aside_info,
            top3,
            radar_alerts,
            paper_summary,
            warnings,
            audited_positions=audited_positions,
            portfolio_heat=portfolio_heat,
            fng=fng,
            btc=btc,
            ic_audit=ic_audit,
            ranked_pool=pool_candidates,
            discovery_status=discovery_status,
            trend_top3=trend_top3,
            equity_curve=paper_wallet.get("equity_curve"),
            near_breakout_radar=near_breakout_radar,
            macro_countdown=macro_countdown,
            real_money_line=real_money_tg_line,
            unsupported_symbols=tko_unsupp_syms,
            macro_cap_sniper=macro_cap_sniper,
        )
        paper_wallet["last_notified_net_equity_usd"] = float(
            paper_summary.get("net_after_fees_equity_usd", paper_summary.get("total_equity_usd", 10000.0))
        )
        save_json(PAPER_WALLET_PATH, paper_wallet)

        write_dashboard(
            now_str,
            fng,
            macro_status,
            btc,
            eth,
            audited_positions,
            telemetry,
            portfolio_heat,
            radar_alerts,
            top3,
            warnings,
            paper_summary=paper_summary,
            stand_aside_info=stand_aside_info,
            calibration_info=calibration_info,
            ic_audit=ic_audit,
            decision_audit=decision_audit,
            ranked_pool=pool_candidates,
            discovery_status=discovery_status,
            portfolio_bt_summary=portfolio_bt_summary,
            trend_top3=trend_top3,
        )
        try:
            import ops_analytics as _oa_hb

            _rw_hb = load_json(BASE_DIR / "state" / "real_money_wallet.json", {})
            _tko_err = str(_rw_hb.get("last_error") or "").strip()
            _tko_ok = (not _tko_err) if str(_rw_hb.get("mode") or "") == "TOKOCRYPTO_READ_ONLY" else None
            _oa_hb.record_system_heartbeat(
                BASE_DIR, job="daily_scan", ok=True, tokocrypto_ok=_tko_ok, tokocrypto_error=_tko_err
            )
        except Exception:
            pass

    print_digest(
        now_str,
        fng,
        macro_status,
        btc,
        eth,
        audited_positions,
        telemetry,
        portfolio_heat,
        radar_alerts,
        warnings,
        pool_candidates,
        top3,
        cooldown_symbols,
        paper_summary=paper_summary,
        stand_aside_info=stand_aside_info,
        calibration_info=calibration_info,
        ic_audit=ic_audit,
        decision_audit=decision_audit,
        discovery_status=discovery_status,
        portfolio_bt_summary=portfolio_bt_summary,
    )


def _precompute_backtest_series(candles: list[dict[str, Any]]) -> dict[str, Any]:
    """Precompute O(N) closes, highs, lows, RSI(14), ATR(14), 20D prior low, CMF20, Amihud30D, CLV, and 14D Garman-Klass ISR."""
    opens = [float(c.get("open") or c["close"]) for c in candles]
    highs = [float(c["high"]) for c in candles]
    lows = [float(c["low"]) for c in candles]
    closes = [float(c["close"]) for c in candles]
    qvols = [float(c.get("quote_volume") or 0.0) for c in candles]
    n = len(closes)
    has_real_ohlc = any(abs(opens[k] - closes[k]) > 1e-12 for k in range(n)) and any(q > 0.0 for q in qvols)
    rsi = calc_rsi_series(closes, 14)

    trs: list[float] = []
    for k in range(n):
        if k == 0:
            trs.append(max(0.0, highs[0] - lows[0]))
        else:
            trs.append(
                max(
                    highs[k] - lows[k],
                    abs(highs[k] - closes[k - 1]),
                    abs(lows[k] - closes[k - 1]),
                )
            )
    atr: list[float | None] = [None] * n
    if n >= 15:
        cur_atr = sum(trs[1:15]) / 14.0
        atr[14] = cur_atr
        for k in range(15, n):
            cur_atr = (cur_atr * 13.0 + trs[k]) / 14.0
            atr[k] = cur_atr

    low20: list[float | None] = [None] * n
    high16_prev: list[float | None] = [None] * n
    high20_prev: list[float | None] = [None] * n
    high22: list[float | None] = [None] * n
    for k in range(19, n):
        low20[k] = min(lows[k - 19 : k + 1])
    for k in range(16, n):
        high16_prev[k] = max(highs[k - 16 : k])
    for k in range(20, n):
        high20_prev[k] = max(highs[k - 20 : k])
    for k in range(21, n):
        high22[k] = max(highs[k - 21 : k + 1])

    ema50: list[float | None] = [None] * n
    if n >= 50:
        cur_ema = sum(closes[:50]) / 50.0
        ema50[49] = cur_ema
        mult = 2.0 / 51.0
        for k in range(50, n):
            cur_ema = closes[k] * mult + cur_ema * (1.0 - mult)
            ema50[k] = cur_ema

    ema200: list[float | None] = [None] * n
    if n >= 200:
        cur_ema2 = sum(closes[:200]) / 200.0
        ema200[199] = cur_ema2
        mult2 = 2.0 / 201.0
        for k in range(200, n):
            cur_ema2 = closes[k] * mult2 + cur_ema2 * (1.0 - mult2)
            ema200[k] = cur_ema2

    log_rets = [
        math.log(closes[k] / closes[k - 1]) if closes[k - 1] > 0.0 and closes[k] > 0.0 else 0.0
        for k in range(1, n)
    ]
    rv14: list[float | None] = [None] * n
    ann_scale = math.sqrt(365.0) * 100.0
    for k in range(15, n):
        rv14[k] = statistics.stdev(log_rets[k - 14 : k]) * ann_scale

    # O(N) sliding-window CMF(20), Amihud Illiquidity(30), Close Location Value (CLV) & 1D Return
    mfv: list[float] = [0.0] * n
    clv_arr: list[float] = [0.0] * n
    ret1d_arr: list[float] = [0.0] * n
    am_day: list[float] = [0.0] * n
    am_valid: list[int] = [0] * n
    for k in range(n):
        rng = highs[k] - lows[k]
        clv = ((closes[k] - lows[k]) - (highs[k] - closes[k])) / rng if rng > 1e-12 else 0.0
        clv_arr[k] = clv
        if k > 0 and closes[k - 1] > 0.0 and closes[k] > 0.0:
            ret1d_arr[k] = (closes[k] / closes[k - 1]) - 1.0
        qv = qvols[k]
        if qv > 0.0:
            mfv[k] = clv * qv
            if k > 0 and closes[k - 1] > 0.0 and closes[k] > 0.0:
                abs_ret_pct = abs(ret1d_arr[k]) * 100.0
                am_day[k] = min(25.0, abs_ret_pct / max(0.05, qv / 1_000_000.0))
                am_valid[k] = 1

    cmf20: list[float | None] = [None] * n
    amihud30: list[float | None] = [None] * n
    run_mfv = run_qv = 0.0
    run_am = 0.0
    run_am_cnt = 0
    for k in range(n):
        run_mfv += mfv[k]
        run_qv += qvols[k]
        if k >= 20:
            run_mfv -= mfv[k - 20]
            run_qv -= qvols[k - 20]
        if k >= 19:
            cmf20[k] = max(-1.0, min(1.0, run_mfv / run_qv)) if run_qv > 0.0 else 0.0

        run_am += am_day[k]
        run_am_cnt += am_valid[k]
        if k >= 30:
            run_am -= am_day[k - 30]
            run_am_cnt -= am_valid[k - 30]
        if k >= 30:
            amihud30[k] = (run_am / run_am_cnt) if run_am_cnt > 0 else 0.0

    # O(N) sliding-window 14D Garman-Klass Intraday Stress Ratio (ISR = sigma_GK / sigma_CC)
    isr14: list[float | None] = [None] * n
    if has_real_ohlc and n >= 15:
        c_gk = 2.0 * math.log(2.0) - 1.0
        gk_day = [0.0] * n
        cc_day = [0.0] * n
        for k in range(n):
            if opens[k] > 0.0 and highs[k] > 0.0 and lows[k] > 0.0 and closes[k] > 0.0 and highs[k] >= lows[k]:
                hl = math.log(highs[k] / lows[k])
                co = math.log(closes[k] / opens[k])
                gk_day[k] = max(0.0, 0.5 * hl * hl - c_gk * co * co)
            if k > 0 and closes[k - 1] > 0.0 and closes[k] > 0.0:
                lr = math.log(closes[k] / closes[k - 1])
                cc_day[k] = lr * lr
        run_gk = run_cc = 0.0
        for k in range(n):
            run_gk += gk_day[k]
            run_cc += cc_day[k]
            if k >= 14:
                run_gk -= gk_day[k - 14]
                run_cc -= cc_day[k - 14]
            if k >= 14:
                sgk = math.sqrt(max(0.0, run_gk / 14.0))
                scc = math.sqrt(max(1e-12, run_cc / 14.0))
                isr14[k] = min(3.0, sgk / scc)

    # O(N) sliding-window Abdi-Ranaldo (2017, RFS) 21D CHL spread (bps) & Campbell-Grossman-Wang (1993, QJE) Vol-Reversal
    ar_spread_21d: list[float | None] = [None] * n
    cgw_interaction: list[float | None] = [None] * n
    if has_real_ohlc and n >= 22:
        eta_arr: list[float | None] = [
            0.5 * (math.log(highs[k]) + math.log(lows[k])) if (highs[k] > 0.0 and lows[k] > 0.0) else None
            for k in range(n)
        ]
        ln_c_arr: list[float | None] = [math.log(closes[k]) if closes[k] > 0.0 else None for k in range(n)]
        ar_day: list[float] = [0.0] * n
        for k in range(1, n):
            if ln_c_arr[k - 1] is not None and eta_arr[k - 1] is not None and eta_arr[k] is not None:
                prod_ar = (ln_c_arr[k - 1] - eta_arr[k - 1]) * (ln_c_arr[k - 1] - eta_arr[k])
                ar_day[k] = 2.0 * math.sqrt(max(0.0, prod_ar)) * 10000.0
        run_ar = 0.0
        for k in range(n):
            run_ar += ar_day[k]
            if k >= 21:
                run_ar -= ar_day[k - 21]
            if k >= 21:
                ar_spread_21d[k] = run_ar / 21.0

        run_v30 = 0.0
        for k in range(n):
            run_v30 += qvols[k]
            if k >= 30:
                run_v30 -= qvols[k - 30]
            if k >= 30 and run_v30 > 0.0 and closes[k - 3] > 0.0 and closes[k] > 0.0:
                v30_avg = run_v30 / 30.0
                v3_avg = (qvols[k] + qvols[k - 1] + qvols[k - 2]) / 3.0
                rvol3 = v3_avg / v30_avg
                r3_pct = math.log(closes[k] / closes[k - 3]) * 100.0
                cgw_interaction[k] = (-r3_pct) * math.log(max(0.25, rvol3))

    high10_prev: list[float | None] = [max(highs[k - 10 : k]) if k >= 10 else None for k in range(n)]
    ret28: list[float | None] = [None] * n
    sharpe_mom28: list[float | None] = [None] * n
    for k in range(28, n):
        if closes[k - 28] > 0.0:
            r28_v = (closes[k] - closes[k - 28]) / closes[k - 28]
            ret28[k] = r28_v
            d_r = [(closes[j] - closes[j - 1]) / closes[j - 1] for j in range(k - 27, k + 1) if closes[j - 1] > 0.0]
            sd_28 = statistics.stdev(d_r) if len(d_r) >= 10 else 0.0
            sharpe_mom28[k] = (r28_v / (sd_28 * math.sqrt(28.0))) if sd_28 > 1e-9 else 0.0

    er20_arr: list[float | None] = [None] * n
    for k in range(20, n):
        net20 = abs(closes[k] - closes[k - 20])
        path20 = sum(abs(closes[j] - closes[j - 1]) for j in range(k - 19, k + 1))
        er20_arr[k] = (net20 / path20) if path20 > 1e-12 else 0.0

    return {
        "opens": opens,
        "highs": highs,
        "lows": lows,
        "closes": closes,
        "rsi": rsi,
        "atr": atr,
        "er20": er20_arr,
        "low20": low20,
        "high10_prev": high10_prev,
        "high16_prev": high16_prev,
        "high20_prev": high20_prev,
        "high22": high22,
        "ema50": ema50,
        "ema200": ema200,
        "rv14": rv14,
        "cmf20": cmf20,
        "amihud30": amihud30,
        "clv": clv_arr,
        "ret1d": ret1d_arr,
        "ret28": ret28,
        "sharpe_mom28": sharpe_mom28,
        "isr14": isr14,
        "ar_spread_21d": ar_spread_21d,
        "cgw_interaction": cgw_interaction,
        "len": n,
    }


def _align_klines_chronologically(
    klines_by_symbol: dict[str, list[dict[str, Any]]]
) -> tuple[list[str], dict[str, list[dict[str, Any] | None]], dict[str, dict[str, Any]]]:
    """Align multi-asset klines chronologically by UTC date (if open_time present) or right-aligned index."""
    non_empty = {sym.upper(): rows for sym, rows in klines_by_symbol.items() if rows}
    if not non_empty:
        return [], {}, {}

    def _make_bar(pre: dict[str, Any], idx: int) -> dict[str, Any]:
        return {
            "open_idx": idx,
            "open": pre["opens"][idx],
            "high": pre["highs"][idx],
            "low": pre["lows"][idx],
            "close": pre["closes"][idx],
            "prev_close": pre["closes"][idx - 1],
            "rsi": pre["rsi"][idx],
            "atr": pre["atr"][idx],
            "er20": pre["er20"][idx],
            "low20": pre["low20"][idx],
            "prev_low20": pre["low20"][idx - 1],
            "high10_prev": pre["high10_prev"][idx],
            "high16_prev": pre["high16_prev"][idx],
            "high20_prev": pre["high20_prev"][idx],
            "high22": pre["high22"][idx],
            "ema50": pre["ema50"][idx],
            "ema200": pre["ema200"][idx],
            "rv14": pre["rv14"][idx],
            "cmf20": pre["cmf20"][idx],
            "amihud30": pre["amihud30"][idx],
            "clv": pre["clv"][idx],
            "ret1d": pre["ret1d"][idx],
            "ret28": pre["ret28"][idx],
            "sharpe_mom28": pre["sharpe_mom28"][idx],
            "isr14": pre["isr14"][idx],
            "ar_spread_21d": pre["ar_spread_21d"][idx],
            "cgw_interaction": pre["cgw_interaction"][idx],
        }

    has_ts = all("open_time" in rows[-1] for rows in non_empty.values())
    precomp: dict[str, dict[str, Any]] = {}
    if has_ts:
        all_days: set[str] = set()
        sym_day_idx: dict[str, dict[str, int]] = {}
        for sym, rows in non_empty.items():
            closed = rows[:-1] if len(rows) > 35 else rows
            precomp[sym] = _precompute_backtest_series(closed)
            dmap: dict[str, int] = {}
            for idx, bar in enumerate(closed):
                day_iso = datetime.fromtimestamp(float(bar["open_time"]) / 1000.0, tz=timezone.utc).date().isoformat()
                dmap[day_iso] = idx
                all_days.add(day_iso)
            sym_day_idx[sym] = dmap

        timeline = sorted(all_days)[-1500:]
        aligned: dict[str, list[dict[str, Any] | None]] = {}
        for sym in non_empty:
            dmap = sym_day_idx[sym]
            pre = precomp[sym]
            arr: list[dict[str, Any] | None] = []
            for day_iso in timeline:
                idx = dmap.get(day_iso)
                arr.append(None if (idx is None or idx < 50) else _make_bar(pre, idx))
            aligned[sym] = arr
        return timeline, aligned, precomp

    max_len = max(len(rows) for rows in non_empty.values())
    timeline = [f"BAR_{i:04d}" for i in range(max_len)]
    aligned = {}
    for sym, rows in non_empty.items():
        pre = _precompute_backtest_series(rows)
        precomp[sym] = pre
        offset = max_len - len(rows)
        arr = [None] * max_len
        for idx in range(50, len(rows)):
            arr[offset + idx] = _make_bar(pre, idx)
        aligned[sym] = arr
    return timeline, aligned, precomp


def _calc_probabilistic_sharpe_ratio(daily_rets: list[float], benchmark_sr_daily: float = 0.0) -> float | None:
    """Compute Bailey & Lopez de Prado (2012) Probabilistic Sharpe Ratio (PSR %) adjusting for skewness & kurtosis."""
    n = len(daily_rets)
    if n < 20:
        return None
    mu = statistics.mean(daily_rets)
    sd = statistics.stdev(daily_rets)
    if sd <= 1e-12:
        return None
    sr = mu / sd
    m3 = sum(((r - mu) / sd) ** 3 for r in daily_rets) / float(n)
    m4 = sum(((r - mu) / sd) ** 4 for r in daily_rets) / float(n)
    denom_sq = 1.0 - m3 * sr + ((m4 - 1.0) / 4.0) * (sr * sr)
    if denom_sq <= 1e-9:
        denom_sq = 1e-9
    z = ((sr - benchmark_sr_daily) * math.sqrt(float(n - 1))) / math.sqrt(denom_sq)
    psr = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))) * 100.0
    return round(max(0.0, min(100.0, psr)), 1)


def _calc_block_bootstrap_portfolio_ci(
    daily_rets: list[float],
    n_boot: int = 400,
    block_len: int = 20,
    seed: int = 42,
) -> dict[str, float | None]:
    """Deterministic Politis-Romano Circular Block Bootstrap 95% CI for cumulative ROI, Sharpe, and tail MaxDD."""
    n = len(daily_rets)
    if n < 40:
        return {
            "roi_lo_pct": None,
            "roi_hi_pct": None,
            "sharpe_lo": None,
            "sharpe_hi": None,
            "max_dd_worst_95_pct": None,
        }
    rng = random.Random(seed)
    blk = max(5, min(block_len, n // 4))
    rois: list[float] = []
    sharpes: list[float] = []
    dds: list[float] = []
    for _ in range(n_boot):
        sample: list[float] = []
        while len(sample) < n:
            start = rng.randrange(n)
            for j in range(blk):
                if len(sample) >= n:
                    break
                sample.append(daily_rets[(start + j) % n])
        eq = 1.0
        pk = 1.0
        mdd = 0.0
        for r in sample:
            eq *= max(0.01, 1.0 + r)
            if eq > pk:
                pk = eq
            dd = (eq / pk - 1.0) * 100.0
            if dd < mdd:
                mdd = dd
        rois.append((eq - 1.0) * 100.0)
        dds.append(mdd)
        mu = sum(sample) / float(n)
        var = sum((r - mu) ** 2 for r in sample) / float(max(1, n - 1))
        sd = math.sqrt(max(0.0, var))
        sharpes.append(((mu / sd) * math.sqrt(365.0)) if sd > 1e-12 else 0.0)
    rois.sort()
    sharpes.sort()
    dds.sort()
    lo_idx = max(0, int(0.025 * len(rois)))
    hi_idx = min(len(rois) - 1, int(0.975 * len(rois)))
    dd_idx = max(0, int(0.05 * len(dds)))
    return {
        "roi_lo_pct": round(rois[lo_idx], 2),
        "roi_hi_pct": round(rois[hi_idx], 2),
        "sharpe_lo": round(sharpes[lo_idx], 2),
        "sharpe_hi": round(sharpes[hi_idx], 2),
        "max_dd_worst_95_pct": round(dds[dd_idx], 2),
    }


def run_portfolio_walk_forward_backtest(
    klines_by_symbol: dict[str, list[dict[str, Any]]],
    config: dict[str, Any] | None = None,
    initial_capital: float = 10000.0,
) -> dict[str, Any]:
    """Simulate realistic Quant Science v11.3 portfolio rotation over historical 1D bars.

    Features Next-Bar Open[t+1] execution, asymmetric market/SL slippage, pessimistic intra-bar ordering
    (no same-bar DCA->TP1 or TP1->TP2 fills), live-parity Drawdown Circuit Breaker, True Sortino,
    Probabilistic Sharpe Ratio (PSR), Circular Block Bootstrap 95% CI, BTC/Altcoin benchmarks,
    and yearly/regime breakdowns.
    """
    cfg = config or DEFAULT_CONFIG
    max_pos = max(1, int(cfg.get("max_active_paper_positions", 8)))
    max_per_sec = max(1, int(cfg.get("max_positions_per_sector", 2)))
    max_heat_pct = float(cfg.get("max_portfolio_heat_pct", 10.0))
    fee_side = float(cfg.get("paper_fee_bps", 12.5)) / 10000.0
    entry_slip_bps = max(0.0, float(cfg.get("backtest_entry_slippage_bps", 10.0)))
    sl_slip_bps = max(0.0, float(cfg.get("backtest_sl_slippage_bps", 25.0)))
    entry_slip = entry_slip_bps / 10000.0
    sl_slip = sl_slip_bps / 10000.0
    trail_act_prog = float(cfg.get("trailing_stop_activation_progress", 0.50))
    trail_atr_mult = float(cfg.get("trailing_stop_atr_mult", 1.5))
    cb_thresh_pct = float(cfg.get("drawdown_circuit_breaker_pct", -10.0))
    cb_window_days = int(cfg.get("drawdown_circuit_breaker_window_days", 90))
    cb_alloc_mult = float(cfg.get("drawdown_alloc_multiplier", 0.50))
    eq_ema_days = int(cfg.get("equity_curve_ema_days", DEFAULT_CONFIG["equity_curve_ema_days"]))
    eq_ema_mult = float(cfg.get("equity_curve_below_ema_mult", DEFAULT_CONFIG["equity_curve_below_ema_mult"]))
    gk_isr_thresh = float(cfg.get("gk_isr_threshold", 1.30))
    gk_isr_mult = float(cfg.get("gk_isr_alloc_multiplier", 0.80))
    max_ar_bps = float(cfg.get("max_abdi_ranaldo_spread_bps", DEFAULT_CONFIG["max_abdi_ranaldo_spread_bps"]))
    cgw_rank_w = float(cfg.get("cgw_reversal_rank_weight", DEFAULT_CONFIG["cgw_reversal_rank_weight"]))
    dca_freeze_on_macro = bool(cfg.get("dca_freeze_on_macro_block", DEFAULT_CONFIG["dca_freeze_on_macro_block"]))
    dual_engine_on = bool(cfg.get("dual_engine_enabled", DEFAULT_CONFIG["dual_engine_enabled"]))
    trend_slots = max(0, int(cfg.get("trend_sleeve_max_slots", DEFAULT_CONFIG["trend_sleeve_max_slots"]))) if dual_engine_on else 0
    dip_slots = max(0, int(cfg.get("dip_sleeve_max_slots", DEFAULT_CONFIG["dip_sleeve_max_slots"]))) if dual_engine_on else max_pos
    isolated_heat = bool(cfg.get("isolated_sleeve_heat", DEFAULT_CONFIG["isolated_sleeve_heat"])) and dual_engine_on
    dip_max_heat_pct = float(cfg.get("dip_sleeve_max_heat_pct", DEFAULT_CONFIG["dip_sleeve_max_heat_pct"]))
    dip_req_btc_ema50 = bool(cfg.get("dip_require_btc_above_ema50", DEFAULT_CONFIG["dip_require_btc_above_ema50"])) and dual_engine_on
    pyr_enabled = bool(cfg.get("winner_pyramiding_enabled", DEFAULT_CONFIG["winner_pyramiding_enabled"])) and dual_engine_on
    pyr_add_pct = float(cfg.get("pyramid_add_pct", DEFAULT_CONFIG["pyramid_add_pct"]))
    pyr_min_atr = float(cfg.get("pyramid_min_atr_gain", DEFAULT_CONFIG["pyramid_min_atr_gain"]))
    mom_rot_on = bool(cfg.get("mom_rotation_enabled", DEFAULT_CONFIG["mom_rotation_enabled"])) and dual_engine_on
    mom_rot_slots = max(0, int(cfg.get("mom_rotation_max_slots", DEFAULT_CONFIG["mom_rotation_max_slots"]))) if mom_rot_on else 0
    mom_rot_alloc = float(cfg.get("mom_rotation_alloc_pct", DEFAULT_CONFIG["mom_rotation_alloc_pct"]))
    mom_rot_rebal = max(1, int(cfg.get("mom_rotation_rebalance_days", DEFAULT_CONFIG["mom_rotation_rebalance_days"])))
    mom_rot_keep_n = max(1, int(cfg.get("mom_rotation_keep_top_n", DEFAULT_CONFIG["mom_rotation_keep_top_n"])))
    mom_rot_min_r28 = float(cfg.get("mom_rotation_min_ret28_pct", DEFAULT_CONFIG["mom_rotation_min_ret28_pct"])) / 100.0
    mom_ch_mult = float(cfg.get("mom_rotation_chandelier_mult", DEFAULT_CONFIG["mom_rotation_chandelier_mult"]))
    vol_target_on = bool(cfg.get("vol_target_sizing_enabled", DEFAULT_CONFIG["vol_target_sizing_enabled"])) and dual_engine_on
    vol_target_risk = float(cfg.get("vol_target_risk_pct", DEFAULT_CONFIG["vol_target_risk_pct"]))
    vol_target_max = float(cfg.get("vol_target_max_alloc_pct", DEFAULT_CONFIG["vol_target_max_alloc_pct"]))
    comp_frac = max(0.0, min(1.0, float(cfg.get("compounding_profit_fraction", DEFAULT_CONFIG["compounding_profit_fraction"]))))
    dyn_comp_on = bool(cfg.get("dynamic_compounding_enabled", DEFAULT_CONFIG["dynamic_compounding_enabled"])) and comp_frac > 0.0
    comp_bull_frac = max(0.0, min(1.0, float(cfg.get("compounding_bull_fraction", DEFAULT_CONFIG["compounding_bull_fraction"]))))
    comp_bear_frac = max(0.0, min(1.0, float(cfg.get("compounding_bear_fraction", DEFAULT_CONFIG["compounding_bear_fraction"]))))
    trend_include_btc_eth = bool(cfg.get("trend_include_btc_eth", DEFAULT_CONFIG["trend_include_btc_eth"]))
    trend_alloc_pct = float(cfg.get("trend_sleeve_alloc_pct", DEFAULT_CONFIG["trend_sleeve_alloc_pct"]))
    ch_atr_mult = float(cfg.get("trend_chandelier_atr_mult", DEFAULT_CONFIG["trend_chandelier_atr_mult"]))
    trend_max_init_sl_pct = float(cfg.get("trend_max_initial_sl_pct", DEFAULT_CONFIG["trend_max_initial_sl_pct"]))
    trend_don_days = int(cfg.get("trend_donchian_days", DEFAULT_CONFIG["trend_donchian_days"]))
    trend_min_er20 = float(cfg.get("trend_min_kaufman_er20", DEFAULT_CONFIG["trend_min_kaufman_er20"]))
    trend_be_shield_atr = float(cfg.get("trend_breakeven_shield_atr", DEFAULT_CONFIG["trend_breakeven_shield_atr"]))
    trend_cd_bars = max(0, int(cfg.get("trend_exit_cooldown_days", DEFAULT_CONFIG["trend_exit_cooldown_days"])))
    trend_max_bo_pct = float(cfg.get("trend_max_breakout_pct", DEFAULT_CONFIG["trend_max_breakout_pct"]))
    cap_no_overlap = bool(cfg.get("cap_sniper_no_overlap", DEFAULT_CONFIG["cap_sniper_no_overlap"]))
    cap_target_syms = [str(s).upper() for s in (cfg.get("cap_sniper_targets") or DEFAULT_CONFIG["cap_sniper_targets"]) if str(s).strip()] or ["BTC"]
    daily_top_n = max(1, int(cfg.get("auto_paper_top_n", DEFAULT_CONFIG["auto_paper_top_n"])))
    cd_bars = 5
    use_time_stop = bool(cfg.get("auto_sell_time_stop_enabled", False))
    max_hold = 20

    timeline, aligned, _ = _align_klines_chronologically(klines_by_symbol)
    n_bars = len(timeline)
    if n_bars < 70:
        return {
            "bars_simulated": n_bars,
            "initial_capital_usd": round(initial_capital, 2),
            "final_equity_usd": round(initial_capital, 2),
            "net_roi_pct": 0.0,
            "total_trades": 0,
            "error": "Insufficient historical bars (<70) for portfolio simulation.",
        }

    benchmarks = {u["symbol"].upper() for u in UNIVERSE if u.get("benchmark")} | {"BTC", "ETH"}
    tko_only_bt = bool(cfg.get("tokocrypto_only_universe", DEFAULT_CONFIG["tokocrypto_only_universe"]))
    tko_excl_bt = (
        {str(s).upper() for s in (cfg.get("tokocrypto_excluded_symbols") or DEFAULT_CONFIG["tokocrypto_excluded_symbols"])}
        if tko_only_bt
        else set()
    )
    tradable_syms = sorted(s for s in aligned if s not in benchmarks and s.upper() not in tko_excl_bt)
    if not tradable_syms:
        tradable_syms = sorted(s for s in aligned if s.upper() not in tko_excl_bt)
    trend_syms = (
        sorted(set(tradable_syms) | ({"BTC", "ETH"} & set(aligned.keys())))
        if trend_include_btc_eth
        else list(tradable_syms)
    )

    cash = float(initial_capital)
    cap_on = bool(cfg.get("cap_sniper_enabled", DEFAULT_CONFIG["cap_sniper_enabled"]))
    cap_dd_thresh = float(cfg.get("cap_sniper_dd_pct", DEFAULT_CONFIG["cap_sniper_dd_pct"]))
    cap_alloc_pct = max(0.0, min(0.50, float(cfg.get("cap_sniper_alloc_pct", DEFAULT_CONFIG["cap_sniper_alloc_pct"]))))
    cap_trail_pct = max(0.05, min(0.50, float(cfg.get("cap_sniper_trail_pct", DEFAULT_CONFIG["cap_sniper_trail_pct"]))))
    cap_max_tranches = max(1, int(cfg.get("cap_sniper_tranches", DEFAULT_CONFIG["cap_sniper_tranches"])))
    cap_spacing_d = max(7, int(cfg.get("cap_sniper_spacing_days", DEFAULT_CONFIG["cap_sniper_spacing_days"])))
    cap_pos: dict[str, dict[str, Any]] = {}
    cap_tranches_filled = 0
    cap_last_tranche_bar = -999
    cap_pending_buy = False
    cap_pending_sell: set[str] = set()
    cap_entries_count = 0
    cap_realized_pnl = 0.0
    btc_high_hist_cap: list[float] = []
    fees_paid = 0.0
    slippage_paid = 0.0
    open_pos: dict[str, dict[str, Any]] = {}
    pending_entries: list[tuple[str, str, dict[str, Any], float, float, str, float]] = []
    pending_pyramids: list[tuple[str, float]] = []
    pending_rot_exits: set[str] = set()
    cooldown_until: dict[str, int] = {}
    last_close: dict[str, float] = {}

    closed_pnls: list[float] = []
    entry_regime_trades: dict[str, list[tuple[float, float]]] = {}
    sleeve_trades: dict[str, list[tuple[float, float]]] = {"TREND_BREAKOUT": [], "MOM_ROTATION": [], "DIP_REVERSION": []}
    hold_days_list: list[int] = []
    sector_trade_counts: dict[str, int] = {}
    symbol_pnl: dict[str, float] = {}
    sym_trade_rets: dict[str, list[float]] = {s: [] for s in tradable_syms}
    causal_ev_blocked = 0
    ar_spread_blocked = 0
    dca_frozen_count = 0
    pyramids_executed = 0
    rotation_exits = 0
    circuit_breaker_days = 0
    prev_macro_blocked = False
    tp1_hits = 0
    tp2_hits = 0
    trailing_exits = 0
    breakeven_exits = 0
    stop_exits = 0
    time_exits = 0

    def _record_closed_trade(sym_c: str, pos_c: dict[str, Any], pnl_c: float, hold_d: int) -> None:
        closed_pnls.append(pnl_c)
        hold_days_list.append(max(1, hold_d))
        symbol_pnl[sym_c] = round(symbol_pnl.get(sym_c, 0.0) + pnl_c, 2)
        tr_ret = pnl_c / max(1.0, float(pos_c.get("max_invested", 1.0)))
        slv_c = str(pos_c.get("sleeve") or "DIP_REVERSION")
        sleeve_trades.setdefault(slv_c, []).append((pnl_c, tr_ret))
        if slv_c == "DIP_REVERSION":
            sym_trade_rets.setdefault(sym_c, []).append(tr_ret)
        e_reg = str(pos_c.get("entry_regime") or "UNKNOWN")
        entry_regime_trades.setdefault(e_reg, []).append((pnl_c, tr_ret))

    peak_eq = float(initial_capital)
    max_dd_pct = 0.0
    dd_sq_sum = 0.0
    equity_curve: list[dict[str, Any]] = []
    eq_hist: list[float] = [float(initial_capital)]
    eq_ema: float = float(initial_capital)
    daily_rets: list[float] = []
    daily_dates: list[str] = []
    daily_eqs: list[float] = []
    deployed_pcts: list[float] = []
    bull_rets: list[float] = []
    bear_rets: list[float] = []
    prev_eq = float(initial_capital)
    start_bar = 50

    for t in range(start_bar, n_bars):
        # 0.0 Execute queued Next-Bar Open[t] Macro Capitulation Sniper (#6A) exits & entries (zero lookahead)
        if cap_on and cap_pending_sell:
            for csym in list(cap_pending_sell):
                cp = cap_pos.get(csym)
                cbn = aligned.get(csym, [None] * n_bars)[t]
                if cp and cbn is not None:
                    copx = float(cbn.get("open") or cbn["close"])
                    if copx > 0.0:
                        cex = copx * (1.0 - entry_slip)
                        cgross = cp["shares"] * cex
                        cfee = cgross * fee_side
                        slippage_paid += cp["shares"] * copx * entry_slip
                        fees_paid += cfee
                        cash += cgross - cfee
                        cap_realized_pnl += (cgross - cfee) - cp["cost"]
                        del cap_pos[csym]
            cap_pending_sell.clear()
            if not cap_pos:
                cap_tranches_filled = 0
        if cap_on and cap_pending_buy:
            cap_pending_buy = False
            tranche_budget = cash * (cap_alloc_pct / float(cap_max_tranches))
            cap_targets = [s for s in cap_target_syms if s in aligned]
            per_sym = tranche_budget / float(max(1, len(cap_targets)))
            filled_any_cap = False
            for csym in cap_targets:
                cbn = aligned.get(csym, [None] * n_bars)[t]
                if cbn is None:
                    continue
                copx = float(cbn.get("open") or cbn["close"])
                cfee = per_sym * fee_side
                if copx > 0.0 and per_sym >= 5.0 and cash >= (per_sym + cfee):
                    cex = copx * (1.0 + entry_slip)
                    cash -= per_sym + cfee
                    fees_paid += cfee
                    slippage_paid += per_sym * entry_slip
                    sh_add = per_sym / cex
                    if csym not in cap_pos:
                        cap_pos[csym] = {"shares": sh_add, "cost": per_sym + cfee, "avg": cex, "peak": cex, "recovered": False}
                    else:
                        cp = cap_pos[csym]
                        cp["shares"] += sh_add
                        cp["cost"] += per_sym + cfee
                        cp["avg"] = cp["cost"] / cp["shares"]
                    filled_any_cap = True
            if filled_any_cap:
                cap_tranches_filled += 1
                cap_last_tranche_bar = t
                cap_entries_count += 1

        # 0A. Execute queued Next-Bar Open[t] Momentum Rotation exits
        if pending_rot_exits:
            for sym_r in list(pending_rot_exits):
                pr = open_pos.get(sym_r)
                bn_r = aligned.get(sym_r, [None] * n_bars)[t]
                if not pr or pr.get("sleeve") != "MOM_ROTATION" or bn_r is None:
                    continue
                opx_r = float(bn_r.get("open") or bn_r["close"])
                if opx_r <= 0.0:
                    continue
                ex_r = opx_r * (1.0 - entry_slip)
                gross_r = pr["shares"] * ex_r
                slippage_paid += pr["shares"] * opx_r * entry_slip
                fee_r = gross_r * fee_side
                cash += gross_r - fee_r
                fees_paid += fee_r
                pnl_r = (gross_r - fee_r) - pr["cost_rem"] + pr["realized_partial"]
                _record_closed_trade(sym_r, pr, pnl_r, t - pr["entry_bar"])
                rotation_exits += 1
                del open_pos[sym_r]
            pending_rot_exits.clear()

        # 0B. Execute queued Next-Bar Open[t] Anti-Martingale Winner Pyramids (+50% add-on on proven winners)
        if pending_pyramids:
            for sym_p, add_usd in pending_pyramids:
                pp = open_pos.get(sym_p)
                bn_p = aligned.get(sym_p, [None] * n_bars)[t]
                if not pp or bn_p is None or pp.get("pyramided"):
                    continue
                opx_p = float(bn_p.get("open") or bn_p["close"])
                fee_p = add_usd * fee_side
                if opx_p <= 0.0 or cash < (add_usd + fee_p):
                    continue
                ex_p = opx_p * (1.0 + entry_slip)
                cash -= add_usd + fee_p
                fees_paid += fee_p
                slippage_paid += add_usd * entry_slip
                pp["shares"] += add_usd / ex_p
                pp["cost_rem"] += add_usd + fee_p
                pp["max_invested"] += add_usd + fee_p
                pp["avg_entry"] = pp["cost_rem"] / pp["shares"]
                pp["pyramided"] = True
                pp["active_sl"] = max(pp["active_sl"], pp["avg_entry"] * 0.99)
                pyramids_executed += 1
            pending_pyramids = []

        # 0C. Execute queued Next-Bar Open[t] signals generated on prior bar close[t-1]
        if pending_entries:
            eff_comp_t = pending_entries[0][6]
            eq_base = calc_compounding_capital_base(
                initial_capital, prev_eq, config={**cfg, "compounding_profit_fraction": eff_comp_t}
            )
            cur_heat_open = 0.0
            sec_counts_open: dict[str, int] = {}
            tr_open_cnt = 0
            dp_open_cnt = 0
            mom_open_cnt = 0
            for sym_o, po in open_pos.items():
                sec_o = _sector_for_symbol(sym_o)
                sec_counts_open[sec_o] = sec_counts_open.get(sec_o, 0) + 1
                slv_o = po.get("sleeve")
                is_runner_o = slv_o in {"TREND_BREAKOUT", "MOM_ROTATION"}
                if slv_o == "TREND_BREAKOUT":
                    tr_open_cnt += 1
                elif slv_o == "MOM_ROTATION":
                    mom_open_cnt += 1
                else:
                    dp_open_cnt += 1
                if (not isolated_heat or not is_runner_o) and po["avg_entry"] > 0 and po["active_sl"] < po["avg_entry"]:
                    cur_heat_open += ((po["avg_entry"] - po["active_sl"]) / po["avg_entry"]) * (po["cost_rem"] / eq_base) * 100.0
            eff_dip_heat_cap = dip_max_heat_pct if isolated_heat else max_heat_pct
            rem_heat_open = max(0.0, eff_dip_heat_cap - cur_heat_open)
            tr_added_day = 0
            dp_added_day = 0
            mom_added_day = 0

            for item_p in pending_entries:
                sleeve_sig, sym, sig_bar, btc_stress_mult, cb_mult_sig, entry_reg_sig, _ = item_p
                if sym in open_pos:
                    continue
                if sleeve_sig != "MOM_ROTATION" and (tr_open_cnt + dp_open_cnt) >= max_pos:
                    continue
                if sleeve_sig == "TREND_BREAKOUT" and (tr_open_cnt >= trend_slots or tr_added_day >= daily_top_n):
                    continue
                if sleeve_sig == "MOM_ROTATION" and (mom_open_cnt >= mom_rot_slots or mom_added_day >= daily_top_n):
                    continue
                if sleeve_sig == "DIP_REVERSION" and (dp_open_cnt >= dip_slots or dp_added_day >= daily_top_n or rem_heat_open < 0.5):
                    continue
                sec = _sector_for_symbol(sym)
                if sleeve_sig != "MOM_ROTATION" and sec != "UNCLASSIFIED" and sec_counts_open.get(sec, 0) >= max_per_sec:
                    continue
                bar_now = aligned[sym][t]
                if bar_now is None:
                    continue
                raw_open = float(bar_now.get("open") or bar_now["close"])
                if raw_open <= 0.0:
                    continue
                exec_px = raw_open * (1.0 + entry_slip)
                atr_t = float(sig_bar["atr"])
                isr_t = sig_bar.get("isr14")
                gk_mult = gk_isr_mult if (isr_t is not None and float(isr_t) > gk_isr_thresh) else 1.0

                if sleeve_sig in {"TREND_BREAKOUT", "MOM_ROTATION"}:
                    is_mom = sleeve_sig == "MOM_ROTATION"
                    sl_mult_use = mom_ch_mult if is_mom else ch_atr_mult
                    base_alloc_use = mom_rot_alloc if is_mom else trend_alloc_pct
                    sl_px = max(0.0001, exec_px - sl_mult_use * atr_t)
                    if not is_mom:
                        sl_px = cap_initial_stop_price(exec_px, sl_px, trend_max_init_sl_pct)
                    stop_dist_pct = max(3.0, (exec_px - sl_px) / exec_px * 100.0)
                    if vol_target_on:
                        base_alloc_use = calc_vol_target_alloc_pct(exec_px, sl_px, config=cfg, fallback_alloc_pct=base_alloc_use)
                    alloc_tr = min(vol_target_max, base_alloc_use * gk_mult * cb_mult_sig)
                    t1_usd = round(eq_base * (alloc_tr / 100.0), 2)
                    t1_fee = t1_usd * fee_side
                    if t1_usd < 150.0 or cash < (t1_usd + t1_fee):
                        continue
                    cash -= t1_usd + t1_fee
                    fees_paid += t1_fee
                    slippage_paid += t1_usd * entry_slip
                    shares = t1_usd / exec_px
                    last_close[sym] = exec_px
                    open_pos[sym] = {
                        "sleeve": sleeve_sig,
                        "entry_bar": t,
                        "entry_regime": entry_reg_sig,
                        "budget_usd": t1_usd,
                        "shares": shares,
                        "cost_rem": t1_usd + t1_fee,
                        "max_invested": t1_usd + t1_fee,
                        "avg_entry": (t1_usd + t1_fee) / shares,
                        "active_sl": sl_px,
                        "atr_entry": atr_t,
                        "high_since": exec_px,
                        "filled": [1],
                        "tp1_hit": False,
                        "trailing_active": False,
                        "pyramided": False,
                        "realized_partial": 0.0,
                    }
                    if is_mom:
                        mom_open_cnt += 1
                        mom_added_day += 1
                    else:
                        tr_open_cnt += 1
                        tr_added_day += 1
                    if not isolated_heat:
                        rem_heat_open = max(0.0, rem_heat_open - (stop_dist_pct * (t1_usd / eq_base)))
                else:
                    sl_px = max(0.0001, exec_px - 1.8 * atr_t)
                    stop_dist_pct = max(2.0, (exec_px - sl_px) / exec_px * 100.0)
                    allowed_pct = min(20.0, (rem_heat_open / stop_dist_pct) * 100.0) * btc_stress_mult * gk_mult * cb_mult_sig
                    budget = round(eq_base * (allowed_pct / 100.0), 2)
                    t1_usd = round(budget * 0.40, 2)
                    t1_fee = t1_usd * fee_side
                    if budget < 150.0 or cash < (t1_usd + t1_fee):
                        continue
                    cash -= t1_usd + t1_fee
                    fees_paid += t1_fee
                    slippage_paid += t1_usd * entry_slip
                    shares = t1_usd / exec_px
                    last_close[sym] = exec_px
                    open_pos[sym] = {
                        "sleeve": "DIP_REVERSION",
                        "entry_bar": t,
                        "entry_regime": entry_reg_sig,
                        "budget_usd": budget,
                        "shares": shares,
                        "cost_rem": t1_usd + t1_fee,
                        "max_invested": t1_usd + t1_fee,
                        "avg_entry": (t1_usd + t1_fee) / shares,
                        "dca2": round(exec_px - 0.65 * atr_t, 6),
                        "dca3": round(exec_px - 1.15 * atr_t, 6),
                        "tp1": round(exec_px + 2.0 * atr_t, 6),
                        "tp2": round(exec_px + 3.8 * atr_t, 6),
                        "active_sl": sl_px,
                        "atr_entry": atr_t,
                        "filled": [1],
                        "tp1_hit": False,
                        "trailing_active": False,
                        "realized_partial": 0.0,
                    }
                    dp_open_cnt += 1
                    dp_added_day += 1
                    rem_heat_open = max(0.0, rem_heat_open - (stop_dist_pct * (t1_usd / eq_base)))
                if sec != "UNCLASSIFIED":
                    sec_counts_open[sec] = sec_counts_open.get(sec, 0) + 1
                sector_trade_counts[sec] = sector_trade_counts.get(sec, 0) + 1
            pending_entries = []

        # 1. Manage existing open positions (Trend Chandelier Exit + Dip Pessimistic Intra-Bar Ordering)
        for sym in list(open_pos.keys()):
            bar = aligned[sym][t]
            if bar is None:
                continue
            p = open_pos[sym]
            close_t = float(bar["close"])
            high_t = float(bar["high"])
            low_t = float(bar["low"])
            last_close[sym] = close_t

            if p.get("sleeve") in {"TREND_BREAKOUT", "MOM_ROTATION"}:
                atr_v = float(bar.get("atr") or p["atr_entry"])
                p["high_since"] = max(float(p.get("high_since") or p["avg_entry"]), high_t)
                h22_b = bar.get("high22")
                ref_hi = max(p["high_since"], float(h22_b)) if h22_b is not None else p["high_since"]
                eff_ch_use = mom_ch_mult if p.get("sleeve") == "MOM_ROTATION" else ch_atr_mult
                ch_sl = ref_hi - eff_ch_use * atr_v
                if ch_sl > p["active_sl"]:
                    p["active_sl"] = ch_sl
                    p["trailing_active"] = True
                if (
                    trend_be_shield_atr > 0.0
                    and p.get("sleeve") == "TREND_BREAKOUT"
                    and p["high_since"] >= p["avg_entry"] + trend_be_shield_atr * p["atr_entry"]
                ):
                    be_lvl = p["avg_entry"] * 1.002
                    if be_lvl > p["active_sl"]:
                        p["active_sl"] = be_lvl
                        p["trailing_active"] = True
                if close_t <= p["active_sl"]:
                    exit_px = close_t * (1.0 - sl_slip)
                    gross = p["shares"] * exit_px
                    slippage_paid += p["shares"] * close_t * sl_slip
                    fee = gross * fee_side
                    cash += gross - fee
                    fees_paid += fee
                    pnl = (gross - fee) - p["cost_rem"] + p["realized_partial"]
                    _record_closed_trade(sym, p, pnl, t - p["entry_bar"])
                    if pnl > 0.0:
                        trailing_exits += 1
                    else:
                        stop_exits += 1
                    del open_pos[sym]
                    cooldown_until[sym] = t + trend_cd_bars
                    continue
                if pyr_enabled and p.get("sleeve") == "TREND_BREAKOUT" and (not p.get("pyramided")):
                    h10p_b = bar.get("high10_prev")
                    if (
                        close_t >= p["avg_entry"] + pyr_min_atr * p["atr_entry"]
                        and p["active_sl"] >= p["avg_entry"] * 0.96
                        and h10p_b is not None
                        and close_t > float(h10p_b)
                    ):
                        pending_pyramids.append((sym, round(p["budget_usd"] * pyr_add_pct, 2)))
                continue

            # A. Stop / breakeven / trailing check on confirmed daily close (with adverse SL slippage)
            if close_t <= p["active_sl"]:
                exit_px = close_t * (1.0 - sl_slip)
                gross = p["shares"] * exit_px
                slippage_paid += p["shares"] * close_t * sl_slip
                fee = gross * fee_side
                cash += gross - fee
                fees_paid += fee
                pnl = (gross - fee) - p["cost_rem"] + p["realized_partial"]
                _record_closed_trade(sym, p, pnl, t - p["entry_bar"])
                if p["tp1_hit"]:
                    if p["trailing_active"] and p["active_sl"] > p["avg_entry"]:
                        trailing_exits += 1
                    else:
                        breakeven_exits += 1
                else:
                    stop_exits += 1
                del open_pos[sym]
                cooldown_until[sym] = t + cd_bars
                continue

            # B. Pessimistic Intra-Bar: check TP1 BEFORE DCA so a single bar cannot fill low DCA then sell high TP1
            tp1_just_hit = False
            if not p["tp1_hit"] and high_t >= p["tp1"]:
                sell_sh = p["shares"] * 0.50
                gross = sell_sh * p["tp1"]
                fee = gross * fee_side
                cash += gross - fee
                fees_paid += fee
                cost_sold = p["cost_rem"] * 0.50
                p["realized_partial"] += (gross - fee) - cost_sold
                p["shares"] -= sell_sh
                p["cost_rem"] -= cost_sold
                p["tp1_hit"] = True
                p["active_sl"] = max(p["active_sl"], p["avg_entry"] * (1.0 + 2.0 * fee_side))
                tp1_hits += 1
                tp1_just_hit = True
            elif not p["tp1_hit"]:
                # C. Intraday DCA T2 / T3 limit fills before TP1 (frozen on macro_blocked crash days when enabled)
                if dca_freeze_on_macro and prev_macro_blocked:
                    for idx_t, lvl, _ in ((2, p["dca2"], 0.35), (3, p["dca3"], 0.25)):
                        if idx_t not in p["filled"] and lvl > p["active_sl"] and low_t <= lvl:
                            dca_frozen_count += 1
                else:
                    for idx_t, lvl, frac in ((2, p["dca2"], 0.35), (3, p["dca3"], 0.25)):
                        if idx_t not in p["filled"] and lvl > p["active_sl"] and low_t <= lvl:
                            t_usd = p["budget_usd"] * frac
                            t_fee = t_usd * fee_side
                            if cash >= (t_usd + t_fee):
                                cash -= t_usd + t_fee
                                fees_paid += t_fee
                                add_sh = t_usd / lvl
                                p["shares"] += add_sh
                                p["cost_rem"] += t_usd + t_fee
                                p["max_invested"] += t_usd + t_fee
                                p["avg_entry"] = p["cost_rem"] / p["shares"]
                                p["filled"].append(idx_t)

            # D. Final TP2 runner exit (disallow same-bar TP1+TP2 fill under pessimistic ordering)
            if p["tp1_hit"] and (not tp1_just_hit) and high_t >= p["tp2"] and p["shares"] > 0.0:
                gross = p["shares"] * p["tp2"]
                fee = gross * fee_side
                cash += gross - fee
                fees_paid += fee
                pnl = (gross - fee) - p["cost_rem"] + p["realized_partial"]
                _record_closed_trade(sym, p, pnl, t - p["entry_bar"])
                tp2_hits += 1
                del open_pos[sym]
                cooldown_until[sym] = t + cd_bars
                continue

            # E. ATR Profit-Lock Trailing Stop
            if p["tp1_hit"] and p["shares"] > 0.0:
                p["high_since_tp1"] = max(p.get("high_since_tp1", p["tp1"]), high_t)
                trig = p["tp1"] + trail_act_prog * (p["tp2"] - p["tp1"])
                if p["high_since_tp1"] >= trig:
                    atr_v = float(bar.get("atr") or p["atr_entry"])
                    lock = max(
                        p["tp1"] + 0.15 * (p["high_since_tp1"] - p["tp1"]),
                        p["high_since_tp1"] - trail_atr_mult * atr_v,
                    )
                    if lock > p["active_sl"]:
                        p["active_sl"] = lock
                        p["trailing_active"] = True

            # F. Optional vertical time-stop (OFF by default under Pure Spot rules)
            if use_time_stop and not p["tp1_hit"] and (t - p["entry_bar"]) >= max_hold:
                exit_px = close_t * (1.0 - entry_slip)
                gross = p["shares"] * exit_px
                slippage_paid += p["shares"] * close_t * entry_slip
                fee = gross * fee_side
                cash += gross - fee
                fees_paid += fee
                pnl = (gross - fee) - p["cost_rem"] + p["realized_partial"]
                _record_closed_trade(sym, p, pnl, t - p["entry_bar"])
                time_exits += 1
                del open_pos[sym]
                cooldown_until[sym] = t + cd_bars

        # 2. Mark-to-market daily portfolio equity
        open_val = 0.0
        for sym, p in open_pos.items():
            bar = aligned[sym][t]
            px = float(bar["close"]) if bar is not None else last_close.get(sym, p["avg_entry"])
            if bar is not None:
                last_close[sym] = px
            open_val += p["shares"] * px
        if cap_pos:
            for csym, cp in cap_pos.items():
                cb_m = aligned.get(csym, [None] * n_bars)[t]
                cpx = float(cb_m["close"]) if cb_m is not None else last_close.get(csym, cp["avg"])
                if cb_m is not None:
                    last_close[csym] = cpx
                open_val += cp["shares"] * cpx
        eq_t = cash + open_val
        eq_hist.append(eq_t)
        if eq_t > peak_eq:
            peak_eq = eq_t
        dd = ((eq_t - peak_eq) / peak_eq) * 100.0 if peak_eq > 0.0 else 0.0
        if dd < max_dd_pct:
            max_dd_pct = dd
        dd_sq_sum += dd * dd
        day_ret = ((eq_t - prev_eq) / prev_eq) if prev_eq > 0.0 else 0.0
        daily_rets.append(day_ret)
        daily_dates.append(timeline[t])
        daily_eqs.append(eq_t)
        deployed_pcts.append((open_val / eq_t * 100.0) if eq_t > 0.0 else 0.0)
        prev_eq = eq_t
        if t == start_bar or t == n_bars - 1 or t % 30 == 0:
            equity_curve.append({"bar": timeline[t], "equity_usd": round(eq_t, 2), "open_positions": len(open_pos)})

        # Live-parity Risk Throttle: Self-Adaptive Equity-Curve EMA_30 (v12.5.0) or legacy Rolling-90D DD CB
        eq_above_ema_t: bool | None = None
        if eq_ema_days > 0:
            alpha_eq = 2.0 / (float(eq_ema_days) + 1.0)
            eq_ema = alpha_eq * eq_t + (1.0 - alpha_eq) * eq_ema
            eq_above_ema_t = bool(eq_t >= eq_ema)
            cb_mult = eq_ema_mult if not eq_above_ema_t else 1.0
        else:
            ref_pk = peak_eq if cb_window_days <= 0 else max(eq_hist[-cb_window_days:])
            cb_dd = ((eq_t - ref_pk) / ref_pk) * 100.0 if ref_pk > 0.0 else 0.0
            cb_mult = cb_alloc_mult if cb_dd <= cb_thresh_pct else 1.0
        if cb_mult < 1.0:
            circuit_breaker_days += 1

        # 3. BTC Macro Filter & Regime Tracking before queuing next-bar entries
        btc_bar = aligned.get("BTC", [None] * n_bars)[t]
        macro_blocked = False
        btc_stress_mult = 1.0
        btc_ret = 0.0
        btc_above_ema50 = True
        entry_reg_t = "UNKNOWN"
        if btc_bar is not None:
            btc_prev_c = float(btc_bar["prev_close"])
            btc_c = float(btc_bar["close"])
            btc_ret = ((btc_c - btc_prev_c) / btc_prev_c) if btc_prev_c > 0 else 0.0
            btc_s1 = btc_bar.get("prev_low20")
            btc_rsi = btc_bar.get("rsi")
            btc_ema50 = btc_bar.get("ema50")
            btc_ema200 = btc_bar.get("ema200")
            btc_rv14 = btc_bar.get("rv14")
            if btc_ema50 is not None:
                btc_above_ema50 = bool(btc_c > float(btc_ema50))
                if btc_above_ema50:
                    bull_rets.append(day_ret)
                    entry_reg_t = "BULL_ABOVE_EMA50"
                else:
                    bear_rets.append(day_ret)
                    if btc_ema200 is not None and btc_c <= float(btc_ema200):
                        entry_reg_t = "FULL_BEAR_BELOW_EMA200"
                    else:
                        entry_reg_t = "PULLBACK_EMA200_TO_EMA50"
            if btc_ret <= -0.05 or (btc_s1 and btc_c < float(btc_s1)) or (btc_rsi and float(btc_rsi) >= 72.0):
                macro_blocked = True
            if btc_ema50 and btc_rv14 is not None and btc_c < float(btc_ema50) and float(btc_rv14) >= 55.0:
                btc_stress_mult = 0.55

        prev_macro_blocked = macro_blocked

        # 4. Scan end-of-day Tri-Engine signals and queue for Next-Bar Open[t+1] execution
        if t >= n_bars - 2:
            continue

        btc_crash_t = bool(
            btc_bar is not None
            and (btc_ret <= -0.05 or (btc_bar.get("prev_low20") and float(btc_bar["close"]) < float(btc_bar["prev_low20"])))
        )
        trend_cands: list[tuple[float, str, dict[str, Any]]] = []
        if dual_engine_on and trend_slots > 0 and not btc_crash_t:
            for sym in trend_syms:
                if sym in open_pos or t < cooldown_until.get(sym, 0):
                    continue
                bar = aligned[sym][t]
                if bar is None:
                    continue
                h20p = bar.get("high16_prev") if (trend_don_days == 16 and bar.get("high16_prev") is not None) else bar.get("high20_prev")
                atr_t = bar.get("atr")
                close_t = float(bar["close"])
                if h20p is None or atr_t is None or float(atr_t) <= 0.0 or close_t <= 0.0:
                    continue
                ar_sp_t = bar.get("ar_spread_21d")
                if max_ar_bps > 0.0 and ar_sp_t is not None and float(ar_sp_t) >= max_ar_bps:
                    ar_spread_blocked += 1
                    continue
                er20_t = bar.get("er20")
                if trend_min_er20 > 0.0 and er20_t is not None and float(er20_t) < trend_min_er20:
                    continue
                if close_t > float(h20p):
                    if cap_no_overlap and sym in cap_pos:
                        continue
                    bo_pct = ((close_t - float(h20p)) / max(1e-9, float(h20p))) * 100.0
                    if trend_max_bo_pct > 0.0 and bo_pct > trend_max_bo_pct:
                        continue
                    cmf_t = float(bar.get("cmf20") or 0.0)
                    trend_cands.append((bo_pct + 4.0 * cmf_t, sym, bar))
            trend_cands.sort(key=lambda x: (x[0], x[1]), reverse=True)

        # Sleeve 3: Weekly Sharpe-Momentum 28D Leader Rotation gated on BTC > EMA50
        rot_cands: list[tuple[float, str, dict[str, Any]]] = []
        if mom_rot_on and mom_rot_slots > 0 and ((t - start_bar) % mom_rot_rebal == 0 or not btc_above_ema50 or btc_crash_t):
            if not btc_above_ema50 or btc_crash_t:
                for sym_o, po in open_pos.items():
                    if po.get("sleeve") == "MOM_ROTATION":
                        pending_rot_exits.add(sym_o)
            else:
                ranked_m: list[tuple[float, str, dict[str, Any]]] = []
                for sym in tradable_syms:
                    bar = aligned[sym][t]
                    if bar is None or bar.get("sharpe_mom28") is None or bar.get("ret28") is None or not bar.get("atr"):
                        continue
                    ar_sp_m = bar.get("ar_spread_21d")
                    if max_ar_bps > 0.0 and ar_sp_m is not None and float(ar_sp_m) >= max_ar_bps:
                        continue
                    if float(bar["ret28"]) > mom_rot_min_r28 and (
                        bar.get("ema50") is None or float(bar["close"]) > float(bar["ema50"])
                    ):
                        ranked_m.append((float(bar["sharpe_mom28"]), sym, bar))
                ranked_m.sort(key=lambda x: (x[0], x[1]), reverse=True)
                top_keep_m = {s for _, s, _ in ranked_m[:mom_rot_keep_n]}
                for sym_o, po in open_pos.items():
                    if po.get("sleeve") == "MOM_ROTATION" and sym_o not in top_keep_m:
                        pending_rot_exits.add(sym_o)
                for sc_m, sym, bar in ranked_m[:mom_rot_slots]:
                    if sym not in open_pos and t >= cooldown_until.get(sym, 0):
                        rot_cands.append((sc_m, sym, bar))

        cands: list[tuple[float, str, dict[str, Any]]] = []
        dip_regime_ok = (not dip_req_btc_ema50) or btc_above_ema50
        if not macro_blocked and dip_slots > 0 and dip_regime_ok:
            cur_heat = 0.0
            for sym_o, po in open_pos.items():
                if isolated_heat and po.get("sleeve") in {"TREND_BREAKOUT", "MOM_ROTATION"}:
                    continue
                if po["avg_entry"] > 0 and po["active_sl"] < po["avg_entry"]:
                    cur_heat += ((po["avg_entry"] - po["active_sl"]) / po["avg_entry"]) * (po["cost_rem"] / initial_capital) * 100.0
            eff_dip_cap_sig = dip_max_heat_pct if isolated_heat else max_heat_pct
            if (eff_dip_cap_sig - cur_heat) >= 0.5:
                for sym in tradable_syms:
                    if sym in open_pos or t < cooldown_until.get(sym, 0):
                        continue
                    bar = aligned[sym][t]
                    if bar is None:
                        continue
                    rsi_t = bar.get("rsi")
                    low20_t = bar.get("low20")
                    atr_t = bar.get("atr")
                    close_t = float(bar["close"])
                    prev_c = float(bar["prev_close"])
                    if rsi_t is None or low20_t is None or atr_t is None or float(atr_t) <= 0.0 or close_t <= 0.0:
                        continue
                    prior_rets = sym_trade_rets.get(sym) or []
                    if len(prior_rets) >= 3 and statistics.mean(prior_rets) < 0.0:
                        causal_ev_blocked += 1
                        continue
                    primary = rsi_t <= 38.0 and close_t <= float(low20_t) * 1.06
                    secondary = 38.0 < rsi_t <= 42.0 and close_t <= float(low20_t) * 1.035 and close_t > prev_c
                    if primary or secondary:
                        ar_sp_t = bar.get("ar_spread_21d")
                        if max_ar_bps > 0.0 and ar_sp_t is not None and float(ar_sp_t) >= max_ar_bps:
                            ar_spread_blocked += 1
                            continue
                        cmf_t = float(bar.get("cmf20") or 0.0)
                        am_t = float(bar.get("amihud30") or 0.0)
                        clv_t = float(bar.get("clv") or 0.0)
                        has_vol = cmf_t != 0.0 or am_t != 0.0
                        rel_res = ((float(bar.get("ret1d") or 0.0) - btc_ret) * 100.0) if btc_bar is not None else 0.0
                        reclaim_bonus = (2.5 * clv_t + max(-2.0, min(3.0, rel_res * 0.4))) if has_vol else 0.0
                        cgw_t = bar.get("cgw_interaction")
                        cgw_bonus = max(-3.0, min(3.0, float(cgw_t) * cgw_rank_w)) if (has_vol and cgw_t is not None and cgw_rank_w > 0.0) else 0.0
                        prio = (38.0 - float(rsi_t)) + 6.0 * cmf_t - min(2.5, am_t * 1.5) + reclaim_bonus + cgw_bonus
                        cands.append((prio, sym, bar))
                cands.sort(key=lambda x: (x[0], x[1]), reverse=True)

        comp_frac_t = resolve_dynamic_compounding_fraction(
            cfg, eq_above_ema=eq_above_ema_t, btc_above_ema50=btc_above_ema50
        )
        if cap_on and btc_bar is not None:
            btc_hi_cap = float(btc_bar["high"])
            btc_cl_cap = float(btc_bar["close"])
            btc_e200_cap = btc_bar.get("ema200")
            btc_high_hist_cap.append(btc_hi_cap)
            ath_2y_cap = max(btc_high_hist_cap[-730:])
            btc_dd_ath_cap = ((btc_cl_cap - ath_2y_cap) / ath_2y_cap) * 100.0 if ath_2y_cap > 0.0 else 0.0
            for csym, cp in list(cap_pos.items()):
                cb_s = aligned.get(csym, [None] * n_bars)[t]
                if cb_s is None:
                    continue
                ccl = float(cb_s["close"])
                chi = float(cb_s["high"])
                ce200 = cb_s.get("ema200")
                if ce200 is not None and ccl > float(ce200) and ccl >= cp["avg"] * 1.25:
                    cp["recovered"] = True
                if cp["recovered"]:
                    cp["peak"] = max(cp["peak"], chi)
                    if ccl <= cp["peak"] * (1.0 - cap_trail_pct):
                        cap_pending_sell.add(csym)
            if (
                btc_dd_ath_cap <= cap_dd_thresh
                and (btc_e200_cap is None or btc_cl_cap < float(btc_e200_cap))
                and cap_tranches_filled < cap_max_tranches
                and (t - cap_last_tranche_bar) >= cap_spacing_d
            ):
                cap_pending_buy = True
        pending_entries = (
            [("TREND_BREAKOUT", sym, bar, btc_stress_mult, cb_mult, entry_reg_t, comp_frac_t) for _, sym, bar in trend_cands]
            + [("MOM_ROTATION", sym, bar, btc_stress_mult, cb_mult, entry_reg_t, comp_frac_t) for _, sym, bar in rot_cands]
            + [("DIP_REVERSION", sym, bar, btc_stress_mult, cb_mult, entry_reg_t, comp_frac_t) for _, sym, bar in cands]
        )

    # Liquidate any open positions cleanly at final bar for end-of-sample accounting
    for sym in list(open_pos.keys()):
        p = open_pos[sym]
        final_px = last_close.get(sym, p["avg_entry"])
        gross = p["shares"] * final_px
        fee = gross * fee_side
        cash += gross - fee
        fees_paid += fee
        pnl = (gross - fee) - p["cost_rem"] + p["realized_partial"]
        _record_closed_trade(sym, p, pnl, (n_bars - 1) - p["entry_bar"])
    open_pos.clear()
    for csym, cp in list(cap_pos.items()):
        cfin = last_close.get(csym, cp["avg"])
        cgross = cp["shares"] * cfin
        cfee = cgross * fee_side
        cash += cgross - cfee
        fees_paid += cfee
        cap_realized_pnl += (cgross - cfee) - cp["cost"]
    cap_pos.clear()

    final_eq = round(cash, 2)
    net_roi = round(((final_eq - initial_capital) / initial_capital) * 100.0, 2)
    years = max(0.25, (n_bars - start_bar) / 365.0)
    cagr = round((((max(1.0, final_eq) / initial_capital) ** (1.0 / years)) - 1.0) * 100.0, 2)
    wins = [x for x in closed_pnls if x > 0.0]
    losses = [abs(x) for x in closed_pnls if x <= 0.0]
    win_rate = round((len(wins) / len(closed_pnls)) * 100.0, 1) if closed_pnls else None
    profit_factor = round(sum(wins) / sum(losses), 2) if sum(losses) > 0.0 else (99.0 if wins else None)
    calmar = round(cagr / abs(max_dd_pct), 2) if max_dd_pct < 0.0 else None
    ulcer_index = round(math.sqrt(dd_sq_sum / float(max(1, len(daily_rets)))), 2)
    avg_hold_days = round(statistics.mean(hold_days_list), 1) if hold_days_list else None
    avg_deployed_pct = round(statistics.mean(deployed_pcts), 1) if deployed_pcts else 0.0

    sharpe = None
    sortino = None
    sharpe_t_stat = None
    if len(daily_rets) >= 20:
        mean_r = statistics.mean(daily_rets)
        std_r = statistics.stdev(daily_rets)
        if std_r > 0.0:
            sh_raw = (mean_r / std_r) * math.sqrt(365.0)
            sharpe = round(sh_raw, 2)
            sharpe_t_stat = round(sh_raw * math.sqrt(years), 2)
        # Standard Sortino: full-sample downside semi-deviation divided by N (not len(down_r))
        down_sq = sum(r * r for r in daily_rets if r < 0.0)
        if down_sq > 0.0:
            down_std = math.sqrt(down_sq / float(len(daily_rets)))
            if down_std > 0.0:
                sortino = round((mean_r / down_std) * math.sqrt(365.0), 2)

    psr_pct = _calc_probabilistic_sharpe_ratio(daily_rets)
    boot_ci = _calc_block_bootstrap_portfolio_ci(daily_rets, n_boot=400, block_len=20, seed=42)

    # Benchmarks over exact same [start_bar .. n_bars - 1] window
    def _summarize_bench(b_rets: list[float], b_eqs: list[float]) -> dict[str, Any]:
        if len(b_eqs) < 2 or b_eqs[0] <= 0.0:
            return {"roi_pct": None, "cagr_pct": None, "max_dd_pct": None, "calmar_ratio": None, "sharpe_ratio": None}
        b_roi = ((b_eqs[-1] / b_eqs[0]) - 1.0) * 100.0
        b_yrs = max(0.25, len(b_eqs) / 365.0)
        b_cagr = (((max(1e-6, b_eqs[-1]) / b_eqs[0]) ** (1.0 / b_yrs)) - 1.0) * 100.0
        pk = b_eqs[0]
        mdd = 0.0
        for v in b_eqs:
            if v > pk:
                pk = v
            d = (v / pk - 1.0) * 100.0
            if d < mdd:
                mdd = d
        b_sh = None
        if len(b_rets) >= 20:
            sd_b = statistics.stdev(b_rets)
            if sd_b > 0.0:
                b_sh = round((statistics.mean(b_rets) / sd_b) * math.sqrt(365.0), 2)
        return {
            "roi_pct": round(b_roi, 2),
            "cagr_pct": round(b_cagr, 2),
            "max_dd_pct": round(mdd, 2),
            "calmar_ratio": round(b_cagr / abs(mdd), 2) if mdd < 0.0 else None,
            "sharpe_ratio": b_sh,
        }

    btc_eqs = [float(aligned["BTC"][t]["close"]) for t in range(start_bar, n_bars) if "BTC" in aligned and aligned["BTC"][t] is not None]
    btc_b_rets = [(btc_eqs[i] / btc_eqs[i - 1]) - 1.0 for i in range(1, len(btc_eqs)) if btc_eqs[i - 1] > 0.0]
    ew_eq = 10000.0
    ew_eqs = [ew_eq]
    ew_b_rets: list[float] = []
    for t in range(start_bar, n_bars):
        rs = [float(aligned[s][t]["ret1d"]) for s in tradable_syms if aligned[s][t] is not None]
        r_avg = statistics.mean(rs) if rs else 0.0
        ew_b_rets.append(r_avg)
        ew_eq *= max(0.01, 1.0 + r_avg)
        ew_eqs.append(ew_eq)
    bench_summary = {
        "btc_bh": _summarize_bench(btc_b_rets, btc_eqs),
        "ew_altcoins_bh": _summarize_bench(ew_b_rets, ew_eqs),
    }

    # Yearly & Monthly breakdown (only when ISO date timeline is present)
    yearly_roi: dict[str, float] = {}
    monthly_returns: list[dict[str, Any]] = []
    if daily_dates and len(daily_dates[0]) >= 7 and daily_dates[0][:4].isdigit():
        by_yr: dict[str, list[float]] = {}
        by_mo: dict[str, list[tuple[float, float | None, bool]]] = {}
        btc_arr = aligned.get("BTC") or [None] * n_bars
        for idx_day, (d_iso, eq_v) in enumerate(zip(daily_dates, daily_eqs)):
            by_yr.setdefault(d_iso[:4], []).append(eq_v)
            bar_idx = start_bar + idx_day
            b_bar = btc_arr[bar_idx] if bar_idx < len(btc_arr) else None
            b_px = float(b_bar["close"]) if (b_bar and b_bar.get("close")) else None
            b_above = bool(b_px > float(b_bar["ema50"])) if (b_px and b_bar and b_bar.get("ema50")) else True
            by_mo.setdefault(d_iso[:7], []).append((eq_v, b_px, b_above))
        prev_yr_end = float(initial_capital)
        for yr in sorted(by_yr):
            end_v = by_yr[yr][-1]
            yearly_roi[yr] = round(((end_v / prev_yr_end) - 1.0) * 100.0, 2) if prev_yr_end > 0.0 else 0.0
            prev_yr_end = end_v
        prev_mo_eq = float(initial_capital)
        prev_mo_btc: float | None = None
        for ym in sorted(by_mo):
            pts = by_mo[ym]
            end_eq = pts[-1][0]
            s_ret = ((end_eq / prev_mo_eq) - 1.0) if prev_mo_eq > 0.0 else 0.0
            prev_mo_eq = end_eq
            b_vals = [p[1] for p in pts if p[1] is not None and p[1] > 0.0]
            if b_vals:
                b_end = b_vals[-1]
                b_ref = prev_mo_btc if (prev_mo_btc and prev_mo_btc > 0.0) else b_vals[0]
                b_ret = ((b_end / b_ref) - 1.0) if b_ref > 0.0 else 0.0
                prev_mo_btc = b_end
            else:
                b_ret = 0.0
            bull_ratio = sum(1 for p in pts if p[2]) / float(max(1, len(pts)))
            reg_lbl = "BULL" if bull_ratio >= 0.60 else ("BEAR" if bull_ratio <= 0.40 else "NEUTRAL")
            monthly_returns.append({
                "ym": ym,
                "sys_ret": round(s_ret, 5),
                "btc_ret": round(b_ret, 5),
                "regime": reg_lbl,
                "days": len(pts),
                "partial": len(pts) < 20,
            })

    def _reg_stats(r_list: list[float]) -> tuple[float, float | None]:
        if not r_list:
            return 0.0, None
        cum = 1.0
        for r in r_list:
            cum *= max(0.01, 1.0 + r)
        sh_r = None
        if len(r_list) >= 15:
            sd_r = statistics.stdev(r_list)
            if sd_r > 0.0:
                sh_r = round((statistics.mean(r_list) / sd_r) * math.sqrt(365.0), 2)
        return round((cum - 1.0) * 100.0, 2), sh_r

    bull_cum, bull_sh = _reg_stats(bull_rets)
    bear_cum, bear_sh = _reg_stats(bear_rets)

    entry_regime_breakdown: dict[str, dict[str, Any]] = {}
    for e_reg in ("BULL_ABOVE_EMA50", "PULLBACK_EMA200_TO_EMA50", "FULL_BEAR_BELOW_EMA200"):
        trs = entry_regime_trades.get(e_reg) or []
        if not trs:
            continue
        w_e = [p_v for p_v, _ in trs if p_v > 0.0]
        l_e = [abs(p_v) for p_v, _ in trs if p_v <= 0.0]
        pf_e = round(sum(w_e) / sum(l_e), 2) if sum(l_e) > 0.0 else (99.0 if w_e else None)
        entry_regime_breakdown[e_reg] = {
            "trades": len(trs),
            "win_rate_pct": round(len(w_e) / float(len(trs)) * 100.0, 1),
            "avg_ret_pct": round(statistics.mean([r_v * 100.0 for _, r_v in trs]), 2),
            "profit_factor": pf_e,
            "total_pnl_usd": round(sum(p_v for p_v, _ in trs), 2),
        }

    sleeve_breakdown: dict[str, dict[str, Any]] = {}
    for slv_k in ("TREND_BREAKOUT", "MOM_ROTATION", "DIP_REVERSION"):
        trs_s = sleeve_trades.get(slv_k) or []
        if not trs_s:
            continue
        w_s = [p_v for p_v, _ in trs_s if p_v > 0.0]
        l_s = [abs(p_v) for p_v, _ in trs_s if p_v <= 0.0]
        pf_s = round(sum(w_s) / sum(l_s), 2) if sum(l_s) > 0.0 else (99.0 if w_s else None)
        sleeve_breakdown[slv_k] = {
            "trades": len(trs_s),
            "win_rate_pct": round(len(w_s) / float(len(trs_s)) * 100.0, 1),
            "avg_ret_pct": round(statistics.mean([r_v * 100.0 for _, r_v in trs_s]), 2),
            "profit_factor": pf_s,
            "total_pnl_usd": round(sum(p_v for p_v, _ in trs_s), 2),
        }

    if eq_ema_days > 0:
        cb_lbl = f"EqCurve EMA{eq_ema_days} ({eq_ema_mult:.2f}x)"
    else:
        cb_lbl = f"Rolling-{cb_window_days}D DD CB {cb_thresh_pct:.1f}%" if cb_window_days > 0 else f"ATH DD CB {cb_thresh_pct:.1f}%"
    top_contrib = sorted(symbol_pnl.items(), key=lambda x: x[1], reverse=True)[:5]
    dca_lbl = " | Macro-Aware DCA Freeze" if dca_freeze_on_macro else ""
    iso_tag = f" + IsoHeat {dip_max_heat_pct:.1f}%" if isolated_heat else ""
    ema50_tag = " + Dip BTC>EMA50" if dip_req_btc_ema50 else ""
    pyr_tag = " + Winner Pyramid" if pyr_enabled else ""
    vt_tag = f" + VolRisk {vol_target_risk:.1f}%" if vol_target_on else ""
    if dual_engine_on and mom_rot_on and mom_rot_slots > 0:
        dual_lbl = f" | Tri-Engine ({trend_slots}T+{mom_rot_slots}M+{dip_slots}D Donchian{trend_don_days}D/Ch{ch_atr_mult:.1f}x{vt_tag}{pyr_tag} + SharpeMomRot{iso_tag}{ema50_tag})"
    elif dual_engine_on:
        dual_lbl = f" | Dual-Engine ({trend_slots}T+{dip_slots}D Donchian{trend_don_days}D/Ch{ch_atr_mult:.1f}x{vt_tag}{pyr_tag}{iso_tag}{ema50_tag})"
    else:
        dual_lbl = ""
    if dyn_comp_on:
        comp_lbl = f" | DynComp {int(round(comp_bull_frac * 100.0))}/{int(round(comp_frac * 100.0))}/{int(round(comp_bear_frac * 100.0))}%"
    elif comp_frac > 0.0:
        comp_lbl = f" | Comp {int(round(comp_frac * 100.0))}%"
    else:
        comp_lbl = ""
    btc_eth_lbl = " | BTC/ETH Trend" if trend_include_btc_eth else ""
    rob_tags: list[str] = []
    if trend_min_er20 > 0.0:
        rob_tags.append(f"ER20>={trend_min_er20:.2f}")
    if trend_max_init_sl_pct > 0.0:
        rob_tags.append(f"MaxSL<={trend_max_init_sl_pct:.0f}%")
    if trend_be_shield_atr > 0.0:
        rob_tags.append(f"BE{trend_be_shield_atr:.1f}x")
    if trend_max_bo_pct > 0.0:
        rob_tags.append(f"MaxBO<={trend_max_bo_pct:.0f}%")
    if trend_cd_bars != 3:
        rob_tags.append(f"CD{trend_cd_bars}d")
    if cap_on:
        ov_tag = "/NoOv" if cap_no_overlap else ""
        tgt_tag = "/" + "+".join(cap_target_syms)
        rob_tags.append(f"CapSniper{int(round(cap_alloc_pct * 100))}%({cap_dd_thresh:.0f}%{tgt_tag}{ov_tag})")
    rob_lbl = f" | {' + '.join(rob_tags)}" if rob_tags else ""
    return {
        "execution_model": f"Next-Bar Open[t+1] | Entry Slip {entry_slip_bps:.0f}bps / SL Slip {sl_slip_bps:.0f}bps | Pessimistic Intra-Bar | {cb_lbl} | Abdi-Ranaldo CHL <{max_ar_bps:.0f}bps + CGW VolRev{dca_lbl}{dual_lbl}{comp_lbl}{btc_eth_lbl}{rob_lbl}",
        "bars_simulated": n_bars - start_bar,
        "period_start": timeline[start_bar],
        "period_end": timeline[-1],
        "assets_tested": len(tradable_syms),
        "initial_capital_usd": round(initial_capital, 2),
        "final_equity_usd": final_eq,
        "net_roi_pct": net_roi,
        "cagr_pct": cagr,
        "max_drawdown_pct": round(max_dd_pct, 2),
        "ulcer_index": ulcer_index,
        "calmar_ratio": calmar,
        "sharpe_ratio": sharpe,
        "sharpe_t_stat": sharpe_t_stat,
        "probabilistic_sharpe_pct": psr_pct,
        "sortino_ratio": sortino,
        "profit_factor": profit_factor,
        "total_trades": len(closed_pnls),
        "win_rate_pct": win_rate,
        "avg_hold_days": avg_hold_days,
        "avg_deployed_pct": avg_deployed_pct,
        "tp1_partial_hits": tp1_hits,
        "tp2_full_hits": tp2_hits,
        "trailing_profit_exits": trailing_exits,
        "breakeven_exits": breakeven_exits,
        "stopped_out_count": stop_exits,
        "time_stop_exits": time_exits,
        "causal_ev_blocked": causal_ev_blocked,
        "ar_spread_blocked": ar_spread_blocked,
        "dca_frozen_count": dca_frozen_count,
        "pyramids_executed": pyramids_executed,
        "cap_entries_count": cap_entries_count,
        "cap_realized_pnl_usd": round(cap_realized_pnl, 2),
        "rotation_exits": rotation_exits,
        "circuit_breaker_days": circuit_breaker_days,
        "total_fees_paid_usd": round(fees_paid, 2),
        "total_slippage_paid_usd": round(slippage_paid, 2),
        "bootstrap_95ci": boot_ci,
        "benchmarks": bench_summary,
        "yearly_roi_pct": yearly_roi,
        "monthly_returns": monthly_returns,
        "regime_breakdown": {
            "bull_days": len(bull_rets),
            "bull_cum_ret_pct": bull_cum,
            "bull_sharpe": bull_sh,
            "bear_days": len(bear_rets),
            "bear_cum_ret_pct": bear_cum,
            "bear_sharpe": bear_sh,
        },
        "entry_regime_breakdown": entry_regime_breakdown,
        "sleeve_breakdown": sleeve_breakdown,
        "sector_trade_counts": sector_trade_counts,
        "top_contributors": [{"symbol": s, "net_pnl_usd": v} for s, v in top_contrib],
        "equity_curve_sample": equity_curve[-24:],
    }


def run_cpcv_pbo_audit(
    klines_by_symbol: dict[str, list[dict[str, Any]]],
    config: dict[str, Any] | None = None,
    n_groups: int = 6,
    k_test: int = 2,
    embargo_bars: int = 20,
) -> dict[str, Any]:
    """Combinatorial Purged Cross-Validation (CPCV) & Probability of Backtest Overfitting (PBO) audit.

    Evaluates C(n_groups, k_test) purged/embargoed out-of-sample splits across N parameterizations
    of the Spot pullback strategy (Bailey, Borwein, Lopez de Prado & Zhu 2015) using Next-Bar Open
    execution, realistic entry/SL slippage, and hold-aligned embargo (20 bars default).
    """
    cfg = config or DEFAULT_CONFIG
    fee_side = float(cfg.get("paper_fee_bps", 12.5)) / 10000.0
    entry_slip = max(0.0, float(cfg.get("backtest_entry_slippage_bps", 10.0))) / 10000.0
    sl_slip = max(0.0, float(cfg.get("backtest_sl_slippage_bps", 25.0))) / 10000.0
    max_pos = max(1, int(cfg.get("max_active_paper_positions", 8)))
    max_ar_bps = float(cfg.get("max_abdi_ranaldo_spread_bps", DEFAULT_CONFIG["max_abdi_ranaldo_spread_bps"]))
    use_time_stop = bool(cfg.get("auto_sell_time_stop_enabled", False))
    dual_engine_on = bool(cfg.get("dual_engine_enabled", DEFAULT_CONFIG["dual_engine_enabled"]))
    timeline, aligned, precomp = _align_klines_chronologically(klines_by_symbol)
    n_bars = len(timeline)
    start_bar = 50
    usable_bars = n_bars - start_bar

    if n_groups < 4 or k_test < 1 or k_test >= n_groups or usable_bars < n_groups * 20:
        return {
            "status": "INSUFFICIENT_DATA",
            "engine_audited": "TREND_BREAKOUT_DONCHIAN_CHANDELIER" if dual_engine_on else "DIP_REVERSION_RSI_TP",
            "n_groups": n_groups,
            "k_test": k_test,
            "embargo_bars": embargo_bars,
            "n_combinations": 0,
            "pbo_pct": None,
            "mean_is_sharpe": None,
            "mean_oos_sharpe": None,
            "oos_positive_splits_pct": None,
            "overfit_verdict": "INSUFFICIENT_DATA",
        }

    benchmarks = {u["symbol"].upper() for u in UNIVERSE if u.get("benchmark")} | {"BTC", "ETH"}
    tradable_syms = sorted(s for s in aligned if s not in benchmarks)
    if not tradable_syms:
        tradable_syms = sorted(aligned.keys())

    daily_strat_rets: list[list[float]] = []
    btc_arr = aligned.get("BTC", [None] * n_bars)
    engine_audited = "TREND_BREAKOUT_DONCHIAN_CHANDELIER" if dual_engine_on else "DIP_REVERSION_RSI_TP"

    if dual_engine_on:
        # 8 surrounding Donchian x Chandelier Trend-Breakout parameterizations centered on active Don16_Ch3.5
        strategy_grid: list[tuple[Any, ...]] = [
            ("Don16_Ch3.5", 16, 3.5),
            ("Don16_Ch3.0", 16, 3.0),
            ("Don16_Ch4.0", 16, 4.0),
            ("Don10_Ch3.5", 10, 3.5),
            ("Don14_Ch3.5", 14, 3.5),
            ("Don20_Ch3.5", 20, 3.5),
            ("Don26_Ch3.5", 26, 3.5),
            ("Don30_Ch3.5", 30, 3.5),
        ]
        hi_cache: dict[int, dict[str, list[float | None]]] = {}
        for d_len in (10, 14, 16, 20, 26, 30):
            m_sym: dict[str, list[float | None]] = {}
            for s, bs in aligned.items():
                hs = precomp[s]["highs"]
                h_prev = [max(hs[k - d_len : k]) if k >= d_len else None for k in range(len(hs))]
                m_sym[s] = [None if b is None else h_prev[b["open_idx"]] for b in bs]
            hi_cache[d_len] = m_sym

        slot_budget = 10000.0 / float(max_pos)
        for _, d_len, ch_m in strategy_grid:
            cash = 10000.0
            open_p: dict[str, dict[str, Any]] = {}
            pending_p: list[tuple[str, float]] = []
            cd_until: dict[str, int] = {}
            prev_eq = 10000.0
            rets = [0.0] * n_bars
            h_map = hi_cache[d_len]

            for t in range(start_bar, n_bars):
                if pending_p:
                    for sym, sig_atr in pending_p:
                        if sym in open_p or len(open_p) >= max_pos or cash < slot_budget * (1.0 + fee_side):
                            continue
                        b_now = aligned[sym][t]
                        if b_now is None:
                            continue
                        o_px = float(b_now.get("open") or b_now["close"])
                        if o_px <= 0.0:
                            continue
                        ex_px = o_px * (1.0 + entry_slip)
                        cash -= slot_budget * (1.0 + fee_side)
                        open_p[sym] = {
                            "shares": slot_budget / ex_px,
                            "sl": max(0.0001, ex_px - ch_m * sig_atr),
                            "hi": ex_px,
                            "last_px": ex_px,
                            "atr": sig_atr,
                        }
                    pending_p = []

                for sym in list(open_p.keys()):
                    bar = aligned[sym][t]
                    if bar is None:
                        continue
                    close_t = float(bar["close"])
                    high_t = float(bar["high"])
                    po = open_p[sym]
                    po["hi"] = max(po["hi"], high_t)
                    h22 = bar.get("high22")
                    ref_hi = max(po["hi"], float(h22)) if h22 is not None else po["hi"]
                    sl_c = ref_hi - ch_m * float(bar.get("atr") or po["atr"])
                    if sl_c > po["sl"]:
                        po["sl"] = sl_c
                    if close_t <= po["sl"]:
                        cash += po["shares"] * (close_t * (1.0 - sl_slip)) * (1.0 - fee_side)
                        del open_p[sym]
                        cd_until[sym] = t + 3

                open_val = sum(
                    po["shares"] * float((aligned[s][t] or {}).get("close") or po["last_px"])
                    for s, po in open_p.items()
                )
                for s, po in open_p.items():
                    if aligned[s][t] is not None:
                        po["last_px"] = float(aligned[s][t]["close"])
                eq_t = cash + open_val
                rets[t] = (eq_t - prev_eq) / prev_eq if prev_eq > 0 else 0.0
                prev_eq = eq_t

                btc_b = btc_arr[t]
                btc_cr = False
                if btc_b is not None:
                    pc = float(btc_b["prev_close"])
                    if (pc > 0 and (float(btc_b["close"]) - pc) / pc <= -0.05) or (
                        btc_b.get("prev_low20") and float(btc_b["close"]) < float(btc_b["prev_low20"])
                    ):
                        btc_cr = True
                if btc_cr or len(open_p) >= max_pos or t >= n_bars - 2:
                    continue

                cands_t: list[tuple[float, str, float]] = []
                for sym in tradable_syms:
                    if sym in open_p or t < cd_until.get(sym, 0):
                        continue
                    bar = aligned[sym][t]
                    hp = h_map[sym][t]
                    if bar is None or hp is None or not bar.get("atr") or float(bar["atr"]) <= 0.0:
                        continue
                    ar_sp_c = bar.get("ar_spread_21d")
                    if max_ar_bps > 0.0 and ar_sp_c is not None and float(ar_sp_c) >= max_ar_bps:
                        continue
                    close_t = float(bar["close"])
                    if close_t > hp:
                        cands_t.append(((close_t - hp) / max(1e-9, hp), sym, float(bar["atr"])))
                cands_t.sort(reverse=True)
                pending_p = [(sym, a_v) for _, sym, a_v in cands_t]
            daily_strat_rets.append(rets)
    else:
        # Candidate parameterizations surrounding our Spot dip-reversion setup
        strategy_grid = [
            ("Core_RSI38_TP2.0", 38.0, 1.06, 2.0, 1.8, 18),
            ("Deep_RSI32_TP2.4", 32.0, 1.03, 2.4, 1.8, 18),
            ("Balanced_RSI40_TP1.8", 40.0, 1.05, 1.8, 1.6, 15),
            ("Tight_RSI35_TP1.6", 35.0, 1.04, 1.6, 1.4, 12),
            ("Runner_RSI42_TP2.8", 42.0, 1.08, 2.8, 2.2, 22),
            ("Value_RSI30_TP2.0", 30.0, 1.02, 2.0, 1.5, 20),
            ("Shallow_RSI44_TP1.5", 44.0, 1.07, 1.5, 1.4, 10),
            ("Swing_RSI36_TP2.5", 36.0, 1.05, 2.5, 1.9, 20),
        ]

        # Precompute daily equal-slot portfolio net returns across [start_bar .. n_bars - 1] with Next-Bar Open + slippage
        for _, rsi_max, low20_mult, tp_mult, sl_mult, hold_lim in strategy_grid:
            cash = 10000.0
            open_p = {}
            pending_p = []
            cd_until = {}
            prev_eq = 10000.0
            rets = [0.0] * n_bars
            slot_budget = 10000.0 / float(max_pos)

            for t in range(start_bar, n_bars):
                if pending_p:
                    for sym, sig_atr in pending_p:
                        if sym in open_p or len(open_p) >= max_pos or cash < slot_budget * (1.0 + fee_side):
                            continue
                        b_now = aligned[sym][t]
                        if b_now is None:
                            continue
                        o_px = float(b_now.get("open") or b_now["close"])
                        if o_px <= 0.0:
                            continue
                        ex_px = o_px * (1.0 + entry_slip)
                        cash -= slot_budget * (1.0 + fee_side)
                        open_p[sym] = {
                            "entry_bar": t,
                            "shares": slot_budget / ex_px,
                            "sl": max(0.0001, ex_px - sl_mult * sig_atr),
                            "tp": ex_px + tp_mult * sig_atr,
                            "last_px": ex_px,
                        }
                    pending_p = []

                for sym in list(open_p.keys()):
                    bar = aligned[sym][t]
                    if bar is None:
                        continue
                    close_t = float(bar["close"])
                    high_t = float(bar["high"])
                    po = open_p[sym]
                    if close_t <= po["sl"]:
                        cash += po["shares"] * (close_t * (1.0 - sl_slip)) * (1.0 - fee_side)
                        del open_p[sym]
                        cd_until[sym] = t + 4
                    elif high_t >= po["tp"]:
                        cash += po["shares"] * po["tp"] * (1.0 - fee_side)
                        del open_p[sym]
                        cd_until[sym] = t + 4
                    elif use_time_stop and (t - po["entry_bar"]) >= hold_lim:
                        cash += po["shares"] * (close_t * (1.0 - entry_slip)) * (1.0 - fee_side)
                        del open_p[sym]
                        cd_until[sym] = t + 4

                open_val = sum(
                    po["shares"] * float((aligned[s][t] or {}).get("close") or po["last_px"])
                    for s, po in open_p.items()
                )
                for s, po in open_p.items():
                    if aligned[s][t] is not None:
                        po["last_px"] = float(aligned[s][t]["close"])
                eq_t = cash + open_val
                rets[t] = (eq_t - prev_eq) / prev_eq if prev_eq > 0 else 0.0
                prev_eq = eq_t

                btc_b = btc_arr[t]
                macro_blk = False
                if btc_b is not None:
                    pc = float(btc_b["prev_close"])
                    b_ret = ((float(btc_b["close"]) - pc) / pc) if pc > 0 else 0.0
                    if b_ret <= -0.055 or (btc_b.get("rsi") and float(btc_b["rsi"]) >= 74.0):
                        macro_blk = True
                if macro_blk or len(open_p) >= max_pos or t >= n_bars - 2:
                    continue

                cands: list[tuple[float, str, dict[str, Any]]] = []
                for sym in tradable_syms:
                    if sym in open_p or t < cd_until.get(sym, 0):
                        continue
                    bar = aligned[sym][t]
                    if bar is None:
                        continue
                    rsi_t = bar.get("rsi")
                    low20_t = bar.get("low20")
                    atr_t = bar.get("atr")
                    close_t = float(bar["close"])
                    if rsi_t is None or low20_t is None or atr_t is None or float(atr_t) <= 0 or close_t <= 0:
                        continue
                    if float(rsi_t) <= rsi_max and close_t <= float(low20_t) * low20_mult:
                        ar_sp_c = bar.get("ar_spread_21d")
                        if max_ar_bps > 0.0 and ar_sp_c is not None and float(ar_sp_c) >= max_ar_bps:
                            continue
                        cands.append((rsi_max - float(rsi_t), sym, bar))
                cands.sort(reverse=True)
                pending_p = [(sym, float(bar["atr"])) for _, sym, bar in cands]
            daily_strat_rets.append(rets)

    # Partition [start_bar .. n_bars) into n_groups contiguous blocks
    group_bounds: list[tuple[int, int]] = []
    step = usable_bars / float(n_groups)
    for g in range(n_groups):
        g_s = start_bar + int(round(g * step))
        g_e = start_bar + int(round((g + 1) * step)) - 1
        if g == n_groups - 1:
            g_e = n_bars - 1
        group_bounds.append((g_s, g_e))

    def _sharpe(vals: list[float]) -> float:
        if len(vals) < 10:
            return 0.0
        mu = statistics.mean(vals)
        sd = statistics.stdev(vals)
        if sd <= 1e-9:
            return 0.0
        return (mu / sd) * math.sqrt(365.0)

    n_strats = len(strategy_grid)
    splits = list(itertools.combinations(range(n_groups), k_test))
    oos_ranks: list[float] = []
    selected_is_sharpes: list[float] = []
    selected_oos_sharpes: list[float] = []
    selected_names: list[str] = []

    for test_groups in splits:
        test_set = set(test_groups)
        oos_indices: list[int] = []
        is_indices: list[int] = []
        for g in range(n_groups):
            g_s, g_e = group_bounds[g]
            if g in test_set:
                oos_indices.extend(range(g_s, g_e + 1))
            else:
                lo = g_s + (embargo_bars if (g - 1) in test_set else 0)
                hi = g_e - (embargo_bars if (g + 1) in test_set else 0)
                if lo <= hi:
                    is_indices.extend(range(lo, hi + 1))

        if len(oos_indices) < 15 or len(is_indices) < 20:
            continue

        is_sharpes = [_sharpe([daily_strat_rets[s][idx] for idx in is_indices]) for s in range(n_strats)]
        oos_sharpes = [_sharpe([daily_strat_rets[s][idx] for idx in oos_indices]) for s in range(n_strats)]

        best_s = max(range(n_strats), key=lambda i: is_sharpes[i])
        best_oos = oos_sharpes[best_s]
        selected_is_sharpes.append(is_sharpes[best_s])
        selected_oos_sharpes.append(best_oos)
        selected_names.append(strategy_grid[best_s][0])

        below = sum(1 for v in oos_sharpes if v < best_oos)
        ties = sum(1 for v in oos_sharpes if abs(v - best_oos) <= 1e-12)
        rank_pct = (below + 0.5 * ties) / float(n_strats)
        oos_ranks.append(rank_pct)

    if not oos_ranks:
        return {
            "status": "INSUFFICIENT_SPLITS",
            "n_groups": n_groups,
            "k_test": k_test,
            "embargo_bars": embargo_bars,
            "n_combinations": 0,
            "pbo_pct": None,
            "mean_is_sharpe": None,
            "mean_oos_sharpe": None,
            "oos_positive_splits_pct": None,
            "overfit_verdict": "INSUFFICIENT_SPLITS",
        }

    overfit_count = sum(1 for r in oos_ranks if r <= 0.5)
    pbo_pct = round((overfit_count / float(len(oos_ranks))) * 100.0, 1)
    mean_is = round(statistics.mean(selected_is_sharpes), 2)
    mean_oos = round(statistics.mean(selected_oos_sharpes), 2)
    pos_oos_pct = round((sum(1 for s in selected_oos_sharpes if s > 0.0) / float(len(selected_oos_sharpes))) * 100.0, 1)
    degradation_pct = round(((mean_is - mean_oos) / abs(mean_is)) * 100.0, 1) if abs(mean_is) > 1e-6 else 0.0
    full_grid_sharpes = [round(_sharpe(sr[start_bar:]), 2) for sr in daily_strat_rets]
    grid_min_sharpe = min(full_grid_sharpes) if full_grid_sharpes else None
    grid_max_sharpe = max(full_grid_sharpes) if full_grid_sharpes else None

    if pbo_pct <= 25.0 and mean_oos > 0.0:
        verdict = "LOW_OVERFIT_RISK"
    elif (
        mean_oos >= 0.50
        and pos_oos_pct >= 70.0
        and grid_min_sharpe is not None
        and grid_min_sharpe >= 0.70
    ):
        verdict = "ROBUST_PLATEAU"
    elif pbo_pct <= 45.0:
        verdict = "MODERATE_OVERFIT_RISK"
    else:
        verdict = "HIGH_OVERFIT_WARNING"

    return {
        "status": "OK",
        "engine_audited": engine_audited,
        "n_groups": n_groups,
        "k_test": k_test,
        "embargo_bars": embargo_bars,
        "n_combinations": len(oos_ranks),
        "n_strategies_tested": n_strats,
        "pbo_pct": pbo_pct,
        "mean_is_sharpe": mean_is,
        "mean_oos_sharpe": mean_oos,
        "oos_positive_splits_pct": pos_oos_pct,
        "sharpe_degradation_pct": degradation_pct,
        "grid_min_sharpe": grid_min_sharpe,
        "grid_max_sharpe": grid_max_sharpe,
        "overfit_verdict": verdict,
        "dominant_selected_strategy": max(set(selected_names), key=selected_names.count),
    }


def format_portfolio_backtest_markdown(res: dict[str, Any], config: dict[str, Any]) -> str:
    """Format institutional 1500D portfolio walk-forward + CPCV/PBO audit report as Markdown."""
    cpcv = res.get("cpcv_pbo_audit") or {}
    contrib_str = ", ".join(
        f"`{x['symbol']}` (${x['net_pnl_usd']:+,.2f})" for x in res.get("top_contributors", [])
    ) or "N/A"
    ts_policy = "ON" if config.get("auto_sell_time_stop_enabled", False) else "OFF (Pure Spot — keluar hanya via SL 1D-Close / TP1 / TP2 / ATR Trailing)"
    bm = res.get("benchmarks") or {}
    btc_bm = bm.get("btc_bh") or {}
    ew_bm = bm.get("ew_altcoins_bh") or {}
    boot = res.get("bootstrap_95ci") or {}
    reg = res.get("regime_breakdown") or {}
    yr_map = res.get("yearly_roi_pct") or {}

    def _f_pct(val: Any) -> str:
        return f"{float(val):+.2f}%" if val is not None else "N/A"

    def _f_num(val: Any) -> str:
        return f"{float(val):.2f}" if val is not None else "N/A"

    md_lines = [
        f"# 📈 Quant Science v{SCANNER_VERSION} — Institutional Portfolio Walk-Forward & CPCV Overfit Audit (1500 Hari)",
        "",
        f"- **Periode:** `{res.get('period_start')}` → `{res.get('period_end')}` (`{res.get('bars_simulated')}` hari, `{res.get('assets_tested')}` aset) | **Time-Stop:** `{ts_policy}`",
        f"- **Model Eksekusi Realistis:** `{res.get('execution_model')}`",
        f"- **Modal Awal → Akhir (Net After-Fee & Slippage):** **`${res.get('initial_capital_usd', 10000):,.2f}`** → **`${res.get('final_equity_usd', 10000):,.2f}`** (`{_f_pct(res.get('net_roi_pct'))}`, CAGR `{_f_pct(res.get('cagr_pct'))}`)",
        f"- **Risk-Adjusted & Signifikansi:** `MaxDD {_f_pct(res.get('max_drawdown_pct'))}` | `Ulcer {res.get('ulcer_index')}` | `Calmar {_f_num(res.get('calmar_ratio'))}` | `Sharpe {_f_num(res.get('sharpe_ratio'))}` (`t={_f_num(res.get('sharpe_t_stat'))}`, `PSR {res.get('probabilistic_sharpe_pct')}%`) | `True Sortino {_f_num(res.get('sortino_ratio'))}` | `Profit Factor {res.get('profit_factor')}`",
        f"- **Statistik Trade & Biaya:** `{res.get('total_trades')}` trade selesai | `Win Rate {res.get('win_rate_pct')}%` | `Avg Hold {res.get('avg_hold_days')}d` | `Avg Capital Deployed {res.get('avg_deployed_pct')}%` | Fee `${res.get('total_fees_paid_usd', 0.0):,.2f}` • Slippage `${res.get('total_slippage_paid_usd', 0.0):,.2f}` | Disaring Causal EV<0 (`n≥3`): `{res.get('causal_ev_blocked', 0)}` • AR-CHL Spread Gate: `{res.get('ar_spread_blocked', 0)}` • DCA Freeze: `{res.get('dca_frozen_count', 0)}` • DD Circuit Breaker aktif: `{res.get('circuit_breaker_days', 0)}` hari",
        f"- **Breakdown Exit:** `TP1 Parsial {res.get('tp1_partial_hits')}` • `TP2 Penuh {res.get('tp2_full_hits')}` • `Trailing Profit {res.get('trailing_profit_exits')}` • `Breakeven {res.get('breakeven_exits')}` • `Stop-Loss {res.get('stopped_out_count')}` • `Time-Stop {res.get('time_stop_exits')}`",
        f"- **Circular Block Bootstrap 95% CI (400x, block=20d):** ROI `[ {_f_pct(boot.get('roi_lo_pct'))} , {_f_pct(boot.get('roi_hi_pct'))} ]` | Sharpe `[ {_f_num(boot.get('sharpe_lo'))} , {_f_num(boot.get('sharpe_hi'))} ]` | Tail 95% MaxDD `{_f_pct(boot.get('max_dd_worst_95_pct'))}`",
        f"- **Kontributor PnL Terbesar:** {contrib_str}",
        "",
        "## 📊 Perbandingan Benchmark (Periode Identik)",
        "| Strategi / Benchmark | Net ROI | CAGR | Max Drawdown | Calmar | Sharpe |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
        f"| **Quant Science v{SCANNER_VERSION} (Net Fee+Slippage)** | **{_f_pct(res.get('net_roi_pct'))}** | **{_f_pct(res.get('cagr_pct'))}** | **{_f_pct(res.get('max_drawdown_pct'))}** | **{_f_num(res.get('calmar_ratio'))}** | **{_f_num(res.get('sharpe_ratio'))}** |",
        f"| Equal-Weight {res.get('assets_tested')} Altcoins (Buy & Hold) | {_f_pct(ew_bm.get('roi_pct'))} | {_f_pct(ew_bm.get('cagr_pct'))} | {_f_pct(ew_bm.get('max_dd_pct'))} | {_f_num(ew_bm.get('calmar_ratio'))} | {_f_num(ew_bm.get('sharpe_ratio'))} |",
        f"| Bitcoin (BTC Buy & Hold) | {_f_pct(btc_bm.get('roi_pct'))} | {_f_pct(btc_bm.get('cagr_pct'))} | {_f_pct(btc_bm.get('max_dd_pct'))} | {_f_num(btc_bm.get('calmar_ratio'))} | {_f_num(btc_bm.get('sharpe_ratio'))} |",
        "",
        "## 📅 Kinerja Per Tahun & Per Rezim BTC (`EMA50` / `EMA200`)",
        f"- **Yearly Net ROI:** " + (" | ".join(f"`{yr}`: **`{val:+.2f}%`**" for yr, val in yr_map.items()) if yr_map else "N/A"),
        f"- **Daily MTM Rezim Bull (`BTC > EMA50`, `{reg.get('bull_days', 0)}` hari):** Cum Return `{_f_pct(reg.get('bull_cum_ret_pct'))}` | Sharpe `{_f_num(reg.get('bull_sharpe'))}`",
        f"- **Daily MTM Rezim Bear (`BTC <= EMA50`, `{reg.get('bear_days', 0)}` hari):** Cum Return `{_f_pct(reg.get('bear_cum_ret_pct'))}` | Sharpe `{_f_num(reg.get('bear_sharpe'))}`",
    ]
    e_reg_map = res.get("entry_regime_breakdown") or {}
    if e_reg_map:
        md_lines.extend([
            "",
            "### 🎯 Autopsi Trade Berdasarkan Rezim BTC Pada Hari ENTRY (Contrarian Edge Proof)",
            "| Rezim BTC Saat Entry | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |",
            "| :--- | :---: | :---: | :---: | :---: | ---: |",
        ])
        for r_key, rv in e_reg_map.items():
            md_lines.append(
                f"| `{r_key}` | `{rv.get('trades', 0)}` | `{rv.get('win_rate_pct')}%` | `{_f_pct(rv.get('avg_ret_pct'))}` | `{rv.get('profit_factor')}` | `${rv.get('total_pnl_usd', 0.0):+,.2f}` |"
            )
    slv_map = res.get("sleeve_breakdown") or {}
    if slv_map:
        md_lines.extend([
            "",
            "### 🚀 Breakdown Sleeve Portfolio (`TREND_BREAKOUT` & `#6A CAP_SNIPER`)",
            "| Strategy Sleeve | Trades | Win Rate | Avg Return/Trade | Profit Factor | Total Net PnL |",
            "| :--- | :---: | :---: | :---: | :---: | ---: |",
        ])
        for s_key, sv in slv_map.items():
            md_lines.append(
                f"| `{s_key}` | `{sv.get('trades', 0)}` | `{sv.get('win_rate_pct')}%` | `{_f_pct(sv.get('avg_ret_pct'))}` | `{sv.get('profit_factor')}` | `${sv.get('total_pnl_usd', 0.0):+,.2f}` |"
            )
    md_lines.extend([
        "",
        "## 🛡️ Combinatorial Purged Cross-Validation (CPCV) & PBO Anti-Overfitting Audit",
        "",
        f"- **Desain CPCV:** Engine `{cpcv.get('engine_audited', 'TREND_BREAKOUT_DONCHIAN_CHANDELIER')}` | `C({cpcv.get('n_groups')}, {cpcv.get('k_test')}) = {cpcv.get('n_combinations')}` kombinasi purged splits | Embargo `{cpcv.get('embargo_bars')}` bars | Eksekusi `Open[t+1]` + slippage | Strategi kandidat: `{cpcv.get('n_strategies_tested', 0)}`",
        f"- **Probability of Backtest Overfitting (PBO) & Parameter Plateau:** PBO **`{cpcv.get('pbo_pct')}%`** | Plateau Full-Sample Sharpe `[ {cpcv.get('grid_min_sharpe')} .. {cpcv.get('grid_max_sharpe')} ]` (Verdict: **`{cpcv.get('overfit_verdict')}`**)",
        f"- **IS vs OOS Sharpe Ratio:** Mean IS `{cpcv.get('mean_is_sharpe')}` → Mean OOS `{cpcv.get('mean_oos_sharpe')}` (Degradasi `{cpcv.get('sharpe_degradation_pct')}%`, Split OOS Positif `{cpcv.get('oos_positive_splits_pct')}%`)",
        f"- **Strategi Terpilih Dominan IS:** `{cpcv.get('dominant_selected_strategy', 'N/A')}`",
        "",
        "## ⚠️ Catatan Metodologi & Transparansi Bias",
        "- **Survivorship Bias:** Daftar `UNIVERSE` mencerminkan konstituen altcoin syariah yang bertahan di Top-100 saat ini (bukan *point-in-time* 2022); koin lama yang *delisted* tidak tercakup dalam data publik gratis.",
        "- **Proxy Model Fidelity:** Backtest 1500 hari mensimulasikan tulang punggung kuantitatif (`RSI/Low20 + CMF20 + Amihud30 + CLV + GK ISR + BTC Stress + Rolling-90D DD Circuit Breaker + Heat/Sector Cap`), belum mencakup sinyal mikrostruktur *real-time* (`Orderbook L2 OBI`, `4H BOS`, `VPIN`, `DeFiLlama TVL/Fees`) yang hanya tersedia *live*.",
    ])
    return "\n".join(md_lines) + "\n"


def generate_portfolio_backtest_artifacts(
    klines_map: dict[str, list[dict[str, Any]]],
    config: dict[str, Any] | None = None,
    dry_run: bool = False,
    quiet: bool = False,
) -> dict[str, Any]:
    """Run portfolio walk-forward + CPCV/PBO audit on provided klines and persist Markdown/JSON artifacts."""
    cfg = config or DEFAULT_CONFIG
    res = run_portfolio_walk_forward_backtest(klines_map, config=cfg, initial_capital=10000.0)
    cpcv = run_cpcv_pbo_audit(klines_map, config=cfg, n_groups=6, k_test=2, embargo_bars=20)
    res["cpcv_pbo_audit"] = cpcv
    md_text = format_portfolio_backtest_markdown(res, cfg)
    if not dry_run:
        save_json(PORTFOLIO_BACKTEST_JSON_PATH, res)
        atomic_write_text(PORTFOLIO_BACKTEST_MD_PATH, md_text)
    if not quiet:
        print(md_text)
    return res


def run_portfolio_backtest_cli(dry_run: bool = False) -> dict[str, Any]:
    """Fetch 1500D klines across UNIVERSE and run full portfolio walk-forward + CPCV PBO audit."""
    config = load_scanner_config()
    cache_store = load_json(CACHE_PATH, {})
    warnings: list[str] = []
    klines_map: dict[str, list[dict[str, Any]]] = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = {
            meta["symbol"]: pool.submit(fetch_binance_klines, meta["binance_symbol"], "1d", 1500, cache_store, warnings)
            for meta in UNIVERSE
        }
        for sym, fut in futs.items():
            candles, _ = fut.result()
            if candles:
                klines_map[sym] = candles

    res = generate_portfolio_backtest_artifacts(klines_map, config=config, dry_run=dry_run, quiet=False)
    if not dry_run:
        save_cache_json(CACHE_PATH, cache_store)
    return res


def _format_position_monitor_report(
    now_str: str,
    paper_summary: dict[str, Any],
    heat_info: dict[str, Any],
    audited_positions: list[dict[str, Any]],
    radar_alerts: list[str],
    state_changed: bool,
    important_alerts: list[str],
    tg_status: str,
    btc_live: dict[str, Any] | None = None,
) -> str:
    """Build deterministic Bahasa Indonesia Markdown tables for 3H position monitor output."""
    init_bal = float(paper_summary.get("initial_balance_usd", 10000.0))
    cash_bal = float(paper_summary.get("cash_balance_usd", init_bal))
    cash_pct = (cash_bal / init_bal * 100.0) if init_bal > 0.0 else 0.0
    cost_basis = float(paper_summary.get("invested_cost_basis_usd", 0.0))
    unr_val = float(paper_summary.get("unrealized_value_usd", 0.0))
    unr_pnl = float(paper_summary.get("unrealized_pnl_usd", 0.0))
    float_pct_tot = (unr_pnl / cost_basis * 100.0) if cost_basis > 0.0 else 0.0
    eq_gross = float(paper_summary.get("total_equity_usd", init_bal))
    roi_gross = float(paper_summary.get("total_roi_pct", 0.0))
    eq_net = float(paper_summary.get("net_after_fees_equity_usd", eq_gross))
    roi_net = float(paper_summary.get("net_after_fees_roi_pct", roi_gross))
    realized_net = float(paper_summary.get("net_realized_pnl_usd", 0.0))
    realized_prof = float(paper_summary.get("realized_profit_usd", 0.0))
    realized_loss = float(paper_summary.get("realized_loss_usd", 0.0))
    fees_paid = float(paper_summary.get("total_fees_paid_usd", 0.0))
    slippage_paid = float(paper_summary.get("total_slippage_usd", 0.0))
    max_eq_dd = float(paper_summary.get("equity_max_drawdown_pct", 0.0))
    trades_logged = int(paper_summary.get("total_trades_logged", 0))

    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    active_pos = [
        p
        for p in audited_positions
        if p.get("status") in open_statuses and not p.get("closed_at")
    ]

    btc_px = btc_live.get("price") if isinstance(btc_live, dict) else None
    btc_closed = btc_live.get("closed_1d_close") if isinstance(btc_live, dict) else None
    btc_str = f"{fmt_price(btc_px)} (1D Close: {fmt_price(btc_closed)})" if btc_px is not None else "N/A"
    heat_cur = float(heat_info.get("current_heat_pct", 0.0))
    heat_max = float(heat_info.get("max_heat_pct", 10.0))
    heat_rem = float(heat_info.get("remaining_heat_pct", max(0.0, heat_max - heat_cur)))
    sector_str = _fmt_sector_badges(heat_info.get("sector_counts") or {}, int(heat_info.get("max_per_sector", 2)))

    def _s_usd(val: float) -> str:
        v = round(float(val), 2)
        if abs(v) < 0.005:
            return "$+0.00"
        return f"$+{v:,.2f}" if v > 0.0 else f"$-{abs(v):,.2f}"

    def _s_pct(val: float) -> str:
        v = round(float(val), 2)
        if abs(v) < 0.005:
            return "+0.00%"
        return f"+{v:.2f}%" if v > 0.0 else f"-{abs(v):.2f}%"

    lines: list[str] = [
        "",
        "### [MONITOR STATUS & RINGKASAN EKSEKUSI]",
        "| Parameter | Nilai |",
        "| :--- | :--- |",
        f"| **Waktu Pemantauan** | `{now_str}` |",
        f"| **BTC Referensi** | {btc_str} |",
        f"| **Posisi Virtual Aktif** | `{len(active_pos)}` posisi |",
        f"| **Portfolio Heat & Sektor** | `{heat_cur:.2f}% / {heat_max:.1f}% max` (Sisa `{heat_rem:.2f}%`) • {sector_str} |",
        f"| **StateChanged / Alert Kritis** | `{state_changed}` / `{len(important_alerts)}` alert |",
        f"| **Status Telegram** | `{tg_status}` |",
        "| **Kebijakan Exit** | Pure Spot (Time-Stop Auto-Sell `OFF`; exit hanya via `SL 1D-Close`, `TP1`, `TP2`, atau `ATR Trailing Stop`) |",
        "",
        "### [DOMPET VIRTUAL $10,000]",
        "| Metrik | Nilai | Keterangan |",
        "| :--- | ---: | :--- |",
        f"| **Total Ekuitas (Gross)** | **${eq_gross:,.2f}** (`{_s_pct(roi_gross)}`) | Kas + nilai pasar posisi aktif sebelum fee |",
        f"| **Ekuitas Net After-Fee** | **${eq_net:,.2f}** (`{_s_pct(roi_net)}`) | Setelah biaya fee `${fees_paid:,.2f}` (slippage `${slippage_paid:,.2f}`) |",
        f"| **Sisa Kas Menganggur** | **${cash_bal:,.2f}** (`{cash_pct:.1f}%`) | Cadangan likuiditas tunai virtual |",
        f"| **Modal Aktif (Cost → Value)** | **${cost_basis:,.2f}** → **${unr_val:,.2f}** | Floating P/L aktif: `{_s_usd(unr_pnl)}` (`{_s_pct(float_pct_tot)}`) |",
        f"| **Realized P/L & Aktivitas** | **{_s_usd(realized_net)}** (`+${realized_prof:,.2f}` / `-${realized_loss:,.2f}`) | `{trades_logged}` eksekusi tercatat • MaxDD Ekuitas `{max_eq_dd:.2f}%` |",
        "",
        "### [DETAIL POSISI VIRTUAL AKTIF]",
        "| Koin (ID) | Status / Tranche | Invested ($ & % Wallet) | Avg Entry | Harga Live | Floating P/L ($ & %) | Jarak SL / TP1 | Cut-Loss (1D Close) | TP1 (Exit %) | TP2 | Hold |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: | :---: |",
    ]

    if not active_pos:
        lines.append("| - | `CASH_ONLY` | `$0.00` (`0.00%`) | - | - | `$+0.00` (`+0.00%`) | - | - | - | - | - |")
    else:
        for p in active_pos:
            sym = str(p.get("symbol") or "?")
            pid = str(p.get("id") or sym)
            st = str(p.get("status") or "PAPER_TRACKED")
            tranches = p.get("tranches_filled") or []
            tr_lbl = "+".join(f"T{t}" for t in tranches) if tranches else "-"
            inv_usd = float(p.get("cost_basis_remaining_usd") or p.get("invested_usd") or 0.0)
            inv_pct = (inv_usd / init_bal * 100.0) if init_bal > 0.0 else 0.0
            avg_p = p.get("avg_entry_price")
            live_p = p.get("live_price")
            fl_usd = float(p.get("unrealized_pnl_usd") or 0.0)
            fl_pct = float(p.get("floating_pnl_pct") or 0.0)
            sl_p = p.get("cut_loss")
            tp1_p = p.get("tp1")
            tp1_ex = float(p.get("tp1_exit_pct") or 50.0)
            tp2_p = p.get("tp2")
            age_d = int(p.get("days_since_added") or 0)
            max_hd = int(p.get("max_hold_days") or 25)
            sl_dist = f"{((sl_p - live_p) / live_p * 100.0):+.1f}%" if (live_p and sl_p) else "-"
            tp1_dist = f"{((tp1_p - live_p) / live_p * 100.0):+.1f}%" if (live_p and tp1_p) else "-"
            lines.append(
                f"| **{sym}** (`{pid}`) | `{st}` (`{tr_lbl}`) | `${inv_usd:,.2f}` (`{inv_pct:.2f}%`) | "
                f"{fmt_price(avg_p)} | **{fmt_price(live_p)}** | `{_s_usd(fl_usd)}` (`{_s_pct(fl_pct)}`) | "
                f"`{sl_dist}` / `{tp1_dist}` | {fmt_price(sl_p)} | {fmt_price(tp1_p)} (`{tp1_ex:.0f}%`) | "
                f"{fmt_price(tp2_p)} | `H+{age_d}d/{max_hd}d` |"
            )

    lines.extend([
        "",
        "### [EVENT & ALERT INTRADAY]",
        "| Tipe | Aset | Detail Event / Peringatan |",
        "| :--- | :---: | :--- |",
    ])

    alert_rows: list[tuple[str, str, str]] = []
    for al in radar_alerts:
        tag = "ALERT"
        sym_tag = "-"
        if al.startswith("[") and "]" in al:
            hdr = al[1 : al.index("]")]
            if " - " in hdr:
                tag, sym_tag = [x.strip() for x in hdr.split(" - ", 1)]
            else:
                tag = hdr.strip()
        if any(
            k in al
            for k in (
                "[STATE TRANSITION",
                "[TRAILING STOP LOCK",
                "[PAPER SIM DCA",
                "[WICK WARNING",
                "[TIME-STOP",
                "[TIME-STAGNATION INFO",
                "[PRICE ALERT",
                "[UNLOCK ALERT",
            )
        ):
            alert_rows.append((tag, sym_tag, al))

    if not alert_rows:
        lines.append("| `INFO` | `-` | Tidak ada transisi state, pengisian DCA, maupun peringatan harga pada siklus ini. |")
    else:
        for tag, sym_tag, msg in alert_rows:
            clean_msg = msg.replace("|", "/")
            lines.append(f"| `{tag}` | `{sym_tag}` | {clean_msg} |")

    dash_html_uri = (REPORTS_DIR / "dashboard.html").resolve().as_uri()
    lines.extend([
        "",
        f"🔗 **Dashboard HTML Terupdate:** [Buka Web Dashboard Interaktif (dashboard.html)]({dash_html_uri})",
    ])

    return "\n".join(lines)


def _fetch_stablecoin_usdc_usdt() -> float | None:
    """Lightweight live USDCUSDT spot price fetch for Stablecoin Depeg Guard (fails gracefully offline)."""
    try:
        req = urllib.request.Request(
            "https://api.binance.com/api/v3/ticker/price?symbol=USDCUSDT",
            headers={"User-Agent": USER_AGENT},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        px = float(data.get("price") or 0.0)
        return px if px > 0.0 else None
    except Exception:
        return None


def run_position_monitor(dry_run: bool = False) -> dict[str, Any]:
    """Lightweight intraday watcher: monitor ONLY open virtual positions for TP1/DCA/SL/Trailing transitions."""
    now = datetime.now(timezone.utc).astimezone()
    today = now.date()
    now_str = now.isoformat(timespec="seconds")
    config = load_scanner_config()
    watchlist = load_json(WATCHLIST_PATH, {"cooldown_days": 5, "positions": []})
    paper_wallet = load_json(PAPER_WALLET_PATH, default_paper_wallet())
    paper_wallet["paper_fee_bps"] = float(config.get("paper_fee_bps", 12.5))
    paper_wallet["deduct_fees_from_cash"] = bool(config.get("deduct_fees_from_cash", False))

    open_statuses = {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"}
    open_positions = [
        p
        for p in watchlist.get("positions", [])
        if p.get("status") in open_statuses and not p.get("closed_at")
    ]
    init_cap = float(paper_wallet.get("initial_balance_usd", 10000.0))
    cash_bal = float(paper_wallet.get("cash_balance_usd", init_cap))
    max_heat_cfg = float(config.get("max_portfolio_heat_pct", 10.0))
    max_sec_cfg = int(config.get("max_positions_per_sector", 2))
    heat_info = _compute_active_heat_and_sectors(watchlist, init_cap=init_cap, max_heat=max_heat_cfg)
    heat_info["max_per_sector"] = max_sec_cfg
    heat_info["max_active_positions"] = max(
        1,
        int(config.get("trend_sleeve_max_slots", DEFAULT_CONFIG["trend_sleeve_max_slots"]))
        + (int(config.get("mom_rotation_max_slots", DEFAULT_CONFIG["mom_rotation_max_slots"])) if config.get("mom_rotation_enabled", DEFAULT_CONFIG["mom_rotation_enabled"]) else 0)
        + int(config.get("dip_sleeve_max_slots", DEFAULT_CONFIG["dip_sleeve_max_slots"])),
    )
    if not open_positions:
        empty_summary = summarize_paper_wallet(today, paper_wallet, [])
        guard_res: dict[str, Any] = {"status": "SAFE", "alerts": []}
        if not dry_run:
            try:
                import ops_analytics

                sc_px = _fetch_stablecoin_usdc_usdt()
                guard_res = ops_analytics.evaluate_catastrophic_intraday_and_depeg(
                    [], {}, stablecoin_price=sc_px, now_str=now_str
                )
                save_json(DATA_DIR / "intraday_guard_latest.json", guard_res)
                if guard_res.get("alerts"):
                    notif_c = config.get("notifications") or {}
                    tg_t = os.environ.get("TELEGRAM_BOT_TOKEN") or notif_c.get("telegram_bot_token") or ""
                    tg_c = os.environ.get("TELEGRAM_CHAT_ID") or notif_c.get("telegram_chat_id") or ""
                    if tg_t and tg_c:
                        _send_telegram_message(str(tg_t), str(tg_c), ops_analytics.format_emergency_guard_telegram(guard_res))
            except Exception:
                pass
            try:
                import tokocrypto_sync

                latest_m0 = load_json(LATEST_SCAN_PATH, {})
                tokocrypto_sync.sync_real_money_portfolio(
                    BASE_DIR,
                    config=config,
                    universe_symbols={str(u["symbol"]).upper() for u in UNIVERSE},
                    latest_scan=latest_m0,
                    paper_wallet=paper_wallet,
                    dry_run=dry_run,
                )
            except Exception:
                pass
            try:
                import web_dashboard

                web_dashboard.generate_web_dashboard(base_dir=BASE_DIR)
            except Exception:
                pass
        tg_status = "SKIPPED (0 posisi aktif)"
        print(f"[MONITOR POSITIONS] 0 posisi virtual aktif — kas ${cash_bal:,.2f} (100% aman) | Telegram: {tg_status}.")
        print(
            _format_position_monitor_report(
                now_str,
                empty_summary,
                heat_info,
                [],
                [],
                False,
                [],
                tg_status,
            )
        )
        return {
            "active_positions": 0,
            "state_changed": False,
            "alerts": [],
            "paper_summary": empty_summary,
            "heat": heat_info,
            "telegram_status": tg_status,
        }

    cache_store = load_json(CACHE_PATH, {})
    warnings: list[str] = []
    univ_by_sym = {u["symbol"].upper(): u for u in UNIVERSE}
    assets_by_sym: dict[str, dict[str, Any]] = {}
    targets = {str(p.get("symbol") or "").upper() for p in open_positions if p.get("symbol")}
    targets.add("BTC")

    cap_syms_mon = {
        str(p.get("symbol") or "").upper()
        for p in open_positions
        if str(p.get("strategy_sleeve") or "").upper() == "CAP_SNIPER"
    }

    def _fetch_mini(sym: str) -> tuple[str, dict[str, Any]]:
        bsym = (univ_by_sym.get(sym) or {}).get("binance_symbol") or f"{sym}USDT"
        need_bars = 220 if (sym == "BTC" or sym in cap_syms_mon) else 40
        k1d, _ = fetch_binance_klines(bsym, "1d", need_bars, cache_store, warnings)
        ob = fetch_orderbook_metrics(bsym) if sym != "BTC" else {}
        if not k1d:
            return sym, {"symbol": sym, "price": None, "closed_1d_close": None, "low_24h": None, "atr_14": None, "ema200_1d": None, "orderbook": ob}
        closed = k1d[:-1] if len(k1d) > 20 else k1d
        highs = [float(c["high"]) for c in closed]
        lows = [float(c["low"]) for c in closed]
        closes = [float(c["close"]) for c in closed]
        atr_v = calc_atr(highs[-20:], lows[-20:], closes[-20:], 14)
        ema200_v = calc_ema(closes, 200) if len(closes) >= 200 else None
        prev_low20 = min(lows[-21:-1]) if len(lows) >= 21 else (min(lows) if lows else None)
        ret1d = ((closes[-1] - closes[-2]) / closes[-2]) if len(closes) >= 2 and closes[-2] > 0 else 0.0
        dc_info = calc_donchian_chandelier(
            closed,
            atr_14=atr_v,
            donchian_days=int(config.get("trend_donchian_days", DEFAULT_CONFIG["trend_donchian_days"])),
            chandelier_days=int(config.get("trend_chandelier_days", DEFAULT_CONFIG["trend_chandelier_days"])),
            atr_mult=float(config.get("trend_chandelier_atr_mult", DEFAULT_CONFIG["trend_chandelier_atr_mult"])),
        )
        return sym, {
            "symbol": sym,
            "price": float(k1d[-1]["close"]),
            "closed_1d_close": float(closed[-1]["close"]),
            "low_24h": float(k1d[-1]["low"]),
            "high_24h": float(k1d[-1]["high"]),
            "prev_low20": prev_low20,
            "ret1d": ret1d,
            "change_24h_pct": round(((float(k1d[-1]["close"]) - float(closed[-1]["close"])) / float(closed[-1]["close"])) * 100.0, 2)
            if float(closed[-1]["close"]) > 0.0
            else 0.0,
            "atr_14": round(atr_v, 4) if atr_v is not None else None,
            "ema200_1d": round(ema200_v, 4) if ema200_v is not None else None,
            "chandelier_stop_price": dc_info.get("chandelier_stop_price"),
            "high10_prev": dc_info.get("high10_prev"),
            "orderbook": ob,
            "bullish_divergence": False,
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, len(targets))) as pool:
        for sym, rec in pool.map(_fetch_mini, sorted(targets)):
            assets_by_sym[sym] = rec

    btc_mon = assets_by_sym.get("BTC") or {}
    btc_mon_close = btc_mon.get("closed_1d_close")
    btc_mon_l20 = btc_mon.get("prev_low20")
    btc_mon_drop = float(btc_mon.get("ret1d") or 0.0)
    latest_mon = load_json(LATEST_SCAN_PATH, {})
    latest_reg = str((latest_mon.get("macro_status") or {}).get("regime") or "")
    mon_macro_blocked = bool(
        latest_reg in {"EXTREME_RISK_OFF", "MACRO_EVENT_BLACKOUT", "OVERHEATED_BULL_PEAK"}
        or btc_mon_drop <= -0.05
        or (btc_mon_close is not None and btc_mon_l20 is not None and float(btc_mon_close) < float(btc_mon_l20))
    )
    mon_freeze_dca = bool(config.get("dca_freeze_on_macro_block", True) and mon_macro_blocked)
    audited_positions, radar_alerts, _, state_changed = evaluate_portfolio(
        today,
        watchlist,
        assets_by_sym,
        paper_wallet=paper_wallet,
        config=config,
        freeze_dca=mon_freeze_dca,
        freeze_reason=(latest_reg if latest_reg in {"EXTREME_RISK_OFF", "MACRO_EVENT_BLACKOUT", "OVERHEATED_BULL_PEAK"} else "BTC_RISK_OFF"),
    )
    paper_summary = summarize_paper_wallet(today, paper_wallet, audited_positions)
    heat_info = _compute_active_heat_and_sectors(watchlist, init_cap=init_cap, max_heat=max_heat_cfg)
    heat_info["max_per_sector"] = max_sec_cfg
    heat_info["max_active_positions"] = max(
        1,
        int(config.get("trend_sleeve_max_slots", DEFAULT_CONFIG["trend_sleeve_max_slots"]))
        + (int(config.get("mom_rotation_max_slots", DEFAULT_CONFIG["mom_rotation_max_slots"])) if config.get("mom_rotation_enabled", DEFAULT_CONFIG["mom_rotation_enabled"]) else 0)
        + int(config.get("dip_sleeve_max_slots", DEFAULT_CONFIG["dip_sleeve_max_slots"])),
    )

    important = [
        a
        for a in radar_alerts
        if any(
            tag in a
            for tag in ("[STATE TRANSITION", "[CHANDELIER TRAIL", "[CAP SNIPER TRAIL", "[AUTO-PAPER CAP SNIPER", "[TRAILING STOP LOCK", "[PAPER SIM DCA", "[WICK WARNING", "[TIME-STOP", "[TIME-STAGNATION INFO")
        )
    ]

    if not dry_run:
        if state_changed:
            watchlist["last_updated"] = now_str
            save_json(WATCHLIST_PATH, watchlist)
        # Always persist live intraday mark-to-market equity curve & cache so PnL deltas update on every 3H check
        save_json(PAPER_WALLET_PATH, paper_wallet)
        save_cache_json(CACHE_PATH, cache_store)
        guard_res = {"status": "SAFE", "alerts": []}
        try:
            import ops_analytics

            sc_px = _fetch_stablecoin_usdc_usdt()
            guard_res = ops_analytics.evaluate_catastrophic_intraday_and_depeg(
                open_positions, assets_by_sym, stablecoin_price=sc_px, now_str=now_str
            )
            save_json(DATA_DIR / "intraday_guard_latest.json", guard_res)
            if guard_res.get("alerts"):
                for ga in guard_res["alerts"]:
                    radar_alerts.append(str(ga.get("message") or ""))
                notif_e = config.get("notifications") or {}
                tg_te = os.environ.get("TELEGRAM_BOT_TOKEN") or notif_e.get("telegram_bot_token") or ""
                tg_ce = os.environ.get("TELEGRAM_CHAT_ID") or notif_e.get("telegram_chat_id") or ""
                if tg_te and tg_ce:
                    _send_telegram_message(str(tg_te), str(tg_ce), ops_analytics.format_emergency_guard_telegram(guard_res))
        except Exception as exc:
            warnings.append(f"[INTRADAY GUARD WARNING] {exc}")
        try:
            import tokocrypto_sync

            live_px_rm = {
                str(s).upper(): float(r["price"])
                for s, r in assets_by_sym.items()
                if isinstance(r, dict) and r.get("price")
            }
            tokocrypto_sync.sync_real_money_portfolio(
                BASE_DIR,
                config=config,
                live_prices=live_px_rm,
                universe_symbols={str(u["symbol"]).upper() for u in UNIVERSE},
                latest_scan=latest_mon,
                paper_wallet=paper_wallet,
                dry_run=dry_run,
            )
        except Exception as exc:
            warnings.append(f"[REAL-MONEY SYNC WARNING] {exc}")
        try:
            import web_dashboard

            live_px_map = {
                str(s).upper(): float(r["price"])
                for s, r in assets_by_sym.items()
                if isinstance(r, dict) and r.get("price")
            }
            web_dashboard.generate_web_dashboard(base_dir=BASE_DIR, live_price_overrides=live_px_map)
        except Exception as exc:
            warnings.append(f"[WEB DASHBOARD WARNING] {exc}")

    notif_cfg = config.get("notifications") or {}
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN") or notif_cfg.get("telegram_bot_token") or ""
    tg_chat = os.environ.get("TELEGRAM_CHAT_ID") or notif_cfg.get("telegram_chat_id") or ""
    dc_url = os.environ.get("DISCORD_WEBHOOK_URL") or notif_cfg.get("discord_webhook_url") or ""
    notif_enabled = bool(notif_cfg.get("enabled") or (tg_token and tg_chat) or dc_url) and bool((tg_token and tg_chat) or dc_url)
    trans_only = bool(notif_cfg.get("notify_on_state_transition_only", False))

    tg_status = "SKIPPED (dry-run)"
    if not dry_run:
        if not notif_enabled:
            tg_status = "SKIPPED (notifikasi nonaktif / kredensial kosong)"
        elif trans_only and not (state_changed or important):
            tg_status = "SKIPPED (notify_on_state_transition_only=true)"
        else:
            macro_stub = {"regime": "INTRADAY_POSITION_MONITOR", "verdict_rule": "Pantau posisi aktif 3-jam."}
            stand_stub = {"active": False, "reason": "Intraday monitor aktif."}
            warn_before = len(warnings)
            dispatch_notifications(
                config,
                now_str,
                macro_stub,
                stand_stub,
                [],
                radar_alerts,
                paper_summary,
                warnings,
                audited_positions=audited_positions,
                portfolio_heat=heat_info,
                btc=assets_by_sym.get("BTC"),
                equity_curve=paper_wallet.get("equity_curve"),
            )
            new_warns = [w for w in warnings[warn_before:] if "[WEBHOOK WARNING]" in w]
            tg_status = f"FAILED ({'; '.join(new_warns)})" if new_warns else "SENT"
            if not new_warns:
                paper_wallet["last_notified_net_equity_usd"] = float(
                    paper_summary.get("net_after_fees_equity_usd", paper_summary.get("total_equity_usd", 10000.0))
                )
                save_json(PAPER_WALLET_PATH, paper_wallet)
        try:
            import ops_analytics as _oa_mon

            _rw_m = load_json(BASE_DIR / "state" / "real_money_wallet.json", {})
            _tko_err_m = str(_rw_m.get("last_error") or "").strip()
            _tko_ok_m = (not _tko_err_m) if str(_rw_m.get("mode") or "") == "TOKOCRYPTO_READ_ONLY" else None
            _oa_mon.record_system_heartbeat(
                BASE_DIR, job="monitor_3h", ok=True, tokocrypto_ok=_tko_ok_m, tokocrypto_error=_tko_err_m
            )
            _wd_rep = _oa_mon.evaluate_cron_health_watchdog(BASE_DIR)
            if _wd_rep.get("should_alert") and tg_token and tg_chat:
                _wd_msg = _oa_mon.format_watchdog_telegram_alert(_wd_rep, version=SCANNER_VERSION)
                _send_telegram_message(tg_token, tg_chat, _wd_msg)
                _oa_mon.mark_watchdog_alert_sent(BASE_DIR)
        except Exception:
            pass

    print(
        f"[MONITOR POSITIONS] Active: {len(open_positions)} | Equity: ${paper_summary['total_equity_usd']:,.2f} "
        f"| StateChanged: {state_changed} | Alerts: {len(important)} | Telegram: {tg_status}"
    )
    print(
        _format_position_monitor_report(
            now_str,
            paper_summary,
            heat_info,
            audited_positions,
            radar_alerts,
            state_changed,
            important,
            tg_status,
            btc_live=assets_by_sym.get("BTC"),
        )
    )
    return {
        "active_positions": len(open_positions),
        "state_changed": state_changed,
        "alerts": radar_alerts,
        "paper_summary": paper_summary,
        "heat": heat_info,
        "telegram_status": tg_status,
    }


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(description=f"Daily Crypto Spot Analyst Quant Science v{SCANNER_VERSION} (100% Virtual Real-Life Simulation)")
    parser.add_argument("--dry-run", action="store_true", help="Run live scan without writing state, cache, or dashboard files")
    parser.add_argument("--no-auto-paper", action="store_true", help="Disable automatic daily virtual pick logging for this run")
    parser.add_argument("--trigger-discovery", action="store_true", help="Force-run Monthly Discovery Radar (discover_candidates.py) during this scan")
    parser.add_argument("--no-auto-discovery", action="store_true", help="Disable automatic bootstrap/monthly discovery execution for this run")
    parser.add_argument("--no-portfolio-backtest", action="store_true", help="Skip auto-refreshing 1500D PORTFOLIO_BACKTEST.md during daily scan")
    parser.add_argument("--monitor-positions", action="store_true", help="Lightweight check of open virtual positions only (DCA/TP1/SL/Trailing)")
    parser.add_argument("--backtest-portfolio", action="store_true", help="Run 1500-day multi-asset portfolio walk-forward backtest across UNIVERSE")
    parser.add_argument("--web-dashboard", action="store_true", help="Regenerate interactive local HTML dashboard (reports/dashboard.html)")
    parser.add_argument("--check-health", action="store_true", help="Run Cron Health Watchdog audit & optionally alert Telegram on anomalies")
    parser.add_argument("--weekly-report", action="store_true", help="Generate & send Weekly Executive Report (drift, backup, stress test) to Telegram")
    parser.add_argument("--sync-real", action="store_true", help="Sync Tokocrypto Read-Only spot balances/fills & update Real-vs-Paper dashboard")
    parser.add_argument("--log-real-trade", action="store_true", help="Log a manual real-money spot trade into gitignored state/real_money_wallet.json")
    parser.add_argument("--side", default="BUY", help="Manual real-money trade side: BUY or SELL")
    parser.add_argument("--qty", type=float, default=None, help="Manual real-money filled coin quantity")
    parser.add_argument("--ref-price", type=float, default=None, help="Signal reference price for slippage bps calculation")
    parser.add_argument("--fee-usd", type=float, default=None, help="Optional explicit exchange fee in USD (defaults to fee_bps)")
    parser.add_argument("--tax-usd", type=float, default=None, help="Optional explicit PMK 50/2025 PPh22 tax in USD (defaults to 0.21%%)")
    parser.add_argument("--note", default="", help="Optional trade note for --log-real-trade")
    parser.add_argument("--register-pick", action="store_true", help="Register a new virtual simulation spot pick in watchlist_state.json")
    parser.add_argument("--symbol", help="Ticker symbol (e.g., NEAR)")
    parser.add_argument("--status", default="PAPER_TRACKED", help="Position status (PAPER_TRACKED, ACTIVE_DCA, WAITING_DCA, WATCHLIST_ONLY, TP1_HIT, TP2_HIT, STOPPED_OUT)")
    parser.add_argument("--price", type=float, help="Reference spot price")
    parser.add_argument("--blended-dca", type=float, help="Blended DCA target price")
    parser.add_argument("--dca1", help="DCA tranche 1 range 'low-high'")
    parser.add_argument("--dca2", help="DCA tranche 2 range 'low-high'")
    parser.add_argument("--dca3", help="DCA tranche 3 range 'low-high'")
    parser.add_argument("--cut-loss", type=float, help="Hard cut-loss 1D close level")
    parser.add_argument("--tp1", type=float, help="Take-profit 1 price (defaults to algorithmic TP1)")
    parser.add_argument("--tp2", type=float, help="Take-profit 2 price (defaults to algorithmic TP2)")
    parser.add_argument("--tp1-exit-pct", type=float, default=None, help="Algorithmic partial exit %% at TP1 (defaults to scanner alg_tp1_exit_pct)")
    parser.add_argument("--alloc-pct", type=float, default=None, help="Virtual wallet %% allocation of $10,000 initial capital")
    parser.add_argument("--pred-prob", type=float, default=None, help="Predicted win probability (0..1 or 0..100) for Brier calibration")
    parser.add_argument("--max-hold-days", type=int, default=None, help="Triple-barrier vertical time-stop days (defaults to OU half-life alg_max_hold_days or 25)")
    parser.add_argument("--unlock-date", default="", help="Next notable unlock date YYYY-MM-DD")
    parser.add_argument("--unlock-note", default="", help="Short note on upcoming unlock risk")
    parser.add_argument("--thesis", default="", help="One-sentence spot thesis summary")
    parser.add_argument("--report", default="", help="Relative path to archived report markdown")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.register_pick:
        if not args.symbol:
            parser.error("--register-pick requires --symbol")
        register_pick(args)
        return 0
    if args.monitor_positions:
        try:
            run_position_monitor(dry_run=args.dry_run)
        except Exception as exc:
            if not args.dry_run:
                _dispatch_error_heartbeat("Intraday Position Monitor (3H)", exc)
            raise
        return 0
    if args.backtest_portfolio:
        run_portfolio_backtest_cli(dry_run=args.dry_run)
        return 0
    if args.web_dashboard:
        import web_dashboard

        out_p = web_dashboard.generate_web_dashboard(base_dir=BASE_DIR)
        print(f"Generated interactive web dashboard: {out_p}")
        return 0
    if args.sync_real:
        import tokocrypto_sync
        import web_dashboard

        cfg_rm = load_scanner_config()
        pw_rm = load_json(PAPER_WALLET_PATH, default_paper_wallet())
        ls_rm = load_json(LATEST_SCAN_PATH, {})
        res_rm = tokocrypto_sync.sync_real_money_portfolio(
            BASE_DIR,
            config=cfg_rm,
            universe_symbols={str(u["symbol"]).upper() for u in UNIVERSE},
            latest_scan=ls_rm,
            paper_wallet=pw_rm,
            dry_run=args.dry_run,
        )
        live_px_used = res_rm.get("live_prices_used") or None
        rec_rm = tokocrypto_sync.reconcile_real_vs_paper(res_rm.get("wallet"), pw_rm, live_prices=live_px_used, config=cfg_rm)
        print(
            f"[REAL-MONEY SYNC] Mode: {res_rm.get('mode')} | Synced: {res_rm.get('synced')} | "
            f"Equity: ${rec_rm['real_equity_usd']:,.2f} (Rp {rec_rm['real_equity_idr']:,}) | "
            f"Real TWR: {rec_rm['real_roi_pct']:+.2f}% vs Paper: {rec_rm['paper_roi_pct']:+.2f}%"
        )
        if res_rm.get("reason"):
            print(f"  Info: {res_rm['reason']}")
        for sw in rec_rm.get("security_warnings") or []:
            print(f"  [!] {sw}")
        if not args.dry_run:
            out_p = web_dashboard.generate_web_dashboard(base_dir=BASE_DIR, live_price_overrides=live_px_used)
            print(f"Updated interactive web dashboard: {out_p}")
        return 0
    if args.log_real_trade:
        import tokocrypto_sync
        import web_dashboard

        if not args.symbol or args.price is None or args.qty is None:
            parser.error("--log-real-trade requires --symbol, --price, and --qty")
        cfg_rm = load_scanner_config()
        res_log = tokocrypto_sync.log_manual_real_trade(
            BASE_DIR,
            symbol=args.symbol,
            side=args.side,
            price=args.price,
            qty=args.qty,
            fee_usd=args.fee_usd,
            tax_usd=args.tax_usd,
            signal_ref_price=args.ref_price,
            note=args.note,
            config=cfg_rm,
            dry_run=args.dry_run,
        )
        ent = res_log["entry"]
        print(
            f"[LOG REAL TRADE] {ent['side']} {ent['qty']} {ent['symbol']} @ {fmt_price(ent['price'])} "
            f"(${ent['usd_amount']:,.2f} | Fee ${ent['est_fee_usd']:.2f} | PPh22 ${ent['est_pph22_tax_usd']:.2f} | "
            f"Slip: {ent['slippage_bps'] if ent['slippage_bps'] is not None else 'N/A'} bps)"
        )
        if not args.dry_run:
            out_p = web_dashboard.generate_web_dashboard(base_dir=BASE_DIR)
            print(f"Updated interactive web dashboard: {out_p}")
        return 0
    if args.check_health:
        import ops_analytics

        cfg_h = load_scanner_config()
        rep_h = ops_analytics.evaluate_cron_health_watchdog(BASE_DIR)
        msg_h = ops_analytics.format_watchdog_telegram_alert(rep_h, version=SCANNER_VERSION)
        print(f"[SYSTEM WATCHDOG] Status: {rep_h['status']} | Issues: {len(rep_h['issues'])} | Cooldown: {rep_h['in_cooldown']}")
        for it in rep_h["issues"]:
            print(f"  - [{it['severity']}] {it['code']}: {it['msg']}")
        tg_en_h, tg_tok_h, tg_cid_h = _resolve_telegram_credentials(cfg_h)
        if (not args.dry_run) and rep_h.get("should_alert") and tg_en_h and tg_tok_h and tg_cid_h:
            _send_telegram_message(tg_tok_h, tg_cid_h, msg_h)
            ops_analytics.mark_watchdog_alert_sent(BASE_DIR)
            print("Watchdog alert dispatched to Telegram.")
        return 0
    if args.weekly_report:
        import ops_analytics

        cfg_w = load_scanner_config()
        today_w = datetime.now().date()
        pw_w = load_json(PAPER_WALLET_PATH, default_paper_wallet())
        wl_w = load_json(WATCHLIST_PATH, {"positions": []})
        open_cnt_w = sum(1 for p in (wl_w.get("positions") or []) if not p.get("closed_at") and p.get("status") in {"PAPER_TRACKED", "ACTIVE_DCA", "WAITING_DCA", "TP1_HIT"})
        bkp_w = ops_analytics.backup_critical_state(BASE_DIR, today=today_w, keep_days=int(cfg_w.get("backup_retention_days", 30)))
        bt_w = load_json(PORTFOLIO_BACKTEST_JSON_PATH, {})
        dr_w = ops_analytics.compute_live_vs_backtest_drift(pw_w, bt_w, config=cfg_w)
        st_w = load_json(DATA_DIR / "stress_test_latest.json", {})
        msg_w = ops_analytics.format_weekly_telegram_summary(today_w, dr_w, bkp_w, st_w, active_count=open_cnt_w, version=SCANNER_VERSION)
        print(msg_w)
        tg_en_cli, tg_tok_cli, tg_cid_cli = _resolve_telegram_credentials(cfg_w)
        if (not args.dry_run) and tg_en_cli and tg_tok_cli and tg_cid_cli:
            _send_telegram_message(tg_tok_cli, tg_cid_cli, msg_w)
            print("Weekly report dispatched to Telegram.")
        return 0
    try:
        run_scan(
            dry_run=args.dry_run,
            auto_paper_override=(False if args.no_auto_paper else None),
            trigger_discovery=args.trigger_discovery,
            auto_discovery_override=(False if args.no_auto_discovery else None),
            portfolio_backtest_override=(False if args.no_portfolio_backtest else None),
        )
    except Exception as exc:
        if not args.dry_run:
            _dispatch_error_heartbeat("Daily Spot Market Scan", exc)
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
