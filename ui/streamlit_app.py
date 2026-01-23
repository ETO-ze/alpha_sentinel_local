from __future__ import annotations

import os
import time
from io import StringIO
from typing import Any, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

# -------------------------
# Config
# -------------------------
API_BASE = (os.environ.get("API_BASE_URL") or os.environ.get("API_BASE") or "http://localhost:8000").rstrip("/")
BINANCE_SPOT_BASE = os.environ.get("BINANCE_SPOT_BASE", "https://api.binance.com").rstrip("/")
BINANCE_FUT_BASE = os.environ.get("BINANCE_FUT_BASE", "https://fapi.binance.com").rstrip("/")

APP_VERSION = "v1.0.0.6"


def now_ms() -> int:
    return int(time.time() * 1000)


def _req(method: str, path: str, **kwargs) -> Any:
    url = f"{API_BASE}{path}"
    r = requests.request(method, url, timeout=10, **kwargs)
    r.raise_for_status()
    return r.json()


def get_json(path: str) -> Any:
    return _req("GET", path)


def post_json(path: str, payload: dict | None = None) -> Any:
    return _req("POST", path, json=payload or {})


@st.cache_data(ttl=15)
def fetch_binance_klines(market: str, symbol: str, interval: str, limit: int = 300) -> pd.DataFrame:
    """
    仅在需要刷新 Binance K线时才会调用：
    - 用户点击“加载 Binance K线”
    - 或开启“Binance 自动更新”且到达间隔
    """
    symbol = symbol.upper().strip()
    if market == "spot":
        url = f"{BINANCE_SPOT_BASE}/api/v3/klines"
    else:
        url = f"{BINANCE_FUT_BASE}/fapi/v1/klines"

    r = requests.get(url, params={"symbol": symbol, "interval": interval, "limit": int(limit)}, timeout=10)
    r.raise_for_status()
    data = r.json()

    df = pd.DataFrame(
        data,
        columns=[
            "open_time",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "close_time",
            "quote_asset_volume",
            "num_trades",
            "taker_buy_base",
            "taker_buy_quote",
            "ignore",
        ],
    )
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
    for c in ["open", "high", "low", "close", "volume", "quote_asset_volume"]:
        df[c] = df[c].astype(float)
    return df


# -------------------------
# Control-plane: Push & Translate
# -------------------------
def fetch_push_status() -> dict[str, Any]:
    data = get_json("/control/status")
    if not isinstance(data, dict) or not data.get("ok"):
        raise RuntimeError((data or {}).get("error") or "control_status_failed")
    push = data.get("push") or {}
    if not isinstance(push, dict):
        raise RuntimeError("invalid_push_payload")
    return push


def fetch_translate_status(ensure_ready: bool = False) -> dict[str, Any]:
    data = get_json(f"/control/translate/status?ensure_ready={'true' if ensure_ready else 'false'}")
    if not isinstance(data, dict) or not data.get("ok"):
        raise RuntimeError((data or {}).get("error") or "translate_status_failed")
    t = data.get("translate") or {}
    if not isinstance(t, dict):
        raise RuntimeError("invalid_translate_payload")
    return t


def render_push_controls_cn() -> None:
    st.sidebar.subheader("推送控制")
    st.sidebar.caption(f"API: {API_BASE}")

    try:
        push = fetch_push_status()
    except Exception as e:
        st.sidebar.error(f"控制接口不可用：{e}")
        return

    effective_enabled = bool(push.get("enabled"))
    runtime_override = push.get("runtime_override", None)
    muted_until = int(push.get("muted_until_ms") or 0)

    remaining_sec = 0
    if muted_until > 0:
        remaining_sec = max(0, int((muted_until - now_ms()) / 1000))

    with st.sidebar.expander("状态详情", expanded=False):
        st.write(
            {
                "当前是否推送": effective_enabled,
                "运行时覆盖": runtime_override,
                "静音剩余秒": remaining_sec,
            }
        )

    desired = bool(runtime_override) if runtime_override is not None else effective_enabled
    st.session_state.setdefault("push_desired", desired)

    st.sidebar.checkbox("启用推送（运行时）", key="push_desired")
    desired_ui = bool(st.session_state["push_desired"])

    if desired_ui != desired:
        try:
            post_json("/control/push", {"enabled": desired_ui})
            st.sidebar.success("推送状态已更新")
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"更新失败：{e}")
            st.session_state["push_desired"] = desired

    c1, c2 = st.sidebar.columns(2)
    if c1.button("静音10分钟"):
        try:
            post_json("/control/mute", {"seconds": 600})
            st.sidebar.success("已静音10分钟")
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"静音失败：{e}")

    if c2.button("解除静音"):
        try:
            post_json("/control/unmute", {})
            st.sidebar.success("已解除静音")
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"解除失败：{e}")

    seconds = st.sidebar.number_input(
        "自定义静音秒数",
        min_value=0,
        max_value=86400,
        value=0,
        step=30,
        help="0 表示清除静音窗口",
    )
    if st.sidebar.button("应用静音秒数"):
        try:
            post_json("/control/mute", {"seconds": int(seconds)})
            st.sidebar.success("静音已更新")
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"应用失败：{e}")


def render_translate_controls_cn() -> None:
    st.sidebar.subheader("公告中文化（离线翻译）")

    try:
        t = fetch_translate_status(ensure_ready=False)
    except Exception as e:
        st.sidebar.error(f"翻译状态不可用：{e}")
        return

    runtime_override = t.get("runtime_override", None)
    effective_enabled = bool(t.get("effective_enabled"))
    ready = bool(t.get("ready"))

    with st.sidebar.expander("状态详情", expanded=False):
        st.write(
            {
                "翻译是否启用": effective_enabled,
                "运行时覆盖": runtime_override,
                "模型是否就绪": ready,
            }
        )

    modes = ["跟随环境变量", "强制开启", "强制关闭"]
    current_mode = "跟随环境变量" if runtime_override is None else ("强制开启" if bool(runtime_override) else "强制关闭")
    st.session_state.setdefault("translate_mode", current_mode)

    mode = st.sidebar.selectbox("翻译开关（运行时）", modes, index=modes.index(current_mode), key="translate_mode")
    desired_override: Optional[bool]
    if mode == "跟随环境变量":
        desired_override = None
    elif mode == "强制开启":
        desired_override = True
    else:
        desired_override = False

    if desired_override != runtime_override:
        try:
            post_json("/control/translate", {"enabled": desired_override})
            st.sidebar.success("翻译开关已更新")
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"更新失败：{e}")

    if st.sidebar.button("翻译自检（加载模型）"):
        try:
            t2 = fetch_translate_status(ensure_ready=True)
            if bool(t2.get("ready")):
                st.sidebar.success("模型加载成功，翻译可用")
            else:
                st.sidebar.warning(f"模型未就绪：{t2.get('last_error') or 'unknown_error'}")
        except Exception as e:
            st.sidebar.error(f"自检失败：{e}")


# -------------------------
# Views
# -------------------------
def render_sources_status() -> None:
    st.subheader("Sources 状态")
    try:
        ss = get_json("/control/sources/status")
    except Exception as e:
        st.error(f"无法读取 /control/sources/status：{e}")
        return

    sources = (ss or {}).get("sources") or {}
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("#### TokenList")
        st.json(sources.get("tokenlist") or {})

    with c2:
        st.markdown("#### BSC (Onchain)")
        st.json(sources.get("bsc") or {})

    bsc = sources.get("bsc") or {}
    if isinstance(bsc, dict) and (bsc.get("enabled") is False):
        st.info("当前 Onchain enabled=false（跳过链上扫描时属于预期）。")


def render_internal_15s_klines(state: dict[str, Any]) -> None:
    st.subheader("内部15秒K线（来自 /history）")

    symbols = state.get("symbols", []) or []
    meta_map: dict[str, Any] = state.get("meta") or {}

    def display_label(sym: str) -> str:
        m = meta_map.get(sym) or {}
        ts = str(m.get("token_symbol") or "").strip()
        tn = str(m.get("token_name") or "").strip()
        if ts and tn and tn.lower() != ts.lower():
            return f"{ts}（{tn}） {sym}"
        if ts:
            return f"{ts} {sym}"
        return sym

    if not symbols:
        st.info("尚未加载到交易对（/state.symbols 为空）")
        return

    sel = st.selectbox("选择交易对", options=symbols, index=0, format_func=display_label)

    limit = st.slider("抽样条数（限量）", 60, 2000, 480, 60)
    recent_only = st.checkbox("仅展示最近窗口", value=True)
    recent_minutes = st.slider("最近窗口（分钟）", 10, 720, 180, 10, disabled=not recent_only)

    try:
        hist = (get_json(f"/history/{sel}?limit={int(limit)}") or {}).get("klines_15s", [])
    except Exception as e:
        st.error(f"无法读取 /history/{sel}：{e}")
        return

    if not hist:
        st.warning("暂无历史数据，请等待 1-2 分钟采集")
        return

    hdf = pd.DataFrame(hist).sort_values("open_time_ms")
    hdf["t"] = pd.to_datetime(hdf["open_time_ms"], unit="ms")

    if len(hdf) >= 3:
        step_ms = hdf["open_time_ms"].diff().dropna()
        med_step = float(step_ms.median()) if len(step_ms) else 0.0
        st.caption(f"采样步长（中）：{med_step/1000:.1f}s | 最新点：{hdf['t'].iloc[-1]}")

    if recent_only:
        cutoff = pd.Timestamp.now(tz=None) - pd.Timedelta(minutes=int(recent_minutes))
        hdf = hdf[hdf["t"] >= cutoff]

    if hdf.empty:
        st.warning("筛选后无数据，请扩大窗口或关闭“仅展示最近窗口”。")
        return

    y = hdf["close"].astype(float)
    abs_med = float(y.abs().median()) if len(y) else 1.0
    if abs_med < 0.001:
        y_tick = ".10f"
    elif abs_med < 1:
        y_tick = ".6f"
    else:
        y_tick = ".2f"

    required = {"open", "high", "low", "close"}
    if required.issubset(set(hdf.columns)):
        fig = go.Figure(
            data=[
                go.Candlestick(
                    x=hdf["t"],
                    open=hdf["open"],
                    high=hdf["high"],
                    low=hdf["low"],
                    close=hdf["close"],
                )
            ]
        )
        fig.update_layout(height=520, margin=dict(l=10, r=10, t=30, b=10), title=f"{display_label(sel)} 15s Candlestick")
        fig.update_yaxes(tickformat=y_tick)
        st.plotly_chart(fig, use_container_width=True)
    else:
        fig = px.line(hdf, x="t", y="close", title=f"{display_label(sel)} 收盘价（15s）")
        fig.update_layout(height=420, margin=dict(l=10, r=10, t=30, b=10))
        fig.update_yaxes(tickformat=y_tick)
        st.plotly_chart(fig, use_container_width=True)


def _session_df_set(key: str, df: pd.DataFrame) -> None:
    st.session_state[key] = df.to_json(orient="split", date_format="iso")



def _session_df_get(key: str) -> Optional[pd.DataFrame]:
    raw = st.session_state.get(key)
    if not raw:
        return None
    try:
        df = pd.read_json(StringIO(raw), orient="split")
        if "open_time" in df.columns:
            df["open_time"] = pd.to_datetime(df["open_time"])
        return df
    except Exception:
        return None



def render_binance_klines() -> None:
    st.subheader("Binance K线（外部行情源）")
    st.caption("Binance 蜡烛图已做缓存；可选启用“Binance 自动更新”（仅到达间隔才会拉 Binance）。")

    # 不要在创建同 key widget 后再手动修改 session_state[KEY]
    st.session_state.setdefault("bin_market", "spot")
    st.session_state.setdefault("bin_symbol", "BTCUSDT")
    st.session_state.setdefault("bin_interval", "1h")
    st.session_state.setdefault("bin_limit", 300)

    st.session_state.setdefault("bin_auto_update", False)
    st.session_state.setdefault("bin_auto_interval_sec", 30)

    c1, c2, c3, c4 = st.columns([1, 2, 1, 1])
    with c1:
        st.selectbox("Market", ["spot", "futures"], key="bin_market")
    with c2:
        st.text_input("Symbol", key="bin_symbol")
    with c3:
        st.selectbox("Interval", ["1m", "5m", "15m", "1h", "4h", "1d"], key="bin_interval")
    with c4:
        st.slider("Limit", 50, 1000, 300, 50, key="bin_limit")

    market = str(st.session_state.get("bin_market") or "spot")
    symbol = str(st.session_state.get("bin_symbol") or "BTCUSDT").upper().strip()
    interval = str(st.session_state.get("bin_interval") or "1h")
    limit = int(st.session_state.get("bin_limit") or 300)

    a1, a2 = st.columns([1, 2])
    with a1:
        st.checkbox("Binance 自动更新", key="bin_auto_update")
    with a2:
        st.number_input("更新间隔（秒）", min_value=5, max_value=3600, value=int(st.session_state["bin_auto_interval_sec"]), step=5, key="bin_auto_interval_sec")

    b1, b2, b3 = st.columns([1, 1, 2])
    if b1.button("加载 Binance K线"):
        try:
            df = fetch_binance_klines(market=market, symbol=symbol, interval=interval, limit=limit)
            _session_df_set("binance_last_df", df)
            st.session_state["binance_last_params"] = {"market": market, "symbol": symbol, "interval": interval, "limit": limit}
            st.session_state["binance_last_fetch_ms"] = now_ms()
            st.success("已加载（已缓存）")
        except Exception as e:
            st.error(f"获取失败：{e}")

    if b2.button("清除图表缓存"):
        st.session_state.pop("binance_last_df", None)
        st.session_state.pop("binance_last_params", None)
        st.session_state.pop("binance_last_fetch_ms", None)
        st.info("已清除")

    with b3:
        last_params = st.session_state.get("binance_last_params")
        if last_params:
            st.caption(f"当前显示：{last_params.get('symbol')} ({last_params.get('market')}) {last_params.get('interval')} | limit={last_params.get('limit')}")

    # 自动更新：只在“已加载过一次”且达到间隔时触发（避免刷屏请求）
    if bool(st.session_state.get("bin_auto_update")):
        last_params = st.session_state.get("binance_last_params")
        last_fetch = int(st.session_state.get("binance_last_fetch_ms") or 0)
        interval_sec = int(st.session_state.get("bin_auto_interval_sec") or 30)
        due = (now_ms() - last_fetch) >= interval_sec * 1000

        if last_params and due:
            try:
                df = fetch_binance_klines(
                    market=str(last_params.get("market") or market),
                    symbol=str(last_params.get("symbol") or symbol),
                    interval=str(last_params.get("interval") or interval),
                    limit=int(last_params.get("limit") or limit),
                )
                _session_df_set("binance_last_df", df)
                st.session_state["binance_last_fetch_ms"] = now_ms()
                st.toast("Binance K线已自动更新", icon=None)
            except Exception as e:
                st.warning(f"自动更新失败：{e}")

    df_show = _session_df_get("binance_last_df")
    if df_show is None:
        st.info("请点击“加载 Binance K线”")
        return

    fig = go.Figure(
        data=[
            go.Candlestick(
                x=df_show["open_time"],
                open=df_show["open"],
                high=df_show["high"],
                low=df_show["low"],
                close=df_show["close"],
            )
        ]
    )
    fig.update_layout(height=520, margin=dict(l=10, r=10, t=30, b=10), title="Binance Candlestick")
    st.plotly_chart(fig, use_container_width=True)

    fig2 = px.bar(df_show, x="open_time", y="quote_asset_volume", title="成交额（Quote Asset Volume）")
    fig2.update_layout(height=260, margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig2, use_container_width=True)

    with st.expander("K线数据（尾部 30 行）", expanded=False):
        st.dataframe(df_show.tail(30), use_container_width=True)


# -------------------------
# App
# -------------------------
st.set_page_config(page_title="Alpha Sentinel", layout="wide")
st.title(f"Alpha Sentinel — 币安 Alpha/Web3 监控面板 {APP_VERSION}")

render_push_controls_cn()
render_translate_controls_cn()

st.sidebar.subheader("刷新设置")
auto_refresh = st.sidebar.checkbox("自动刷新", value=True, help="用于监控面板；Binance 自动更新仅到达间隔才会请求。")
refresh = st.sidebar.number_input("刷新间隔（秒）", min_value=1, max_value=30, value=3, step=1)

# Main data
try:
    state = get_json("/state")
    alerts = (get_json("/alerts?limit=50") or {}).get("alerts", [])
except Exception as e:
    st.error(f"无法访问 API：{API_BASE}。错误：{e}")
    st.stop()

tab1, tab2, tab3 = st.tabs(["概览", "Sources", "K线"])

with tab1:
    meta_map: dict[str, Any] = state.get("meta") or {}
    rows = []
    for sym, s in (state.get("state") or {}).items():
        m = meta_map.get(sym) or {}
        rows.append(
            {
                "代币": m.get("token_symbol") or "",
                "名称": m.get("token_name") or "",
                "链": m.get("chain") or "",
                "合约": m.get("contract") or "",
                "交易对": sym,
                "最新价": s.get("last_price"),
                "24h涨跌%": s.get("price_change_percent_24h"),
                "24h成交额": s.get("quote_volume_24h"),
                "15s涨跌%": s.get("price_change_15s_pct"),
                "15s成交额": s.get("quote_volume_15s"),
                "15s主动买比": s.get("taker_buy_ratio_15s"),
                "15s量能Z": s.get("zscore_quote_vol_15s"),
                "更新时间(ms)": s.get("updated_at_ms"),
            }
        )
    df = pd.DataFrame(rows)
    if not df.empty and "24h成交额" in df.columns:
        df = df.sort_values(by=["24h成交额"], ascending=False)

    c1, c2 = st.columns([2, 1])
    with c1:
        st.subheader("交易对概览（按24小时成交额排序）")
        st.dataframe(df.head(80), use_container_width=True, height=560)

    with c2:
        st.subheader("最新告警")
        if alerts:
            for a in alerts[:12]:
                title = a.get("title", "")
                sym = a.get("symbol", "")
                msg = a.get("message") or ""
                lines = msg.splitlines()
                preview = lines[1] if len(lines) > 1 else (lines[0] if lines else "")
                st.markdown(f"**{title}**  \n`{sym}`  \n{preview}")
                ts_ms = a.get("ts_ms")
                if ts_ms:
                    st.caption(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(int(ts_ms) / 1000)))
                st.divider()
        else:
            st.info("暂无告警")

with tab2:
    render_sources_status()

with tab3:
    sub1, sub2 = st.tabs(["内部15s", "Binance"])
    with sub1:
        render_internal_15s_klines(state)
    with sub2:
        render_binance_klines()

if auto_refresh:
    time.sleep(int(refresh))
    st.rerun()
