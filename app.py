import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import urllib.parse
import json
import os
import re
from PIL import Image

# -------------------------------------------------------------
# 1. 스튜디오 환경 설정 (모바일 최적화 & 깔끔한 상단 미니 배너)
# -------------------------------------------------------------
st.set_page_config(
    page_title="이자카야 응(ん) 경영관리",
    page_icon="🏮",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .block-container { padding-top: 0.8rem; padding-bottom: 2.5rem; max-width: 100%; }
    
    .mini-month-bar {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 5px solid #0284c7;
        border-radius: 10px;
        padding: 10px 16px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .month-title { font-size: 0.85rem; font-weight: 700; color: #475569; }
    .month-metrics { font-size: 0.95rem; font-weight: 800; color: #0f172a; }
    .month-profit { color: #16a34a; font-weight: 800; }

    .headline-board {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        border-radius: 14px;
        padding: 18px 20px;
        color: #ffffff;
        margin-bottom: 14px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }
    .headline-title { font-size: 0.95rem; color: #94a3b8; font-weight: 700; margin-bottom: 4px; }
    .headline-main-val { font-size: 2.1rem; font-weight: 800; color: #38bdf8; line-height: 1.1; }
    .headline-sub-val { font-size: 0.85rem; color: #cbd5e1; margin-top: 8px; line-height: 1.35; }

    .kpi-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 12px 14px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        margin-bottom: 8px;
    }
    .kpi-label { font-size: 0.78rem; font-weight: 700; color: #64748b; margin-bottom: 3px; }
    .kpi-val { font-size: 1.4rem; font-weight: 800; margin-bottom: 3px; }
    .kpi-badge { display: inline-block; padding: 2px 6px; border-radius: 4px; font-size: 0.72rem; font-weight: 700; }
    
    .badge-rev { background-color: #e0f2fe; color: #0369a1; }
    .badge-cogs { background-color: #fee2e2; color: #b91c1c; }
    .badge-fee { background-color: #fef3c7; color: #b45309; }
    .badge-net { background-color: #dcfce7; color: #15803d; }
    .badge-exp { background-color: #f1f5f9; color: #475569; }

    .rate-danger { background-color: #fee2e2; color: #991b1b; padding: 3px 8px; border-radius: 6px; font-weight: 800; font-size: 0.82rem; }
    .rate-warn { background-color: #fef9c3; color: #854d0e; padding: 3px 8px; border-radius: 6px; font-weight: 800; font-size: 0.82rem; }
    .rate-normal { background-color: #f1f5f9; color: #334155; padding: 3px 8px; border-radius: 6px; font-weight: 700; font-size: 0.82rem; }
    .rate-good { background-color: #dcfce7; color: #166534; padding: 3px 8px; border-radius: 6px; font-weight: 800; font-size: 0.82rem; }

    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        height: 44px;
        border-radius: 8px;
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
# 2. 구글 시트 백엔드 연동 & 설정
# -------------------------------------------------------------
DEFAULT_URL = "https://docs.google.com/spreadsheets/d/1TBAsrg1sPlyTpjc-RJS2469H-8yC6VbE/edit?usp=sharing"

CARD_FEE_RATE = 0.0115  # 카드 수수료 1.15%
GANI_VAT_RATE = 0.0150  # 간이사업자(음식점업 15%*10%=1.5%) 부가세 적립금

st.sidebar.title("🏮 이자카야 응 설정")
sheet_url = st.sidebar.text_input("구글 시트 연동 URL", value=DEFAULT_URL)

KEY_FILE = "gemini_key.txt"
def get_saved_key():
    if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
        return st.secrets["GEMINI_API_KEY"].strip()
    if "GEMINI_API_KEY" in os.environ:
        return os.environ["GEMINI_API_KEY"].strip()
    if os.path.exists(KEY_FILE):
        try:
            with open(KEY_FILE, "r", encoding="utf-8") as f:
                return f.read().strip()
        except:
            pass
    return ""

def set_saved_key(k):
    with open(KEY_FILE, "w", encoding="utf-8") as f:
        f.write(k.strip())

saved_key = get_saved_key()
st.sidebar.markdown("### 🔑 Gemini AI 설정")
api_key_input = st.sidebar.text_input("Gemini API Key", value=saved_key, type="password", key="sidebar_key_field")

col_k1, col_k2 = st.sidebar.columns(2)
with col_k1:
    if st.button("💾 키 영구저장"):
        if api_key_input:
            set_saved_key(api_key_input)
            st.sidebar.success("✅ 저장 완료! 새로고침해도 유지됩니다.")
            st.rerun()
with col_k2:
    if st.button("🔍 연결 테스트"):
        if not api_key_input:
            st.sidebar.error("키를 먼저 입력하세요.")
        else:
            try:
                import google.generativeai as genai
                genai.configure(api_key=api_key_input.strip())
                # 계정에서 지원하는 generateContent 모델 자동 탐색
                available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
                chosen = None
                for candidate in ["gemini-1.5-flash-latest", "gemini-1.5-flash", "gemini-2.0-flash-exp", "gemini-1.5-pro-latest", "gemini-1.5-pro", "gemini-pro"]:
                    for m in available_models:
                        if candidate in m:
                            chosen = m
                            break
                    if chosen:
                        break
                if not chosen and available_models:
                    chosen = available_models[0]
                
                if chosen:
                    test_model = genai.GenerativeModel(chosen)
                    resp = test_model.generate_content("ping")
                    clean_name = chosen.replace("models/", "")
                    st.sidebar.success(f"🟢 정상 연결 확인! ({clean_name})")
                else:
                    st.sidebar.error("❌ generateContent 지원 모델을 찾을 수 없습니다.")
            except Exception as e:
                st.sidebar.error(f"❌ 연결 실패: {e}")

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
        url_items = get_export_url(url, "품목마스터")
        url_bom = get_export_url(url, "BOM_상세")
        url_stock = get_export_url(url, "현재고")
        url_fixed = get_export_url(url, "고정비")
        url_exp = get_export_url(url, "지출내역")

        items = pd.read_csv(url_items)
        bom = pd.read_csv(url_bom)
        stock = pd.read_csv(url_stock)
        fixed = pd.read_csv(url_fixed)
        exp = pd.read_csv(url_exp)
        return items, bom, stock, fixed, exp
    except Exception:
        return None, None, None, None, None

df_items, df_bom, df_stock, df_fixed, df_exp = load_workspace(sheet_url)

# 로컬 일일 마감 DB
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
# 3. 메뉴별 원가 및 BOM 사전 가공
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

# 일일 고정비 계산 (월 고정비 합계 / 30일)
daily_fixed = 0
tot_fixed = 0
if df_fixed is not None:
    tot_fixed = pd.to_numeric(df_fixed["금액"].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum()
    daily_fixed = tot_fixed / 30.0

# -------------------------------------------------------------
# 4. 이번 달 누적 실적(월 매출 / 순수익) 사전 연산
# -------------------------------------------------------------
now_month_prefix = date.today().strftime("%Y-%m")
month_sales_tot = 0
month_cogs_tot = 0
month_net_tot = 0
recorded_days = 0

for d_key, d_val in st.session_state["daily_db"].items():
    if d_key.startswith(now_month_prefix):
        recorded_days += 1
        s_rev = d_val.get("total_sales", 0)
        s_cogs = d_val.get("total_cogs", 0)
        s_gross = s_rev - s_cogs
        s_fee = s_rev * (CARD_FEE_RATE + GANI_VAT_RATE)
        s_net = s_gross - s_fee - daily_fixed
        
        month_sales_tot += s_rev
        month_cogs_tot += s_cogs
        month_net_tot += s_net

# -------------------------------------------------------------
# 5. 첫 화면 상단: 미니 월간 누적 서머리 바
# -------------------------------------------------------------
st.markdown(f"""
<div class="mini-month-bar">
    <div class="month-title">
        📅 <b>{date.today().strftime('%Y년 %m월')}</b> 누적 경영 실적 ({recorded_days}일 마감 반영)
    </div>
    <div class="month-metrics">
        월 매출: <b>{month_sales_tot:,}원</b> &nbsp;|&nbsp; 
        추정 순수익: <span class="month-profit">+{int(month_net_tot):,}원</span> 
        <span style="font-size:0.75rem; color:#64748b; font-weight:normal;">(카드수수료 1.15% & 간이세율 1.5% 공제)</span>
    </div>
</div>
""", unsafe_allow_html=True)

# -------------------------------------------------------------
# 6. 정밀 파일 & AI 비전 자동 파서 (가짜 하드코딩 제거)
# -------------------------------------------------------------
def parse_uploaded_material(uploaded_file, menu_list, api_key=""):
    extracted = {}
    fname = uploaded_file.name.lower()
    
    # 1) 엑셀 / CSV 파싱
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
                if extracted:
                    return extracted, "excel_success"
                return {}, "엑셀 파일에서 등록된 메뉴와 일치하는 항목을 찾지 못했습니다."
            return {}, "엑셀에서 '메뉴명' 또는 '수량' 열을 찾지 못했습니다."
        except Exception as e:
            return {}, f"엑셀 분석 에러: {e}"

    # 2) 이미지 (영수증 / 포스 마감 화면 캡처) - Gemini Vision 연동
    elif fname.endswith((".jpg", ".jpeg", ".png", ".webp")):
        if not api_key:
            return {}, "사진 속 글씨를 읽으려면 사이드바에 'Gemini API Key'를 먼저 입력해야 합니다."
        
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            
            # 계정에 활성화된 최적 모델 동적 선택 (404 방지)
            available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
            chosen = None
            for candidate in ["gemini-1.5-flash-latest", "gemini-1.5-flash", "gemini-2.0-flash-exp", "gemini-1.5-pro-latest", "gemini-1.5-pro", "gemini-pro"]:
                for m in available_models:
                    if candidate in m:
                        chosen = m
                        break
                if chosen:
                    break
            if not chosen and available_models:
                chosen = available_models[0]
            if not chosen:
                chosen = "gemini-1.5-flash-latest"

            model = genai.GenerativeModel(chosen)
            image = Image.open(uploaded_file).convert("RGB")

            prompt = f"""
            당신은 한국 이자카야 매장 '이자카야 응'의 포스기 영수증 및 매출 마감 화면 분석 전문가입니다.
            제공된 이미지에서 판매된 메뉴와 각 메뉴의 '판매 수량'을 정확하게 판독하세요.

            [매장 공식 메뉴 목록]:
            {json.dumps(menu_list, ensure_ascii=False)}

            [규칙]:
            1. 이미지에 적힌 상품명이 공식 메뉴명과 약간 달라도 가장 유사한 공식 메뉴명으로 매핑하세요.
               (예: '모둠회 2인' -> '숙성 모둠회 2인', '미소 돈테키' -> '나고야식 미소타레 돈테키', '하이볼' -> '응 하이볼', '오뎅탕' -> '간사이식 오뎅탕', '기린' -> '기린 생맥 350ml')
            2. 공식 메뉴 목록에 없는 항목(배달팁, 봉투 등)은 제외하세요.
            3. 결과는 반드시 다른 설명 없이 순수 JSON 형식으로만 출력하세요.
            형식:
            {{
              "공식메뉴명": 수량(정수),
              ...
            }}
            """
            
            response = model.generate_content([prompt, image])
            raw_text = response.text.strip()
            
            # JSON 추출
            json_match = re.search(r"\{[\s\S]*\}", raw_text)
            if json_match:
                parsed_json = json.loads(json_match.group(0))
                for k, v in parsed_json.items():
                    k_clean = str(k).strip()
                    try:
                        v_num = int(float(v))
                    except (ValueError, TypeError):
                        continue
                    if k_clean in menu_list and v_num > 0:
                        extracted[k_clean] = v_num
                
                if extracted:
                    return extracted, "image_ai_success"
                return {}, "이미지에서 글자는 인식했으나, 등록된 메뉴 목록과 일치하는 항목을 찾지 못했습니다."
            return {}, f"AI 분석 결과에서 JSON 구조를 찾지 못했습니다: {raw_text[:100]}"
            
        except Exception as img_e:
            return {}, f"AI 사진 분석 오류: {str(img_e)}"

    return {}, "지원하지 않는 파일 형식입니다."

# -------------------------------------------------------------
# 7. 메인 4단 탭
# -------------------------------------------------------------
st.title("🏮 이자카야 응(ん) 모바일 매니저")

tab_cal, tab_close, tab_menu, tab_inventory = st.tabs([
    "📅 1. 경영 캘린더 (일별 순익)", 
    "✍️ 2. 마감 수량 입력 (수정/업로드)", 
    "📊 3. 전 메뉴 원가율 (컬러)", 
    "📦 4. 재고 & 발주서"
])

# [TAB 1: 경영 캘린더]
with tab_cal:
    cal_top_l, cal_top_r = st.columns([1, 3])
    with cal_top_l:
        st.markdown("#### 📆 일자 선택")
        selected_date = st.date_input("조회 일자", value=date.today(), label_visibility="collapsed")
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
            
            card_fee = rev * CARD_FEE_RATE
            gani_tax = rev * GANI_VAT_RATE
            total_fee_tax = card_fee + gani_tax
            
            net = gross - total_fee_tax - daily_fixed - day_exp_total
            cogs_rate = (cogs / rev * 100) if rev > 0 else 0
            margin_rate = 100 - cogs_rate

            st.markdown(f"""
            <div class="headline-board">
                <div class="headline-title">📍 {date_str} ({day_name}) 경영 실적 브리핑</div>
                <div style="display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap;">
                    <div>
                        <span style="font-size:0.85rem; color:#94a3b8;">당일 통장 실수령 순이익</span><br>
                        <span class="headline-main-val">+{int(net):,}원</span>
                    </div>
                    <div style="text-align:right;">
                        <span style="font-size:0.85rem; color:#94a3b8;">공헌마진 (매출-재료비)</span><br>
                        <span style="font-size:1.5rem; font-weight:800; color:#4ade80;">+{int(gross):,}원</span>
                        <span style="font-size:0.85rem; color:#86efac;">({margin_rate:.1f}%)</span>
                    </div>
                </div>
                <div class="headline-sub-val">
                    총매출 <b>{rev:,}원</b> | 식자재비 <b>{int(cogs):,}원({cogs_rate:.1f}%)</b> | 
                    수수료·세금 <b>{int(total_fee_tax):,}원</b>(카드 1.15% + 간이 1.5%) | 일고정비 <b>{int(daily_fixed):,}원</b>
                </div>
            </div>
            """, unsafe_allow_html=True)

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(f'<div class="kpi-card"><div class="kpi-label">💰 일일 총매출</div><div class="kpi-val" style="color:#0284c7;">{rev:,}원</div><span class="kpi-badge badge-rev">매출 100%</span></div>', unsafe_allow_html=True)
            with c2:
                st.markdown(f'<div class="kpi-card"><div class="kpi-label">🥩 식자재 총원가</div><div class="kpi-val" style="color:#dc2626;">{int(cogs):,}원</div><span class="kpi-badge badge-cogs">원가율 {cogs_rate:.1f}%</span></div>', unsafe_allow_html=True)
            with c3:
                st.markdown(f'<div class="kpi-card"><div class="kpi-label">💳 카드수수료·세금</div><div class="kpi-val" style="color:#b45309;">{int(total_fee_tax):,}원</div><span class="kpi-badge badge-fee">카드1.15% + 간이1.5%</span></div>', unsafe_allow_html=True)
            with c4:
                st.markdown(f'<div class="kpi-card"><div class="kpi-label">🏢 고정비·현장지출</div><div class="kpi-val" style="color:#475569;">{int(daily_fixed + day_exp_total):,}원</div><span class="kpi-badge badge-exp">고정 {int(daily_fixed):,} + 지출 {int(day_exp_total):,}</span></div>', unsafe_allow_html=True)

        else:
            st.markdown(f"""
            <div class="headline-board" style="background:#334155;">
                <div class="headline-title">📍 {date_str} ({day_name}) 마감 데이터 없음</div>
                <div style="font-size:0.95rem; color:#cbd5e1; margin-top:8px;">
                    등록된 판매 내역이 없습니다. [2. 마감 수량 입력] 탭에서 수량을 저장해 주세요.
                </div>
            </div>
            """, unsafe_allow_html=True)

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
    st.subheader("✍️ 당일 영업 마감 판매량 입력 & 실시간 인식")
    m_col1, m_col2 = st.columns([1, 2])
    with m_col1:
        target_date = st.date_input("마감 일자 선택", value=date.today(), key="target_date_close_v5")
        target_date_str = target_date.strftime("%Y-%m-%d")

    existing_entry = st.session_state["daily_db"].get(target_date_str, None)
    if existing_entry:
        st.info(f"🔄 **{target_date_str}**의 기존 마감 데이터가 있습니다. 수정 후 저장하면 **자동 덮어쓰기**됩니다.")
        initial_quantities = existing_entry.get("sales", {})
    else:
        initial_quantities = {}

    st.markdown("---")
    input_method = st.radio("입력 방식", ["📂 스마트 자료 올리기 (영수증 사진 / 포스 캡처 / 엑셀)", "✍️ 메뉴판 순서대로 직접 입력"], horizontal=True)
    working_sales = {}

    if input_method == "📂 스마트 자료 올리기 (영수증 사진 / 포스 캡처 / 엑셀)":
        if not api_key_input:
            st.warning("⚠️ 사진 속 한글/숫자를 실제로 읽어내려면 사이드바에 **Gemini API Key**를 넣어주세요. (엑셀 파일은 키 없이도 바로 읽힙니다)")
        
        uploaded_file = st.file_uploader("영수증 사진, 포스 마감 화면 캡처, 또는 마감 엑셀 파일을 올려주세요", type=["jpg", "jpeg", "png", "webp", "xlsx", "xls", "csv"])
        if uploaded_file is not None:
            with st.spinner("AI가 이미지 속 글씨와 메뉴 판매량을 직접 분석 중..."):
                extracted, status = parse_uploaded_material(uploaded_file, ordered_menus, (api_key_input or get_saved_key()).strip())
                if extracted:
                    st.success(f"✅ 사진에서 총 {len(extracted)}개 메뉴 판매량을 실시간으로 읽어냈습니다!")
                    working_sales = extracted
                    preview_list = [{"메뉴명": k, "인식된 수량": f"{v}개", "합계금액": f"{menu_summary[k]['판매가']*v:,}원"} for k, v in extracted.items() if k in menu_summary]
                    st.dataframe(pd.DataFrame(preview_list), use_container_width=True, hide_index=True)
                else:
                    st.error(f"❌ 인식 실패: {status}")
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
                            key=f"in_v5_{target_date_str}_{m_name}"
                        )
                        if v > 0:
                            working_sales[m_name] = v

    if working_sales:
        cur_rev = sum(menu_summary[m]["판매가"] * q for m, q in working_sales.items() if m in menu_summary)
        cur_cogs = sum(menu_summary[m]["식자재원가"] * q for m, q in working_sales.items() if m in menu_summary)
        cur_gross = cur_rev - cur_cogs
        
        cur_fee_tax = cur_rev * (CARD_FEE_RATE + GANI_VAT_RATE)
        cur_net = cur_gross - cur_fee_tax - daily_fixed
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
        sc3.metric("💳 수수료·세금", f"{int(cur_fee_tax):,} 원", "카드 1.15% + 간이 1.5%")
        sc4.metric("🏆 실수령 순이익", f"{int(cur_net):,} 원", f"일고정비 {int(daily_fixed):,}원 차감")

        btn_txt = f"💾 {target_date_str} 마감 데이터 덮어쓰기 저장" if existing_entry else f"💾 {target_date_str} 마감 데이터 저장"
        if st.button(btn_txt, type="primary"):
            st.session_state["daily_db"][target_date_str] = {
                "total_sales": cur_rev,
                "total_cogs": cur_cogs,
                "sales": working_sales,
                "usage": cur_usage
            }
            save_sales_db(st.session_state["daily_db"])
            st.success(f"✅ {target_date_str} 마감 데이터 저장 완료! 상단 및 [1. 경영 캘린더]에 즉시 반영되었습니다.")
            st.rerun()

# [TAB 3: 전 메뉴 원가 및 4단계 원가율 분석]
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

# [TAB 4: 스마트 재고 & 발주 오더]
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
