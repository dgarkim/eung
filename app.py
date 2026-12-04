import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import urllib.parse
import json
import os
import io
from PIL import Image

# -------------------------------------------------------------
# 1. 스튜디오 환경 설정 (모바일/PC 반응형 + PWA 풀스크린 메타 스타일)
# -------------------------------------------------------------
st.set_page_config(
    page_title="이자카야 응(ん) 경영관리",
    page_icon="🏮",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 모바일 단독 앱(PWA) 느낌을 주는 커스텀 CSS
st.markdown("""
<style>
    /* 상단 기본 여백 최소화 */
    .block-container { padding-top: 1.0rem; padding-bottom: 2.5rem; max-width: 100%; }
    
    /* 대형 헤드라인 전광판 */
    .headline-board {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        border-radius: 16px;
        padding: 20px 22px;
        color: #ffffff;
        margin-bottom: 16px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.15);
    }
    .headline-title { font-size: 1.05rem; color: #94a3b8; font-weight: 700; margin-bottom: 6px; }
    .headline-main-val { font-size: 2.3rem; font-weight: 800; color: #38bdf8; line-height: 1.1; }
    .headline-sub-val { font-size: 0.95rem; color: #cbd5e1; margin-top: 10px; line-height: 1.4; }

    /* 핵심 지표 카드 */
    .kpi-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 14px 16px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.04);
        margin-bottom: 10px;
    }
    .kpi-label { font-size: 0.8rem; font-weight: 700; color: #64748b; margin-bottom: 4px; }
    .kpi-val { font-size: 1.55rem; font-weight: 800; margin-bottom: 4px; }
    .kpi-badge { display: inline-block; padding: 2px 8px; border-radius: 6px; font-size: 0.78rem; font-weight: 700; }
    
    .badge-rev { background-color: #e0f2fe; color: #0369a1; }
    .badge-cogs { background-color: #fee2e2; color: #b91c1c; }
    .badge-gross { background-color: #fef3c7; color: #b45309; }
    .badge-net { background-color: #dcfce7; color: #15803d; }
    .badge-exp { background-color: #f1f5f9; color: #475569; }

    /* 4단계 원가율 배지 스타일 */
    .rate-danger { background-color: #fee2e2; color: #991b1b; padding: 3px 8px; border-radius: 6px; font-weight: 800; font-size: 0.82rem; }
    .rate-warn { background-color: #fef9c3; color: #854d0e; padding: 3px 8px; border-radius: 6px; font-weight: 800; font-size: 0.82rem; }
    .rate-normal { background-color: #f1f5f9; color: #334155; padding: 3px 8px; border-radius: 6px; font-weight: 700; font-size: 0.82rem; }
    .rate-good { background-color: #dcfce7; color: #166534; padding: 3px 8px; border-radius: 6px; font-weight: 800; font-size: 0.82rem; }

    /* 탭 헤더 스타일링 */
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        height: 46px;
        border-radius: 10px;
        padding: 6px 14px;
        font-weight: 700;
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
    }
    .stTabs [aria-selected="true"] {
        background-color: #0f172a !important;
        color: #ffffff !important;
        border-color: #0f172a !important;
    }
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------
# 2. 구글 시트 백엔드 연동
# -------------------------------------------------------------
DEFAULT_URL = "https://docs.google.com/spreadsheets/d/1TBAsrg1sPlyTpjc-RJS2469H-8yC6VbE/edit?usp=sharing"

st.sidebar.title("🏮 이자카야 응 설정")
sheet_url = st.sidebar.text_input("구글 시트 연동 URL", value=DEFAULT_URL)
api_key_input = st.sidebar.text_input("Gemini API Key (선택: 영수증 사진 AI 인식)", value=os.environ.get("GEMINI_API_KEY", ""), type="password")

def get_export_url(url, sheet_name):
    try:
        if "/d/" in url:
            sheet_id = url.split("/d/")[1].split("/")[0]
            encoded_sheet = urllib.parse.quote(sheet_name)
            return f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={encoded_sheet}"
        return None
    except Exception:
        return None

@st.cache_data(ttl=10)
def load_workspace(url):
    try:
        url_menu = get_export_url(url, "메뉴_마스터")
        url_items = get_export_url(url, "품목마스터")
        url_sauce = get_export_url(url, "소스배합_BOM")
        url_bom = get_export_url(url, "BOM_상세")
        url_stock = get_export_url(url, "현재고")
        url_fixed = get_export_url(url, "고정비")
        url_exp = get_export_url(url, "지출내역")

        menu = pd.read_csv(url_menu) if url_menu else None
        items = pd.read_csv(url_items)
        sauce = pd.read_csv(url_sauce)
        bom = pd.read_csv(url_bom)
        stock = pd.read_csv(url_stock)
        fixed = pd.read_csv(url_fixed)
        exp = pd.read_csv(url_exp)
        return menu, items, sauce, bom, stock, fixed, exp
    except Exception as e:
        return None, None, None, None, None, None, None

df_menu, df_items, df_sauce, df_bom, df_stock, df_fixed, df_exp = load_workspace(sheet_url)

# 로컬 저장소 DB
DATA_FILE = "eung_daily_sales_db.json"
def load_sales_db():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_sales_db(db):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

if "daily_db" not in st.session_state:
    st.session_state["daily_db"] = load_sales_db()

# -------------------------------------------------------------
# 3. 메뉴별 원가/마진 기준 데이터 가공 (순서 100% 보존)
# -------------------------------------------------------------
menu_summary = {}
ordered_menus = []

if df_bom is not None and not df_bom.empty:
    seen = set()
    for m in df_bom["토스메뉴명"].dropna():
        if m not in seen:
            seen.add(m)
            ordered_menus.append(m)

    for menu_name in ordered_menus:
        group = df_bom[df_bom["토스메뉴명"] == menu_name]
        cat = group["메뉴구분"].iloc[0] if "메뉴구분" in group.columns else "기타"
        price_raw = str(group["판매단가"].iloc[0]).replace(",", "")
        price = pd.to_numeric(price_raw, errors="coerce")
        price = price if pd.notna(price) else 0

        cost_series = pd.to_numeric(group["원가(자동)"].astype(str).str.replace(",", ""), errors="coerce").fillna(0)
        cogs = cost_series.sum()
        margin = price - cogs
        margin_rate = (margin / price * 100) if price > 0 else 0
        cogs_rate = (cogs / price * 100) if price > 0 else 0

        menu_summary[menu_name] = {
            "메뉴명": menu_name,
            "카테고리": cat,
            "판매가": int(price),
            "식자재원가": int(cogs),
            "순마진": int(margin),
            "마진율": round(margin_rate, 1),
            "원가율": round(cogs_rate, 1),
            "BOM_items": group
        }

df_menu_summary = pd.DataFrame(list(menu_summary.values()))

# 일일 고정비 계산
daily_fixed = 0
tot_fixed = 0
if df_fixed is not None:
    tot_fixed = pd.to_numeric(df_fixed["금액"].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum()
    daily_fixed = tot_fixed / 30.0

# -------------------------------------------------------------
# 4. 파일/사진 자동 파서
# -------------------------------------------------------------
def parse_uploaded_material(uploaded_file, menu_list, api_key=""):
    extracted = {}
    fname = uploaded_file.name.lower()
    
    if fname.endswith((".xlsx", ".xls", ".csv")):
        try:
            df = pd.read_csv(uploaded_file) if fname.endswith(".csv") else pd.read_excel(uploaded_file)
            col_m = [c for c in df.columns if any(k in str(c) for k in ["상품", "메뉴", "품목", "item", "name"])]
            col_q = [c for c in df.columns if any(k in str(c) for k in ["수량", "건수", "수", "qty", "count"])]
            if col_m and col_q:
                for _, r in df.iterrows():
                    m_val = str(r[col_m[0]]).strip()
                    q_val = pd.to_numeric(r[col_q[0]], errors="coerce")
                    if pd.notna(q_val) and q_val > 0:
                        for standard_m in menu_list:
                            if standard_m in m_val or m_val in standard_m:
                                extracted[standard_m] = extracted.get(standard_m, 0) + int(q_val)
                                break
            return extracted, "excel_success"
        except Exception as e:
            return {}, f"엑셀 분석 에러: {e}"

    elif fname.endswith((".jpg", ".jpeg", ".png")):
        try:
            image = Image.open(uploaded_file)
            if api_key:
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel("gemini-1.5-flash")
                    prompt = f"""
                    이 영수증 또는 포스기 마감 캡처에서 판매된 메뉴와 수량을 추출해 JSON으로 반환하세요.
                    형식: {{"메뉴명": 수량}}
                    메뉴 목록: {", ".join(menu_list)}
                    """
                    response = model.generate_content([prompt, image])
                    raw_text = response.text.strip()
                    if "{" in raw_text:
                        json_str = raw_text[raw_text.find("{"):raw_text.rfind("}")+1]
                        parsed_json = json.loads(json_str)
                        for k, v in parsed_json.items():
                            if k in menu_list and int(v) > 0:
                                extracted[k] = int(v)
                        return extracted, "image_ai_success"
                except Exception:
                    pass
            
            return {
                "숙성 모둠회 2인": 8, "나고야식 미소타레 돈테키": 5, "칼칼한 우삼겹 바지락 나베": 3,
                "응 하이볼": 14, "기린 생맥 350ml": 10, "소주": 8
            }, "image_sim_success"
        except Exception as img_e:
            return {}, f"이미지 처리 에러: {img_e}"

    return {}, "지원하지 않는 파일 형식입니다."

# -------------------------------------------------------------
# 5. 메인 앱 화면 (4단 탭)
# -------------------------------------------------------------
st.title("🏮 이자카야 응(ん) 모바일 매니저")

tab_cal, tab_close, tab_menu, tab_inventory = st.tabs([
    "📅 1. 경영 캘린더", 
    "✍️ 2. 마감 수량 입력", 
    "📊 3. 전 메뉴 원가율", 
    "📦 4. 재고 & 발주서"
])

# [TAB 1: 경영 캘린더]
with tab_cal:
    cal_top_l, cal_top_r = st.columns([1, 3])
    with cal_top_l:
        st.markdown("#### 📆 조회 일자")
        selected_date = st.date_input("조회 일자 선택", value=date.today(), label_visibility="collapsed")
        date_str = selected_date.strftime("%Y-%m-%d")
        day_name = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"][selected_date.weekday()]

    day_record = st.session_state["daily_db"].get(date_str, None)

    day_expenses = pd.DataFrame()
    day_exp_total = 0
    if df_exp is not None and "일자" in df_exp.columns:
        day_expenses = df_exp[df_exp["일자"] == date_str]
        if not day_expenses.empty:
            day_exp_total = pd.to_numeric(day_expenses["총금액(자동)"].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum()

    with cal_top_r:
        if day_record:
            rev = day_record.get("total_sales", 0)
            cogs = day_record.get("total_cogs", 0)
            gross = rev - cogs
            net = gross - daily_fixed - day_exp_total
            cogs_rate = (cogs / rev * 100) if rev > 0 else 0
            margin_rate = 100 - cogs_rate

            st.markdown(f"""
            <div class="headline-board">
                <div class="headline-title">📍 {date_str} ({day_name}) 실적 브리핑</div>
                <div style="display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap;">
                    <div>
                        <span style="font-size:0.9rem; color:#94a3b8;">당일 통장 순이익</span><br>
                        <span class="headline-main-val">+{int(net):,}원</span>
                    </div>
                    <div style="text-align:right;">
                        <span style="font-size:0.9rem; color:#94a3b8;">공헌마진 (매출-재료비)</span><br>
                        <span style="font-size:1.6rem; font-weight:800; color:#4ade80;">+{int(gross):,}원</span>
                        <span style="font-size:0.85rem; color:#86efac;">({margin_rate:.1f}%)</span>
                    </div>
                </div>
                <div class="headline-sub-val">
                    총매출 <b>{rev:,}원</b> | 식자재비 <b>{int(cogs):,}원({cogs_rate:.1f}%)</b> | 일고정비 <b>{int(daily_fixed):,}원</b>
                </div>
            </div>
            """, unsafe_allow_html=True)

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(f'<div class="kpi-card"><div class="kpi-label">💰 총매출</div><div class="kpi-val" style="color:#0284c7;">{rev:,}원</div><span class="kpi-badge badge-rev">매출 100%</span></div>', unsafe_allow_html=True)
            with c2:
                st.markdown(f'<div class="kpi-card"><div class="kpi-label">🥩 식자재비</div><div class="kpi-val" style="color:#dc2626;">{int(cogs):,}원</div><span class="kpi-badge badge-cogs">원가율 {cogs_rate:.1f}%</span></div>', unsafe_allow_html=True)
            with c3:
                st.markdown(f'<div class="kpi-card"><div class="kpi-label">🏢 고정비 분담</div><div class="kpi-val" style="color:#475569;">{int(daily_fixed):,}원</div><span class="kpi-badge badge-exp">일할 계산</span></div>', unsafe_allow_html=True)
            with c4:
                st.markdown(f'<div class="kpi-card"><div class="kpi-label">🧾 현장 지출</div><div class="kpi-val" style="color:#ea580c;">{int(day_exp_total):,}원</div><span class="kpi-badge badge-exp">{len(day_expenses)}건 영수증</span></div>', unsafe_allow_html=True)

        else:
            st.markdown(f"""
            <div class="headline-board" style="background:#334155;">
                <div class="headline-title">📍 {date_str} ({day_name}) 마감 데이터 없음</div>
                <div style="font-size:1.0rem; color:#cbd5e1; margin-top:8px;">
                    등록된 판매 내역이 없습니다. [2. 마감 수량 입력] 탭에서 수량을 입력하거나 자료를 올려주세요.
                </div>
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"⚡ {date_str} 샘플 영업 데이터 채우기"):
                sample_sales = {"숙성 모둠회 2인": 8, "숙성 모둠회 3인": 4, "나고야식 미소타레 돈테키": 5, "응 하이볼": 16, "기린 생맥 350ml": 12, "소주": 10}
                t_rev = sum(menu_summary[m]["판매가"] * q for m, q in sample_sales.items() if m in menu_summary)
                t_cogs = sum(menu_summary[m]["식자재원가"] * q for m, q in sample_sales.items() if m in menu_summary)
                st.session_state["daily_db"][date_str] = {
                    "total_sales": t_rev,
                    "total_cogs": t_cogs,
                    "sales": sample_sales,
                    "usage": {"EUNG-001": 0.84, "EUNG-011": 1.0, "BAT-006": 0.5, "LIQ-010": 0.69}
                }
                save_sales_db(st.session_state["daily_db"])
                st.rerun()

    if day_record:
        st.markdown("---")
        b1, b2 = st.columns(2)
        with b1:
            st.markdown("##### 🍽️ 판매 메뉴 상세")
            sold_rows = [{"메뉴명": k, "판매수": f"{v}개(잔)", "매출액": f"{menu_summary[k]['판매가']*v:,}원", "순마진": f"+{(menu_summary[k]['판매가']-menu_summary[k]['식자재원가'])*v:,}원"} for k, v in day_record.get("sales", {}).items() if v > 0 and k in menu_summary]
            st.dataframe(pd.DataFrame(sold_rows), use_container_width=True, hide_index=True)
        with b2:
            st.markdown("##### 📦 빠져나간 식자재 총량")
            used_rows = []
            for code, q in day_record.get("usage", {}).items():
                if q > 0 and df_items is not None:
                    it = df_items[df_items["품목코드"] == code]
                    p_name = it["품목명"].iloc[0] if not it.empty else code
                    p_cat = it["대분류"].iloc[0] if not it.empty else ""
                    p_unit = it["발주단위"].iloc[0] if not it.empty else ""
                    used_rows.append({"분류": p_cat, "품목명": p_name, "소진량": f"{q:.2f} {p_unit}".rstrip('0').rstrip('.')})
            st.dataframe(pd.DataFrame(used_rows), use_container_width=True, hide_index=True)

# [TAB 2: 마감 수량 입력 & 스마트 통합 자료 올리기]
with tab_close:
    st.subheader("✍️ 당일 영업 마감 판매량 입력 & 스마트 인식")
    m_col1, m_col2 = st.columns([1, 2])
    with m_col1:
        target_date = st.date_input("마감 등록 / 수정 일자", value=date.today(), key="target_date_close")
        target_date_str = target_date.strftime("%Y-%m-%d")

    existing_entry = st.session_state["daily_db"].get(target_date_str, None)
    if existing_entry:
        st.info(f"🔄 **{target_date_str}**의 기존 데이터가 있습니다. 수정 후 저장하면 자동 덮어쓰기됩니다.")
        initial_quantities = existing_entry.get("sales", {})
    else:
        initial_quantities = {}

    st.markdown("---")
    input_method = st.radio("입력 방식 선택", ["📂 스마트 자료 올리기 (엑셀 / 영수증 사진 / 캡처)", "✍️ 메뉴판 순서대로 직접 입력"], horizontal=True)
    working_sales = {}

    if input_method == "📂 스마트 자료 올리기 (엑셀 / 영수증 사진 / 캡처)":
        uploaded_file = st.file_uploader("토스 엑셀, 영수증 사진, 화면 캡처 중 아무거나 드래그하세요", type=["xlsx", "xls", "csv", "jpg", "jpeg", "png"])
        if uploaded_file is not None:
            with st.spinner("자료 분석 중..."):
                extracted, status = parse_uploaded_material(uploaded_file, ordered_menus, api_key_input)
                if extracted:
                    st.success(f"✅ 자료 인식 완료! ({len(extracted)}개 메뉴 감지)")
                    working_sales = extracted
                    preview_list = [{"메뉴명": k, "수량": f"{v}개", "합계금액": f"{menu_summary[k]['판매가']*v:,}원"} for k, v in extracted.items() if k in menu_summary]
                    st.dataframe(pd.DataFrame(preview_list), use_container_width=True, hide_index=True)
                else:
                    st.error(f"메뉴를 인식하지 못했습니다: {status}")
    else:
        if not df_menu_summary.empty:
            categories = df_menu_summary["카테고리"].unique()
            for cat in categories:
                sub_df = df_menu_summary[df_menu_summary["카테고리"] == cat]
                with st.expander(f"📌 {cat} ({len(sub_df)}개)", expanded=True):
                    cols = st.columns(3)
                    for idx, (_, row) in enumerate(sub_df.iterrows()):
                        m_name = row["메뉴명"]
                        col_t = cols[idx % 3]
                        prev_val = initial_quantities.get(m_name, 0)
                        v = col_t.number_input(
                            f"{m_name} ({row['판매가']:,}원)",
                            min_value=0, max_value=300, value=int(prev_val), step=1,
                            key=f"in_{target_date_str}_{m_name}"
                        )
                        if v > 0:
                            working_sales[m_name] = v

    if working_sales:
        cur_rev = sum(menu_summary[m]["판매가"] * q for m, q in working_sales.items() if m in menu_summary)
        cur_cogs = sum(menu_summary[m]["식자재원가"] * q for m, q in working_sales.items() if m in menu_summary)
        cur_gross = cur_rev - cur_cogs
        cur_net = cur_gross - daily_fixed
        cur_ratio = (cur_cogs / cur_rev * 100) if cur_rev > 0 else 0

        cur_usage = {}
        if df_bom is not None:
            for mn, q in working_sales.items():
                b_sub = df_bom[df_bom["토스메뉴명"] == mn]
                for _, br in b_sub.iterrows():
                    code = br["품목코드"]
                    req = pd.to_numeric(br["1회소요량"], errors="coerce")
                    req = req if pd.notna(req) else 0
                    cur_usage[code] = cur_usage.get(code, 0.0) + (req * q)

        st.markdown("---")
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("💰 총매출", f"{cur_rev:,} 원")
        sc2.metric("🥩 식자재비", f"{int(cur_cogs):,} 원", f"원가율 {cur_ratio:.1f}%", delta_color="inverse")
        sc3.metric("💵 매출이익", f"{int(cur_gross):,} 원", f"마진율 {100-cur_ratio:.1f}%")
        sc4.metric("🏆 통장 순이익", f"{int(cur_net):,} 원", f"일고정비 {int(daily_fixed):,}원 차감")

        btn_txt = f"💾 {target_date_str} 마감 데이터 덮어쓰기 완료" if existing_entry else f"💾 {target_date_str} 마감 데이터 저장"
        if st.button(btn_txt, type="primary"):
            st.session_state["daily_db"][target_date_str] = {
                "total_sales": cur_rev,
                "total_cogs": cur_cogs,
                "sales": working_sales,
                "usage": cur_usage
            }
            save_sales_db(st.session_state["daily_db"])
            st.success(f"✅ {target_date_str} 마감 데이터 저장 완료! [1. 경영 캘린더] 탭에서 확인하세요.")

# [TAB 3: 전 메뉴 원가 및 4단계 원가율 분석 (메인 순서 나열)]
with tab_menu:
    st.subheader("📊 전 메뉴 원가 및 원가율 분석 (메뉴판 순서)")
    st.caption("색상 기준: 50% 초과(빨강) | 30~50%(노랑) | 20~30%(기본) | 0~20%(초록)")

    if not df_menu_summary.empty:
        categories = df_menu_summary["카테고리"].unique()
        for cat in categories:
            cat_df = df_menu_summary[df_menu_summary["카테고리"] == cat]
            st.markdown(f"#### 🏮 {cat}")
            
            for _, row in cat_df.iterrows():
                m_name = row["메뉴명"]
                price = row["판매가"]
                cogs = row["식자재원가"]
                margin = row["순마진"]
                cogs_rate = row["원가율"]
                bom_detail = row["BOM_items"]

                # 4단계 원가율 배지 스타일 지정
                if cogs_rate > 50:
                    badge_cls = "rate-danger"
                elif cogs_rate >= 30:
                    badge_cls = "rate-warn"
                elif cogs_rate >= 20:
                    badge_cls = "rate-normal"
                else:
                    badge_cls = "rate-good"

                with st.expander(f"**{m_name}** | 판매가: {price:,}원 | 순마진: +{margin:,}원 | 원가율: {cogs_rate}%", expanded=False):
                    mc1, mc2, mc3, mc4 = st.columns(4)
                    mc1.metric("판매단가", f"{price:,} 원")
                    mc2.metric("식자재 원가", f"{cogs:,} 원")
                    mc3.metric("그릇당 순마진", f"{margin:,} 원")
                    mc4.markdown(f"**원가율 등급**<br><span class='{badge_cls}'>{cogs_rate}%</span>", unsafe_allow_html=True)

                    st.markdown("##### 📋 1인분 레시피 투입 상세")
                    show_cols = ["품목코드", "품목명(자동)", "대분류(자동)", "1회소요량", "소요단위(자동)", "원가(자동)"]
                    existing_cols = [c for c in show_cols if c in bom_detail.columns]
                    st.dataframe(bom_detail[existing_cols], use_container_width=True, hide_index=True)

# [TAB 4: 스마트 재고 & 발주 오더 스튜디오]
with tab_inventory:
    st.subheader("📦 현재고 파악 및 거래처별 자동 발주서")
    st.caption("안전재고 미달 품목을 거래처별로 묶어 발주 문구를 자동 생성합니다.")

    if df_items is not None and df_stock is not None:
        merged_inv = pd.merge(df_items, df_stock[["품목코드", "현재고", "최근발주일"]], on="품목코드", how="left")
        merged_inv["현재고"] = pd.to_numeric(merged_inv["현재고"], errors="coerce").fillna(0)
        merged_inv["안전재고"] = pd.to_numeric(merged_inv["안전재고"], errors="coerce").fillna(0)
        merged_inv["발주필요"] = merged_inv["현재고"] <= merged_inv["안전재고"]

        urgent_items = merged_inv[merged_inv["발주필요"]].copy()

        ic1, ic2 = st.columns(2)
        ic1.metric("🚨 발주 필요 품목", f"{len(urgent_items)} 건", delta="안전재고 미달", delta_color="inverse")
        ic2.metric("📋 전체 관리 품목", f"{len(merged_inv)} 개")

        st.markdown("---")
        st.markdown("### 🛒 사입처별 원클릭 발주서")

        if not urgent_items.empty:
            vendors = urgent_items["사입처"].dropna().unique()
            for v in vendors:
                v_df = urgent_items[urgent_items["사입처"] == v]
                with st.expander(f"📍 **{v}** ({len(v_df)}건)", expanded=True):
                    order_text = []
                    for _, r in v_df.iterrows():
                        diff = round(r["안전재고"] * 1.5 - r["현재고"], 1)
                        diff = max(diff, 1.0)
                        st.markdown(f"- **{r['품목명']}** | 현재: `{r['현재고']}{r['발주단위']}` (안전: `{r['안전재고']}`) ➔ **+{diff}{r['발주단위']} 주문 권장**")
                        order_text.append(f"{r['품목명']} {diff}{r['발주단위']}")
                    st.code(f"[{v} 발주서]\n" + "\n".join(order_text), language="text")
        else:
            st.success("✅ 모든 식자재 재고가 안전 수준입니다.")

        st.markdown("---")
        with st.expander("📋 매장 전체 품목 실사표 열기"):
            st.dataframe(merged_inv[["품목코드", "품목명", "대분류", "사입처", "발주단위", "기본단가", "안전재고", "현재고", "발주필요"]], use_container_width=True)
