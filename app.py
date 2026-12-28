import streamlit as st
import pandas as pd
import joblib
import plotly.graph_objects as go
import plotly.express as px

# 1. 페이지 및 모델 로드
st.set_page_config(page_title="가스터빈 압축기 예지보전", layout="wide", initial_sidebar_state="expanded")

@st.cache_resource
def load_model():
    return joblib.load('best_rf_model.pkl')

model = load_model()

# 2. 물리적 논리가 완벽히 맞아떨어지는 시나리오 프리셋 정의
PRESETS = {
    "수동 조작 모드": {},
    "최고 부하 (상태 최상)": {
        "lever": 9.3, "speed": 27.0, "gtt": 72765.0, "ts": 645.0, "tp": 645.0, 
        "gtn": 3560.0, "ggn": 9734.0, "mf": 1.73, "tic": 87.5, 
        "t48": 1051.0, "t2": 770.0, "p2": 22.8, "p48": 4.54, "pexh": 1.05
    },
    "최고 부하 (압축기 열화/경고)": {
        "lever": 9.3, "speed": 27.0, "gtt": 72772.0, "ts": 645.0, "tp": 645.0, 
        "gtn": 3560.0, "ggn": 9785.0, "mf": 1.80, "tic": 91.0, 
        "t48": 1102.0, "t2": 786.0, "p2": 22.4, "p48": 4.48, "pexh": 1.05
    }
}

# 3. Session State 초기화 (앱 최초 실행 시 '최상' 상태로 세팅)
if 'initialized' not in st.session_state:
    for key, value in PRESETS["최고 부하 (상태 최상)"].items():
        st.session_state[key] = value
    st.session_state['initialized'] = True

# 4. 시나리오 선택 시 발동하는 콜백 함수 (모든 센서값을 한 번에 덮어씌움)
def apply_scenario():
    selected = st.session_state.scenario_selector
    if selected != "수동 조작 모드":
        for key, value in PRESETS[selected].items():
            st.session_state[key] = value

# ==========================================
# 대시보드 UI 영역
# ==========================================
st.title("⚓ 함정 가스터빈 압축기 예지보전(PdM) 대시보드")
st.markdown("현재 가동 중인 가스터빈의 주요 센서 데이터를 기반으로 **압축기 열화 계수(Decay State Coefficient)**를 실시간 예측합니다.")

# 사이드바 - 시나리오 선택기
st.sidebar.header("⚙️ 운항 시나리오 선택")
st.sidebar.selectbox(
    "현장 상황에 맞는 프리셋을 선택하세요.", 
    options=list(PRESETS.keys()), 
    key="scenario_selector", 
    on_change=apply_scenario # 선택이 바뀌면 함수 자동 실행
)

st.sidebar.divider()

# 사이드바 - 입력 위젯 (Session State와 양방향 바인딩)
st.sidebar.subheader("1. 운항 제어 조건")
lever = st.sidebar.slider("Lever position", min_value=1.0, max_value=9.3, step=0.1, key="lever")
speed = st.sidebar.number_input("Ship speed (v) [knots]", min_value=0.0, max_value=30.0, key="speed")

st.sidebar.subheader("2. 핵심 동력 지표")
gtt = st.sidebar.number_input("GT shaft torque (GTT)", min_value=0.0, max_value=100000.0, key="gtt")
ts = st.sidebar.number_input("Starboard Propeller (Ts)", min_value=0.0, max_value=2000.0, key="ts")
tp = st.sidebar.number_input("Port Propeller (Tp)", min_value=0.0, max_value=2000.0, key="tp")
gtn = st.sidebar.number_input("GT revs (GTn) [rpm]", min_value=0.0, max_value=5000.0, key="gtn")
ggn = st.sidebar.number_input("Gas Generator revs (GGn)", min_value=0.0, max_value=15000.0, key="ggn")

st.sidebar.subheader("3. 열역학 및 연료 지표")
mf = st.sidebar.number_input("Fuel flow (mf) [kg/s]", min_value=0.0, max_value=5.0, key="mf")
tic = st.sidebar.number_input("Turbine Injecton Control (TIC)", min_value=0.0, max_value=100.0, key="tic")
t48 = st.sidebar.number_input("HP Turbine exit temp (T48)", min_value=0.0, max_value=2000.0, key="t48")
t2 = st.sidebar.number_input("GT Compressor outlet temp (T2)", min_value=0.0, max_value=1500.0, key="t2")
p2 = st.sidebar.number_input("GT Compressor outlet pressure (P2)", min_value=0.0, max_value=30.0, key="p2")
p48 = st.sidebar.number_input("HP Turbine exit pressure (P48)", min_value=0.0, max_value=10.0, key="p48")
pexh = st.sidebar.number_input("GT exhaust pressure (Pexh)", min_value=0.0, max_value=5.0, key="pexh")

# 데이터 프레임 구성
def process_input():
    original_features = model.feature_names_in_
    input_data = {col: [0.0] for col in original_features}
    
    for col in original_features:
        if 'GTT' in col: input_data[col] = [gtt]
        elif 'T48' in col: input_data[col] = [t48]
        elif 'TIC' in col: input_data[col] = [tic]
        elif 'GTn' in col: input_data[col] = [gtn]
        elif 'GGn' in col: input_data[col] = [ggn]
        elif 'T2' in col: input_data[col] = [t2]
        elif 'P2' in col: input_data[col] = [p2]
        elif 'P48' in col: input_data[col] = [p48]
        elif 'Pexh' in col: input_data[col] = [pexh]
        elif 'mf' in col: input_data[col] = [mf]
        elif 'Avg' in col: input_data[col] = [(ts + tp) / 2]
        elif 'Starboard' in col: input_data[col] = [ts]
        elif 'Port' in col: input_data[col] = [tp]
        elif 'Lever' in col: input_data[col] = [lever]
        elif 'speed' in col: input_data[col] = [speed]
    return pd.DataFrame(input_data)

input_df = process_input()

st.subheader("📊 실시간 모니터링 데이터")
st.dataframe(input_df, use_container_width=True)
st.divider()

col1, col2 = st.columns([1, 2])

with col1:
    predict_btn = st.button("진단 실행 (Run Diagnostics)", type="primary", use_container_width=True)

if predict_btn:
    prediction = model.predict(input_df)[0]
    
    with col2:
        if prediction >= 0.990:
            st.success(f"✅ 예측된 열화 계수: {prediction:.4f} (상태: 최상)")
        elif prediction >= 0.980:
            st.info(f"ℹ️ 예측된 열화 계수: {prediction:.4f} (상태: 정상)")
        else:
            st.error(f"🚨 예측된 열화 계수: {prediction:.4f} (상태: 불량)")
            st.warning("⚠️ **경고:** 압축기 열화가 한계치에 도달했습니다. 즉각적인 설비 점검을 권장합니다.")

    st.divider()
    
    # 7. 시각화 대시보드 영역 추가
    st.subheader("📈 설비 상태 정밀 진단 뷰")
    
    viz_col1, viz_col2 = st.columns(2)
    
    # [시각화 1] 상태 게이지 차트
    with viz_col1:
        fig_gauge = go.Figure(go.Indicator(
            mode = "gauge+number",
            value = prediction,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "압축기 건전성 지수 (Health Score)", 'font': {'size': 16, 'color': 'gray'}},
            number = {'valueformat': ".4f"},
            gauge = {
                'axis': {'range': [0.95, 1.0], 'tickwidth': 1, 'tickcolor': "darkblue"},
                'bar': {'color': "black"},
                'steps': [
                    {'range': [0.95, 0.98], 'color': "#ff6b6b"}, # 불량 (Red)
                    {'range': [0.98, 0.99], 'color': "#feca57"}, # 정상 (Yellow)
                    {'range': [0.99, 1.0], 'color': "#1dd1a1"}   # 최상 (Green)
                ],
                'threshold': {
                    'line': {'color': "black", 'width': 4},
                    'thickness': 0.75,
                    'value': prediction
                }
            }
        ))
        fig_gauge.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig_gauge, use_container_width=True)

    # [시각화 2] 열화 보상 작용 모니터링 (온도, 연료, 제어율)
    with viz_col2:
        # 입력된 데이터에서 핵심 3변수만 추출
        core_features = ['HP Turbine exit temp (T48)', 'Turbine Injecton Control (TIC)', 'Fuel flow (mf)']
        core_values = [t48, tic, mf]
        
        fig_bar = px.bar(
            x=core_features, 
            y=core_values, 
            text=core_values,
            color=core_features,
            title="🔥 주요 열역학/연료 부하 상태 (가설 1 검증 지표)",
            labels={'x': '센서 지표', 'y': '현재 측정값'}
        )
        # 텍스트 라벨 위치 및 디자인 조정
        fig_bar.update_traces(texttemplate='%{text:.1f}', textposition='outside')
        fig_bar.update_layout(
            height=300, 
            showlegend=False, 
            margin=dict(l=20, r=20, t=50, b=20),
            yaxis_range=[0, max(core_values)*1.2] # 막대 텍스트가 잘리지 않도록 여백 확보
        )
        st.plotly_chart(fig_bar, use_container_width=True)