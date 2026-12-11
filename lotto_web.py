import json
import os
import random
import time
from collections import Counter
from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(page_title="로또 번호 분석 & 추출기 Pro", page_icon="🎱", layout="wide", initial_sidebar_state="expanded")

DATA_FILE = "lotto_history.json"
PURCHASE_FILE = "my_purchases.json"
STATE_FILE = "lotto_web_state.json"
LEARN_FILE = "lotto_ai_learning.json"
OFFICIAL_URL = "https://www.dhlottery.co.kr/lt645/selectPstLt645Info.do"
MIRROR_URL = "https://smok95.github.io/lotto/results/all.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": "https://www.dhlottery.co.kr/lt645/result",
    "Accept": "application/json, text/javascript, */*; q=0.01",
}

PAGES = [
    "📊 대시보드",
    "🎲 AI 번호 추천",
    "🧠 AI 모의 학습",
    "📋 전체 통계 표",
    "📝 구매 & 복기",
]
CNT_OPTS = ["랜덤", "0", "1", "2", "3", "4", "5", "6"]
SUM_MODE_OPTS = ["6개 총합만 적용", "7개 총합만 적용", "6개+7개 모두 적용", "적용 안 함"]
ABSENT_FILTER_OPTS = ["제한 없음", "1개 이상 포함", "0개 (장기 미출현 제외)"]
EMPTY_SEC_OPTS = ["제한 없음", "멸구간 1개 이상 포함", "멸구간 없음 (전 구간 출현)"]
LEARN_MODE_OPTS = ["🤖 AI 자동 진단 기준 (기본)", "👤 내 추천 조건 따오기 (내 전략 검증)"]

DEFAULT_SETTINGS = {
    "opt_recent_n": 30, "opt_logic_type": "Hot+Cold 혼합", "opt_ai_base": "통산",
    "opt_ai_game_cnt": 2, "opt_inc_wave": False,
    "opt_ai_exc_cnt": 1, "opt_use_learning": True,
    "opt_hmc_split": "15 / 15 / 15 균등", "opt_hmc_mode": "자동 (가중치 혼합)",
    "opt_hmc_hot": "랜덤", "opt_hmc_mid": "2", "opt_hmc_cold": "랜덤",
    "opt_sec_1": "랜덤", "opt_sec_2": "랜덤", "opt_sec_3": "랜덤", "opt_sec_4": "랜덤",
    "opt_inc_nums": [], "opt_exc_nums": [],
    "opt_sum_mode": "6개 총합만 적용",
    "opt_sum_range": (100, 175), "opt_sum7_range": (125, 195),
    "opt_fsum_range": (60, 110), "opt_ac_range": (7, 10),
    "opt_odd_filter": "균형 (2:4~4:2)", "opt_carry_filter": "1~2개 포함",
    "opt_max_consec": 1, "opt_max_last_digit": 2,
    "opt_spec_ld_digits": [], "opt_spec_ld_max": 1,
    "opt_long_absent_filter": "제한 없음",
    "opt_empty_sec_filter": "제한 없음",
    "opt_spread_range": (15, 44),
    "opt_learn_mode": "🤖 AI 자동 진단 기준 (기본)",
    "opt_learn_use_fixed_exc": False,
    "opt_sim_n": 50,
}

st.markdown("""
<style>
.block-container { padding-top: 1.5rem; }

/* 최상단 고정 내비게이션 바 (불투명 배경 고정) */
div[data-testid="stVerticalBlock"] > div:has(div.sticky-nav-anchor) {
    position: sticky;
    top: 2.8rem;
    z-index: 999;
    background-color: #0E1117 !important;
    padding: 6px 0 8px 0;
    border-bottom: 1px solid rgba(128,128,128,0.32);
    box-shadow: 0 4px 10px rgba(0,0,0,0.35);
}
@media (prefers-color-scheme: light) {
    div[data-testid="stVerticalBlock"] > div:has(div.sticky-nav-anchor) {
        background-color: #FFFFFF !important;
        box-shadow: 0 4px 10px rgba(0,0,0,0.08);
    }
}

/* 모바일(768px 이하) 전용: 5개 탭 가로 1줄 강제 유지 + 콤팩트 사이즈 */
@media (max-width: 768px) {
    .block-container { padding-top: 1rem; padding-left: 0.7rem; padding-right: 0.7rem; }
    div[data-testid="stVerticalBlock"] > div:has(div.sticky-nav-anchor) {
        top: 2.6rem;
        padding: 4px 0 6px 0;
    }
    div[data-testid="stVerticalBlock"] > div:has(div.sticky-nav-anchor) div[data-testid="stHorizontalBlock"] {
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        gap: 4px !important;
    }
    div[data-testid="stVerticalBlock"] > div:has(div.sticky-nav-anchor) div[data-testid="column"],
    div[data-testid="stVerticalBlock"] > div:has(div.sticky-nav-anchor) div[data-testid="stColumn"] {
        min-width: 0 !important;
        flex: 1 1 0 !important;
        width: 20% !important;
    }
    div[data-testid="stVerticalBlock"] > div:has(div.sticky-nav-anchor) button {
        padding: 4px 2px !important;
        min-height: 38px !important;
        border-radius: 8px !important;
    }
    div[data-testid="stVerticalBlock"] > div:has(div.sticky-nav-anchor) button p {
        font-size: 10.5px !important;
        line-height: 1.15 !important;
        white-space: pre-wrap !important;
        word-break: keep-all !important;
    }
}

.ball { display:inline-flex; align-items:center; justify-content:center; width:36px; height:36px; border-radius:50%; color:#fff; font-weight:700; font-size:15px; margin:2px; box-shadow:0 2px 4px rgba(0,0,0,0.25); cursor:default; }
.ball-sm { width:28px; height:28px; font-size:12px; margin:2px; }
.ball-xs { width:25px; height:25px; font-size:11px; margin:1.5px; }
.ball-hit { border:3px solid #FACC15; box-shadow:0 0 8px rgba(250,204,21,0.9); transform:scale(1.06); }
.ball-miss { opacity:0.35; }
.plus-sign { display:inline-flex; align-items:center; font-weight:700; font-size:14px; margin:0 4px; color:#9CA3AF; }
.badge { display:inline-block; padding:2px 8px; border-radius:12px; font-size:12px; font-weight:600; background:rgba(148,163,184,0.2); margin:0 4px 3px 0; }
.sim-box { padding:16px; border-radius:12px; background:#1E293B; color:#F8FAFC; text-align:center; border:1px solid #334155; margin-bottom:10px; }
.pat-table { width:100%; border-collapse:collapse; font-size:13.5px; }
.pat-table th { padding:9px 8px; text-align:center; font-weight:700; background:rgba(148,163,184,0.16); border-bottom:2px solid rgba(148,163,184,0.35); }
.pat-table td { padding:8px 6px; text-align:center; border-bottom:1px solid rgba(148,163,184,0.18); }
.pat-table tr:hover { background:rgba(148,163,184,0.08); }
.num-normal { display:inline-block; min-width:24px; font-weight:600; margin:0 2px; }
.num-carry { display:inline-block; min-width:24px; padding:1px 5px; margin:0 2px; border-radius:6px; background:#10B981; color:#fff; font-weight:800; }
.carry-tag { display:inline-block; padding:2px 7px; border-radius:6px; background:rgba(16,185,129,0.2); color:#34D399; font-weight:700; }
.consec-tag { display:inline-block; padding:2px 7px; border-radius:6px; background:rgba(245,158,11,0.2); color:#FBBF24; font-weight:700; }
</style>
""", unsafe_allow_html=True)

def get_ball_color(n):
    return "#F59E0B" if n <= 10 else ("#3B82F6" if n <= 20 else ("#EF4444" if n <= 30 else ("#6B7280" if n <= 40 else "#10B981")))

def render_balls(nums, bonus=None, size="md", win_set=None, bonus_win=None, tooltips=None):
    cls = "ball ball-xs" if size == "xs" else ("ball ball-sm" if size == "sm" else "ball")
    parts = []
    for n in nums:
        extra = " ball-hit" if (win_set is not None and (n in win_set or n == bonus_win)) else (" ball-miss" if win_set is not None else "")
        tip_attr = f' title="{tooltips[n]}"' if (tooltips and n in tooltips) else ""
        parts.append(f'<span class="{cls}{extra}" style="background:{get_ball_color(n)};"{tip_attr}>{n}</span>')
    html = "".join(parts)
    if bonus is not None:
        html += f'<span class="plus-sign">+</span><span class="{cls}" style="background:{get_ball_color(bonus)}; border:2px solid #F8FAFC;">{bonus}</span>'
    return html

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f: return json.load(f)
        except Exception: return default
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)

def save_web_state():
    data = {k: (list(st.session_state.get(k, v)) if isinstance(v, tuple) else st.session_state.get(k, v)) for k, v in DEFAULT_SETTINGS.items()}
    for k in ("extracted_games", "sim_top6", "sim_total_runs"): data[k] = st.session_state.get(k)
    save_json(STATE_FILE, data)

def export_backup_json():
    settings = {k: (list(st.session_state.get(k, v)) if isinstance(v, tuple) else st.session_state.get(k, v)) for k, v in DEFAULT_SETTINGS.items()}
    payload = {
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "purchases": st.session_state.get("purchases", []),
        "ai_learning": st.session_state.get("ai_learning", None),
        "settings": settings,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)

def import_backup_json(raw_bytes):
    data = json.loads(raw_bytes.decode("utf-8"))
    if "purchases" in data and isinstance(data["purchases"], list):
        st.session_state.purchases = data["purchases"]
        save_json(PURCHASE_FILE, data["purchases"])
    if "ai_learning" in data:
        st.session_state.ai_learning = data["ai_learning"]
        if data["ai_learning"] is not None:
            save_json(LEARN_FILE, data["ai_learning"])
    if "settings" in data and isinstance(data["settings"], dict):
        for k, dv in DEFAULT_SETTINGS.items():
            if k in data["settings"]:
                val = data["settings"][k]
                if isinstance(dv, tuple) and isinstance(val, list):
                    val = tuple(val)
                st.session_state[k] = val
        save_web_state()

def init_session_state():
    if "state_initialized" in st.session_state: return
    saved = load_json(STATE_FILE, {})
    for k, dv in DEFAULT_SETTINGS.items():
        val = saved.get(k, dv)
        if isinstance(dv, tuple) and isinstance(val, list): val = tuple(val)
        if k in ("opt_hmc_hot", "opt_hmc_mid", "opt_hmc_cold", "opt_sec_1", "opt_sec_2", "opt_sec_3", "opt_sec_4"):
            val = str(val) if str(val) in CNT_OPTS else dv
        if k == "opt_hmc_mode" and val == "직접 비율 지정 (합계 6개)":
            val = "직접 비율 지정 (일부 랜덤 가능)"
        if k == "opt_sum_mode" and val not in SUM_MODE_OPTS: val = dv
        if k == "opt_long_absent_filter" and val not in ABSENT_FILTER_OPTS: val = dv
        if k == "opt_empty_sec_filter" and val not in EMPTY_SEC_OPTS: val = dv
        if k == "opt_learn_mode" and val not in LEARN_MODE_OPTS: val = dv
        st.session_state[k] = val
    st.session_state.extracted_games = saved.get("extracted_games", [])
    st.session_state.sim_top6 = saved.get("sim_top6", [])
    st.session_state.sim_total_runs = saved.get("sim_total_runs", 0)
    st.session_state.backtest_rows = None
    st.session_state.purchases = load_json(PURCHASE_FILE, [])
    st.session_state.ai_learning = load_json(LEARN_FILE, None)
    st.session_state.current_page = PAGES[0]
    st.session_state.from_rec_hint = ""
    st.session_state.auto_learn_running = False
    st.session_state.auto_learn_tries = 0
    st.session_state.auto_learn_last = None
    st.session_state.auto_learn_best = None
    st.session_state.state_initialized = True

def nav_to(page_name, hint=""):
    st.session_state.auto_learn_running = False
    st.session_state.current_page = page_name
    st.session_state.from_rec_hint = hint

def reset_basic_opts():
    for k in ("opt_recent_n", "opt_logic_type", "opt_ai_base", "opt_ai_game_cnt", "opt_inc_wave", "opt_ai_exc_cnt", "opt_use_learning"):
        st.session_state[k] = DEFAULT_SETTINGS[k]

def reset_hmc_opts():
    for k in ("opt_hmc_split", "opt_hmc_mode", "opt_hmc_hot", "opt_hmc_mid", "opt_hmc_cold"):
        st.session_state[k] = DEFAULT_SETTINGS[k]

def reset_sec_opts():
    for k in ("opt_sec_1", "opt_sec_2", "opt_sec_3", "opt_sec_4"):
        st.session_state[k] = "랜덤"

def reset_num_opts():
    st.session_state["opt_inc_nums"], st.session_state["opt_exc_nums"] = [], []

def reset_adv_opts():
    for k in ("opt_sum_mode", "opt_sum_range", "opt_sum7_range", "opt_fsum_range", "opt_ac_range", "opt_odd_filter", "opt_carry_filter", "opt_max_consec", "opt_max_last_digit", "opt_spec_ld_digits", "opt_spec_ld_max", "opt_long_absent_filter", "opt_empty_sec_filter", "opt_spread_range"):
        st.session_state[k] = DEFAULT_SETTINGS[k]
    reset_sec_opts()

def reset_all_opts():
    reset_basic_opts(); reset_hmc_opts(); reset_sec_opts(); reset_num_opts(); reset_adv_opts()
    st.session_state["opt_sim_n"] = DEFAULT_SETTINGS["opt_sim_n"]

def apply_recommended_opts(rec):
    st.session_state["opt_logic_type"] = rec["logic_type"]
    st.session_state["opt_sum_range"] = rec["sum_range"]
    if rec.get("sum7_range"):
        st.session_state["opt_sum7_range"] = rec["sum7_range"]
    st.session_state["opt_odd_filter"] = rec["odd_filter"]
    st.session_state["opt_carry_filter"] = rec["carry_filter"]
    st.session_state["opt_ac_range"], st.session_state["opt_max_consec"], st.session_state["opt_max_last_digit"] = (7, 10), 1, 2

def apply_wave_ranges(r6, r7):
    st.session_state["opt_sum_range"] = r6
    st.session_state["opt_sum7_range"] = r7
    st.session_state["opt_sum_mode"] = "6개+7개 모두 적용"

def toggle_exc_num(num):
    cur_inc = set(st.session_state.get("opt_inc_nums", []))
    cur_exc = list(st.session_state.get("opt_exc_nums", []))
    if num in cur_exc: cur_exc.remove(num)
    elif num not in cur_inc and len(cur_exc) < 10: cur_exc.append(num)
    st.session_state["opt_exc_nums"] = sorted(cur_exc)

def add_to_inc(nums):
    cur_inc = list(st.session_state.get("opt_inc_nums", []))
    cur_exc = list(st.session_state.get("opt_exc_nums", []))
    for n in nums:
        if n not in cur_inc and len(cur_inc) < 3:
            cur_inc.append(n)
            if n in cur_exc: cur_exc.remove(n)
    st.session_state["opt_inc_nums"] = sorted(cur_inc)
    st.session_state["opt_exc_nums"] = sorted(cur_exc)

def add_carry_to_exc(carry_nums):
    cur_inc, cur_exc = set(st.session_state.get("opt_inc_nums", [])), list(st.session_state.get("opt_exc_nums", []))
    for n in carry_nums:
        if n not in cur_inc and n not in cur_exc and len(cur_exc) < 10: cur_exc.append(n)
    st.session_state["opt_exc_nums"] = sorted(cur_exc)

def parse_hmc_state():
    if st.session_state.get("opt_hmc_mode") != "직접 비율 지정 (일부 랜덤 가능)":
        return None, True, "자동 (가중치 혼합)"
    vh = None if st.session_state.get("opt_hmc_hot", "랜덤") == "랜덤" else int(st.session_state["opt_hmc_hot"])
    vm = None if st.session_state.get("opt_hmc_mid", "2") == "랜덤" else int(st.session_state["opt_hmc_mid"])
    vc = None if st.session_state.get("opt_hmc_cold", "랜덤") == "랜덤" else int(st.session_state["opt_hmc_cold"])
    fsum = sum(v for v in (vh, vm, vc) if v is not None)
    rnames = [nm for nm, v in (("Hot", vh), ("중간", vm), ("Cold", vc)) if v is None]
    if fsum > 6 or (not rnames and fsum != 6):
        return None, False, f"H:M:C 합계 오류 ({fsum}개)"
    if len(rnames) == 3:
        return None, True, "전부 랜덤 (자동 혼합)"
    if not rnames:
        return (vh, vm, vc), True, f"고정 ({vh}:{vm}:{vc})"
    return (vh, vm, vc), True, f"고정 {fsum}개 + {6-fsum}개 {'·'.join(rnames)} 랜덤"

def parse_sec_state():
    vals = [None if st.session_state.get(f"opt_sec_{i}", "랜덤") == "랜덤" else int(st.session_state[f"opt_sec_{i}"]) for i in range(1, 5)]
    fixed_sum = sum(v for v in vals if v is not None)
    has_rand = any(v is None for v in vals)
    if fixed_sum > 6 or (not has_rand and fixed_sum != 6):
        return None, False, f"구간 합계 오류 ({fixed_sum}개)"
    if all(v is None for v in vals): return None, True, "전 구간 랜덤"
    if not has_rand: return tuple(vals), True, f"고정 ({':'.join(map(str, vals))})"
    return tuple(vals), True, f"고정 {fixed_sum}개 + 나머지 {6 - fixed_sum}개 랜덤"

def build_user_cfg_from_state(use_fixed_exc=False):
    hmc_ratio, hmc_ok, hmc_msg = parse_hmc_state()
    sec_ratio, sec_ok, sec_msg = parse_sec_state()
    return {
        "valid": hmc_ok and sec_ok,
        "hmc_msg": hmc_msg,
        "sec_msg": sec_msg,
        "logic_type": st.session_state.get("opt_logic_type", "Hot+Cold 혼합"),
        "inc_nums": list(st.session_state.get("opt_inc_nums", [])) if use_fixed_exc else [],
        "exc_nums": list(st.session_state.get("opt_exc_nums", [])) if use_fixed_exc else [],
        "sum_mode": st.session_state.get("opt_sum_mode", "6개 총합만 적용"),
        "sum_range": tuple(st.session_state.get("opt_sum_range", (100, 175))),
        "sum7_range": tuple(st.session_state.get("opt_sum7_range", (125, 195))),
        "fsum_range": tuple(st.session_state.get("opt_fsum_range", (60, 110))),
        "ac_range": tuple(st.session_state.get("opt_ac_range", (7, 10))),
        "spread_range": tuple(st.session_state.get("opt_spread_range", (15, 44))),
        "odd_filter": st.session_state.get("opt_odd_filter", "균형 (2:4~4:2)"),
        "carry_filter": st.session_state.get("opt_carry_filter", "1~2개 포함"),
        "max_consec": st.session_state.get("opt_max_consec", 1),
        "max_last_digit": st.session_state.get("opt_max_last_digit", 2),
        "spec_ld_digits": list(st.session_state.get("opt_spec_ld_digits", [])),
        "spec_ld_max": st.session_state.get("opt_spec_ld_max", 1),
        "long_absent_filter": st.session_state.get("opt_long_absent_filter", "제한 없음"),
        "empty_sec_filter": st.session_state.get("opt_empty_sec_filter", "제한 없음"),
        "hmc_ratio": hmc_ratio,
        "sec_ratio": sec_ratio,
    }

def parse_manual_numbers(text):
    nums = []
    for p in text.replace(",", " ").split():
        if p.strip().isdigit():
            v = int(p.strip())
            if 1 <= v <= 45 and v not in nums: nums.append(v)
    return sorted(nums)

def evaluate_rank(nums, win_nums, bonus_num):
    matched = sorted(list(set(nums) & set(win_nums)))
    m, b = len(matched), (bonus_num in nums)
    if m == 6: return 1, "🏆 1등 당첨!!", matched, b
    if m == 5 and b: return 2, "🥈 2등 당첨!!", matched, b
    if m == 5: return 3, "🥉 3등 당첨!", matched, b
    if m == 4: return 4, "🎉 4등 당첨!", matched, b
    if m == 3: return 5, "🎉 5등 당첨!", matched, b
    return 0, f"낙첨 ({m}개 일치)", matched, b

def fetch_latest_data(current_history):
    parsed, errors = None, []
    try:
        res = requests.get(OFFICIAL_URL, params={"srchLtEpsd": "all"}, headers=HEADERS, timeout=15)
        res.raise_for_status()
        items = res.json().get("data", {}).get("list")
        if items:
            parsed = {str(int(it["ltEpsd"])): {"numbers": sorted(int(it[f"tm{i}WnNo"]) for i in range(1, 7)), "bonus": int(it["bnsWnNo"])} for it in items}
    except Exception as e: errors.append(f"동행복권: {e}")
    if not parsed:
        try:
            res = requests.get(MIRROR_URL, headers={"User-Agent": HEADERS["User-Agent"]}, timeout=15)
            res.raise_for_status()
            parsed = {str(int(it["draw_no"])): {"numbers": sorted(int(n) for n in it["numbers"]), "bonus": int(it["bonus_no"])} for it in res.json()}
        except Exception as e: errors.append(f"미러서버: {e}")
    if not parsed: return current_history, 0, " / ".join(errors)
    old_cnt = len(current_history)
    current_history.update(parsed)
    save_json(DATA_FILE, current_history)
    return current_history, len(current_history) - old_cnt, ""

# ==========================================
# 통계 & 분석 함수
# ==========================================
def get_freq_counter(history, keys):
    nums = []
    for k in keys: nums.extend(history[str(k)]["numbers"])
    return Counter(nums)

def calc_absent_streaks(history, all_sorted):
    streaks = {}
    for n in range(1, 46):
        gap = 0
        for k in all_sorted:
            if n in history[str(k)]["numbers"]:
                break
            gap += 1
        streaks[n] = gap
    return streaks

def calc_alltime_longest_absent_top5(history, all_sorted, top_n=5):
    """역대 전체 회차 중 가장 길었던 연속 미출현 기록 Top N 산출"""
    asc = sorted(all_sorted)
    if not asc:
        return []
    records = []
    for n in range(1, 46):
        cur_len = 0
        start_d = None
        prev_k = asc[0]
        for k in asc:
            if n in history[str(k)]["numbers"]:
                if cur_len > 0:
                    records.append((cur_len, n, start_d, prev_k, False))
                    cur_len = 0
                    start_d = None
            else:
                if cur_len == 0:
                    start_d = k
                cur_len += 1
            prev_k = k
        if cur_len > 0:
            records.append((cur_len, n, start_d, asc[-1], True))
    records.sort(key=lambda x: (-x[0], x[1], x[2]))
    return records[:top_n]

def calc_long_absent_hit_history(history, all_sorted, n_recent=10, threshold=10):
    """최근 N회차 각각에 대해 직전 회차 기준 장기 미출현수(threshold주+)의 실제 등장 여부 집계"""
    rows = []
    hit_draws = 0
    for k in all_sorted[:n_recent]:
        prior_sorted = [d for d in all_sorted if d < k]
        if not prior_sorted:
            continue
        prior_streaks = calc_absent_streaks(history, prior_sorted)
        la_before = sorted([(n, g) for n, g in prior_streaks.items() if g >= threshold], key=lambda x: (-x[1], x[0]))
        la_map = dict(la_before)
        actual_nums = history[str(k)]["numbers"]
        hits = [(n, la_map[n]) for n in actual_nums if n in la_map]
        if hits:
            hit_draws += 1
        before_str = ", ".join(f"{n}({g}주)" for n, g in la_before) if la_before else "없음"
        hit_str = ", ".join(f"{n}번({g}주 만)" for n, g in hits) if hits else "-"
        rows.append({
            "회차": f"{k}회",
            "직전 기준 10주+ 미출현 번호": before_str,
            "등장 여부": f"✅ {len(hits)}개 등장" if hits else "❌ 미등장",
            "등장한 번호": hit_str,
        })
    return rows, hit_draws

def calc_companion_and_rival(history, all_sorted, target_nums):
    if not target_nums: return [], []
    t_set = set(target_nums)
    co_cnt = Counter({n: 0 for n in range(1, 46) if n not in t_set})
    tot_cnt = get_freq_counter(history, all_sorted)
    for k in all_sorted:
        nums = history[str(k)]["numbers"]
        hit_t = len(set(nums) & t_set)
        if hit_t > 0:
            for n in nums:
                if n not in t_set: co_cnt[n] += hit_t
    companions = sorted(co_cnt.items(), key=lambda x: (-x[1], x[0]))[:5]
    rivals = sorted(co_cnt.items(), key=lambda x: (x[1], -tot_cnt.get(x[0], 0), x[0]))[:5]
    return companions, rivals

def backtest_combos_all_history(games, history, all_sorted):
    rows = []
    for idx, g in enumerate(games, 1):
        g_set = set(g["numbers"])
        rc = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        best_rank, best_draw = 99, None
        for k in all_sorted:
            wi = history[str(k)]
            m = len(g_set & set(wi["numbers"]))
            b = wi["bonus"] in g_set
            rk = 1 if m == 6 else (2 if (m == 5 and b) else (3 if m == 5 else (4 if m == 4 else (5 if m == 3 else 0))))
            if rk > 0:
                rc[rk] += 1
                if rk < best_rank: best_rank, best_draw = rk, k
        rows.append({
            "게임": f"게임 {idx}",
            "번호": ", ".join(map(str, g["numbers"])),
            "1등": rc[1], "2등": rc[2], "3등": rc[3], "4등": rc[4], "5등": rc[5],
            "총 당첨(5등↑)": sum(rc.values()),
            "역대 최고 기록": f"{best_rank}등 ({best_draw}회)" if best_draw else "기록 없음",
        })
    return rows

def split_hot_mid_cold(history, keys, split_mode="15 / 15 / 15 균등"):
    c = get_freq_counter(history, keys)
    ranked = sorted(range(1, 46), key=lambda n: (-c.get(n, 0), n))
    return (set(ranked[:10]), set(ranked[10:35]), set(ranked[35:])) if split_mode == "10 / 25 / 10 집중" else (set(ranked[:15]), set(ranked[15:30]), set(ranked[30:]))

def calc_hmc_history(history, all_sorted, n_recent, base_window=30, split_mode="15 / 15 / 15 균등"):
    recs = []
    for k in all_sorted[:n_recent]:
        pk = [d for d in all_sorted if d < k][:base_window]
        if not pk: continue
        hs, ms, cs = split_hot_mid_cold(history, pk, split_mode)
        nums = history[str(k)]["numbers"]
        recs.append((k, sum(n in hs for n in nums), sum(n in ms for n in nums), sum(n in cs for n in nums)))
    return recs

def calc_section_avgs(history, keys):
    if not keys: return [0, 0, 0, 0]
    sec = [0, 0, 0, 0]
    for k in keys:
        for n in history[str(k)]["numbers"]:
            sec[0 if n <= 10 else (1 if n <= 20 else (2 if n <= 30 else 3))] += 1
    return [round(s / len(keys), 2) for s in sec]

def calc_odd_even_stats(history, keys):
    if not keys: return 3.0, 3.0, 50.0, 50.0
    o = sum(1 for k in keys for n in history[str(k)]["numbers"] if n % 2 != 0)
    return o / len(keys), 6.0 - o / len(keys), (o / (len(keys) * 6)) * 100, 100.0 - (o / (len(keys) * 6)) * 100

def calc_carryover_history(history, all_sorted, n_recent):
    recs = []
    for i in range(min(n_recent, len(all_sorted) - 1)):
        ck, pk = all_sorted[i], all_sorted[i + 1]
        m = sorted(list(set(history[str(ck)]["numbers"]) & set(history[str(pk)]["numbers"])))
        recs.append((ck, len(m), m))
    return recs

def get_consecutive_pairs(nums):
    return [f"{nums[i]}-{nums[i+1]}" for i in range(len(nums) - 1) if nums[i + 1] - nums[i] == 1]

def calc_consec_stats(history, keys):
    if not keys: return 0.0, 0.0
    p = [len(get_consecutive_pairs(history[str(k)]["numbers"])) for k in keys]
    return sum(p) / len(keys), (sum(1 for x in p if x > 0) / len(keys)) * 100

def analyze_similar_sum_wave(history, all_sorted, top_k=25):
    asc = sorted(all_sorted)
    if len(asc) < 35: return None
    s7 = [sum(history[str(k)]["numbers"]) + history[str(k)]["bonus"] for k in asc]
    s6 = [sum(history[str(k)]["numbers"]) for k in asc]
    cur_v, cur_prev, cur_prev2 = s7[-1], s7[-2], s7[-3]
    cur_d1, cur_d2 = cur_v - cur_prev, cur_prev - cur_prev2

    cands = []
    for i in range(2, len(asc) - 1):
        v, p1, p2 = s7[i], s7[i - 1], s7[i - 2]
        d1, d2 = v - p1, p1 - p2
        dist = abs(v - cur_v) * 1.4 + abs(d1 - cur_d1) * 1.0 + abs(d2 - cur_d2) * 0.5
        cands.append((dist, asc[i], s7[i + 1], s6[i + 1], s7[i + 1] - v))

    cands.sort(key=lambda x: x[0])
    picked = cands[:top_k]
    next_s7, next_s6, deltas = sorted(x[2] for x in picked), sorted(x[3] for x in picked), [x[4] for x in picked]
    up_pct = sum(1 for d in deltas if d > 0) / len(deltas) * 100
    down_pct = sum(1 for d in deltas if d < 0) / len(deltas) * 100
    avg_delta = sum(deltas) / len(deltas)

    lo_i, hi_i = max(0, int(len(picked) * 0.2)), min(len(picked) - 1, int(len(picked) * 0.8))
    rec_s6 = (max(60, min(200, next_s6[lo_i])), max(70, min(215, next_s6[hi_i])))
    rec_s7 = (max(75, min(230, next_s7[lo_i])), max(85, min(245, next_s7[hi_i])))
    if rec_s6[1] - rec_s6[0] < 24:
        mid6 = (rec_s6[0] + rec_s6[1]) // 2
        rec_s6 = (max(60, mid6 - 15), min(215, mid6 + 15))
    if rec_s7[1] - rec_s7[0] < 24:
        mid7 = (rec_s7[0] + rec_s7[1]) // 2
        rec_s7 = (max(75, mid7 - 15), min(245, mid7 + 15))

    dir_txt = f"하락 {down_pct:.0f}% (평균 {avg_delta:+.1f})" if down_pct >= up_pct else f"상승 {up_pct:.0f}% (평균 {avg_delta:+.1f})"
    return {
        "cur_s7": cur_v, "cur_d1": cur_d1, "top_k": len(picked),
        "up_pct": up_pct, "down_pct": down_pct, "avg_delta": avg_delta,
        "dir_txt": dir_txt, "rec_s6": rec_s6, "rec_s7": rec_s7,
        "samples": [f"{x[1]}회" for x in picked[:5]],
    }

def diagnose_next_draw_conditions(history, all_sorted):
    wave = analyze_similar_sum_wave(history, all_sorted, top_k=25)
    if wave:
        rec_sum, rec_sum7 = wave["rec_s6"], wave["rec_s7"]
        sum_r = f"역대 유사 7개 총합 파동({wave['top_k']}건) 분석: 다음 회차 {wave['dir_txt']} ➔ 유도 6개 합({rec_sum[0]}~{rec_sum[1]}) / 7개 합({rec_sum7[0]}~{rec_sum7[1]})"
    else:
        rec_sum, rec_sum7, sum_r = (110, 165), (130, 190), "황금 구간(110~165) 유지 추천"

    _, _, po10, _ = calc_odd_even_stats(history, all_sorted[:10])
    if po10 < 46.0: rec_odd, odd_r = "4:2", f"최근 10회 홀수({po10:.1f}%) 저조 ➔ 홀수 반등(4:2) 추천"
    elif po10 > 54.0: rec_odd, odd_r = "2:4", f"최근 10회 홀수({po10:.1f}%) 과열 ➔ 짝수 반등(2:4) 추천"
    else: rec_odd, odd_r = "균형 (2:4~4:2)", f"최근 10회 홀짝({po10:.1f}%) 균형 ➔ 2:4~4:2 유지 추천"

    cr = [r[1] for r in calc_carryover_history(history, all_sorted, 2)]
    if sum(cr) == 0: rec_carry, carry_r = "1~2개 포함", "직전 2회 연속 이월수 없음 ➔ 이번 회차 이월수 1~2개 출현 유력"
    elif cr and cr[0] >= 2: rec_carry, carry_r = "0개 (이월수 제외)", f"직전 회차 이월수 과다({cr[0]}개) ➔ 이월수 제외(0개) 고려"
    else: rec_carry, carry_r = "1~2개 포함", "통산 평균 이월수 패턴(1~2개 포함) 유지 추천"

    s3 = [sum(get_freq_counter(history, [pk for pk in all_sorted if pk < k][:100]).get(n, 0) for n in history[str(k)]["numbers"]) for k in all_sorted[:3]]
    avg3 = sum(s3) / len(s3) if s3 else 80
    if avg3 < 74: rec_logic, logic_r = "Hot 중심", f"최근 3회 비인기 번호 위주(합 {avg3:.1f}) ➔ Hot 번호 반등 추천"
    elif avg3 > 88: rec_logic, logic_r = "Cold 중심", f"최근 3회 인기 번호 과열(합 {avg3:.1f}) ➔ Cold 번호 반등 추천"
    else: rec_logic, logic_r = "Hot+Cold 혼합", f"최근 3회 출현합계({avg3:.1f}) 적정 ➔ Hot+Cold 혼합 추천"
    return {"sum_range": rec_sum, "sum7_range": rec_sum7, "odd_filter": rec_odd, "carry_filter": rec_carry, "logic_type": rec_logic, "reasons": [sum_r, odd_r, carry_r, logic_r]}

def calc_ac_value(nums):
    return len({nums[j] - nums[i] for i in range(len(nums)) for j in range(i + 1, len(nums))}) - (len(nums) - 1)

def compute_ai_weights(history, all_sorted, base_period_str, custom_draw, learn_profile=None, hot_set=None, mid_set=None, cold_set=None):
    base_keys = all_sorted if base_period_str == "통산" else (all_sorted[:100] if base_period_str == "100회" else (all_sorted[:500] if base_period_str == "500회" else all_sorted[:custom_draw]))
    base_sec, rec_sec, base_cnt = calc_section_avgs(history, base_keys), calc_section_avgs(history, all_sorted[:10]), get_freq_counter(history, base_keys)
    sec_w, reasons = [1.0, 1.0, 1.0, 1.0], []
    for i in range(4):
        diff = rec_sec[i] - base_sec[i]
        if diff < -0.15: sec_w[i] = 2.6; reasons.append(f"{i+1}구간 반등보정")
        elif diff > 0.15: sec_w[i] = 0.65; reasons.append(f"{i+1}구간 과열축소")
    if not reasons: reasons.append(f"{base_period_str} 기준 균형 유지")

    learn_tag = ""
    if learn_profile:
        l_sec = learn_profile.get("sec_mult", [1.0, 1.0, 1.0, 1.0])
        for i in range(4): sec_w[i] *= l_sec[i]
        learn_tag = " + 🧠학습/복기 보정"

    avg_exp = (len(base_keys) * 6) / 45.0 if base_keys else 1.0
    l_hmc = learn_profile.get("hmc_mult", [1.0, 1.0, 1.0]) if learn_profile else [1.0, 1.0, 1.0]
    num_w = []
    for n in range(1, 46):
        w = sec_w[0 if n <= 10 else (1 if n <= 20 else (2 if n <= 30 else 3))]
        cnt_n = base_cnt.get(n, 0)
        if cnt_n < avg_exp * 0.90: w *= 1.35
        elif cnt_n > avg_exp * 1.10: w *= 0.85
        if learn_profile and hot_set and mid_set and cold_set:
            if n in hot_set: w *= l_hmc[0]
            elif n in mid_set: w *= l_hmc[1]
            elif n in cold_set: w *= l_hmc[2]
        num_w.append(w)
    return num_w, f"[{base_period_str} 기준{learn_tag}] " + ", ".join(reasons)

def sample_without_replacement(pool, weights, k):
    chosen = set()
    while len(chosen) < k: chosen.add(random.choices(pool, weights=weights, k=1)[0])
    return list(chosen)

def generate_single_combo(logic_type, hot_set, mid_set, cold_set, inc_nums, exc_nums, count_100, last_nums, sum_range, fsum_range, ac_range, max_consec, max_last_digit, odd_filter, carry_filter, custom_weights=None, hmc_ratio=None, sec_ratio=None, sum_mode="6개 총합만 적용", sum7_range=(125, 195), spec_ld_digits=None, spec_ld_max=1, long_absent_set=None, long_absent_filter="제한 없음", empty_sec_filter="제한 없음", spread_range=(5, 44), max_tries_override=None):
    needed = 6 - len(inc_nums)
    forbidden = set(inc_nums) | set(exc_nums)
    spec_ld_set = set(spec_ld_digits or [])
    eff_spec_max = min(spec_ld_max, max_last_digit)
    if spec_ld_set and eff_spec_max == 0:
        for n in range(1, 46):
            if (n % 10) in spec_ld_set and n not in inc_nums: forbidden.add(n)

    la_set = set(long_absent_set or [])
    if long_absent_filter == "0개 (장기 미출현 제외)" and la_set:
        for n in la_set:
            if n not in inc_nums: forbidden.add(n)

    candidates = [n for n in range(1, 46) if n not in forbidden]
    if len(candidates) < needed: return None

    def get_w(n):
        w = (3.5 if n in hot_set else (1.5 if n in mid_set else 1.0)) if logic_type == "Hot 중심" else ((3.5 if n in cold_set else (1.5 if n in mid_set else 1.0)) if logic_type == "Cold 중심" else (3.0 if (n in hot_set or n in cold_set) else 1.2))
        return w * custom_weights[n - 1] if custom_weights else w

    fixed_tasks, rand_pool, rand_weights, rem_rand = [], [], [], 0
    if hmc_ratio is not None:
        fixed_rem = 0
        for tc, gs in ((hmc_ratio[0], hot_set), (hmc_ratio[1], mid_set), (hmc_ratio[2], cold_set)):
            if tc is not None:
                rg = tc - sum(1 for n in inc_nums if n in gs)
                gp = [n for n in candidates if n in gs]
                if rg < 0 or len(gp) < rg: return None
                if rg > 0: fixed_tasks.append((gp, [custom_weights[n - 1] if custom_weights else 1.0 for n in gp], rg))
                fixed_rem += rg
            else: rand_pool.extend([n for n in candidates if n in gs])
        rem_rand = needed - fixed_rem
        if rem_rand < 0 or len(rand_pool) < rem_rand: return None
        if rem_rand > 0: rand_weights = [get_w(n) for n in rand_pool]
    else:
        all_w = [get_w(n) for n in candidates]

    last_set = set(last_nums)
    if max_tries_override is not None:
        max_tries = max_tries_override
    else:
        max_tries = 25000 if (sec_ratio is not None or spec_ld_set or long_absent_filter != "제한 없음" or empty_sec_filter != "제한 없음") else 15000

    for _ in range(max_tries):
        if hmc_ratio is not None:
            picks = []
            for gp, gw, rg in fixed_tasks: picks.extend(sample_without_replacement(gp, gw, rg))
            if rem_rand > 0: picks.extend(sample_without_replacement(rand_pool, rand_weights, rem_rand))
            nums = sorted(inc_nums + picks)
        else:
            nums = sorted(inc_nums + sample_without_replacement(candidates, all_w, needed))

        sp_val = nums[-1] - nums[0]
        if not (spread_range[0] <= sp_val <= spread_range[1]): continue

        sc = [sum(1 <= n <= 10 for n in nums), sum(11 <= n <= 20 for n in nums), sum(21 <= n <= 30 for n in nums), sum(31 <= n <= 45 for n in nums)]
        if sec_ratio is not None:
            if any(sec_ratio[i] is not None and sc[i] != sec_ratio[i] for i in range(4)):
                continue

        empty_cnt = sc.count(0)
        if empty_sec_filter == "멸구간 1개 이상 포함" and empty_cnt == 0: continue
        elif empty_sec_filter == "멸구간 없음 (전 구간 출현)" and empty_cnt > 0: continue

        la_cnt = len(set(nums) & la_set) if la_set else 0
        if long_absent_filter == "1개 이상 포함" and la_set and la_cnt == 0: continue
        elif long_absent_filter == "0개 (장기 미출현 제외)" and la_cnt > 0: continue

        ts = sum(nums)
        est_s7 = ts + 23
        if sum_mode in ("6개 총합만 적용", "6개+7개 모두 적용"):
            if not (sum_range[0] <= ts <= sum_range[1]): continue
        if sum_mode in ("7개 총합만 적용", "6개+7개 모두 적용"):
            if not (sum7_range[0] <= est_s7 <= sum7_range[1]): continue

        fs100 = sum(count_100.get(n, 0) for n in nums)
        if not (fsum_range[0] <= fs100 <= fsum_range[1]): continue
        oc = sum(1 for n in nums if n % 2 != 0)
        if odd_filter == "균형 (2:4~4:2)" and oc not in (2, 3, 4): continue
        elif odd_filter not in ("균형 (2:4~4:2)", "제한 없음") and oc != int(odd_filter.split(":")[0]): continue
        ac = calc_ac_value(nums)
        if not (ac_range[0] <= ac <= ac_range[1]): continue
        cc = sum(1 for i in range(5) if nums[i + 1] - nums[i] == 1)
        if cc > max_consec: continue

        ld_counter = Counter(n % 10 for n in nums)
        if ld_counter.most_common(1)[0][1] > max_last_digit: continue
        if spec_ld_set and any(ld_counter.get(d, 0) > eff_spec_max for d in spec_ld_set): continue

        carry = len(set(nums) & last_set)
        if carry_filter == "0개 (이월수 제외)" and carry != 0: continue
        elif carry_filter == "1개 포함" and carry != 1: continue
        elif carry_filter == "1~2개 포함" and carry not in (1, 2): continue

        return {
            "numbers": nums, "sum": ts, "est_sum7": est_s7, "fsum100": fs100, "odd_even": f"{oc}:{6-oc}", "ac": ac, "consec": cc,
            "carry": carry, "sec": f"{sc[0]}:{sc[1]}:{sc[2]}:{sc[3]}", "spread": sp_val, "la_cnt": la_cnt,
            "hmc": f"{sum(n in hot_set for n in nums)}:{sum(n in mid_set for n in nums)}:{sum(n in cold_set for n in nums)}",
        }
    return None

def make_ai_special_wave_pick(history, all_sorted, count_100, hot_set, mid_set, cold_set, learn_profile=None, exc_nums=None):
    last_nums = history[str(all_sorted[0])]["numbers"]
    wave = analyze_similar_sum_wave(history, all_sorted, top_k=25)
    if wave:
        min_s, max_s = wave["rec_s6"]
        w_msg = f"역대 유사파동({wave['top_k']}건) {wave['dir_txt']} ➔ 유도 합({min_s}~{max_s})"
    else:
        min_s, max_s, w_msg = 115, 155, "평균 수렴(115~155) 유지"
    ai_w, ai_r = compute_ai_weights(history, all_sorted, "통산", 776, learn_profile, hot_set, mid_set, cold_set)
    res = generate_single_combo("Hot+Cold 혼합", hot_set, mid_set, cold_set, [], exc_nums or [], count_100, last_nums, (min_s, max_s), (55, 115), (7, 10), 1, 2, "균형 (2:4~4:2)", "1개 포함", custom_weights=ai_w)
    if res: res["tag"], res["reason"] = "🌟 AI 파동 & 이월수 특별 조합", f"{ai_r} | {w_msg}"
    return res

def analyze_purchase_review(rec, history, all_sorted):
    drw_no = int(rec.get("draw_no", 0))
    drw_str = str(drw_no)
    if drw_str not in history or not rec.get("games"): return None
    wi = history[drw_str]
    actual_nums, actual_bonus = wi["numbers"], wi["bonus"]
    actual_set, games, snap = set(actual_nums), rec["games"], rec.get("strategy_snapshot") or {}

    prior_sorted = [d for d in all_sorted if d < drw_no]
    hmc_win, hmc_sp = snap.get("recent_n", 30), snap.get("hmc_split", "15 / 15 / 15 균등")
    hs, ms, cs = split_hot_mid_cold(history, prior_sorted[:hmc_win], hmc_sp) if prior_sorted else (set(), set(), set())

    g_cnt = len(games)
    p_avg_sum = sum(sum(g["numbers"]) for g in games) / g_cnt
    p_avg_odd = sum(sum(n % 2 != 0 for n in g["numbers"]) for g in games) / g_cnt
    p_sec = [sum(sum(lo <= n <= hi for n in g["numbers"]) for g in games) / g_cnt for lo, hi in ((1,10),(11,20),(21,30),(31,45))]
    p_hmc = [sum(sum(n in s for n in g["numbers"]) for g in games) / g_cnt for s in (hs, ms, cs)]

    a_sum = sum(actual_nums)
    a_odd = sum(n % 2 != 0 for n in actual_nums)
    a_sec = [sum(lo <= n <= hi for n in actual_nums) for lo, hi in ((1,10),(11,20),(21,30),(31,45))]
    a_hmc = [sum(n in s for n in actual_nums) for s in (hs, ms, cs)]

    pred_parts = [f"평균 총합 **{p_avg_sum:.0f}**", f"홀:짝 **{p_avg_odd:.1f}:{6-p_avg_odd:.1f}**", f"H:M:C **{p_hmc[0]:.1f}:{p_hmc[1]:.1f}:{p_hmc[2]:.1f}**"]
    if snap.get("sum_range"): pred_parts.append(f"목표 총합 `{snap['sum_range'][0]}-{snap['sum_range'][1]}`")
    if snap.get("exc_nums"): pred_parts.append(f"제외수 `{snap['exc_nums']}`")

    actual_summary = f"총합 **{a_sum}** (7개 합 **{a_sum+actual_bonus}**), 홀:짝 **{a_odd}:{6-a_odd}**, 구간 **{':'.join(map(str, a_sec))}**, H:M:C **{':'.join(map(str, a_hmc))}**"
    insights = []
    if snap.get("exc_nums"):
        exc_hits = sorted(list(set(snap["exc_nums"]) & actual_set))
        if not exc_hits: insights.append(f"✅ 지정한 제외수 `{snap['exc_nums']}`는 실제 당첨에 1개도 안 나와 **완벽하게 걸러냈습니다.**")
        else: insights.append(f"⚠️ 제외한 번호 중 **`{exc_hits}`**가 실제 당첨 번호로 출현했습니다.")
    if snap.get("inc_nums"):
        inc_hits = sorted(list(set(snap["inc_nums"]) & actual_set))
        if inc_hits: insights.append(f"🎯 고정수 중 **`{inc_hits}`**가 적중했습니다.")
        else: insights.append(f"📌 고정수 `{snap['inc_nums']}`는 이번 회차에 나오지 않았습니다.")

    s_diff = a_sum - p_avg_sum
    if abs(s_diff) >= 18:
        insights.append(f"📊 예상 평균 총합({p_avg_sum:.0f})보다 실제 총합({a_sum})이 **{'높게(고번호 강세)' if s_diff > 0 else '낮게(저번호 강세)'}** 형성되었습니다.")
    strong_secs = [f"{i+1}구간" for i in range(4) if a_sec[i] - p_sec[i] >= 0.8]
    weak_secs = [f"{i+1}구간" for i in range(4) if p_sec[i] - a_sec[i] >= 0.8]
    if strong_secs:
        insights.append(f"📈 실제 당첨에서는 예상보다 **{', '.join(strong_secs)}** 비중이 높았습니다." + (f" ({', '.join(weak_secs)} 약세)" if weak_secs else ""))
    hmc_names = ["Hot", "중간(Mid)", "Cold"]
    strong_hmc = [hmc_names[i] for i in range(3) if a_hmc[i] - p_hmc[i] >= 0.8]
    if strong_hmc:
        insights.append(f"🔥 그룹별로는 **{', '.join(strong_hmc)}** 번호가 예상보다 강하게 출현했습니다.")
    if not insights:
        insights.append("✨ 이번 회차 예측 패턴(총합·구간·H:M:C)이 실제 당첨 흐름과 전반적으로 잘 맞았습니다.")

    sec_mult = [round(max(0.80, min(1.35, 1.0 + (a_sec[i] - p_sec[i]) * 0.12)), 2) for i in range(4)]
    hmc_mult = [round(max(0.80, min(1.35, 1.0 + (a_hmc[i] - p_hmc[i]) * 0.12)), 2) for i in range(3)]
    sec_labels = ["1구간(1-10)", "2구간(11-20)", "3구간(21-30)", "4구간(31-45)"]
    b_sec = [f"{sec_labels[i]}(x{sec_mult[i]})" for i in range(4) if sec_mult[i] > 1.05]
    b_hmc = [f"{hmc_names[i]}(x{hmc_mult[i]})" for i in range(3) if hmc_mult[i] > 1.05]
    next_plan = f"제 {drw_no}회 실전 복기 반영! " + (f"강화 구간: {', '.join(b_sec)} | " if b_sec else "") + (f"강화 그룹: {', '.join(b_hmc)}" if b_hmc else ("전 구간 균형 유지" if not b_sec else ""))

    return {"draw_no": drw_no, "pred_summary": " · ".join(pred_parts), "actual_summary": actual_summary, "insights": insights, "sec_mult": sec_mult, "hmc_mult": hmc_mult, "next_plan": next_plan}

def apply_real_review_to_learning(review_data):
    cur = st.session_state.get("ai_learning")
    if cur:
        cur["sec_mult"] = [round(max(0.75, min(1.45, (cur["sec_mult"][i] + review_data["sec_mult"][i]) / 2)), 2) for i in range(4)]
        cur["hmc_mult"] = [round(max(0.75, min(1.45, (cur["hmc_mult"][i] + review_data["hmc_mult"][i]) / 2)), 2) for i in range(3)]
        cur["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur["summary"] = review_data["next_plan"]
        st.session_state.ai_learning = cur
        save_json(LEARN_FILE, cur)
    else:
        new_learn = {
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "test_n": 1, "avg_hits": 0.0, "max_hits": 0,
            "sec_mult": review_data["sec_mult"], "hmc_mult": review_data["hmc_mult"],
            "summary": review_data["next_plan"], "logs": [],
        }
        st.session_state.ai_learning = new_learn
        save_json(LEARN_FILE, new_learn)
    st.session_state["opt_use_learning"] = True

def run_ai_walkforward_learning(history, all_sorted, test_n=5, sims_per_draw=20, base_period="통산", custom_draw=776, hmc_window=30, hmc_split="15 / 15 / 15 균등", learn_mode="🤖 AI 자동 진단 기준 (기본)", user_cfg=None, silent=False, save=True, progress_cb=None):
    target_draws = sorted(all_sorted[:test_n])
    logs, sec_diff_acc, hmc_diff_acc = [], [0.0]*4, [0.0]*3
    running_profile = {"sec_mult": [1.0]*4, "hmc_mult": [1.0]*3}
    prog = st.progress(0) if not silent else None
    status = st.empty() if not silent else None
    use_user = (learn_mode == LEARN_MODE_OPTS[1]) and (user_cfg is not None)

    for idx, k in enumerate(target_draws, 1):
        if progress_cb:
            progress_cb(idx, len(target_draws), k)
        if not silent:
            status.info(f"🧠 제 {k}회 블라인드 모의 추첨 및 오답 분석 중... ({idx}/{len(target_draws)})")
        prior_sorted = [d for d in all_sorted if d < k]
        if len(prior_sorted) < 20: continue

        hs, ms, cs = split_hot_mid_cold(history, prior_sorted[:hmc_window], hmc_split)
        c100 = get_freq_counter(history, prior_sorted[:100])
        ai_w, _ = compute_ai_weights(history, prior_sorted, base_period, custom_draw, running_profile, hs, ms, cs)
        prev_nums = history[str(prior_sorted[0])]["numbers"]

        pool, cnt = [], Counter()
        if use_user:
            prior_abs = calc_absent_streaks(history, prior_sorted)
            prior_la_set = {n for n, g in prior_abs.items() if g >= 10}
            fail_streak = 0
            for _ in range(sims_per_draw):
                c = generate_single_combo(
                    user_cfg["logic_type"], hs, ms, cs, user_cfg["inc_nums"], user_cfg["exc_nums"],
                    c100, prev_nums, user_cfg["sum_range"], user_cfg["fsum_range"], user_cfg["ac_range"],
                    user_cfg["max_consec"], user_cfg["max_last_digit"], user_cfg["odd_filter"], user_cfg["carry_filter"],
                    custom_weights=ai_w, hmc_ratio=user_cfg["hmc_ratio"], sec_ratio=user_cfg["sec_ratio"],
                    sum_mode=user_cfg["sum_mode"], sum7_range=user_cfg["sum7_range"],
                    spec_ld_digits=user_cfg["spec_ld_digits"], spec_ld_max=user_cfg["spec_ld_max"],
                    long_absent_set=prior_la_set, long_absent_filter=user_cfg["long_absent_filter"],
                    empty_sec_filter=user_cfg["empty_sec_filter"], spread_range=user_cfg["spread_range"],
                    max_tries_override=2500,
                )
                if c:
                    pool.append(c); cnt.update(c["numbers"]); fail_streak = 0
                else:
                    fail_streak += 1
                    if fail_streak >= 3:
                        break
        else:
            diag = diagnose_next_draw_conditions(history, prior_sorted)
            fail_streak = 0
            for _ in range(sims_per_draw):
                c = generate_single_combo(diag["logic_type"], hs, ms, cs, [], [], c100, prev_nums, diag["sum_range"], (55, 115), (7, 10), 1, 2, diag["odd_filter"], diag["carry_filter"], custom_weights=ai_w, max_tries_override=2500)
                if c:
                    pool.append(c); cnt.update(c["numbers"]); fail_streak = 0
                else:
                    fail_streak += 1
                    if fail_streak >= 3:
                        break
        if not pool: continue

        pred_nums = max(pool, key=lambda x: sum(cnt[n] for n in x["numbers"]))["numbers"]
        actual_nums, actual_bonus = history[str(k)]["numbers"], history[str(k)]["bonus"]
        _, rk_txt, matched, _ = evaluate_rank(pred_nums, actual_nums, actual_bonus)

        p_sec = [sum(lo<=n<=hi for n in pred_nums) for lo, hi in ((1,10),(11,20),(21,30),(31,45))]
        a_sec = [sum(lo<=n<=hi for n in actual_nums) for lo, hi in ((1,10),(11,20),(21,30),(31,45))]
        p_hmc = [sum(n in s for n in pred_nums) for s in (hs, ms, cs)]
        a_hmc = [sum(n in s for n in actual_nums) for s in (hs, ms, cs)]

        notes = []
        s_diff = sum(actual_nums) - sum(pred_nums)
        if abs(s_diff) >= 20: notes.append(f"예상 합계({sum(pred_nums)})보다 실제 합계({sum(actual_nums)})가 {'높게' if s_diff>0 else '낮게'} 나왔습니다.")
        strong_secs = [f"{i+1}구간" for i in range(4) if a_sec[i] - p_sec[i] >= 1]
        if strong_secs: notes.append(f"실제 당첨에서는 **{', '.join(strong_secs)}** 강세가 나타났습니다.")
        hmc_names = ["Hot", "중간(Mid)", "Cold"]
        strong_hmc = [hmc_names[i] for i in range(3) if a_hmc[i] - p_hmc[i] >= 1]
        if strong_hmc: notes.append(f"**{', '.join(strong_hmc)}** 비중이 예상보다 높았습니다. 다음 가중치에 반영하겠습니다.")
        if not notes: notes.append("예상 패턴(합계·구간·HMC)이 실제 당첨 흐름과 매우 유사했습니다.")

        for i in range(4):
            sec_diff_acc[i] += (a_sec[i] - p_sec[i])
            running_profile["sec_mult"][i] = round(max(0.75, min(1.45, 1.0 + sec_diff_acc[i] * 0.08)), 2)
        for i in range(3):
            hmc_diff_acc[i] += (a_hmc[i] - p_hmc[i])
            running_profile["hmc_mult"][i] = round(max(0.75, min(1.45, 1.0 + hmc_diff_acc[i] * 0.08)), 2)

        logs.append({
            "draw_no": k, "pred_nums": pred_nums, "actual_nums": actual_nums, "actual_bonus": actual_bonus,
            "matched": matched, "hit_cnt": len(matched), "rank_txt": rk_txt,
            "pred_sum": sum(pred_nums), "actual_sum": sum(actual_nums),
            "pred_hmc": f"{p_hmc[0]}:{p_hmc[1]}:{p_hmc[2]}", "actual_hmc": f"{a_hmc[0]}:{a_hmc[1]}:{a_hmc[2]}",
            "note": " ".join(notes),
        })
        if not silent: prog.progress(idx / len(target_draws))

    if not silent: prog.empty(); status.empty()
    sec_labels = ["1구간(1-10)", "2구간(11-20)", "3구간(21-30)", "4구간(31-45)"]
    hmc_labels = ["Hot", "중간(Mid)", "Cold"]
    b_sec = [f"{sec_labels[i]}(x{running_profile['sec_mult'][i]})" for i in range(4) if running_profile["sec_mult"][i] > 1.05]
    b_hmc = [f"{hmc_labels[i]}(x{running_profile['hmc_mult'][i]})" for i in range(3) if running_profile["hmc_mult"][i] > 1.05]
    mode_tag = "[내 조건]" if use_user else "[AI 자동]"
    summary_txt = f"{mode_tag} 최근 {len(logs)}회 학습 완료! " + (f"강화 구간: {', '.join(b_sec)} | " if b_sec else "") + (f"강화 그룹: {', '.join(b_hmc)}" if b_hmc else ("전 구간 균형 유지" if not b_sec else ""))

    result = {
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "test_n": len(logs),
        "learn_mode": learn_mode,
        "avg_hits": round(sum(x["hit_cnt"] for x in logs) / len(logs), 2) if logs else 0.0,
        "max_hits": max((x["hit_cnt"] for x in logs), default=0),
        "sec_mult": running_profile["sec_mult"], "hmc_mult": running_profile["hmc_mult"],
        "summary": summary_txt, "logs": list(reversed(logs)),
    }
    if save and logs: save_json(LEARN_FILE, result)
    return result

# ==========================================
# 메인 앱 시작
# ==========================================
if "history" not in st.session_state:
    st.session_state.history = load_json(DATA_FILE, {})
init_session_state()
for k in DEFAULT_SETTINGS:
    if k in st.session_state:
        st.session_state[k] = st.session_state[k]

if st.session_state.get("opt_spec_ld_max", 1) > st.session_state.get("opt_max_last_digit", 2):
    st.session_state["opt_spec_ld_max"] = st.session_state.get("opt_max_last_digit", 2)

history = st.session_state.history
all_sorted = sorted([int(k) for k in history.keys()], reverse=True) if history else []
latest_drw = all_sorted[0] if all_sorted else 0
latest_info = history.get(str(latest_drw)) if latest_drw else None

with st.sidebar:
    st.title("🎱 로또 분석기 Pro")
    if st.button("🔄 최신 당첨 번호 업데이트", use_container_width=True, type="primary"):
        with st.spinner("최신 당첨 데이터를 불러오는 중..."):
            uh, nc, err = fetch_latest_data(history)
            st.session_state.history = uh
            if err: st.error(f"실패: {err}")
            elif nc > 0: st.success(f"완료! {nc}개 회차 추가 (총 {len(uh)}회)")
            else: st.info(f"이미 최신 상태입니다. (총 {len(uh)}회)")
            st.rerun()

    if latest_info:
        with st.container(border=True):
            st.markdown(f"**🏆 제 {latest_drw}회 최신 당첨번호**")
            st.markdown(render_balls(latest_info["numbers"], latest_info["bonus"], size="xs"), unsafe_allow_html=True)
            s6_now = sum(latest_info["numbers"])
            st.caption(f"총 {len(history)}회 누적 | 6개합 {s6_now} · 7개합 {s6_now + latest_info['bonus']}")

    st.divider()
    st.subheader("⚙️ 분석 기준 설정")
    custom_draw = st.number_input("📌 커스텀 기준 회차 (Top/Bottom)", 10, 2000, 776, 10)
    recent_flow_n = st.selectbox("🌊 최근 흐름 분석 범위 (평균 통계용)", [10, 20, 30, 50, 100], index=1)
    freq_sum_n = st.number_input("📈 출현합계 기준 회차", 10, 1000, 100, 10)
    c_t1, c_t2 = st.columns(2)
    top_start, top_end = c_t1.number_input("🔥 Top 시작", 1, 45, 1), c_t2.number_input("🔥 Top 끝", 1, 45, 10)
    c_b1, c_b2 = st.columns(2)
    bot_start, bot_end = c_b1.number_input("❄️ Bot 시작", 1, 45, 1), c_b2.number_input("❄️ Bot 끝", 1, 45, 10)

    st.divider()
    with st.expander("💾 클라우드 백업 / 복원", expanded=False):
        st.caption("구매 기록 · AI 학습 가중치 · 현재 필터 설정을 파일 1개로 저장하거나 불러옵니다.")
        st.download_button(
            "📥 백업 파일 다운로드",
            data=export_backup_json(),
            file_name=f"lotto_backup_{datetime.now().strftime('%Y%m%d')}.json",
            mime="application/json",
            use_container_width=True,
        )
        up_file = st.file_uploader("📤 백업 파일 불러오기 (.json)", type=["json"], key="backup_uploader")
        if up_file is not None:
            if st.button("✅ 이 백업으로 복원 적용", type="primary", use_container_width=True):
                try:
                    import_backup_json(up_file.getvalue())
                    st.success("복원 완료!")
                    st.rerun()
                except Exception as e:
                    st.error(f"복원 실패: {e}")

if not history:
    st.warning("왼쪽 사이드바의 **[🔄 최신 당첨 번호 업데이트]** 버튼을 먼저 눌러주세요!")
    st.stop()

absent_streaks = calc_absent_streaks(history, all_sorted)
long_absent_list = sorted([(n, g) for n, g in absent_streaks.items() if g >= 10], key=lambda x: (-x[1], x[0]))
long_absent_set = {n for n, _ in long_absent_list}

with st.container():
    st.markdown('<div class="sticky-nav-anchor"></div>', unsafe_allow_html=True)
    nav_cols = st.columns(5)
    for idx_p, p_name in enumerate(PAGES):
        nav_cols[idx_p].button(
            p_name, key=f"top_nav_{idx_p}",
            type="primary" if st.session_state.current_page == p_name else "secondary",
            use_container_width=True, on_click=nav_to, args=(p_name, ""),
        )

cur_page = st.session_state.current_page

# ==========================================
# PAGE 1: 시각화 대시보드
# ==========================================
if cur_page == PAGES[0]:
    if st.session_state.get("from_rec_hint"):
        rc1, rc2 = st.columns([4.5, 1.5])
        rc1.info(f"📌 **{st.session_state.from_rec_hint}** 확인 중입니다. 여기서 범위를 바꾸면 추천 탭에 자동 반영됩니다.")
        rc2.button("⬅️ AI 번호 추천으로 돌아가기", type="primary", use_container_width=True, on_click=nav_to, args=(PAGES[1], ""))
    else:
        _, gc2 = st.columns([5, 1.5])
        gc2.button("🎲 AI 번호 추천으로 이동 ➔", use_container_width=True, on_click=nav_to, args=(PAGES[1], ""))

    target_keys = all_sorted[:custom_draw]
    fm = {n: get_freq_counter(history, target_keys).get(n, 0) for n in range(1, 46)}
    s_top = sorted(range(1, 46), key=lambda n: (-fm[n], n))
    s_bot = sorted(range(1, 46), key=lambda n: (fm[n], n))
    top_slice = s_top[max(0, top_start-1):min(45, top_end)]
    bot_slice = s_bot[max(0, bot_start-1):min(45, bot_end)]
    top_rank_map = {n: i + 1 for i, n in enumerate(s_top)}
    bot_rank_map = {n: i + 1 for i, n in enumerate(s_bot)}
    top_tips = {n: f"{n}번 · {fm[n]}회 출현 (다출현 {top_rank_map[n]}위)" for n in top_slice}
    bot_tips = {n: f"{n}번 · {fm[n]}회 출현 (저출현 {bot_rank_map[n]}위)" for n in bot_slice}

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown(f"**🔥 [최근 {len(target_keys)}회] 다출현 Top {top_start}~{top_end}위** *(번호순 · 마우스 오버 시 횟수/순위)*")
            st.markdown(render_balls(sorted(top_slice), size="sm", tooltips=top_tips), unsafe_allow_html=True)
    with c2:
        with st.container(border=True):
            st.markdown(f"**❄️ [최근 {len(target_keys)}회] 저출현 Bottom {bot_start}~{bot_end}위** *(번호순 · 마우스 오버 시 횟수/순위)*")
            st.markdown(render_balls(sorted(bot_slice), size="sm", tooltips=bot_tips), unsafe_allow_html=True)

    alltime_top5 = calc_alltime_longest_absent_top5(history, all_sorted, top_n=5)
    la_hit_rows, la_hit_cnt = calc_long_absent_hit_history(history, all_sorted, n_recent=10, threshold=10)
    with st.container(border=True):
        if long_absent_list:
            la_tips = {n: f"{n}번 · 현재 {g}주 연속 미출현" for n, g in long_absent_list}
            la_txt = " · ".join(f"**{n}번**({g}주)" for n, g in long_absent_list)
            st.markdown(f"**⏳ 현재 장기 미출현수 (10주 이상 잠수 중인 번호: {len(long_absent_list)}개)** — {la_txt}")
            la_c1, la_c2 = st.columns([4, 2])
            la_c1.markdown(render_balls(sorted([n for n, _ in long_absent_list]), size="sm", tooltips=la_tips), unsafe_allow_html=True)
            la_c2.selectbox("🎯 장기 미출현수 필터 (추천 탭 연동)", ABSENT_FILTER_OPTS, key="opt_long_absent_filter")
        else:
            st.caption("⏳ 현재 10주 이상 연속 미출현 중인 번호가 없습니다.")

        if alltime_top5:
            st.divider()
            st.markdown("**🏆 역대 최장기 미출현 기록 Top 5**")
            t5_cols = st.columns(5)
            for idx_t, (gap_len, num_v, s_drw, e_drw, is_now) in enumerate(alltime_top5, 1):
                now_tag = " (진행중)" if is_now else ""
                with t5_cols[idx_t - 1]:
                    st.markdown(
                        f'<div style="padding:8px; border-radius:8px; background:rgba(148,163,184,0.12); text-align:center;">'
                        f'<div style="font-size:12px; color:#94A3B8; font-weight:700; margin-bottom:4px;">Top {idx_t}</div>'
                        f'{render_balls([num_v], size="sm")}'
                        f'<div style="font-size:13px; font-weight:700; margin-top:4px;">{gap_len}주 연속{now_tag}</div>'
                        f'<div style="font-size:11.5px; color:#9CA3AF;">{s_drw}~{e_drw}회차</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

        if la_hit_rows:
            st.divider()
            hit_rate = (la_hit_cnt / len(la_hit_rows)) * 100
            st.markdown(f"**📋 최근 10회차 장기 미출현수(10주+) 실제 등장 여부** *(최근 {len(la_hit_rows)}회 중 **{la_hit_cnt}회 등장 · {hit_rate:.0f}%**)*")
            st.dataframe(pd.DataFrame(la_hit_rows), use_container_width=True, hide_index=True)

    ao_r, ae_r, _, _ = calc_odd_even_stats(history, all_sorted[:recent_flow_n])
    ao_a, ae_a, po_a, _ = calc_odd_even_stats(history, all_sorted)
    c_recs = calc_carryover_history(history, all_sorted, recent_flow_n)
    avg_c = sum(r[1] for r in c_recs) / len(c_recs) if c_recs else 0
    zc_p = (sum(1 for r in c_recs if r[1] == 0) / len(c_recs) * 100) if c_recs else 0
    hmc_w, hmc_sp = st.session_state.get("opt_recent_n", 30), st.session_state.get("opt_hmc_split", "15 / 15 / 15 균등")
    h_recs = calc_hmc_history(history, all_sorted, recent_flow_n, hmc_w, hmc_sp)
    ah, am, ac = (sum(r[1] for r in h_recs)/len(h_recs), sum(r[2] for r in h_recs)/len(h_recs), sum(r[3] for r in h_recs)/len(h_recs)) if h_recs else (2, 2, 2)
    ac_r, pc_r = calc_consec_stats(history, all_sorted[:recent_flow_n])
    _, pc_a = calc_consec_stats(history, all_sorted)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        with st.container(border=True):
            st.markdown(f"**⚖️ 최근 {recent_flow_n}회 홀:짝** — **{ao_r:.1f}:{ae_r:.1f}**")
            st.caption(f"통산: {ao_a:.1f}:{ae_a:.1f} (홀 {po_a:.1f}%)")
    with k2:
        with st.container(border=True):
            st.markdown(f"**🔁 최근 {recent_flow_n}회 이월수** — **{avg_c:.2f}개**")
            st.caption(f"출현율 {100-zc_p:.0f}% (0개 {zc_p:.0f}%)")
    with k3:
        with st.container(border=True):
            st.markdown(f"**🔥 최근 {recent_flow_n}회 H:M:C** — **{ah:.1f}:{am:.1f}:{ac:.1f}**")
            st.caption(f"기준: {hmc_w}회 / {hmc_sp}")
    with k4:
        with st.container(border=True):
            st.markdown(f"**🔗 최근 {recent_flow_n}회 연번** — **{ac_r:.2f}쌍**")
            st.caption(f"출현율 {pc_r:.0f}% (통산 {pc_a:.0f}%)")

    pat_n_lbl = st.radio("📋 핵심 패턴 표 조회 범위", ["최근 10회", "최근 20회", "최근 30회"], index=0, horizontal=True)
    pat_n = int(pat_n_lbl.replace("최근 ", "").replace("회", ""))
    st.markdown(f"#### 📋 최근 {pat_n}회차 핵심 패턴 한눈에 보기 (🟢 초록 배지 = 직전 회차 이월수)")
    cm_p = {d: (c, ns) for d, c, ns in calc_carryover_history(history, all_sorted, pat_n)}
    hm_p = {d: (h, m, c) for d, h, m, c in calc_hmc_history(history, all_sorted, pat_n, hmc_w, hmc_sp)}
    trs = []
    for k in all_sorted[:pat_n]:
        nums, bn = history[str(k)]["numbers"], history[str(k)]["bonus"]
        oc = sum(n % 2 != 0 for n in nums)
        cc, cns = cm_p.get(k, (0, []))
        cs = set(cns)
        n_html = "".join(f'<span class="num-carry">{n:2d}</span>' if n in cs else f'<span class="num-normal">{n:2d}</span>' for n in nums)
        c_cell = f'<span class="carry-tag">{cc}개 ({", ".join(map(str, cns))})</span>' if cns else '<span style="color:#9CA3AF;">0개</span>'
        cp = get_consecutive_pairs(nums)
        cp_cell = f'<span class="consec-tag">{len(cp)}쌍 ({", ".join(cp)})</span>' if cp else '<span style="color:#9CA3AF;">없음</span>'
        h, m, c = hm_p.get(k, (0, 0, 0))
        trs.append(f"<tr><td><b>{k}회</b></td><td>{n_html} <span style='color:#9CA3AF;'>+ ({bn})</span></td><td><b>{sum(nums)}</b></td><td>{oc}:{6-oc}</td><td>{c_cell}</td><td>{cp_cell}</td><td>{h}:{m}:{c}</td></tr>")
    st.markdown(f'<table class="pat-table"><thead><tr><th>회차</th><th>당첨 번호 (이월수 강조)</th><th>총합</th><th>홀:짝</th><th>직전 이월수</th><th>연번</th><th>H:M:C</th></tr></thead><tbody>{"".join(trs)}</tbody></table>', unsafe_allow_html=True)

    st.write("")
    with st.container(border=True):
        st.markdown("**⚡ 핵심 패턴 보면서 바로 조건 세팅 (AI 번호 추천 탭에 즉시 연동)**")
        carry_10 = calc_carryover_history(history, all_sorted, 10)
        c_seq, c_uniq = [], []
        for _, _, c_nums in carry_10:
            c_seq.append("(0)" if not c_nums else (str(c_nums[0]) if len(c_nums) == 1 else f"[{', '.join(map(str, c_nums))}]"))
            for n in c_nums:
                if n not in c_uniq: c_uniq.append(n)
        st.caption(f"🔁 **최근 10회 이월번호 흐름 (최신순):** {', '.join(c_seq)}  *(아래 번호를 클릭하면 제외수에 바로 추가/해제됩니다)*")

        if c_uniq:
            btn_cols = st.columns(min(len(c_uniq), 10))
            cur_exc_set = set(st.session_state.get("opt_exc_nums", []))
            for idx_b, cn in enumerate(c_uniq[:10]):
                is_ex = cn in cur_exc_set
                btn_cols[idx_b].button(
                    f"✅ {cn} 제외됨" if is_ex else f"🚫 {cn} 제외",
                    key=f"dash_exc_{cn}",
                    type="primary" if is_ex else "secondary",
                    use_container_width=True,
                    on_click=toggle_exc_num,
                    args=(cn,),
                )

        st.write("")
        q_c1, q_c2, q_c3, q_c4, q_c5 = st.columns([1.6, 1.8, 1.1, 1.1, 1.1])
        q_c1.selectbox("⚖️ 홀:짝 비율 바로 설정", ["균형 (2:4~4:2)", "3:3", "4:2", "2:4", "제한 없음"], key="opt_odd_filter")
        q_c2.selectbox("🔥 H:M:C 배분 방식", ["자동 (가중치 혼합)", "직접 비율 지정 (일부 랜덤 가능)"], key="opt_hmc_mode")
        if st.session_state.get("opt_hmc_mode") == "직접 비율 지정 (일부 랜덤 가능)":
            q_c3.selectbox("🔥 Hot", CNT_OPTS, key="opt_hmc_hot")
            q_c4.selectbox("⚖️ 중간", CNT_OPTS, key="opt_hmc_mid")
            q_c5.selectbox("❄️ Cold", CNT_OPTS, key="opt_hmc_cold")
        else:
            q_c3.caption("자동 혼합 사용 중")

    st.divider()
    gr = st.radio("📈 아래 흐름 그래프 조회 범위 빠른 선택", ["최근 10회", "최근 20회", "최근 30회"], index=1, horizontal=True)
    gn = int(gr.replace("최근 ", "").replace("회", ""))
    r_asc = sorted(all_sorted[:gn])

    ch1, ch2 = st.columns([3, 2])
    with ch1:
        st.markdown(f"#### 🌊 최근 {gn}회차 [직전 {freq_sum_n}회 출현합계] 파동 흐름")
        wd = [f"{k}회" for k in r_asc]
        ws = [sum(get_freq_counter(history, [pk for pk in all_sorted if pk < k][:freq_sum_n]).get(n, 0) for n in history[str(k)]["numbers"]) for k in r_asc]
        fw = go.Figure(go.Scatter(x=wd, y=ws, mode="lines+markers+text", text=ws, textposition="top center", line=dict(color="#2563EB", width=3)))
        fw.add_hline(y=sum(ws)/len(ws), line_dash="dash", line_color="#EF4444", annotation_text=f"평균 ({sum(ws)/len(ws):.1f})")

        cur_fsum = st.session_state.get("opt_fsum_range", (60, 110))
        if freq_sum_n == 100:
            fw.add_hrect(y0=cur_fsum[0], y1=cur_fsum[1], fillcolor="#3B82F6", opacity=0.16, line_width=1, line_color="#3B82F6", annotation_text=f"🎯 내 설정 범위 ({cur_fsum[0]}~{cur_fsum[1]})", annotation_position="top left")
        fw.update_layout(height=340, margin=dict(l=20, r=20, t=20, b=20), hovermode="x unified")
        st.plotly_chart(fw, use_container_width=True)

        st.slider("🎯 100회 출현합계 목표 범위 직접 설정 (그래프 파란 음영에 즉시 표시)", 20, 160, key="opt_fsum_range")
        if freq_sum_n != 100:
            st.caption("※ 사이드바 출현합계 기준을 100회로 두면 그래프 위에 설정 범위 음영이 표시됩니다.")

    with ch2:
        st.markdown(f"#### 🎯 구간별 평균 출현 비교 (최근 {gn}회 vs 통산)")
        sl = ["1구간(1~10)", "2구간(11~20)", "3구간(21~30)", "4구간(31~45)"]
        sr, sa = calc_section_avgs(history, all_sorted[:gn]), calc_section_avgs(history, all_sorted)
        fs = go.Figure([go.Bar(name=f"최근 {gn}회", x=sl, y=sr, marker_color="#3B82F6", text=sr, textposition="auto"), go.Bar(name="통산 평균", x=sl, y=sa, marker_color="#9CA3AF", text=sa, textposition="auto")])
        fs.update_layout(barmode="group", height=340, margin=dict(l=20, r=20, t=20, b=20), legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
        st.plotly_chart(fs, use_container_width=True)

        sc_hdr1, sc_hdr2 = st.columns([3.5, 1.5])
        sc_hdr1.markdown("**🎯 구간별 개수 지정** *(남는 자리는 랜덤)*")
        sc_hdr2.button("↺ 초기화", key="dash_rst_sec", use_container_width=True, on_click=reset_sec_opts)
        s1c, s2c, s3c, s4c = st.columns(4)
        s1c.selectbox("1구간", CNT_OPTS, key="opt_sec_1")
        s2c.selectbox("2구간", CNT_OPTS, key="opt_sec_2")
        s3c.selectbox("3구간", CNT_OPTS, key="opt_sec_3")
        s4c.selectbox("4구간", CNT_OPTS, key="opt_sec_4")
        _, sec_ok, sec_msg = parse_sec_state()
        if sec_ok: st.caption(f"✅ {sec_msg}")
        else: st.error(f"⚠️ {sec_msg}")

    st.markdown(f"#### ➕ 최근 {gn}회차 당첨번호 총합 흐름 (6개 & 7개 목표 구간 시각화)")
    sc1, sc2, sc3 = st.columns([2, 2, 3])
    sh_ex = sc1.checkbox("🟢 6개 총합 (보너스 제외)", True)
    sh_in = sc2.checkbox("🟣 7개 총합 (보너스 포함)", True)
    sc3.selectbox("🎯 총합 필터 적용 방식 (추천 탭 연동)", SUM_MODE_OPTS, key="opt_sum_mode")

    sd = [f"{k}회" for k in r_asc]
    sx = [sum(history[str(k)]["numbers"]) for k in r_asc]
    si = [sum(history[str(k)]["numbers"]) + history[str(k)]["bonus"] for k in r_asc]
    fsum_fig = go.Figure()
    cur_sum = st.session_state.get("opt_sum_range", (100, 175))
    cur_sum7 = st.session_state.get("opt_sum7_range", (125, 195))
    cur_s_mode = st.session_state.get("opt_sum_mode", "6개 총합만 적용")

    if sh_ex:
        fsum_fig.add_trace(go.Scatter(x=sd, y=sx, mode="lines+markers+text", text=sx, textposition="bottom center", line=dict(color="#10B981", width=3), name="6개 총합"))
        fsum_fig.add_hline(y=sum(sx)/len(sx), line_dash="dot", line_color="#10B981", annotation_text=f"6개 평균 ({sum(sx)/len(sx):.1f})", annotation_position="bottom right")
        if cur_s_mode in ("6개 총합만 적용", "6개+7개 모두 적용"):
            fsum_fig.add_hrect(y0=cur_sum[0], y1=cur_sum[1], fillcolor="#10B981", opacity=0.14, line_width=1, line_color="#10B981", annotation_text=f"🟢 6개 목표 ({cur_sum[0]}~{cur_sum[1]})", annotation_position="bottom left")
    if sh_in:
        fsum_fig.add_trace(go.Scatter(x=sd, y=si, mode="lines+markers+text", text=si, textposition="top center", line=dict(color="#8B5CF6", width=3), name="7개 총합"))
        fsum_fig.add_hline(y=sum(si)/len(si), line_dash="dot", line_color="#8B5CF6", annotation_text=f"7개 평균 ({sum(si)/len(si):.1f})", annotation_position="top right")
        if cur_s_mode in ("7개 총합만 적용", "6개+7개 모두 적용"):
            fsum_fig.add_hrect(y0=cur_sum7[0], y1=cur_sum7[1], fillcolor="#8B5CF6", opacity=0.14, line_width=1, line_color="#8B5CF6", annotation_text=f"🟣 7개 목표 ({cur_sum7[0]}~{cur_sum7[1]})", annotation_position="top left")
    if sh_ex or sh_in:
        fsum_fig.update_layout(height=350, margin=dict(l=20, r=20, t=25, b=20), hovermode="x unified", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
        st.plotly_chart(fsum_fig, use_container_width=True)

    sl_c1, sl_c2 = st.columns(2)
    sl_c1.slider("🟢 6개 번호 총합 목표 범위 직접 설정", 50, 220, key="opt_sum_range")
    sl_c2.slider("🟣 7개 번호 총합 목표 범위 직접 설정 (보너스 평균 23 기준 추정)", 70, 250, key="opt_sum7_range")

    wave_info = analyze_similar_sum_wave(history, all_sorted, top_k=25)
    if wave_info:
        with st.container(border=True):
            wc1, wc2 = st.columns([4.4, 1.6])
            with wc1:
                st.markdown(f"**🌊 역대 유사 파동 분석 (7개 총합 최근 흐름: `{wave_info['cur_s7']}`, 직전 대비 `{wave_info['cur_d1']:+d}`)**")
                st.markdown(
                    f"• 역대 전체에서 가장 비슷했던 **{wave_info['top_k']}건**({', '.join(wave_info['samples'])} 등)의 다음 회차 통계: **{wave_info['dir_txt']}** "
                    f"*(상승 {wave_info['up_pct']:.0f}% / 하락 {wave_info['down_pct']:.0f}%)*"
                )
                st.markdown(
                    f"• **유도 핵심 밀집 구간:** 🟢 6개 총합 **`{wave_info['rec_s6'][0]} ~ {wave_info['rec_s6'][1]}`**  |  "
                    f"🟣 7개 총합 **`{wave_info['rec_s7'][0]} ~ {wave_info['rec_s7'][1]}`**"
                )
            with wc2:
                st.write("")
                st.button("✨ 유도 구간 바로 적용", type="primary", use_container_width=True, on_click=apply_wave_ranges, args=(wave_info["rec_s6"], wave_info["rec_s7"]))

    st.divider()

    st.markdown(f"#### 🔢 끝수(일의 자리) 기간별 트렌드 & 같은 끝수(동끝) 흐름")
    ld_c1, ld_c2 = st.columns(2)
    with ld_c1:
        ld_period_opts = [f"최근 {gn}회", "최근 100회", "최근 500회", f"최근 {custom_draw}회", "통산 전체"]
        ld_p_sel = st.radio("0끝~9끝 조회 기간 선택", ld_period_opts, index=0, horizontal=True, key="dash_ld_period")
        if ld_p_sel == f"최근 {gn}회": ld_keys = r_asc
        elif ld_p_sel == "최근 100회": ld_keys = all_sorted[:100]
        elif ld_p_sel == "최근 500회": ld_keys = all_sorted[:500]
        elif ld_p_sel == f"최근 {custom_draw}회": ld_keys = all_sorted[:custom_draw]
        else: ld_keys = all_sorted

        ld_cnt = Counter(n % 10 for k in ld_keys for n in history[str(k)]["numbers"])
        ld_x = list(range(10))
        ld_y = [ld_cnt.get(d, 0) for d in ld_x]
        top_ld = set(sorted(ld_x, key=lambda d: (-ld_cnt.get(d, 0), d))[:2])
        bot_ld = set(sorted(ld_x, key=lambda d: (ld_cnt.get(d, 0), d))[:2])
        ld_colors = ["#DC2626" if d in top_ld else ("#2563EB" if d in bot_ld else "#94A3B8") for d in ld_x]
        ld_texts = [f"<b>{ld_cnt.get(d, 0)}</b>" if (d in top_ld or d in bot_ld) else str(ld_cnt.get(d, 0)) for d in ld_x]
        fig_ld1 = go.Figure(go.Bar(x=[f"{d}끝" for d in ld_x], y=ld_y, marker_color=ld_colors, text=ld_texts, textposition="outside"))
        fig_ld1.update_layout(title=f"[{ld_p_sel}] 0끝~9끝 출현 빈도 (🔴상위2 / 🔵하위2)", height=310, margin=dict(l=20, r=20, t=40, b=20), yaxis_title="출현 횟수")
        st.plotly_chart(fig_ld1, use_container_width=True)

        cur_max_ld = st.session_state.get("opt_max_last_digit", 2)
        sp_c1, sp_c2 = st.columns([3, 2])
        sp_c1.multiselect("🎯 특정 끝수(N끝) 제한 선택", list(range(10)), format_func=lambda d: f"{d}끝", key="opt_spec_ld_digits", placeholder="제한할 끝수 선택 (예: 3끝)")
        sp_c2.selectbox("선택한 N끝 최대 허용", list(range(cur_max_ld + 1)), format_func=lambda x: "0개 (완전 제외)" if x == 0 else f"최대 {x}개", key="opt_spec_ld_max", help=f"전체 동끝 최대 허용({cur_max_ld}개) 이하로 자동 제한")

    with ld_c2:
        st.write(""); st.write("")
        ld_drws = [f"{k}회" for k in r_asc]
        ld_max_vals, ld_hovers = [], []
        for k in r_asc:
            nums_k = history[str(k)]["numbers"]
            c_ld_k = Counter(n % 10 for n in nums_k)
            ld_max_vals.append(c_ld_k.most_common(1)[0][1])
            dups = [f"{d}끝({','.join(str(x) for x in nums_k if x % 10 == d)})" for d, cnt in sorted(c_ld_k.items()) if cnt >= 2]
            ld_hovers.append(", ".join(dups) if dups else "동끝 없음")
        dup_rate = sum(1 for v in ld_max_vals if v >= 2) / len(ld_max_vals) * 100 if ld_max_vals else 0
        ld_bar_cols = ["#94A3B8" if v == 1 else ("#10B981" if v == 2 else "#F59E0B") for v in ld_max_vals]
        fig_ld2 = go.Figure(go.Bar(
            x=ld_drws, y=ld_max_vals, marker_color=ld_bar_cols,
            text=[f"{v}동끝" if v >= 2 else "-" for v in ld_max_vals], textposition="outside",
            hovertext=ld_hovers, hovertemplate="<b>%{x}</b><br>%{hovertext}<extra></extra>",
        ))
        fig_ld2.update_layout(
            title=f"[최근 {gn}회] 회차별 같은 끝수(동끝) 흐름 (출현율 {dup_rate:.0f}%)", height=310,
            margin=dict(l=20, r=20, t=40, b=20),
            yaxis=dict(range=[0, 4.5], tickvals=[1, 2, 3, 4], ticktext=["없음", "2동끝", "3동끝", "4동끝"]),
        )
        st.plotly_chart(fig_ld2, use_container_width=True)

        st.selectbox("🎯 전체 같은 끝수(동끝) 최대 허용 바로 설정 (추천 탭 연동)", [1, 2, 3, 4], format_func=lambda x: f"최대 {x}개 ({'동끝 제외' if x==1 else f'{x}동끝까지 허용'})", key="opt_max_last_digit")

    ld_100 = Counter(n % 10 for k in all_sorted[:100] for n in history[str(k)]["numbers"])
    ld_500 = Counter(n % 10 for k in all_sorted[:500] for n in history[str(k)]["numbers"])
    ld_cus = Counter(n % 10 for k in all_sorted[:custom_draw] for n in history[str(k)]["numbers"])
    ld_all = Counter(n % 10 for k in all_sorted for n in history[str(k)]["numbers"])
    ld_comp_rows = [
        {"기간": "최근 100회", **{f"{d}끝": ld_100.get(d, 0) for d in range(10)}},
        {"기간": "최근 500회", **{f"{d}끝": ld_500.get(d, 0) for d in range(10)}},
        {"기간": f"최근 {custom_draw}회", **{f"{d}끝": ld_cus.get(d, 0) for d in range(10)}},
        {"기간": "통산 전체", **{f"{d}끝": ld_all.get(d, 0) for d in range(10)}},
    ]
    st.dataframe(pd.DataFrame(ld_comp_rows), use_container_width=True, hide_index=True)

    st.divider()

    st.markdown(f"#### 📊 1~45번 번호별 출현 빈도 분포 (🟢 {latest_drw}회 당첨6 · 🟣 보너스 · 🔴 상위6 · 🔵 하위6)")
    pc = st.radio("조회 기간 선택", ["최근 100회", "최근 500회", f"최근 {custom_draw}회", "통산 전체"], horizontal=True)
    sk = all_sorted[:100] if pc == "최근 100회" else (all_sorted[:500] if pc == "최근 500회" else (all_sorted[:custom_draw] if pc == f"최근 {custom_draw}회" else all_sorted))
    csel = get_freq_counter(history, sk)
    nx = list(range(1, 46))
    t6, b6 = set(sorted(nx, key=lambda n: (-csel.get(n, 0), n))[:6]), set(sorted(nx, key=lambda n: (csel.get(n, 0), n))[:6])
    win6_set, bonus_n = set(latest_info["numbers"]), latest_info["bonus"]
    win7_avg = sum(csel.get(n, 0) for n in (latest_info["numbers"] + [bonus_n])) / 7.0

    bar_cols, bar_txts = [], []
    for n in nx:
        cnt_n = csel.get(n, 0)
        if n in win6_set: bar_cols.append("#10B981"); bar_txts.append(f"<b>★{cnt_n}</b>")
        elif n == bonus_n: bar_cols.append("#8B5CF6"); bar_txts.append(f"<b>+B {cnt_n}</b>")
        elif n in t6: bar_cols.append("#DC2626"); bar_txts.append(f"<b>{cnt_n}</b>")
        elif n in b6: bar_cols.append("#2563EB"); bar_txts.append(f"<b>{cnt_n}</b>")
        else: bar_cols.append("#94A3B8"); bar_txts.append(str(cnt_n))

    fb = go.Figure(go.Bar(x=[f"{n}번" for n in nx], y=[csel.get(n, 0) for n in nx], marker_color=bar_cols, text=bar_txts, textposition="outside"))
    fb.add_hline(y=win7_avg, line_dash="dash", line_color="#10B981", line_width=2, annotation_text=f"★ 제 {latest_drw}회 당첨 7개 평균 ({win7_avg:.1f}회)", annotation_position="top right")
    fb.update_layout(height=380, margin=dict(l=20, r=20, t=35, b=20), yaxis_title="출현 횟수", xaxis_tickangle=-45)
    st.plotly_chart(fb, use_container_width=True)

# ==========================================
# PAGE 2: AI 번호 추천
# ==========================================
elif cur_page == PAGES[1]:
    h1, h2, h3 = st.columns([5, 1.5, 1.5])
    h1.markdown(f"#### 🎯 제 {latest_drw + 1}회 나만의 전략 번호 추출기")
    if h2.button("💾 임시저장", use_container_width=True): save_web_state(); st.toast("임시저장 완료!", icon="💾")
    h3.button("🔄 전체 초기화", use_container_width=True, on_click=reset_all_opts)

    rec_cond = diagnose_next_draw_conditions(history, all_sorted)
    with st.container(border=True):
        r1, r2 = st.columns([4, 1.4])
        with r1:
            st.markdown(f"**🧠 제 {latest_drw + 1}회 데이터 기반 추천 조건 진단**")
            for rt in rec_cond["reasons"]: st.caption(f"• {rt}")
        with r2:
            st.write("")
            st.button("✨ 내 조건에 적용", type="primary", use_container_width=True, on_click=apply_recommended_opts, args=(rec_cond,))

    learn_data = st.session_state.get("ai_learning")
    with st.container(border=True):
        lc1, lc2 = st.columns([4.2, 1.8])
        if learn_data:
            safe_sum = learn_data["summary"].replace("~", "-")
            use_learning = lc1.checkbox(f"🧠 학습/실전복기 보정 가중치 AI 추천에 반영 ({safe_sum})", key="opt_use_learning")
            lc2.button("🧠 오답노트 / 재학습", use_container_width=True, on_click=nav_to, args=(PAGES[2], ""))
        else:
            use_learning = False
            lc1.info("💡 아직 AI 학습/복기 기록이 없습니다. 모의 학습이나 구매 복기에서 가중치를 반영해 보세요!")
            lc2.button("🧠 AI 모의 학습 하러가기", type="primary", use_container_width=True, on_click=nav_to, args=(PAGES[2], ""))

    ai_base_opts = ["통산", f"{custom_draw}회", "500회", "100회"]
    if st.session_state.get("opt_ai_base") not in ai_base_opts: st.session_state["opt_ai_base"] = "통산"

    with st.container(border=True):
        bh1, bh2 = st.columns([6, 1.2])
        bh1.markdown("**⚙️ 기본 추천 설정 (총 5게임 고정 · 자동 배분)**")
        bh2.button("↺ 기본 초기화", key="rst_b", use_container_width=True, on_click=reset_basic_opts)

        co1, co2, co3 = st.columns(3)
        recent_n = co1.selectbox("Hot/Mid/Cold 기준 회차", [10, 30, 50, 100], key="opt_recent_n")
        logic_type = co2.selectbox("내 조건 기본 성향", ["Hot+Cold 혼합", "Hot 중심", "Cold 중심"], key="opt_logic_type")
        ai_base = co3.selectbox("AI 수렴 기준 기간", ai_base_opts, key="opt_ai_base")

        gc1, gc2, gc3 = st.columns(3)
        with gc3:
            inc_wave = st.checkbox("🌟 AI 파동 분석 특별 1조합 포함", key="opt_inc_wave")
        max_ai = 4 if inc_wave else 5
        if st.session_state.get("opt_ai_game_cnt", 0) > max_ai:
            st.session_state["opt_ai_game_cnt"] = max_ai
        ai_game_cnt = gc1.slider("🤖 AI 추천 게임 수", 0, max_ai, key="opt_ai_game_cnt")
        user_game_cnt = max_ai - ai_game_cnt
        with gc2:
            st.metric("👤 내 조건 맞춤 게임 수 (자동 배분)", f"{user_game_cnt} 게임")
        with gc3:
            if st.session_state.get("opt_ai_exc_cnt", 0) > ai_game_cnt:
                st.session_state["opt_ai_exc_cnt"] = ai_game_cnt
            if ai_game_cnt > 0:
                ai_exc_cnt = st.selectbox("AI 중 내 제외수 적용 게임 수", list(range(ai_game_cnt + 1)), format_func=lambda x: f"{x}게임 제외수 적용 (순수 AI {ai_game_cnt - x}게임)", key="opt_ai_exc_cnt")
            else:
                ai_exc_cnt = 0
            wave_lbl = " + 파동 1" if inc_wave else ""
            st.caption(f"총 추출: **5게임 고정** (AI {ai_game_cnt}{wave_lbl} + 내 조건 {user_game_cnt})")

        st.divider()
        hh1, hh2 = st.columns([6, 1.2])
        hh1.markdown("**🔥⚖️❄️ Hot / 중간(Mid) / Cold 비율 설정 (내 조건 적용)**")
        hh2.button("↺ 비율 초기화", key="rst_h", use_container_width=True, on_click=reset_hmc_opts)
        hc1, hc2 = st.columns(2)
        hmc_split_mode = hc1.selectbox("그룹 분할 기준", ["15 / 15 / 15 균등", "10 / 25 / 10 집중"], key="opt_hmc_split")
        hmc_mode = hc2.selectbox("배분 방식", ["자동 (가중치 혼합)", "직접 비율 지정 (일부 랜덤 가능)"], key="opt_hmc_mode")

        if hmc_mode == "직접 비율 지정 (일부 랜덤 가능)":
            q1, q2, q3, q4 = st.columns([1.2, 1.2, 1.2, 2.4])
            q1.selectbox("🔥 Hot", CNT_OPTS, key="opt_hmc_hot")
            q2.selectbox("⚖️ 중간", CNT_OPTS, key="opt_hmc_mid")
            q3.selectbox("❄️ Cold", CNT_OPTS, key="opt_hmc_cold")
            hmc_ratio_tuple, hmc_valid, hmc_msg = parse_hmc_state()
            with q4:
                st.write(""); st.write("")
                if not hmc_valid: st.error(hmc_msg)
                elif hmc_ratio_tuple is None: st.info(hmc_msg)
                else: st.success(hmc_msg)
        else:
            hmc_ratio_tuple, hmc_valid = None, True

        st.divider()
        nh1, nh2 = st.columns([6, 1.2])
        nh1.markdown("**📌 고정수 / 제외수 지정 & 🤝 궁합수 · 💔 견우직녀수 분석**")
        nh2.button("↺ 번호 초기화", key="rst_n", use_container_width=True, on_click=reset_num_opts)
        cn1, cn2 = st.columns(2)
        inc_nums = cn1.multiselect("📌 고정수 (최대 3개)", list(range(1, 46)), max_selections=3, key="opt_inc_nums")
        st.session_state["opt_exc_nums"] = [n for n in st.session_state.get("opt_exc_nums", []) if n not in inc_nums]
        exc_nums = cn2.multiselect("🚫 제외수 (최대 10개)", [n for n in range(1, 46) if n not in inc_nums], max_selections=10, key="opt_exc_nums")

        if inc_nums:
            comps, rivals = calc_companion_and_rival(history, all_sorted, inc_nums)
            cr1, cr2 = st.columns(2)
            with cr1:
                st.caption(f"🤝 **고정수 {inc_nums}의 역대 단짝(궁합수) Top 5** *(클릭 시 고정수 추가)*")
                cc_cols = st.columns(5)
                for idx_c, (cn_num, co_c) in enumerate(comps):
                    cc_cols[idx_c].button(f"➕ {cn_num} ({co_c}회)", key=f"add_comp_{cn_num}", use_container_width=True, on_click=add_to_inc, args=([cn_num],), disabled=(len(inc_nums) >= 3))
            with cr2:
                st.caption(f"💔 **고정수 {inc_nums}의 역대 견우직녀(상극수) Top 5** *(클릭 시 제외수 추가)*")
                rv_cols = st.columns(5)
                cur_exc_s = set(exc_nums)
                for idx_r, (rv_num, rv_c) in enumerate(rivals):
                    is_ex = rv_num in cur_exc_s
                    rv_cols[idx_r].button(f"{'✅' if is_ex else '🚫'} {rv_num} ({rv_c}회)", key=f"add_rival_{rv_num}", type="primary" if is_ex else "secondary", use_container_width=True, on_click=toggle_exc_num, args=(rv_num,))
        else:
            st.caption("💡 고정수를 1개 이상 선택하면 역대 **단짝(궁합수) Top 5**와 **견우직녀(상극수) Top 5**가 자동으로 표시됩니다.")

        carry_10 = calc_carryover_history(history, all_sorted, 10)
        c_seq_parts, c_10_uniq = [], []
        for _, _, c_nums in carry_10:
            c_seq_parts.append("(0)" if not c_nums else (str(c_nums[0]) if len(c_nums) == 1 else f"[{', '.join(map(str, c_nums))}]"))
            for n in c_nums:
                if n not in c_10_uniq: c_10_uniq.append(n)
        st.info(f"💡 **최근 10회차 이월번호 흐름 (최신순):** {', '.join(c_seq_parts)}")
        if c_10_uniq:
            tc1, tc2 = st.columns([4.5, 1.5])
            sel_carry_exc = tc1.multiselect("제외수에 추가할 이월번호 선택", c_10_uniq, key="sel_carry_exc_pick", label_visibility="collapsed", placeholder="위 이월번호 중 제외할 번호를 선택하세요")
            tc2.button("➕ 선택 번호 제외수 추가", use_container_width=True, on_click=add_carry_to_exc, args=(sel_carry_exc,))

    with st.container(border=True):
        af1, af2 = st.columns([6, 1.2])
        af1.markdown("**🔬 역대 1등 패턴 고급 필터 & 구간·끝수·멸구간·미출현 지정 (내 조건 적용)**")
        af2.button("↺ 필터 초기화", key="rst_a", use_container_width=True, on_click=reset_adv_opts)
        j1, j2, j3, _ = st.columns([1.6, 1.8, 2.0, 1.6])
        j1.button("📊 총합 흐름 보기", use_container_width=True, on_click=nav_to, args=(PAGES[0], "최근 당첨번호 총합 흐름"))
        j2.button("🌊 출현합계 파동 보기", use_container_width=True, on_click=nav_to, args=(PAGES[0], "출현합계 파동 흐름"))
        j3.button("📋 홀짝·이월수·연번 표 보기", use_container_width=True, on_click=nav_to, args=(PAGES[0], "최근 패턴 표"))

        sm1, sm2, sm3 = st.columns([1.6, 2.2, 2.2])
        sum_mode = sm1.selectbox("🎯 총합 필터 적용 방식", SUM_MODE_OPTS, key="opt_sum_mode")
        sum_range = sm2.slider("🟢 6개 번호 총합 구간 (권장: 100~175)", 50, 220, key="opt_sum_range", disabled=(sum_mode in ("7개 총합만 적용", "적용 안 함")))
        sum7_range = sm3.slider("🟣 7개 번호 총합 구간 (보너스 평균 23 추정)", 70, 250, key="opt_sum7_range", disabled=(sum_mode in ("6개 총합만 적용", "적용 안 함")))

        f2, f3, f_sp = st.columns(3)
        fsum_range = f2.slider("100회 출현합계 구간 (권장: 60~110)", 20, 160, key="opt_fsum_range")
        ac_range = f3.slider("AC값 복잡도 (권장: 7~10)", 0, 10, key="opt_ac_range", help="6개 번호가 얼마나 불규칙하게 섞였는지 0~10점으로 표시")
        spread_range = f_sp.slider("📏 번호 폭 (최대-최소, 권장: 25~42)", 5, 44, key="opt_spread_range", help="가장 큰 번호와 가장 작은 번호의 차이")

        f4, f5, f6, f7 = st.columns(4)
        odd_filter = f4.selectbox("홀:짝 비율", ["균형 (2:4~4:2)", "3:3", "4:2", "2:4", "제한 없음"], key="opt_odd_filter")
        carry_filter = f5.selectbox("직전 회차 이월수", ["제한 없음", "1~2개 포함", "1개 포함", "0개 (이월수 제외)"], key="opt_carry_filter")
        max_consec = f6.selectbox("연속 번호 최대 허용", [0, 1, 2, 3], format_func=lambda x: f"최대 {x}쌍", key="opt_max_consec")
        max_last_digit = f7.selectbox("전체 같은 끝수(동끝) 최대 허용", [1, 2, 3, 4], format_func=lambda x: f"최대 {x}개", key="opt_max_last_digit")

        if st.session_state.get("opt_spec_ld_max", 1) > max_last_digit:
            st.session_state["opt_spec_ld_max"] = max_last_digit
        nf1, nf2, nf3, nf4 = st.columns([1.8, 1.8, 2.0, 1.4])
        long_absent_filter = nf1.selectbox(f"⏳ 장기 미출현수(10주+ / {len(long_absent_set)}개)", ABSENT_FILTER_OPTS, key="opt_long_absent_filter")
        empty_sec_filter = nf2.selectbox("🕳️ 멸구간(0개인 구간) 조건", EMPTY_SEC_OPTS, key="opt_empty_sec_filter")
        spec_ld_digits = nf3.multiselect("🎯 특정 끝수(N끝) 제한", list(range(10)), format_func=lambda d: f"{d}끝", key="opt_spec_ld_digits", placeholder="예: 3끝")
        spec_ld_max = nf4.selectbox("N끝 최대 허용", list(range(max_last_digit + 1)), format_func=lambda x: "0개(제외)" if x == 0 else f"최대 {x}개", key="opt_spec_ld_max")

        st.divider()
        sc1, sc2, sc3, sc4, sc5 = st.columns([1.2, 1.2, 1.2, 1.2, 2.2])
        sc1.selectbox("🎯 1구간(1~10)", CNT_OPTS, key="opt_sec_1")
        sc2.selectbox("🎯 2구간(11~20)", CNT_OPTS, key="opt_sec_2")
        sc3.selectbox("🎯 3구간(21~30)", CNT_OPTS, key="opt_sec_3")
        sc4.selectbox("🎯 4구간(31~45)", CNT_OPTS, key="opt_sec_4")
        sec_ratio_tuple, sec_valid, sec_msg = parse_sec_state()
        with sc5:
            st.write(""); st.write("")
            if sec_valid: st.caption(f"✅ 구간 설정: {sec_msg}")
            else: st.error(f"⚠️ {sec_msg}")

    a1, a2, a3 = st.columns([3, 1.2, 3])
    b_single = a1.button("🎲 1회 바로 추출하기", type="primary", use_container_width=True)
    sim_n = a2.number_input("반복", 10, 300, step=10, key="opt_sim_n", label_visibility="collapsed")
    b_sim = a3.button(f"🚀 나 대신 {sim_n}회 자동 돌리기", use_container_width=True)

    if b_single or b_sim:
        if user_game_cnt > 0 and (not hmc_valid or not sec_valid): st.error("Hot/Mid/Cold 또는 구간별 비율 설정을 확인해 주세요!")
        else:
            st.session_state.backtest_rows = None
            hs, ms, cs = split_hot_mid_cold(history, all_sorted[:recent_n], hmc_split_mode)
            c100 = get_freq_counter(history, all_sorted[:100])
            active_learn = learn_data if use_learning else None
            ai_w, ai_r = compute_ai_weights(history, all_sorted, ai_base, custom_draw, active_learn, hs, ms, cs)
            hmc_desc = f"H:M:C {':'.join('랜덤' if v is None else str(v) for v in hmc_ratio_tuple)}" if hmc_ratio_tuple else logic_type
            sec_desc = f" / 구간({':'.join('R' if v is None else str(v) for v in sec_ratio_tuple)})" if sec_ratio_tuple else ""

            ai_exc_n = min(ai_exc_cnt, ai_game_cnt)
            ai_pure_n = ai_game_cnt - ai_exc_n

            if b_single:
                res_list, err_m = [], ""
                for _ in range(ai_exc_n):
                    c = generate_single_combo(rec_cond["logic_type"], hs, ms, cs, [], exc_nums, c100, latest_info["numbers"], rec_cond["sum_range"], (55, 115), (7, 10), 1, 2, rec_cond["odd_filter"], rec_cond["carry_filter"], custom_weights=ai_w)
                    if c: c["tag"], c["reason"] = f"🤖 AI 추천 + 내 제외수 ({ai_base})", f"{ai_r} / 진단({rec_cond['logic_type']})"; res_list.append(c)
                    else: err_m = "AI(제외수 적용) 조합 생성 실패"; break
                if not err_m:
                    for _ in range(ai_pure_n):
                        c = generate_single_combo(rec_cond["logic_type"], hs, ms, cs, [], [], c100, latest_info["numbers"], rec_cond["sum_range"], (55, 115), (7, 10), 1, 2, rec_cond["odd_filter"], rec_cond["carry_filter"], custom_weights=ai_w)
                        if c: c["tag"], c["reason"] = f"🤖 AI 순수 추천 ({ai_base})", f"{ai_r} / 진단({rec_cond['logic_type']})"; res_list.append(c)
                        else: err_m = "AI 순수 조합 생성 실패"; break
                if not err_m and inc_wave:
                    wp = make_ai_special_wave_pick(history, all_sorted, c100, hs, ms, cs, active_learn, [])
                    if wp: res_list.append(wp)
                    else: err_m = "AI 파동 특별 조합 생성 실패"
                if not err_m:
                    for _ in range(user_game_cnt):
                        c = generate_single_combo(
                            logic_type, hs, ms, cs, inc_nums, exc_nums, c100, latest_info["numbers"],
                            sum_range, fsum_range, ac_range, max_consec, max_last_digit, odd_filter, carry_filter,
                            hmc_ratio=hmc_ratio_tuple, sec_ratio=sec_ratio_tuple,
                            sum_mode=sum_mode, sum7_range=sum7_range,
                            spec_ld_digits=spec_ld_digits, spec_ld_max=spec_ld_max,
                            long_absent_set=long_absent_set, long_absent_filter=long_absent_filter,
                            empty_sec_filter=empty_sec_filter, spread_range=spread_range,
                        )
                        if c: c["tag"], c["reason"] = f"👤 내 조건 맞춤 ({hmc_desc}{sec_desc})", f"{hmc_desc}{sec_desc} / {sum_mode} / 폭 {c['spread']}"; res_list.append(c)
                        else: err_m = "내 조건이 너무 까다롭습니다. 필터(총합/구간/끝수/멸구간)를 조금 완화해 보세요!"; break
                if err_m: st.error(f"⚠️ {err_m}")
                else:
                    st.session_state.extracted_games = res_list
                    st.session_state.sim_top6, st.session_state.sim_total_runs = [], 0
            else:
                anim, bar = st.empty(), st.progress(0)
                t_steps = (sim_n if ai_exc_n > 0 else 0) + (sim_n if ai_pure_n > 0 else 0) + (sim_n if user_game_cnt > 0 else 0)
                t_steps = max(1, t_steps)
                delay = 0.1 if t_steps <= 60 else max(0.015, 5.5 / t_steps)
                step, final_r, t_cnt, t_runs, err_m = 0, [], Counter(), 0, ""

                if ai_exc_n > 0:
                    pool, cnt = [], Counter()
                    for i_s in range(1, sim_n + 1):
                        c = generate_single_combo(rec_cond["logic_type"], hs, ms, cs, [], exc_nums, c100, latest_info["numbers"], rec_cond["sum_range"], (55, 115), (7, 10), 1, 2, rec_cond["odd_filter"], rec_cond["carry_filter"], custom_weights=ai_w)
                        step += 1
                        if c:
                            pool.append(c); cnt.update(c["numbers"])
                            anim.markdown(f'<div class="sim-box"><div style="font-size:14px;color:#94A3B8;margin-bottom:8px;">🤖 AI(제외수 적용) 추첨 중... ({i_s}/{sim_n})</div>{render_balls(c["numbers"])}</div>', unsafe_allow_html=True)
                        bar.progress(min(1.0, step / t_steps)); time.sleep(delay)
                    if not pool: err_m = "AI(제외수 적용) 시뮬레이션 실패"
                    else:
                        t_cnt.update(cnt); t_runs += len(pool)
                        seen, sc = set(), []
                        for c in pool:
                            kt = tuple(c["numbers"])
                            if kt in seen: continue
                            seen.add(kt); c["sim_score"] = sum(cnt[n] for n in c["numbers"])
                            c["tag"], c["reason"] = f"🤖 AI+제외수 {len(pool)}회 엄선 ({ai_base})", f"합의도 {c['sim_score']}점 | {ai_r}"
                            sc.append(c)
                        sc.sort(key=lambda x: x["sim_score"], reverse=True); final_r.extend(sc[:ai_exc_n])

                if not err_m and ai_pure_n > 0:
                    pool, cnt = [], Counter()
                    for i_s in range(1, sim_n + 1):
                        c = generate_single_combo(rec_cond["logic_type"], hs, ms, cs, [], [], c100, latest_info["numbers"], rec_cond["sum_range"], (55, 115), (7, 10), 1, 2, rec_cond["odd_filter"], rec_cond["carry_filter"], custom_weights=ai_w)
                        step += 1
                        if c:
                            pool.append(c); cnt.update(c["numbers"])
                            anim.markdown(f'<div class="sim-box"><div style="font-size:14px;color:#94A3B8;margin-bottom:8px;">🤖 순수 AI 추첨 중... ({i_s}/{sim_n})</div>{render_balls(c["numbers"])}</div>', unsafe_allow_html=True)
                        bar.progress(min(1.0, step / t_steps)); time.sleep(delay)
                    if not pool: err_m = "순수 AI 시뮬레이션 실패"
                    else:
                        t_cnt.update(cnt); t_runs += len(pool)
                        seen, sc = set(), []
                        for c in pool:
                            kt = tuple(c["numbers"])
                            if kt in seen: continue
                            seen.add(kt); c["sim_score"] = sum(cnt[n] for n in c["numbers"])
                            c["tag"], c["reason"] = f"🤖 순수 AI {len(pool)}회 엄선 ({ai_base})", f"합의도 {c['sim_score']}점 | {ai_r}"
                            sc.append(c)
                        sc.sort(key=lambda x: x["sim_score"], reverse=True); final_r.extend(sc[:ai_pure_n])

                if not err_m and inc_wave:
                    wp = make_ai_special_wave_pick(history, all_sorted, c100, hs, ms, cs, active_learn, [])
                    if wp: final_r.append(wp); t_cnt.update(wp["numbers"])
                    else: err_m = "AI 파동 특별 조합 생성 실패"

                if not err_m and user_game_cnt > 0:
                    pool, cnt = [], Counter()
                    for i_s in range(1, sim_n + 1):
                        c = generate_single_combo(
                            logic_type, hs, ms, cs, inc_nums, exc_nums, c100, latest_info["numbers"],
                            sum_range, fsum_range, ac_range, max_consec, max_last_digit, odd_filter, carry_filter,
                            hmc_ratio=hmc_ratio_tuple, sec_ratio=sec_ratio_tuple,
                            sum_mode=sum_mode, sum7_range=sum7_range,
                            spec_ld_digits=spec_ld_digits, spec_ld_max=spec_ld_max,
                            long_absent_set=long_absent_set, long_absent_filter=long_absent_filter,
                            empty_sec_filter=empty_sec_filter, spread_range=spread_range,
                        )
                        step += 1
                        if c:
                            pool.append(c); cnt.update(c["numbers"])
                            anim.markdown(f'<div class="sim-box"><div style="font-size:14px;color:#94A3B8;margin-bottom:8px;">👤 내 조건 추첨 중... ({i_s}/{sim_n})</div>{render_balls(c["numbers"])}</div>', unsafe_allow_html=True)
                        bar.progress(min(1.0, step / t_steps)); time.sleep(delay)
                    if not pool: err_m = "내 조건 시뮬레이션 실패 (조건을 조금 완화해 주세요)"
                    else:
                        t_cnt.update(cnt); t_runs += len(pool)
                        seen, sc = set(), []
                        for c in pool:
                            kt = tuple(c["numbers"])
                            if kt in seen: continue
                            seen.add(kt); c["sim_score"] = sum(cnt[n] for n in c["numbers"])
                            c["tag"], c["reason"] = f"👤 내 조건 {len(pool)}회 엄선 ({hmc_desc}{sec_desc})", f"합의도 {c['sim_score']}점 | {sum_mode}"
                            sc.append(c)
                        sc.sort(key=lambda x: x["sim_score"], reverse=True); final_r.extend(sc[:user_game_cnt])
                anim.empty(); bar.empty()
                if err_m: st.error(f"⚠️ {err_m}")
                else:
                    st.session_state.extracted_games = final_r
                    st.session_state.sim_top6 = sorted([n for n, _ in t_cnt.most_common(6)]) if t_runs > 0 else []
                    st.session_state.sim_total_runs = t_runs

    if st.session_state.get("sim_top6"):
        with st.container(border=True):
            st.markdown(f"**🔥 [총 {st.session_state.sim_total_runs}회 시뮬레이션] 최다 선택 TOP 6**")
            st.markdown(render_balls(st.session_state.sim_top6), unsafe_allow_html=True)

    if st.session_state.extracted_games:
        rh1, rh2 = st.columns([4, 2])
        rh1.markdown(f"#### ✨ 추천 번호 추출 결과 (총 {len(st.session_state.extracted_games)}게임)")
        if rh2.button(f"⏪ 역대 전 회차({len(all_sorted)}회) 백테스트", use_container_width=True):
            st.session_state.backtest_rows = backtest_combos_all_history(st.session_state.extracted_games, history, all_sorted)

        if st.session_state.get("backtest_rows"):
            with st.container(border=True):
                st.markdown(f"**⏪ 역대 1회~{latest_drw}회 전체 백테스트 성적표**")
                st.dataframe(pd.DataFrame(st.session_state.backtest_rows), use_container_width=True, hide_index=True)

        for idx, g in enumerate(st.session_state.extracted_games, 1):
            with st.container(border=True):
                cl, cr = st.columns([3, 4])
                cl.markdown(f"**게임 {idx}** · `{g['tag']}`")
                cl.markdown(render_balls(g["numbers"]), unsafe_allow_html=True)
                sp_v = g.get("spread", g["numbers"][-1] - g["numbers"][0])
                cr.markdown(f'<span class="badge">H:M:C {g.get("hmc","-")}</span><span class="badge">구간 {g["sec"]}</span><span class="badge">6개합 {g["sum"]}</span><span class="badge">추정7합 {g.get("est_sum7", g["sum"]+23)}</span><span class="badge">폭 {sp_v}</span><span class="badge">AC {g["ac"]}</span><span class="badge">홀짝 {g["odd_even"]}</span><span class="badge">이월 {g["carry"]}개</span>', unsafe_allow_html=True)
                cr.caption(f"💡 {g['reason']}")

        with st.container(border=True):
            st.markdown(f"**🛒 제 {latest_drw + 1}회 구매 확정 및 선택 이유 기록**")
            pre_memo = st.text_input("선택 이유 / 상황 메모", placeholder="예: 유사 파동 + 궁합/견우직녀 + 장기미출현 필터 적용", key="purchase_pre_memo")
            inc_t6 = st.checkbox("🔥 시뮬레이션 최다 선택 TOP 6도 구매 게임으로 추가 저장", False) if st.session_state.get("sim_top6") else False
            if st.button(f"✅ 제 {latest_drw + 1}회 구매 내역으로 저장하기", type="primary", use_container_width=True):
                c100_n = get_freq_counter(history, all_sorted[:100])
                gs = [{"game_no": i, "numbers": g["numbers"], "sum": g["sum"], "sum_100": g["fsum100"], "odd_even": g["odd_even"], "setting": f"{g['tag']} - {g['reason']}"} for i, g in enumerate(st.session_state.extracted_games, 1)]
                if inc_t6 and st.session_state.get("sim_top6"):
                    t6 = st.session_state.sim_top6
                    oc = sum(n % 2 != 0 for n in t6)
                    gs.append({"game_no": len(gs)+1, "numbers": t6, "sum": sum(t6), "sum_100": sum(c100_n.get(n,0) for n in t6), "odd_even": f"{oc}:{6-oc}", "setting": f"🔥 시뮬레이션({st.session_state.sim_total_runs}회) 최다 선택 TOP 6"})
                snapshot = {
                    "sum_mode": sum_mode, "sum_range": list(sum_range), "sum7_range": list(sum7_range),
                    "odd_filter": odd_filter, "carry_filter": carry_filter,
                    "inc_nums": inc_nums, "exc_nums": exc_nums, "logic_type": logic_type,
                    "recent_n": recent_n, "hmc_split": hmc_split_mode,
                }
                st.session_state.purchases.append({
                    "draw_no": latest_drw+1, "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "memo": pre_memo.strip(), "review_memo": "", "games": gs,
                    "sim_top6": st.session_state.get("sim_top6", []), "sim_total_runs": st.session_state.get("sim_total_runs", 0),
                    "strategy_snapshot": snapshot,
                })
                save_json(PURCHASE_FILE, st.session_state.purchases)
                st.success(f"🎉 제 {latest_drw + 1}회 구매 기록({len(gs)}게임) 및 예측 조건이 저장되었습니다!")

# ==========================================
# PAGE 3: 🧠 AI 모의 학습 & 오답노트
# ==========================================
elif cur_page == PAGES[2]:
    st.markdown("#### 🧠 AI 과거 회차 블라인드 모의 학습 & 자동 오답노트")
    st.caption("과거 회차를 당첨 번호를 모르는 상태로 되돌려 모의 추첨합니다. AI 자동 기준 또는 내가 세팅한 추천 조건을 그대로 가져와 검증할 수 있습니다.")

    with st.container(border=True):
        lm_c1, lm_c2 = st.columns([3.2, 2.8])
        learn_mode = lm_c1.radio("🎯 모의 학습 기준 선택", LEARN_MODE_OPTS, horizontal=True, key="opt_learn_mode", disabled=st.session_state.auto_learn_running)
        with lm_c2:
            if learn_mode == LEARN_MODE_OPTS[1]:
                st.write("")
                use_fixed_exc = st.checkbox("내 고정수/제외수도 포함 (주의: 최신 회차 기준)", key="opt_learn_use_fixed_exc", disabled=st.session_state.auto_learn_running)
            else:
                use_fixed_exc = False

        cur_user_cfg = build_user_cfg_from_state(use_fixed_exc=use_fixed_exc)
        cur_ai_base = st.session_state.get("opt_ai_base", "통산")
        cur_hmc_w = st.session_state.get("opt_recent_n", 30)
        cur_hmc_sp = st.session_state.get("opt_hmc_split", "15 / 15 / 15 균등")

        if learn_mode == LEARN_MODE_OPTS[0]:
            st.info(
                f"📋 **현재 모의 학습 기준 (AI 자동 진단):** "
                f"수렴기준 `{cur_ai_base}` · H:M:C `{cur_hmc_w}회({cur_hmc_sp})` · "
                f"매 회차 직전 시점의 **유사 파동 총합 / 홀짝 / 이월수 / Hot·Cold** 자동 진단 + "
                f"기본 안전 필터(`출현합계 55-115`, `AC 7-10`, `연번 ≤1쌍`, `동끝 ≤2개`)"
            )
        else:
            s_lbl = f"6합 {cur_user_cfg['sum_range'][0]}-{cur_user_cfg['sum_range'][1]}" if cur_user_cfg["sum_mode"] == "6개 총합만 적용" else (
                f"7합 {cur_user_cfg['sum7_range'][0]}-{cur_user_cfg['sum7_range'][1]}" if cur_user_cfg["sum_mode"] == "7개 총합만 적용" else (
                    f"6합 {cur_user_cfg['sum_range'][0]}-{cur_user_cfg['sum_range'][1]} & 7합 {cur_user_cfg['sum7_range'][0]}-{cur_user_cfg['sum7_range'][1]}" if cur_user_cfg["sum_mode"] == "6개+7개 모두 적용" else "총합 제한 없음"
                )
            )
            ld_spec_txt = f" · 특정끝수({','.join(f'{d}끝' for d in cur_user_cfg['spec_ld_digits'])} ≤{cur_user_cfg['spec_ld_max']})" if cur_user_cfg["spec_ld_digits"] else ""
            fx_txt = f" · 고정{cur_user_cfg['inc_nums']} / 제외{cur_user_cfg['exc_nums']}" if use_fixed_exc else " · 고정/제외 미적용"
            st.info(
                f"📋 **현재 모의 학습 기준 (내 조건 따오기):** "
                f"성향 `{cur_user_cfg['logic_type']}` · H:M:C `{cur_user_cfg['hmc_msg']}` · 구간 `{cur_user_cfg['sec_msg']}` · "
                f"`{s_lbl}` · 출현합 `{cur_user_cfg['fsum_range'][0]}-{cur_user_cfg['fsum_range'][1]}` · "
                f"AC `{cur_user_cfg['ac_range'][0]}-{cur_user_cfg['ac_range'][1]}` · 폭 `{cur_user_cfg['spread_range'][0]}-{cur_user_cfg['spread_range'][1]}` · "
                f"홀짝 `{cur_user_cfg['odd_filter']}` · 이월 `{cur_user_cfg['carry_filter']}` · 연번 `≤{cur_user_cfg['max_consec']}쌍` · 동끝 `≤{cur_user_cfg['max_last_digit']}개`{ld_spec_txt} · "
                f"장기미출현 `{cur_user_cfg['long_absent_filter']}` · 멸구간 `{cur_user_cfg['empty_sec_filter']}`{fx_txt}"
            )
            if not cur_user_cfg["valid"]:
                st.error("⚠️ 추천 탭의 H:M:C 또는 구간 개수 설정에 합계 오류가 있습니다. 먼저 수정해 주세요!")

        l_c1, l_c2, l_c3, l_c4 = st.columns(4)
        test_n = l_c1.slider("모의 학습할 최근 회차 수", 3, 10, 5, key="learn_test_n")
        sims_k = l_c2.slider("회차당 모의 추첨 횟수", 10, 50, 15, step=5, key="learn_sims_k")
        target_avg = l_c3.number_input("🎯 목표 평균 적중 (이상)", min_value=0.0, max_value=6.0, value=1.6, step=0.2, key="learn_target_avg")
        target_max = l_c4.number_input("🏆 목표 최고 적중 (이상)", min_value=0, max_value=6, value=3, step=1, key="learn_target_max")

        can_run = (learn_mode == LEARN_MODE_OPTS[0]) or cur_user_cfg["valid"]
        b_c1, b_c2, b_c3 = st.columns([2, 2.5, 1.5])
        btn_learn_once = b_c1.button(f"🚀 최근 {test_n}회 1회 학습", use_container_width=True, disabled=(st.session_state.auto_learn_running or not can_run))
        btn_auto_start = b_c2.button("🎰 목표 나올 때까지 드르륵 돌리기", type="primary", use_container_width=True, disabled=(st.session_state.auto_learn_running or not can_run))
        btn_auto_stop = b_c3.button("⏹️ 멈춤 (Stop)", use_container_width=True, disabled=not st.session_state.auto_learn_running)

    if btn_auto_stop:
        st.session_state.auto_learn_running = False
        if st.session_state.auto_learn_best:
            st.session_state.ai_learning = st.session_state.auto_learn_best
            save_json(LEARN_FILE, st.session_state.auto_learn_best)
        st.warning(f"⏹️ {st.session_state.auto_learn_tries}회 시도 후 탐색을 멈췄습니다. 지금까지 나온 최고 기록이 저장되었습니다!")

    if btn_auto_start:
        st.session_state.auto_learn_running = True
        st.session_state.auto_learn_tries = 0
        st.session_state.auto_learn_last = None
        st.session_state.auto_learn_best = None
        st.rerun()

    if btn_learn_once:
        res_once = run_ai_walkforward_learning(
            history, all_sorted, test_n=test_n, sims_per_draw=sims_k,
            base_period=cur_ai_base, custom_draw=custom_draw,
            hmc_window=cur_hmc_w, hmc_split=cur_hmc_sp,
            learn_mode=learn_mode, user_cfg=cur_user_cfg,
        )
        if not res_once["logs"]:
            st.error("⚠️ 설정하신 조건이 너무 까다로워 모의 조합을 생성하지 못했습니다. 필터를 조금 완화해 보세요!")
        else:
            st.session_state.ai_learning = res_once
            st.success("✅ 1회 모의 학습과 오답노트 작성이 완료되었습니다!")

    if st.session_state.auto_learn_running:
        live_box = st.empty()
        cur_try_no = st.session_state.auto_learn_tries + 1
        prev_best_show = st.session_state.auto_learn_best
        prev_last_show = st.session_state.auto_learn_last
        best_txt = f"평균 <b style='color:#FACC15;'>{prev_best_show['avg_hits']}개</b> · 최고 <b style='color:#FACC15;'>{prev_best_show['max_hits']}개</b>" if prev_best_show else "계산 중..."
        last_txt = f"평균 <b>{prev_last_show['avg_hits']}개</b> · 최고 <b>{prev_last_show['max_hits']}개</b>" if prev_last_show else "첫 시도 중..."

        def update_live_status(step_i, total_i, drw_k):
            live_box.markdown(
                f'<div class="sim-box">'
                f'<div style="font-size:15px; font-weight:700; color:#38BDF8; margin-bottom:6px;">🎰 목표(평균 {target_avg}↑ / 최고 {target_max}↑) 탐색 중... ({cur_try_no}회차 시도 · 제 {drw_k}회 분석 {step_i}/{total_i})</div>'
                f'<div style="font-size:14px; color:#E2E8F0;">직전 결과: {last_txt}  |  지금까지 최고 기록: {best_txt}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        res = run_ai_walkforward_learning(
            history, all_sorted, test_n=test_n, sims_per_draw=sims_k,
            base_period=cur_ai_base, custom_draw=custom_draw,
            hmc_window=cur_hmc_w, hmc_split=cur_hmc_sp,
            learn_mode=learn_mode, user_cfg=cur_user_cfg,
            silent=True, save=False, progress_cb=update_live_status,
        )
        if not res["logs"]:
            live_box.empty()
            st.session_state.auto_learn_running = False
            st.error("⚠️ 설정하신 조건이 너무 까다로워 조합을 생성하지 못했습니다. 필터(출현합/구간/연번 등)를 조금 완화해 주세요.")
        else:
            st.session_state.auto_learn_tries += 1
            st.session_state.auto_learn_last = res

            prev_best = st.session_state.auto_learn_best
            if (prev_best is None) or ((res["avg_hits"], res["max_hits"]) > (prev_best["avg_hits"], prev_best["max_hits"])):
                st.session_state.auto_learn_best = res
                st.session_state.ai_learning = res

            cur_best = st.session_state.auto_learn_best
            if res["avg_hits"] >= target_avg and res["max_hits"] >= target_max:
                live_box.empty()
                st.session_state.auto_learn_running = False
                st.session_state.ai_learning = res
                save_json(LEARN_FILE, res)
                st.success(f"🎉 목표 달성! ({st.session_state.auto_learn_tries}회 만에 평균 {res['avg_hits']}개 / 최고 {res['max_hits']}개 기록)")
            else:
                live_box.markdown(
                    f'<div class="sim-box">'
                    f'<div style="font-size:15px; font-weight:700; color:#38BDF8; margin-bottom:6px;">🎰 목표(평균 {target_avg}↑ / 최고 {target_max}↑) 탐색 중... ({st.session_state.auto_learn_tries}회 완료)</div>'
                    f'<div style="font-size:14px; color:#E2E8F0;">방금 결과: 평균 <b>{res["avg_hits"]}개</b> · 최고 <b>{res["max_hits"]}개</b>  |  '
                    f'지금까지 최고 기록: 평균 <b style="color:#FACC15;">{cur_best["avg_hits"]}개</b> · 최고 <b style="color:#FACC15;">{cur_best["max_hits"]}개</b></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                time.sleep(0.05)
                st.rerun()

    ld = st.session_state.get("ai_learning")
    if ld:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("학습 완료 회차", f"최근 {ld['test_n']}회")
        m2.metric("모의고사 평균 적중", f"{ld['avg_hits']} 개")
        m3.metric("모의고사 최고 적중", f"{ld['max_hits']} 개")
        with m4:
            st.write("")
            if st.button("🗑️ 학습 가중치 초기화", use_container_width=True, disabled=st.session_state.auto_learn_running):
                st.session_state.ai_learning = None
                if os.path.exists(LEARN_FILE): os.remove(LEARN_FILE)
                st.rerun()

        with st.container(border=True):
            st.markdown(f"**🎯 다음 회차(제 {latest_drw + 1}회)에 반영될 학습/복기 보정 가중치** *(업데이트: {ld['updated_at']})*")
            st.info(ld["summary"].replace("~", "-"))
            w_c1, w_c2 = st.columns(2)
            sm, hm = ld["sec_mult"], ld["hmc_mult"]
            w_c1.markdown(f"• **구간 가중치:** 1구간 `x{sm[0]}` | 2구간 `x{sm[1]}` | 3구간 `x{sm[2]}` | 4구간 `x{sm[3]}`")
            w_c2.markdown(f"• **그룹 가중치:** Hot `x{hm[0]}` | 중간(Mid) `x{hm[1]}` | Cold `x{hm[2]}`")

        if ld.get("logs"):
            st.markdown("#### ✍️ 회차별 AI 예상 vs 실제 당첨 오답노트")
            for item in ld.get("logs", []):
                with st.container(border=True):
                    st.markdown(f"**📌 제 {item['draw_no']}회 모의고사 결과** · `{item['rank_txt']}`")
                    oc1, oc2 = st.columns(2)
                    with oc1:
                        st.markdown("**🤖 예상 번호** " + render_balls(item["pred_nums"], size="sm", win_set=set(item["actual_nums"]), bonus_win=item["actual_bonus"]), unsafe_allow_html=True)
                        st.caption(f"예상 합계: {item['pred_sum']} | 예상 H:M:C: {item['pred_hmc']}")
                    with oc2:
                        st.markdown("**🏆 실제 당첨 번호** " + render_balls(item["actual_nums"], item["actual_bonus"], size="sm"), unsafe_allow_html=True)
                        st.caption(f"실제 합계: {item['actual_sum']} | 실제 H:M:C: {item['actual_hmc']}")
                    st.markdown(f"💬 **오답노트:** {item['note']}")

# ==========================================
# PAGE 4: 전체 통계 표
# ==========================================
elif cur_page == PAGES[3]:
    st.markdown("#### 📋 1~45번 기간별 출현 통계 & 현재 미출현 기간")
    c100, c500, cc, ca = get_freq_counter(history, all_sorted[:100]), get_freq_counter(history, all_sorted[:500]), get_freq_counter(history, all_sorted[:custom_draw]), get_freq_counter(history, all_sorted)
    d1, d5, dc, da = min(100, len(all_sorted)), min(500, len(all_sorted)), min(custom_draw, len(all_sorted)), len(all_sorted)
    rows = [{"번호": n, "미출현(주)": absent_streaks.get(n, 0), "100회": c100.get(n,0), "100회(%)": round(c100.get(n,0)/d1*100,1), "500회": c500.get(n,0), "500회(%)": round(c500.get(n,0)/d5*100,1), f"{custom_draw}회": cc.get(n,0), f"{custom_draw}회(%)": round(cc.get(n,0)/dc*100,1), "통산": ca.get(n,0), "통산(%)": round(ca.get(n,0)/da*100,1)} for n in range(1, 46)]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True, height=650)

# ==========================================
# PAGE 5: 구매 기록 & 실전 자동 복기
# ==========================================
elif cur_page == PAGES[4]:
    purchases = st.session_state.purchases
    tg, dg, tm, wc = 0, 0, 0, {1:0, 2:0, 3:0, 4:0, 5:0}
    for rec in purchases:
        ds, gl = str(rec.get("draw_no", "")), rec.get("games", [])
        tg += len(gl)
        if ds in history:
            wi = history[ds]
            for g in gl:
                dg += 1
                rk, _, ml, _ = evaluate_rank(g.get("numbers", []), wi["numbers"], wi["bonus"])
                tm += len(ml)
                if rk in wc: wc[rk] += 1

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("총 구매 게임", f"{tg} 게임")
    m2.metric("총 당첨 (5등 이상)", f"{sum(wc.values())} 회")
    m3.metric("평균 적중 번호", f"{(tm/dg) if dg else 0:.2f} 개")
    m4.metric("등수별 내역", " / ".join(f"{r}등:{c}" for r, c in wc.items() if c > 0) or "아직 없음")

    with st.expander("➕ 수동 구매 번호 직접 입력하기"):
        md = st.number_input("구매 회차", 1, 3000, latest_drw + 1, key="mdrw")
        mm = st.text_input("선택 이유 / 메모", key="mmemo")
        mins = [st.text_input(f"게임 {i+1}", placeholder="3, 12, 19, 25, 34, 42", key=f"mg_{i}") for i in range(5)]
        if st.button("💾 수동 저장", type="primary"):
            c100_n = get_freq_counter(history, all_sorted[:100])
            vg, err = [], False
            for i, txt in enumerate(mins, 1):
                if not txt.strip(): continue
                p = parse_manual_numbers(txt)
                if len(p) != 6: st.error(f"게임 {i} 번호 오류"); err = True; break
                oc = sum(n % 2 != 0 for n in p)
                vg.append({"game_no": i, "numbers": p, "sum": sum(p), "sum_100": sum(c100_n.get(n,0) for n in p), "odd_even": f"{oc}:{6-oc}", "setting": "수동 입력"})
            if not err and vg:
                st.session_state.purchases.append({"draw_no": int(md), "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "memo": mm.strip(), "review_memo": "", "games": vg})
                save_json(PURCHASE_FILE, st.session_state.purchases); st.rerun()

    pre_items = [it for it in reversed(purchases) if str(it.get("draw_no", "")) not in history]
    if pre_items:
        lp = pre_items[0]
        kl = [f"[{lp.get('draw_no')}회차 구매 기록]"] + [f"• 게임 {g.get('game_no',1)}: {sorted(g.get('numbers',[]))}" for g in lp.get("games", [])]
        if lp.get("memo"): kl.append(f"📝 메모: {lp.get('memo')}")
        with st.expander(f"📋 제 {lp.get('draw_no')}회 카톡 복사용 요약"): st.code("\n".join(kl), language="text")

    st.divider()
    for r_i, rec in enumerate(reversed(purchases)):
        ri = len(purchases) - 1 - r_i
        dn, ds, sdt = rec.get("draw_no", "-"), str(rec.get("draw_no", "")), rec.get("date", "-")
        drawn = ds in history
        with st.container(border=True):
            tc1, tc2 = st.columns([5, 1])
            with tc1:
                if drawn:
                    wi = history[ds]
                    st.markdown(f"#### 📌 제 {dn}회 구매 기록 · `추첨 완료` ({sdt})")
                    st.markdown("**실제 당첨:** " + render_balls(wi["numbers"], wi["bonus"], size="sm"), unsafe_allow_html=True)
                else:
                    st.markdown(f"#### ⏳ 제 {dn}회 구매 기록 · `추첨 대기` ({sdt})")
            if tc2.button("🗑️ 삭제", key=f"del_{ri}", use_container_width=True):
                st.session_state.purchases.pop(ri); save_json(PURCHASE_FILE, st.session_state.purchases); st.rerun()

            st6 = rec.get("sim_top6", [])
            if st6:
                tr = rec.get("sim_total_runs", 0)
                if drawn:
                    _, rk_t6, _, _ = evaluate_rank(st6, wi["numbers"], wi["bonus"])
                    st.markdown(f"**🔥 시뮬레이션({tr}회) 최다 선택 TOP 6** · `{rk_t6}` " + render_balls(st6, size="xs", win_set=set(wi["numbers"]), bonus_win=wi["bonus"]), unsafe_allow_html=True)
                else:
                    st.markdown(f"**🔥 시뮬레이션({tr}회) 최다 선택 TOP 6** " + render_balls(st6, size="xs"), unsafe_allow_html=True)

            for g in rec.get("games", []):
                gn, ns, stxt = g.get("game_no", 1), sorted(g.get("numbers", [])), g.get("setting", "")
                gc1, gc2 = st.columns([3.2, 3.8])
                with gc1:
                    if drawn:
                        _, rkt, ml, bh = evaluate_rank(ns, wi["numbers"], wi["bonus"])
                        st.markdown(f"**게임 {gn}** · **{rkt}**")
                        st.markdown(render_balls(ns, size="sm", win_set=set(wi["numbers"]), bonus_win=wi["bonus"]), unsafe_allow_html=True)
                    else:
                        st.markdown(f"**게임 {gn}**")
                        st.markdown(render_balls(ns, size="sm"), unsafe_allow_html=True)
                with gc2:
                    if drawn:
                        hs = ", ".join(map(str, ml)) if ml else "없음"
                        b_str = f" + 보너스({wi['bonus']})" if bh else ""
                        st.markdown(f'<span class="badge">적중: {hs}{b_str}</span>', unsafe_allow_html=True)
                    st.caption(f"⚙️ {stxt}")

            if drawn:
                rev = analyze_purchase_review(rec, history, all_sorted)
                if rev:
                    st.write("")
                    with st.container(border=True):
                        st.markdown(f"**🔍 제 {dn}회 실전 예측 vs 실제 당첨 자동 복기 리포트**")
                        st.markdown(f"• **우리의 예측:** {rev['pred_summary']}")
                        st.markdown(f"• **실제 결과:** {rev['actual_summary']}")
                        for ins in rev["insights"]:
                            st.markdown(f"• {ins}")
                        rv_c1, rv_c2 = st.columns([3.8, 2.2])
                        rv_c1.info(f"➡️ **다음 회차 반영안:** {rev['next_plan']}")
                        with rv_c2:
                            st.write("")
                            if st.button("✨ 다음 회차 AI 가중치에 반영", key=f"apply_rev_{ri}", type="primary", use_container_width=True):
                                apply_real_review_to_learning(rev)
                                st.toast(f"제 {dn}회 실전 복기 결과가 다음 회차 AI 가중치에 반영되었습니다!", icon="🧠")

            st.divider()
            mc1, mc2 = st.columns(2)
            np = mc1.text_area("💭 구매 전 선택 이유", rec.get("memo", ""), height=70, key=f"pm_{ri}")
            nr = mc2.text_area("✍️ 추첨 후 당첨 복기", rec.get("review_memo", ""), height=70, key=f"rm_{ri}")
            if st.button("💾 메모 저장", key=f"sm_{ri}"):
                st.session_state.purchases[ri]["memo"], st.session_state.purchases[ri]["review_memo"] = np.strip(), nr.strip()
                save_json(PURCHASE_FILE, st.session_state.purchases); st.toast("저장 완료!", icon="✍️")
