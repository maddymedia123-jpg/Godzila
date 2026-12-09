import csv
import io
import json
import time
from datetime import datetime, timedelta, timezone

import streamlit as st

from dino_partner import DinoPartner
from stream_manager import AUDIT_SIGNAL_TAGS, BinanceFuturesStreamManager

st.set_page_config(
    page_title="Godzilla",
    page_icon="🦖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @keyframes gzBlinkRed {
        0% { opacity: 1; box-shadow: 0 0 12px rgba(248, 113, 113, 0.95); }
        50% { opacity: 0.25; box-shadow: 0 0 2px rgba(248, 113, 113, 0.2); }
        100% { opacity: 1; box-shadow: 0 0 12px rgba(248, 113, 113, 0.95); }
    }
    .gz-blink-red {
        animation: gzBlinkRed 1.0s infinite;
        background-color: #1f0508 !important;
        border: 1px solid #f87171 !important;
        color: #ff6b6b !important;
        font-weight: 900 !important;
        padding: 8px 12px !important;
        border-radius: 6px !important;
        display: inline-block;
    }
    .gz-blink-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background-color: #ff3b3b;
        margin-right: 8px;
        animation: gzBlinkRed 0.9s infinite;
    }
    .stApp, .block-container {
        background-color: #000000 !important;
        color: #ffffff !important;
        padding-top: 1.2rem;
        padding-bottom: 2rem;
    }
    h1, h2, h3, h4, h5, h6, p, span, div, label {
        color: #ffffff;
    }
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label,
    .stRadio label span,
    .stCheckbox label span,
    .stToggle label span {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    [data-testid="stExpander"],
    [data-testid="stExpander"] > details,
    [data-testid="stExpander"] summary,
    [data-testid="stExpanderDetails"] {
        background-color: #070e16 !important;
        color: #ffffff !important;
        border-color: #1e3a5f !important;
    }
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary p {
        color: #38bdf8 !important;
        font-weight: 800 !important;
    }
    .stButton > button, .stDownloadButton > button {
        background-color: #0b1926 !important;
        color: #ffffff !important;
        border: 1px solid #38bdf8 !important;
        font-weight: 800 !important;
    }
    input, textarea, [data-baseweb="input"] > div, [data-baseweb="textarea"] > div {
        background-color: #0b131e !important;
        color: #ffffff !important;
        border-color: #25415e !important;
    }
    .stMetric {
        background-color: #070c12 !important;
        padding: 14px 16px !important;
        border-radius: 8px !important;
        border: 1px solid #1e3a5f !important;
    }
    [data-testid="stMetricLabel"] > div,
    [data-testid="stMetricLabel"] p {
        color: #38bdf8 !important;
        font-weight: 800 !important;
        font-size: 13px !important;
    }
    [data-testid="stMetricValue"] > div {
        color: #ffffff !important;
        font-weight: 900 !important;
    }
    [data-testid="stMetricDelta"] > div,
    [data-testid="stMetricDelta"] span {
        color: #34d399 !important;
        font-weight: 800 !important;
        background-color: #0b1926 !important;
        border-radius: 6px !important;
        padding: 2px 8px !important;
    }
    .gz-entry-banner {
        background-color: #051712 !important;
        border: 1px solid #34d399 !important;
        border-radius: 8px !important;
        padding: 12px 16px !important;
        color: #6ee7b7 !important;
        font-weight: 800 !important;
        margin-bottom: 12px !important;
    }
    .gz-nosignal-box {
        background-color: #000000 !important;
        border: 1px solid #38bdf8 !important;
        border-radius: 8px !important;
        padding: 16px 18px !important;
        color: #38bdf8 !important;
        font-weight: 800 !important;
        line-height: 1.7 !important;
    }
    .gz-dino-sleep {
        background-color: #090d14 !important;
        border: 1px dashed #64748b !important;
        border-radius: 8px !important;
        padding: 10px 14px !important;
        color: #cbd5e1 !important;
        font-weight: 800 !important;
        margin-bottom: 10px !important;
    }
    .gz-dark-wrapper {
        background-color: #000000;
        color: #ffffff;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #1e3a5f;
        margin-top: 10px;
        margin-bottom: 20px;
    }
    .gz-tracker-header {
        background: linear-gradient(90deg, #07111a 0%, #0e1f2f 100%);
        color: #ffffff;
        font-size: 13px;
        font-weight: 900;
        letter-spacing: 0.06em;
        padding: 14px 16px;
        border-radius: 8px 8px 0 0;
        border: 1px solid #1e3a5f;
        margin-bottom: 8px;
    }
    .gz-row-container {
        background: linear-gradient(90deg, #070e16 0%, #0c1824 50%, #070e16 100%);
        border: 1px solid #1e3a5f;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 12px;
        color: #ffffff;
    }
    .gz-progress-track {
        background-color: #132232;
        border-radius: 4px;
        height: 10px;
        width: 100%;
        overflow: hidden;
        margin: 6px 0 10px 0;
        border: 1px solid #25415e;
    }
    .gz-progress-fill-green {
        background: linear-gradient(90deg, #059669, #34d399);
        height: 100%;
    }
    .gz-progress-fill-red {
        background: linear-gradient(90deg, #dc2626, #f87171);
        height: 100%;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_stream_manager():
    return BinanceFuturesStreamManager(active_symbol="BTCUSDT")


manager = get_stream_manager()

ASSETS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "TAOUSDT", "AAVEUSDT"]
COIN_BADGES = {
    "BTCUSDT": ("₿", "#facc15"),
    "ETHUSDT": ("Ξ", "#38bdf8"),
    "SOLUSDT": ("◎", "#34d399"),
    "XRPUSDT": ("✕", "#22d3ee"),
    "DOGEUSDT": ("Ð", "#fbbf24"),
    "TAOUSDT": ("τ", "#c084fc"),
    "AAVEUSDT": ("👻", "#38bdf8"),
}

if "student_coin" not in st.session_state:
    st.session_state.student_coin = "BTCUSDT"
if "student_balance" not in st.session_state:
    st.session_state.student_balance = 100.00
if "dino_api_key" not in st.session_state:
    st.session_state.dino_api_key = ""
if "dino_model" not in st.session_state:
    st.session_state.dino_model = "openrouter/free"
if "dino_sync_epoch" not in st.session_state:
    st.session_state.dino_sync_epoch = 0
if "dino_latest_brief" not in st.session_state:
    st.session_state.dino_latest_brief = None


def fmt_px(val: float) -> str:
    if val <= 0:
        return "$0.00"
    if val < 1.0:
        return f"${val:,.4f}"
    if val < 100.0:
        return f"${val:,.3f}"
    return f"${val:,.2f}"


def get_coin_liq(coin: str, mid_price: float, liq_raw: dict, vol_pct: float = 1.5) -> dict:
    long_c = float(liq_raw.get("long_cluster", 0.0) or 0.0)
    short_c = float(liq_raw.get("short_cluster", 0.0) or 0.0)
    long_usd = float(liq_raw.get("long_usd", 0.0) or 0.0)
    short_usd = float(liq_raw.get("short_usd", 0.0) or 0.0)

    if mid_price > 0:
        out_of_range = (
            long_c <= 0
            or short_c <= 0
            or long_c >= mid_price
            or short_c <= mid_price
            or (mid_price - long_c) / mid_price > 0.35
            or (short_c - mid_price) / mid_price > 0.35
        )
        if out_of_range:
            band = max(0.012, min(0.08, (vol_pct / 100.0) * 1.4))
            long_c = mid_price * (1.0 - band)
            short_c = mid_price * (1.0 + band)

    return {
        "coin": coin,
        "long_cluster": long_c,
        "short_cluster": short_c,
        "long_usd": long_usd,
        "short_usd": short_usd,
    }


def build_audit_csv(rows: list) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Symbol",
        "Timeframe",
        "Direction",
        "Entry",
        "SL",
        "TP1",
        "TP2",
        "TP3",
        "Status",
        "AuditTag",
        "AuditNote",
        "SqueezeAlert",
        "LoggedTS",
        "LifecycleState",
        "CreatedAt",
        "TP1HitAt",
        "ClosedAt",
        "ExpiredAt",
        "GuardrailState",
    ])
    for r in rows:
        writer.writerow([
            r.get("symbol", ""),
            r.get("timeframe", ""),
            r.get("direction", ""),
            r.get("entry_price", 0),
            r.get("stop_loss", 0),
            r.get("tp1", 0),
            r.get("tp2", 0),
            r.get("tp3", 0),
            r.get("status_note", ""),
            r.get("audit_tag", "PENDING_REVIEW"),
            r.get("audit_note", ""),
            r.get("squeeze_alert", ""),
            r.get("committed_at", 0),
            r.get("lifecycle_state", ""),
            r.get("created_at", r.get("committed_at", 0)),
            r.get("tp1_hit_at", ""),
            r.get("closed_at", ""),
            r.get("expired_at", ""),
            r.get("guardrail_state", ""),
        ])
    return buf.getvalue()


def filter_audit_review_state(rows: list, review_filter: str) -> list:
    if review_filter == "All Signals":
        return list(rows)
    expected_state = "UNREVIEWED" if review_filter == "Needs Review" else "REVIEWED"
    return [
        row
        for row in rows
        if row.get(
            "audit_review_state",
            "UNREVIEWED" if row.get("audit_tag", "PENDING_REVIEW") == "PENDING_REVIEW" else "REVIEWED",
        )
        == expected_state
    ]


def _invoke_dino_all(snap: dict, mode_label: str) -> dict:
    brief = DinoPartner.run_all_on_demand(
        snap=snap,
        api_key=st.session_state.dino_api_key,
        model=st.session_state.dino_model,
        mode_label=mode_label,
    )
    if hasattr(manager, "save_dino_entry"):
        manager.save_dino_entry(brief)
    else:
        with manager._lock:
            if not hasattr(manager, "dino_memory"):
                manager.dino_memory = []
            manager.dino_memory.insert(0, brief)
            manager._save_portfolio_to_turso()

    st.session_state.dino_latest_brief = brief
    st.session_state.dino_sync_epoch = time.time()
    return brief


def _get_current_dino_brief(snap: dict) -> dict | None:
    if st.session_state.dino_latest_brief:
        return st.session_state.dino_latest_brief
    mem = snap.get("dino_memory", [])
    return mem[0] if mem else None


def render_top_dino_banner(coin: str, snap: dict):
    brief = _get_current_dino_brief(snap)
    title_lbl = (
        f"🦖 Dino Market & Roadmap Brief ({brief.get('pkt_str', '')}) — Click to Expand / Collapse"
        if brief
        else "🦖 Dino Market & Roadmap Brief (Collapsed — Click to Expand or Run Dino)"
    )
    with st.expander(title_lbl, expanded=False):
        if brief:
            coin_note = brief.get("coin_summaries", {}).get(coin, "")
            st.markdown(
                f"<div style='color:#ffffff;font-weight:700;line-height:1.65;margin-bottom:8px;'>{brief.get('market_summary', '')}</div>"
                f"<div style='color:#38bdf8;font-weight:700;line-height:1.6;margin-bottom:8px;'><strong>{coin} Desk Note:</strong> {coin_note}</div>"
                f"<div style='color:#facc15;font-weight:700;line-height:1.55;'><strong>Roadmap & Memory Check:</strong> {brief.get('reconciliation_note', '')}</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<div style='color:#cbd5e1;font-weight:700;'>No Dino market brief saved yet. Hit Run Dino from anywhere to generate and store the overall market brief, coin notes, and roadmap.</div>",
                unsafe_allow_html=True,
            )


def render_prioritized_signal_card(sig, mid_price: float, rank_idx: int, snap: dict):
    is_long = sig.direction == "LONG"
    dir_color = "#34d399" if is_long else "#f87171"
    rank_label = "PRIMARY PRIORITY SIGNAL (#1)" if rank_idx == 0 else f"SECONDARY QUALIFIED SIGNAL (#{rank_idx + 1})"
    rank_color = "#facc15" if rank_idx == 0 else "#38bdf8"
    sq_alert = getattr(sig, "squeeze_alert", "")
    early_warn = getattr(sig, "early_warning", "")

    with st.container(border=True):
        st.markdown(
            f"<div style='color:{rank_color};font-weight:900;font-size:13px;letter-spacing:0.05em;margin-bottom:4px;'>★ {rank_label} · ACCURACY INDEX: {sig.accuracy_score:.1f}</div>",
            unsafe_allow_html=True,
        )
        r1, r2, r3 = st.columns([2.2, 2.6, 1.4])
        r1.markdown(
            f"### {sig.symbol} · <span style='color:{dir_color};'>{sig.direction}</span> · <span style='color:#facc15;'>[{sig.timeframe}]</span>",
            unsafe_allow_html=True,
        )
        r2.markdown(
            f"<div style='color:#ffffff;font-weight:700;'><strong>Mode:</strong> {sig.risk_tier}</div>"
            f"<div style='color:#ffffff;font-weight:700;margin-top:4px;'>{sig.htf_summary}</div>"
            f"<div style='color:#34d399;font-weight:900;margin-top:4px;'>Alignment: {sig.alignment_status}</div>",
            unsafe_allow_html=True,
        )
        r3.markdown(
            f"<div style='color:#ffffff;font-weight:800;'>Leverage: <span style='color:#facc15;'>{sig.leverage}x</span></div>"
            f"<div style='color:#ffffff;font-weight:800;margin-top:4px;'>Margin: <span style='color:#38bdf8;'>${sig.margin_required_usd:,.2f}</span></div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            f"<div class='gz-entry-banner'>✅ {sig.entry_status} — Current Price: <strong>{fmt_px(mid_price)}</strong> vs Entry: <strong>{fmt_px(sig.entry_price)}</strong></div>",
            unsafe_allow_html=True,
        )

        if sq_alert:
            st.markdown(
                f"<div class='gz-blink-red' style='margin-bottom:10px;'><span class='gz-blink-dot'></span>{sq_alert}</div>",
                unsafe_allow_html=True,
            )
        if early_warn:
            st.markdown(
                f"<div style='color:#facc15;font-weight:800;margin-bottom:10px;'>⏳ {early_warn}</div>",
                unsafe_allow_html=True,
            )

        p1, p2, p3, p4, p5 = st.columns(5)
        p1.metric("Entry Zone", fmt_px(sig.entry_price))
        p2.metric("Shared SL", fmt_px(sig.stop_loss))
        p3.metric("TP 1", fmt_px(sig.tp1), sig.eta_tp1_str)
        p4.metric("TP 2", fmt_px(sig.tp2), sig.eta_tp2_str)
        p5.metric("TP 3", fmt_px(sig.tp3), sig.eta_tp3_str)

        st.markdown(
            f"<div style='color:#facc15;font-weight:700;margin-bottom:8px;'>⚠️ {sig.risk_warning}</div>",
            unsafe_allow_html=True,
        )

        brief = _get_current_dino_brief(snap)
        matched_oneliner = None
        if brief and st.session_state.dino_sync_epoch > 0:
            for item in brief.get("active_signal_oneliners", []):
                if item.get("target_id") == sig.signal_id or item.get("label") == f"{sig.symbol} [{sig.timeframe}] {sig.direction}":
                    matched_oneliner = item
                    break

        if matched_oneliner:
            with st.expander(f"🦖 Dino One-Liner · {matched_oneliner.get('call','GOOD TO GO')}", expanded=True):
                st.markdown(
                    f"<div style='color:#ffffff;font-weight:700;'>{matched_oneliner.get('oneliner','')}</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                "<div class='gz-dino-sleep'>💤 Dino is sleeping on active signals until you run Dino.</div>",
                unsafe_allow_html=True,
            )

        act_c1, act_c2 = st.columns([2.2, 1.3])
        with act_c1:
            if st.button(
                f"🔒 Lock [{sig.timeframe}] {sig.symbol} {sig.direction} into Active Trades",
                key=f"commit_prio_{rank_idx}_{sig.signal_id}",
            ):
                trade_record = {
                    "trade_id": sig.signal_id,
                    "symbol": sig.symbol,
                    "direction": sig.direction,
                    "timeframe": sig.timeframe,
                    "entry_price": sig.entry_price,
                    "stop_loss": sig.stop_loss,
                    "tp1": sig.tp1,
                    "tp2": sig.tp2,
                    "tp3": sig.tp3,
                    "leverage": sig.leverage,
                    "margin_usd": sig.margin_required_usd,
                    "eta_tp1": sig.eta_tp1_str,
                    "eta_tp2": sig.eta_tp2_str,
                    "eta_tp3": sig.eta_tp3_str,
                    "alignment_status": sig.alignment_status,
                    "accuracy_score": sig.accuracy_score,
                    "squeeze_alert": sq_alert,
                    "committed_at": time.time(),
                }
                ok, msg = manager.commit_trade(trade_record)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)
        with act_c2:
            if st.button(
                "🦖 Run Dino (All Sync)",
                key=f"ask_dino_sig_{rank_idx}_{sig.signal_id}",
            ):
                _invoke_dino_all(snap, f"ALL-SYNC ({sig.symbol} {sig.direction})")
                st.rerun()


def render_active_trades_table(trades_list: list, tickers: dict, tab_prefix: str, snap: dict):
    if not trades_list:
        st.markdown(
            f"<div style='color:#ffffff;font-weight:700;'>No active {tab_prefix} trades locked in Godzilla Cloud yet.</div>",
            unsafe_allow_html=True,
        )
        return

    brief = _get_current_dino_brief(snap)
    trade_reads_map = {}
    if brief:
        for r in brief.get("committed_trade_reads", []):
            if r.get("target_id"):
                trade_reads_map[r.get("target_id")] = r
            if r.get("label"):
                trade_reads_map[r.get("label")] = r

    st.markdown('<div class="gz-dark-wrapper">', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="gz-tracker-header">
            <div style="display:grid;grid-template-columns:1.3fr 1.3fr 1.2fr 3.2fr 1.4fr 1.3fr 0.4fr;align-items:center;color:#38bdf8;">
                <div>ASSET / PAIR</div>
                <div>LIVE vs ENTRY PRICE</div>
                <div>SHARED SL</div>
                <div>PROXIMITY BAR (SL-LEFT, TP-RIGHT)</div>
                <div>TP TARGET & PKT TIME</div>
                <div>STATUS</div>
                <div style="text-align:center;">KILL</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for tr in trades_list:
        t_id = tr.get("trade_id", "")
        t_sym = tr.get("symbol", "BTCUSDT")
        t_tf = tr.get("timeframe", "1H")
        t_dir = tr.get("direction", "LONG")
        t_entry = float(tr.get("entry_price", 0.0))
        t_sl = float(tr.get("stop_loss", 0.0))
        t_tp1 = float(tr.get("tp1", 0.0))
        t_tp2 = float(tr.get("tp2", 0.0))
        t_tp3 = float(tr.get("tp3", 0.0))
        eta1 = tr.get("eta_tp1", "~1h")
        eta2 = tr.get("eta_tp2", "~4h")
        eta3 = tr.get("eta_tp3", "~8h")
        sq_alert = tr.get("squeeze_alert", "")

        live_px = float(tickers.get(t_sym, {}).get("price", 0.0))
        if live_px <= 0:
            live_px = t_entry

        is_long = t_dir == "LONG"
        sl_hit = bool(tr.get("sl_hit", False))
        actual_sl_hit = bool(
            sl_hit or (t_sl > 0 and live_px > 0 and ((is_long and live_px <= t_sl) or ((not is_long) and live_px >= t_sl)))
        )
        tp1_hit = tr.get("tp1_hit", False)
        tp2_hit = tr.get("tp2_hit", False)
        tp3_hit = tr.get("tp3_hit", False)

        sl_pct = ((t_sl - t_entry) / max(t_entry, 1e-8)) * 100.0
        price_diff_pct = ((live_px - t_entry) / max(t_entry, 1e-8)) * 100.0
        diff_color = "#34d399" if (price_diff_pct >= 0 if is_long else price_diff_pct <= 0) else "#f87171"

        icon_char, icon_color = COIN_BADGES.get(t_sym, ("◈", "#38bdf8"))
        dir_color = "#34d399" if is_long else "#f87171"
        fill_class = "gz-progress-fill-green" if is_long else "gz-progress-fill-red"
        tf_badge_bg = "#2563eb" if t_tf == "1H" else "#7c3aed"

        def get_progress_val(tp_val: float, hit: bool) -> float:
            if hit or tp3_hit:
                return 100.0
            if actual_sl_hit:
                return 0.0
            if is_long:
                dist = max(tp_val - t_entry, 1e-8)
                progress = live_px - t_entry
            else:
                dist = max(t_entry - tp_val, 1e-8)
                progress = t_entry - live_px
            return float(min(100.0, max(0.0, (progress / dist) * 100.0)))

        p1_pct = get_progress_val(t_tp1, tp1_hit)
        p2_pct = get_progress_val(t_tp2, tp2_hit)
        p3_pct = get_progress_val(t_tp3, tp3_hit)

        with st.container():
            st.markdown('<div class="gz-row-container">', unsafe_allow_html=True)
            if sq_alert and not actual_sl_hit:
                st.markdown(
                    f"<div class='gz-blink-red' style='margin-bottom:10px;'><span class='gz-blink-dot'></span>{sq_alert}</div>",
                    unsafe_allow_html=True,
                )
            cols = st.columns([1.3, 1.3, 1.2, 3.2, 1.4, 1.3, 0.4])

            with cols[0]:
                st.markdown(
                    f"""
                    <span style="display:inline-block;width:24px;height:24px;line-height:24px;text-align:center;border-radius:50%;background:{icon_color};color:#000000;font-weight:900;margin-right:6px;font-size:13px;">{icon_char}</span>
                    <strong style="font-size:16px;color:#ffffff;">{t_sym.replace('USDT','')}/USDT</strong>
                    <span style="background:{tf_badge_bg};color:#ffffff;font-size:11px;font-weight:900;padding:2px 6px;border-radius:3px;margin-left:4px;">{t_tf}</span><br/>
                    <span style="color:{dir_color};font-size:14px;font-weight:900;margin-left:30px;">{t_dir}</span>
                    """,
                    unsafe_allow_html=True,
                )

            with cols[1]:
                st.markdown(
                    f"""
                    <div style='font-size:15px;font-weight:900;color:#ffffff;'>Live: {fmt_px(live_px)}</div>
                    <div style='font-size:13px;font-weight:800;color:#38bdf8;'>Entry: {fmt_px(t_entry)}</div>
                    <div style='font-size:13px;font-weight:900;color:{diff_color};'>({price_diff_pct:+.2f}%)</div>
                    """,
                    unsafe_allow_html=True,
                )

            with cols[2]:
                st.markdown(
                    f"<div style='font-size:15px;font-weight:800;color:#ffffff;padding-top:4px;'>{fmt_px(t_sl)}<br/>"
                    f"<span style='color:#f87171;font-size:13px;font-weight:800;'>({sl_pct:+.2f}%)</span></div>",
                    unsafe_allow_html=True,
                )

            with cols[3]:
                if actual_sl_hit:
                    st.markdown(
                        "<div style='font-size:13px;color:#f87171;font-weight:900;padding:12px 0;text-align:center;'>STOP-LOSS HIT — MONITORING FROZEN</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                        <div style="display:flex;justify-content:space-between;align-items:center;font-size:13px;color:#ffffff;margin-bottom:2px;font-weight:800;">
                            <span>TP1 Progress:</span><span style="color:#34d399;">{p1_pct:.0f}%</span>
                        </div>
                        <div class="gz-progress-track"><div class="{fill_class}" style="width:{p1_pct}%;"></div></div>
                        <div style="display:flex;justify-content:space-between;align-items:center;font-size:13px;color:#ffffff;margin-bottom:2px;font-weight:800;">
                            <span>TP2 Progress:</span><span style="color:#34d399;">{p2_pct:.0f}%</span>
                        </div>
                        <div class="gz-progress-track"><div class="{fill_class}" style="width:{p2_pct}%;"></div></div>
                        <div style="display:flex;justify-content:space-between;align-items:center;font-size:13px;color:#ffffff;margin-bottom:2px;font-weight:800;">
                            <span>TP3 Progress:</span><span style="color:#34d399;">{p3_pct:.0f}%</span>
                        </div>
                        <div class="gz-progress-track"><div class="{fill_class}" style="width:{p3_pct}%;"></div></div>
                        """,
                        unsafe_allow_html=True,
                    )

            with cols[4]:
                if actual_sl_hit:
                    st.markdown(
                        "<div style='font-size:13px;color:#f87171;font-weight:800;padding-top:14px;'>Halted at SL.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                        <div style="font-size:13px;line-height:1.7;color:#ffffff;font-weight:800;padding-top:2px;">
                            <div>TP1: <strong>{fmt_px(t_tp1)}</strong><br/><span style='color:#38bdf8;font-size:12px;'>🕒 {eta1}</span></div>
                            <div>TP2: <strong>{fmt_px(t_tp2)}</strong><br/><span style='color:#38bdf8;font-size:12px;'>🕒 {eta2}</span></div>
                            <div>TP3: <strong>{fmt_px(t_tp3)}</strong><br/><span style='color:#38bdf8;font-size:12px;'>🕒 {eta3}</span></div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with cols[5]:
                def status_badge(lbl: str, hit: bool, pct: float) -> str:
                    if actual_sl_hit:
                        return "<span class='gz-blink-red'><span class='gz-blink-dot'></span>SL HIT</span>"
                    if tp3_hit and lbl == "TP3":
                        return "<span style='color:#34d399;font-weight:900;font-size:13px;'>ALL TPs HIT</span>"
                    if hit or pct >= 100.0:
                        return f"<span style='color:#34d399;font-weight:900;font-size:13px;'>{lbl} HIT</span>"
                    return f"<span style='color:#38bdf8;font-weight:800;font-size:13px;'>{pct:.0f}% to {lbl}</span>"

                b1 = status_badge("TP1", tp1_hit, p1_pct)
                b2 = status_badge("TP2", tp2_hit, p2_pct)
                b3 = status_badge("TP3", tp3_hit, p3_pct)
                st.markdown(f"<div style='line-height:2.0;padding-top:4px;'>{b1}<br/>{b2}<br/>{b3}</div>", unsafe_allow_html=True)

            with cols[6]:
                st.write("")
                if st.button("✕", key=f"kill_{tab_prefix}_{t_id}", help=f"Kill {t_sym} [{t_tf}] trade"):
                    manager.kill_trade(t_id)
                    st.rerun()

            matched_tr = trade_reads_map.get(t_id) or trade_reads_map.get(f"{t_sym} [{t_tf}] {t_dir}")
            exp_title = (
                f"🦖 Dino Desk Check-In · {matched_tr.get('call','GOOD TO GO')}"
                if matched_tr
                else "🦖 Dino Desk Check-In (Click to Expand / Run Dino)"
            )
            with st.expander(exp_title, expanded=bool(matched_tr)):
                if matched_tr:
                    st.markdown(
                        f"<div style='color:#ffffff;font-weight:700;line-height:1.6;'>{matched_tr.get('paragraph','')}</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        "<div style='color:#cbd5e1;font-weight:700;'>No Dino check-in yet. One click updates all committed trades, active signals, and logs together.</div>",
                        unsafe_allow_html=True,
                    )
                if st.button("🦖 Run Dino (Updates Everything)", key=f"dino_tr_{tab_prefix}_{t_id}"):
                    _invoke_dino_all(snap, f"ALL-SYNC ({t_sym} [{t_tf}] {t_dir})")
                    st.rerun()

            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)


pkt_tz = timezone(timedelta(hours=5))
now_pkt = datetime.now(timezone.utc).astimezone(pkt_tz)

hdr_col1, hdr_col2, hdr_col3 = st.columns([3.2, 1.4, 1.4])
with hdr_col1:
    st.markdown("## 🦖 Godzilla")
    st.markdown(
        f"<div style='color:#ffffff;font-weight:800;'>🕒 Server Clock: <span style='color:#facc15;'>{now_pkt.strftime('%H:%M:%S')} PKT</span> · Perp Framework: <span style='color:#34d399;'>1H & 4H</span></div>",
        unsafe_allow_html=True,
    )

with hdr_col2:
    st.write("")
    scanner_active = st.toggle("🟢 LIVE AUTO-SCANNER: ON", value=True)

with hdr_col3:
    st.write("")
    auto_refresh = st.toggle("⚡ Real-Time Stream (1.5s)", value=True)

tab_student, tab_pro, tab_vault, tab_scalp = st.tabs([
    "🎯 Godzilla Prioritized Signal Terminal (1H · 4H)",
    "🔬 Godzilla Order Book & Audit Terminal",
    "💾 Persistent Backtest & Accuracy Vault (Turso)",
    "Scalp Signals (1M · 5M)",
])

with tab_student:
    ctrl_col1, ctrl_col2 = st.columns([2.4, 1.1])
    with ctrl_col1:
        selected_coin = st.radio(
            "Select Perpetual Asset to Scan",
            ASSETS,
            index=ASSETS.index(st.session_state.student_coin),
            horizontal=True,
        )
        st.session_state.student_coin = selected_coin

    with ctrl_col2:
        student_balance = st.number_input(
            "My Account Balance ($)",
            min_value=10.0,
            value=float(st.session_state.student_balance),
            step=10.0,
            format="%.2f",
        )
        st.session_state.student_balance = student_balance

    manager.update_config(
        active_symbol=st.session_state.student_coin,
        scanner_active=scanner_active,
        account_balance=25000.0,
        student_balance=st.session_state.student_balance,
        risk_pct=1.0,
        decay_lambda=0.35,
        imbalance_threshold=0.25,
        max_spread_phi=0.0008,
        garch_k=1.8,
        structural_zones=[],
    )

    @st.fragment(run_every=1.5 if auto_refresh else None)
    def render_godzilla_dashboard():
        coin = st.session_state.student_coin
        snap = manager.get_snapshot(coin)
        render_top_dino_banner(coin, snap)

        metrics = snap.get("metrics", {})
        tickers = snap.get("coin_tickers", {})
        tf_bias = snap.get("tf_bias", {})
        tf_rsi = snap.get("tf_rsi", {})
        prioritized_signals = snap.get("prioritized_signals", [])
        status_1h = snap.get("status_1h", "CALIBRATING...")
        status_4h = snap.get("status_4h", "CALIBRATING...")
        active_trades = snap.get("active_trades", [])
        audit_archive = snap.get("audit_archive", [])
        squeeze_state = metrics.get("squeeze_state", "NORMAL")
        squeeze_msg = metrics.get("squeeze_msg", "")
        momentum_msg = metrics.get("momentum_msg", "")
        has_sl_in_active = any(t.get("sl_hit") for t in active_trades)

        if squeeze_state != "NORMAL" or has_sl_in_active:
            alert_txt = squeeze_msg or "ACTIVE TRADE WARNING: STOP-LOSS OR SQUEEZE CONDITION DETECTED"
            st.markdown(
                f"<div class='gz-blink-red' style='width:100%;margin-bottom:10px;'><span class='gz-blink-dot'></span>{alert_txt}</div>",
                unsafe_allow_html=True,
            )

        if momentum_msg:
            st.markdown(
                f"<div style='color:#facc15;font-weight:800;margin-bottom:10px;'>⏳ {momentum_msg}</div>",
                unsafe_allow_html=True,
            )

        mid_price = float(metrics.get("mid_price", 0.0) or 0.0)
        if mid_price <= 0.0 and coin in tickers:
            mid_price = float(tickers[coin].get("price", 0.0))

        imbalance = float(metrics.get("imbalance_t", 0.0))
        garch_vol = float(metrics.get("garch_sigma", 0.0045))
        liq = get_coin_liq(coin, mid_price, snap.get("liq_stats", {}), garch_vol * 100.0)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric(f"{coin} Live Price", fmt_px(mid_price))
        m2.metric("1H / 4H / 1D Bias", f"{tf_bias.get('1H', '—')} / {tf_bias.get('4H', '—')} / {tf_bias.get('1D', '—')}")
        m3.metric("L2 Imbalance / Vol", f"{imbalance:+.3f} | {garch_vol*100:.2f}%")
        m4.metric("Stream Ticks", f"{snap.get('msg_count', 0):,}")

        st.markdown("---")

        st.subheader(f"🔥 {coin} Liquidation Clusters (Own Coin Levels)")
        l1, l2, l3 = st.columns(3)
        l1.metric(
            f"{coin} Long Liquidation Zone",
            fmt_px(liq.get("long_cluster", 0.0)),
            f"${liq.get('long_usd', 0.0):,.0f} Est. Pool" if liq.get("long_usd", 0.0) > 0 else f"{coin} Support Watch",
        )
        l2.metric(
            f"{coin} Short Liquidation Zone",
            fmt_px(liq.get("short_cluster", 0.0)),
            f"${liq.get('short_usd', 0.0):,.0f} Est. Pool" if liq.get("short_usd", 0.0) > 0 else f"{coin} Upside Watch",
        )
        l3.metric("RSI Momentum (1H / 4H)", f"1H: {tf_rsi.get('1H', 50.0):.1f} | 4H: {tf_rsi.get('4H', 50.0):.1f}")

        brief = _get_current_dino_brief(snap)
        if brief and brief.get("coin_summaries", {}).get(coin):
            st.markdown(
                f"<div style='color:#cbd5e1;font-weight:700;margin-top:6px;'>🦖 {coin} Check: {brief['coin_summaries'][coin]}</div>",
                unsafe_allow_html=True,
            )

        st.markdown("---")

        st.subheader(f"📡 Godzilla High-Accuracy Signal Queue — {coin}")
        if prioritized_signals:
            for idx, sig in enumerate(prioritized_signals):
                render_prioritized_signal_card(sig, mid_price, idx, snap)
        else:
            st.markdown(
                f"""
                <div class="gz-nosignal-box">
                    ⏸️ NO QUALIFYING SIGNAL RIGHT NOW — Framework filters are holding back trades.<br/><br/>
                    • 4H Status: {status_4h}<br/>
                    • 1H Status: {status_1h}
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("---")
        trades_1h = [t for t in active_trades if t.get("timeframe") == "1H"]
        trades_4h = [t for t in active_trades if t.get("timeframe") == "4H"]

        st.subheader(f"📊 Godzilla Active Cloud Trades ({len(active_trades)} / 10 Locked)")
        act_tab_all, act_tab_1h, act_tab_4h = st.tabs([
            f"📋 All Active Trades ({len(active_trades)})",
            f"⚡ Active 1H Trades ({len(trades_1h)})",
            f"🌊 Active 4H Trades ({len(trades_4h)})",
        ])

        with act_tab_all:
            render_active_trades_table(active_trades, tickers, "ALL", snap)

        with act_tab_1h:
            render_active_trades_table(trades_1h, tickers, "1H", snap)

        with act_tab_4h:
            render_active_trades_table(trades_4h, tickers, "4H", snap)

        st.markdown("---")
        st.subheader("🦖 Dino — Single-Run Partner Sync (Committed + Active Signals + Turso Memory)")

        dk1, dk2, dk3 = st.columns([2.0, 1.4, 1.3])
        with dk1:
            key_in = st.text_input(
                "OpenRouter API Key (or set in Secrets/Env)",
                value=st.session_state.dino_api_key,
                type="password",
                placeholder="sk-or-v1-...",
            )
            st.session_state.dino_api_key = key_in
        with dk2:
            model_in = st.text_input(
                "OpenRouter Model ID",
                value=st.session_state.dino_model,
                placeholder="openrouter/free",
            )
            st.session_state.dino_model = model_in
        with dk3:
            st.write("")
            if st.button("🦖 Run Dino Now (All-In-One)"):
                _invoke_dino_all(snap, f"FULL ALL-IN-ONE SYNC ({coin})")
                st.rerun()

        latest_brief = _get_current_dino_brief(snap)
        if latest_brief:
            with st.expander(f"🦖 Dino Latest Partner Note ({latest_brief.get('pkt_str','')})", expanded=True):
                st.markdown(
                    f"<div style='color:#ffffff;font-weight:700;line-height:1.6;'>{latest_brief.get('market_summary','')}</div>"
                    f"<div style='color:#facc15;font-weight:700;line-height:1.5;margin-top:6px;'>{latest_brief.get('reconciliation_note','')}</div>",
                    unsafe_allow_html=True,
                )
            with st.expander("📲 Bot-Ready Summary Payload"):
                st.code(latest_brief.get("bot_message", ""), language="text")
        else:
            st.markdown(
                "<div class='gz-dino-sleep'>💤 Dino is sleeping — one click on 'Run Dino Now' updates all active signals, committed trades, and memory together.</div>",
                unsafe_allow_html=True,
            )

        st.markdown("---")
        st.subheader(f"📚 Godzilla Automatic Signal Audit Logbook ({len(audit_archive)} Tracked Bot Signals)")
        st.markdown(
            f"<div style='color:#38bdf8;font-weight:700;margin-bottom:8px;'>Storage: <strong>{snap.get('db_status', 'LOCAL FILE ONLY')}</strong> · Every signal emitted by the framework is recorded, tracked for TP1/TP2/TP3/SL, and saved.</div>",
            unsafe_allow_html=True,
        )

        dl_col1, dl_col2 = st.columns(2)
        with dl_col1:
            st.download_button(
                "⬇️ Export Audit Logbook (CSV)",
                data=build_audit_csv(audit_archive),
                file_name="godzilla_audit_logbook.csv",
                mime="text/csv",
            )
        with dl_col2:
            st.download_button(
                "⬇️ Export Full Backtest + Audit + Dino JSON",
                data=json.dumps({
                    "audit_archive": audit_archive,
                    "backtest_snapshots": snap.get("backtest_snapshots", []),
                    "audit_reviews": snap.get("audit_reviews", []),
                    "dino_memory": snap.get("dino_memory", []),
                }, indent=2),
                file_name="godzilla_full_backup.json",
                mime="application/json",
            )

        audit_filter = st.radio(
            "Audit Timeframe Filter",
            ["All Time", "Last 24 Hours (1 Day)", "Last 7 Days (1 Week)", "Last 30 Days (1 Month)"],
            horizontal=True,
        )
        review_filter = st.radio(
            "Audit Review Status",
            ["All Signals", "Needs Review", "Reviewed"],
            horizontal=True,
        )

        filtered_audit = []
        now_ts = time.time()
        for arch in audit_archive:
            c_time = arch.get("created_at") or arch.get("committed_at") or now_ts
            diff = now_ts - c_time
            if audit_filter == "Last 24 Hours (1 Day)" and diff > 86400:
                continue
            if audit_filter == "Last 7 Days (1 Week)" and diff > 7 * 86400:
                continue
            if audit_filter == "Last 30 Days (1 Month)" and diff > 30 * 86400:
                continue
            filtered_audit.append(arch)
        filtered_audit = filter_audit_review_state(filtered_audit, review_filter)

        outcome_audit = [
            a for a in filtered_audit
            if a.get("audit_review_state") == "REVIEWED"
            or a.get("tp1_hit")
            or a.get("tp2_hit")
            or a.get("tp3_hit")
            or a.get("sl_hit")
        ]
        sl_count = sum(1 for a in outcome_audit if a.get("sl_hit"))
        tp_count = sum(1 for a in outcome_audit if a.get("tp1_hit") or a.get("tp2_hit") or a.get("tp3_hit"))
        open_count = sum(
            1
            for a in filtered_audit
            if not a.get("sl_hit")
            and not a.get("tp3_hit")
            and a.get("lifecycle_state") != "EXPIRED"
        )
        decided = tp_count + sl_count
        realized_acc = (tp_count / decided * 100.0) if decided > 0 else 0.0
        needs_review_count = len(filter_audit_review_state(filtered_audit, "Needs Review"))

        s1, s2, s3, s4, s5, s6 = st.columns(6)
        s1.metric("Total Signals Logged", f"{len(filtered_audit)}")
        s2.metric("TP Hits (TP1+)", f"{tp_count}")
        s3.metric("SL Hits", f"{sl_count}")
        s4.metric("Still Tracking", f"{open_count}")
        s5.metric("Needs Review", f"{needs_review_count}")
        s6.metric("Audited Accuracy", f"{realized_acc:.1f}%")

        with st.expander(f"📖 Full Automated Audit Logbook ({len(filtered_audit)} Signals)", expanded=True):
            if filtered_audit:
                for idx, arch in enumerate(filtered_audit):
                    created_ts = arch.get("created_at") or arch.get("committed_at") or time.time()
                    c_pkt = datetime.fromtimestamp(created_ts + 18000, tz=timezone.utc).strftime("%a %H:%M PKT").upper()
                    lifecycle_state = arch.get("lifecycle_state", "ACTIVE")
                    tp1_hit_ts = arch.get("tp1_hit_at")
                    closed_ts = arch.get("closed_at")
                    guardrail_state = arch.get("guardrail_state", "")
                    squeeze_alert = arch.get("squeeze_alert", "")
                    tp1_pkt = datetime.fromtimestamp(tp1_hit_ts + 18000, tz=timezone.utc).strftime("%a %H:%M PKT").upper() if tp1_hit_ts else "—"
                    closed_pkt = datetime.fromtimestamp(closed_ts + 18000, tz=timezone.utc).strftime("%a %H:%M PKT").upper() if closed_ts else "—"
                    d_col = "#34d399" if arch.get("direction") == "LONG" else "#f87171"
                    status_note = arch.get("status_note", "ACTIVE")
                    status_color = "#f87171" if "SL" in status_note or "KILLED" in status_note else "#34d399"
                    src_tag = arch.get("source_mode", "BOT_SIGNAL")
                    a_tag = arch.get("audit_tag", "PENDING_REVIEW")
                    a_note = arch.get("audit_note", "")
                    audit_review_state = arch.get(
                        "audit_review_state",
                        "UNREVIEWED" if a_tag == "PENDING_REVIEW" else "REVIEWED",
                    )
                    note_html = f" · Audit: <span style='color:#facc15;'>[{a_tag}] {a_note}</span>" if a_note or a_tag != "PENDING_REVIEW" else ""
                    st.markdown(
                        f"""
                        <div style='color:#ffffff;font-weight:700;'>
                        <strong>#{idx+1} | {arch.get('symbol')} <span style='color:#facc15;'>[{arch.get('timeframe')}]</span> <span style='color:{d_col};'>{arch.get('direction')}</span></strong>
                        — Outcome: <span style='color:{status_color};font-weight:900;'>{status_note}</span>
                        — Source: <span style='color:#38bdf8;'>{src_tag}</span>
                        — Review: <span style='color:#facc15;'>{audit_review_state}</span>
                        — Logged: <span style='color:#facc15;'>{c_pkt}</span>{note_html}<br/>
                        Lifecycle: <strong>{lifecycle_state}</strong> | TP1 hit: <strong>{tp1_pkt}</strong> | Closed: <strong>{closed_pkt}</strong><br/>
                        {f"<span style='color:#f87171;font-weight:900;'>⚠️ {guardrail_state}: {squeeze_alert}</span><br/>" if guardrail_state and squeeze_alert else ""}
                        Entry: <strong>{fmt_px(arch.get('entry_price', 0))}</strong> | SL: <strong style='color:#f87171;'>{fmt_px(arch.get('stop_loss', 0))}</strong> |
                        TP1: <strong style='color:#34d399;'>{fmt_px(arch.get('tp1', 0))}</strong> |
                        TP2: <strong style='color:#34d399;'>{fmt_px(arch.get('tp2', 0))}</strong> |
                        TP3: <strong style='color:#34d399;'>{fmt_px(arch.get('tp3', 0))}</strong>
                        </div>
                        <hr style='border-color:#1e3a5f;margin:8px 0;'/>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.markdown(
                    "<div style='color:#ffffff;font-weight:700;'>No signals logged in this window yet. As soon as a 1H or 4H signal qualifies, it will be recorded automatically.</div>",
                    unsafe_allow_html=True,
                )

    render_godzilla_dashboard()

with tab_pro:
    st.subheader("🔬 Godzilla Microstructure & Audit Terminal")
    p_col1, p_col2, p_col3, p_col4 = st.columns(4)
    with p_col1:
        pro_symbol = st.selectbox("Pro Perpetual Asset", ASSETS, index=0)
    with p_col2:
        decay_lambda = st.slider("Decay Lambda (λ)", 0.05, 1.0, 0.35, 0.05)
    with p_col3:
        imbalance_threshold = st.slider("Imbalance Threshold", 0.10, 0.80, 0.25, 0.05)
    with p_col4:
        garch_k = st.slider("GARCH Multiplier (k)", 1.0, 3.0, 1.8, 0.1)

    max_spread_phi = st.number_input("Max Spread Filter (φ)", value=0.0008, format="%.5f")

    manager.update_config(
        active_symbol=pro_symbol,
        scanner_active=scanner_active,
        account_balance=25000.0,
        student_balance=st.session_state.student_balance,
        risk_pct=1.0,
        decay_lambda=decay_lambda,
        imbalance_threshold=imbalance_threshold,
        max_spread_phi=max_spread_phi,
        garch_k=garch_k,
        structural_zones=[],
    )

    pro_snap = manager.get_snapshot(pro_symbol)
    pro_metrics = pro_snap.get("metrics", {})

    pm1, pm2, pm3, pm4 = st.columns(4)
    pm1.metric("Mid Price", fmt_px(pro_metrics.get("mid_price", 0.0)))
    pm2.metric("Spread (φ)", f"{pro_metrics.get('phi_t', 0.0):.6f}")
    pm3.metric("Weighted Imbalance", f"{pro_metrics.get('imbalance_t', 0.0):+.4f}")
    pm4.metric("Connection Status", str(pro_snap.get("status", "ACTIVE")))

    ob_col1, ob_col2 = st.columns(2)
    with ob_col1:
        st.markdown("**Top Bids (Price, Size)**")
        st.dataframe(pro_metrics.get("raw_bids", [])[:15], width="stretch")
    with ob_col2:
        st.markdown("**Top Asks (Price, Size)**")
        st.dataframe(pro_metrics.get("raw_asks", [])[:15], width="stretch")

with tab_scalp:
    @st.fragment(run_every=1.5 if auto_refresh else None)
    def render_scalp_signals():
        coin = st.session_state.student_coin
        scalp_data = manager.get_scalp_signals(coin)

        scalp_col_1m, scalp_col_5m = st.columns(2)
        for column, tf, title in (
            (scalp_col_1m, "1m", "1M Scalp Signal"),
            (scalp_col_5m, "5m", "5M Scalp Signal"),
        ):
            signal = scalp_data.get(tf)
            with column:
                if signal is None:
                    st.markdown(
                        "<div style='border:1px solid #1e3a5f;border-radius:10px;"
                        "padding:18px;background:#070e16;color:#94a3b8;font-weight:800;'>"
                        "Scanning 1M / 5M order flow — awaiting confirmed setup"
                        "</div>",
                        unsafe_allow_html=True,
                    )
                    continue

                direction = str(signal.get("direction", ""))
                direction_color = "#34d399" if direction == "LONG" else "#f87171"
                status = str(signal.get("status", "ACTIVE"))
                status_color = "#34d399" if status not in ("STOPPED OUT", "TP1/TP2 SECURED") else "#f87171"
                timestamp = float(signal.get("timestamp", 0.0))
                pkt_time = datetime.fromtimestamp(timestamp + 18000, tz=timezone.utc).strftime(
                    "%a %H:%M:%S PKT"
                ).upper() if timestamp > 0 else "—"

                tp1_hit = bool(signal.get("tp1_hit", False))
                tp2_hit = bool(signal.get("tp2_hit", False))
                tp3_hit = bool(signal.get("tp3_hit", False))
                tp1_text = f"{'✅ ' if tp1_hit else ''}{fmt_px(signal.get('tp1', 0.0))}"
                tp2_text = f"{'✅ ' if tp2_hit else ''}{fmt_px(signal.get('tp2', 0.0))}"
                tp3_text = f"{'✅ ' if tp3_hit else ''}{fmt_px(signal.get('tp3', 0.0))}"

                st.markdown(
                    "<div style='border:1px solid #1e3a5f;border-radius:10px;"
                    "padding:14px;background:#070e16;'>"
                    f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                    f"<strong style='color:#ffffff;font-size:16px;'>{title}</strong>"
                    f"<span style='color:{direction_color};border:1px solid {direction_color};"
                    f"border-radius:999px;padding:4px 8px;font-size:11px;font-weight:900;'>{direction}</span>"
                    f"</div>"
                    f"<div style='margin-top:8px;color:{status_color};font-weight:900;'>{status}</div>"
                    f"<div style='color:#94a3b8;margin:4px 0 10px 0;font-size:12px;'>{pkt_time}</div>"
                    f"<div style='color:#ffffff;font-weight:800;'>Entry: {fmt_px(signal.get('entry', 0.0))}</div>"
                    f"<div style='color:#f87171;font-weight:800;'>SL: {fmt_px(signal.get('sl', 0.0))}</div>"
                    f"<div style='color:#34d399;font-weight:800;'>TP1: {tp1_text}</div>"
                    f"<div style='color:#34d399;font-weight:800;'>TP2: {tp2_text}</div>"
                    f"<div style='color:#34d399;font-weight:800;'>TP3: {tp3_text}</div>"
                    "</div>",
                    unsafe_allow_html=True,
                )

        st.markdown("---")
        closed = scalp_data.get("recent_closed", [])
        if closed:
            rows = []
            for record in reversed(closed):
                timestamp = float(record.get("timestamp", record.get("closed_at", 0.0)))
                time_text = datetime.fromtimestamp(timestamp + 18000, tz=timezone.utc).strftime(
                    "%Y-%m-%d %H:%M PKT"
                ).upper() if timestamp > 0 else "—"
                rows.append({
                    "Time": time_text,
                    "TF": str(record.get("tf", "—")).upper(),
                    "Side": str(record.get("direction", "—")),
                    "Entry": fmt_px(record.get("entry", 0.0)),
                    "SL": fmt_px(record.get("sl", 0.0)),
                    "TP1": fmt_px(record.get("tp1", 0.0)),
                    "TP2": fmt_px(record.get("tp2", 0.0)),
                    "TP3": fmt_px(record.get("tp3", 0.0)),
                    "Outcome": str(record.get("outcome", record.get("status", "—"))),
                })
            st.dataframe(rows, hide_index=True, width="stretch")
        else:
            st.markdown(
                "<div style='color:#94a3b8;font-weight:700;'>No closed 1M / 5M test signals yet.</div>",
                unsafe_allow_html=True,
            )

    render_scalp_signals()

with tab_vault:
    st.subheader("💾 Persistent Backtest & Accuracy Audit Vault (Turso + Local Backup)")
    v_snap = manager.get_snapshot(st.session_state.student_coin)
    st.markdown(
        f"<div style='color:#34d399;font-weight:800;margin-bottom:12px;'>Database Connection Status: {v_snap.get('db_status', 'LOCAL FILE ONLY')}</div>",
        unsafe_allow_html=True,
    )

    v_col1, v_col2 = st.columns(2)
    with v_col1:
        st.markdown("### 📊 Save Perpetual Backtest Results")
        bt_title = st.text_input("Backtest Label", value="Perp Backtest Snapshot")
        bt_text = st.text_area(
            "Paste Perpetual Backtest Results & Parameters",
            height=180,
            placeholder="Paste return %, max drawdown, win rate, fees/funding, coin scope, and caveats...",
        )
        if st.button("💾 Save Backtest to Turso & App"):
            if bt_text.strip():
                manager.save_backtest_snapshot(bt_title, bt_text)
                st.success("Backtest snapshot saved permanently to Turso and local backup.")
                st.rerun()

    with v_col2:
        st.markdown("### 🔍 Log Framework Inaccuracy / Missing Point")
        rev_tag = st.selectbox(
            "Framework Audit Category",
            [
                "FRAMEWORK_WORKING_NORMAL_LOSS",
                "FRAMEWORK_MISSING_FILTER",
                "WARNING_FALSE_NOISE",
                "WARNING_MISSED_MOVE",
                "CHOP_OR_SQUEEZE_TRAP",
            ],
        )
        rev_note = st.text_input(
            "What Was Wrong or Missing in Framework / Warning?",
            placeholder="e.g., Normal SL in trend vs warning triggered too early or filter missed chop",
        )
        rev_payload = st.text_area(
            "Paste Audit Log / Trade Details for Future Framework Update",
            height=135,
            placeholder="Paste trade IDs, prices, timestamps, or notes to update framework from logs...",
        )
        if st.button("💾 Save Audit Review to Turso & App"):
            if rev_note.strip() or rev_payload.strip():
                manager.save_audit_review(rev_tag, rev_note, rev_payload)
                st.success("Audit review saved permanently to Turso and local backup.")
                st.rerun()

    st.markdown("---")
    st.markdown("### 🏷️ Tag Logged Signals by Framework Behavior")
    all_audits = v_snap.get("audit_archive", [])
    audit_by_id = {
        str(a["trade_id"]): a
        for a in all_audits
        if a.get("trade_id") is not None
    }
    if audit_by_id:
        chosen_trade_id = st.selectbox(
            "Select Logged Signal to Audit",
            list(audit_by_id),
            format_func=lambda trade_id: (
                f"{audit_by_id[trade_id].get('symbol')} "
                f"[{audit_by_id[trade_id].get('timeframe')}] "
                f"{audit_by_id[trade_id].get('direction')} @ "
                f"{audit_by_id[trade_id].get('entry_price')} · "
                f"{audit_by_id[trade_id].get('lifecycle_state', 'ACTIVE')} · "
                f"{audit_by_id[trade_id].get('audit_review_state', 'UNREVIEWED')}"
            ),
        )
        t_col1, t_col2 = st.columns([1.2, 2.5])
        with t_col1:
            sig_tag = st.selectbox("Signal Audit Tag", AUDIT_SIGNAL_TAGS)
        with t_col2:
            sig_note = st.text_input(
                "Audit Note for This Signal",
                placeholder="Was this a normal loss/win within framework or a genuine framework/warning gap?",
            )
        if st.button("✅ Save Tag to Signal Record"):
            if manager.tag_audit_record(chosen_trade_id, sig_tag, sig_note):
                st.success("Signal audit tag saved to Turso.")
                st.rerun()
            else:
                st.error("Signal audit record was not found; no changes were saved.")

    st.markdown("---")
    st.markdown("### 🦖 Saved Dino Partner Summaries & Memory History")
    dino_hist = v_snap.get("dino_memory", [])
    if dino_hist:
        for d_item in dino_hist[:15]:
            with st.expander(f"{d_item.get('pkt_str','')} · {d_item.get('symbol','')} · {d_item.get('mode_label','')}", expanded=False):
                st.markdown(
                    f"<div style='color:#ffffff;font-weight:700;'>{d_item.get('market_summary','')}</div>"
                    f"<div style='color:#38bdf8;font-weight:700;margin-top:6px;'>Roadmap: {d_item.get('reconciliation_note','')}</div>"
                    f"<div style='color:#facc15;font-weight:700;margin-top:6px;'>Memory Note: {d_item.get('self_improvement_note','')}</div>",
                    unsafe_allow_html=True,
                )
    else:
        st.markdown("<div style='color:#ffffff;font-weight:700;'>No Dino summaries saved yet.</div>", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📋 Copy-Paste Ready Stored Data (For Future Framework Updates)")
    combined_export = json.dumps({
        "db_status": v_snap.get("db_status", ""),
        "backtest_snapshots": v_snap.get("backtest_snapshots", []),
        "audit_reviews": v_snap.get("audit_reviews", []),
        "dino_memory": dino_hist[:20],
        "recent_audit_archive": all_audits[:50],
    }, indent=2)
    st.code(combined_export, language="json")
