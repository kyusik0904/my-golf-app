import streamlit as st
import pandas as pd
import datetime
import os
import plotly.express as px

# 1. 페이지 설정
st.set_page_config(page_title="A2B Screen Golf Admin", layout="wide")

# ERP 스타일 CSS
st.markdown("""
    <style>
    .main { background-color: #ffffff; }
    .stButton>button { background-color: #28a745; color: white; border-radius: 5px; width: 100%; }
    .sidebar .sidebar-content { background-color: #001f3f; color: white; }
    h1, h2, h3 { color: #001f3f; border-bottom: 2px solid #28a745; padding-bottom: 10px; }
    </style>
    """, unsafe_allow_html=True)

# 2. 데이터 관리 함수
DB_FILE = "golf_records.csv"

def load_data():
    if os.path.exists(DB_FILE):
        df = pd.read_csv(DB_FILE)
        df['날짜'] = pd.to_datetime(df['날짜'], errors='coerce').dt.date
        # G핸디와 최종점수는 소수점 유지, 게임 스코어는 정수로 변환 시도
        if 'G핸디' in df.columns: df['G핸디'] = pd.to_numeric(df['G핸디']).round(1)
        if '최종점수' in df.columns: df['최종점수'] = pd.to_numeric(df['최종점수']).round(1)
        if '1게임' in df.columns: df['1게임'] = pd.to_numeric(df['1게임']).fillna(0).astype(int)
        if '2게임' in df.columns: df['2게임'] = pd.to_numeric(df['2게임']).fillna(0).astype(int)
        return df
    else:
        return pd.DataFrame(columns=["날짜", "이름", "G핸디", "1게임", "2게임", "최종점수"])

def save_data(df):
    df.to_csv(DB_FILE, index=False)

def get_score_category(score):
    if score <= 144: return "144이하(언더파)"
    elif score <= 158: return "158이하(싱글)"
    elif score <= 178: return "178이하(중급)"
    elif score <= 198: return "198이하(보기)"
    else: return "199이상(입문)"

df_records = load_data()

# 3. 사이드바 메뉴
st.sidebar.title("⛳ 골프 모임 ERP")
menu = st.sidebar.radio("메뉴 이동", ["📊 대시보드 & 분석", "📝 성적 입력", "🏆 주간 랭킹", "⚙️ 데이터 수정/삭제"])

# --- 메뉴 1: 대시보드 & 분석 ---
if menu == "📊 대시보드 & 분석":
    st.header("📈 퍼포먼스 분석")
    if not df_records.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("👤 라운드별 점수 추이 (최근 5경기)")
            user_list = df_records["이름"].unique()
            selected_user = st.selectbox("선수 선택", user_list)
            
            user_df = df_records[df_records["이름"] == selected_user].sort_values("날짜", ascending=True).tail(5)
            
            plot_data = []
            for _, row in user_df.iterrows():
                if row['1게임'] > 0:
                    plot_data.append({"표시날짜": f"{row['날짜']}", "게임": "1게임", "점수": int(row['1게임'])})
                if row['2게임'] > 0:
                    plot_data.append({"표시날짜": f"{row['날짜']}", "게임": "2게임", "점수": int(row['2게임'])})
            
            if plot_data:
                plot_df = pd.DataFrame(plot_data)
                fig_scatter = px.scatter(plot_df, x=plot_df.index, y="점수", color="게임",
                                         text="점수", title=f"{selected_user}님의 경기별 흐름",
                                         color_discrete_map={"1게임": "#dc3545", "2게임": "#fd7e14"})
                
                # y축과 텍스트 라벨을 정수로 강제 설정
                fig_scatter.update_layout(
                    xaxis = dict(tickmode = 'array', tickvals = plot_df.index, ticktext = plot_df['표시날짜']),
                    yaxis = dict(tickformat = 'd') # y축 눈금을 정수(d) 형식으로
                )
                fig_scatter.update_traces(marker=dict(size=12), textposition='top center', texttemplate='%{y}')
                st.plotly_chart(fig_scatter, use_container_width=True)
            else:
                st.write("표시할 게임 데이터가 없습니다.")
            
        with col2:
            st.subheader("⛳ 선수별 평균 성적 (빨주노초파)")
            avg_scores = df_records.groupby("이름")["최종점수"].mean().sort_values().reset_index()
            avg_scores['구간'] = avg_scores['최종점수'].apply(get_score_category)
            color_map = {
                "144이하(언더파)": "#dc3545", "158이하(싱글)": "#fd7e14", 
                "178이하(중급)": "#ffc107", "198이하(보기)": "#28a745", "199이상(입문)": "#007bff"
            }
            fig_avg = px.bar(avg_scores, x="이름", y="최종점수", color="구간",
                             color_discrete_map=color_map,
                             category_orders={"구간": ["144이하(언더파)", "158이하(싱글)", "178이하(중급)", "198이하(보기)", "199이상(입문)"]})
            st.plotly_chart(fig_avg, use_container_width=True)
    else:
        st.info("데이터가 없습니다.")

# --- 메뉴 2: 성적 입력 ---
elif menu == "📝 성적 입력":
    st.header("📝 경기 결과 기록")
    with st.form("input_form"):
        c1, c2 = st.columns(2)
        with c1:
            date = st.date_input("경기 일자", datetime.date.today())
            name = st.text_input("선수명")
            g_handi = st.number_input("G핸디 (소수점/음수 가능)", value=0.0, step=0.1, format="%.1f")
        with c2:
            g1 = st.number_input("1게임 스코어", min_value=0, max_value=200, value=80)
            g2 = st.number_input("2게임 스코어", min_value=0, max_value=200, value=0)
        
        if st.form_submit_button("기록 저장"):
            if name:
                final = round(float(g1 + g2) - float(g_handi), 1)
                new_row = pd.DataFrame([[date, name, g_handi, int(g1), int(g2), final]], 
                                     columns=["날짜", "이름", "G핸디", "1게임", "2게임", "최종점수"])
                df_records = pd.concat([df_records, new_row], ignore_index=True)
                save_data(df_records)
                st.success(f"✅ {name}님 저장 완료! 최종 점수: {final:.1f}타")
            else:
                st.warning("이름을 입력하세요.")

# --- 메뉴 3: 주간 랭킹 ---
elif menu == "🏆 주간 랭킹":
    st.header("🏆 이번 주 스코어보드")
    if not df_records.empty:
        latest = df_records["날짜"].max()
        st.write(f"📅 최근 경기일: {latest}")
        weekly = df_records[df_records["날짜"] == latest].copy()
        def calc_avg(row):
            scores = [s for s in [row['1게임'], row['2게임']] if s > 0]
            return sum(scores) / len(scores) if scores else 0
        weekly["평균 점수"] = weekly.apply(calc_avg, axis=1).round(1)
        weekly = weekly.sort_values("최종점수").reset_index(drop=True)
        weekly.index += 1
        st.table(weekly[["이름", "G핸디", "1게임", "2게임", "평균 점수", "최종점수"]].style.format({
            "G핸디": "{:.1f}", "평균 점수": "{:.1f}", "최종점수": "{:.1f}", "1게임": "{:d}", "2게임": "{:d}"
        }))

# --- 메뉴 4: 데이터 수정/삭제 ---
elif menu == "⚙️ 데이터 수정/삭제":
    st.header("⚙️ 데이터 관리 (수정 및 삭제)")
    if not df_records.empty:
        df_with_id = df_records.copy()
        df_with_id.insert(0, '선택', False)
        edited_df = st.data_editor(
            df_with_id,
            column_config={
                "선택": st.column_config.CheckboxColumn("선택"),
                "최종점수": st.column_config.NumberColumn("최종점수", format="%.1f", disabled=True),
                "1게임": st.column_config.NumberColumn("1게임", format="%d"),
                "2게임": st.column_config.NumberColumn("2게임", format="%d"),
                "날짜": st.column_config.DateColumn("날짜", format="YYYY-MM-DD")
            },
            hide_index=True, use_container_width=True
        )
        if st.button("🗑️ 선택 항목 삭제 및 변경사항 저장"):
            final_df = edited_df[edited_df['선택'] == False].drop(columns=['선택'])
            final_df['최종점수'] = (final_df['1게임'].astype(float) + final_df['2게임'].astype(float)) - final_df['G핸디'].astype(float)
            final_df['최종점수'] = final_df['최종점수'].round(1)
            save_data(final_df)
            st.success("데이터가 업데이트되었습니다!")
            st.rerun()