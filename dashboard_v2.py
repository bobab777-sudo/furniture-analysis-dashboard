import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from io import BytesIO

# 페이지 설정
st.set_page_config(
    page_title="대물 품목 분석 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 커스텀 CSS
st.markdown("""
    <style>
    .main { background-color: #f5f7fa; }
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px; background-color: white; padding: 15px;
        border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    .stTabs [data-baseweb="tab"] {
        height: 55px; padding: 0 30px; background-color: #f8f9fa;
        border-radius: 10px; font-weight: 600; font-size: 16px;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    h1 { color: #2c3e50; font-weight: 800; }
    h2 { color: #34495e; font-weight: 700; font-size: 28px; }
    h3 { color: #495057; font-weight: 600; font-size: 20px; }
    </style>
""", unsafe_allow_html=True)

# 데이터 로드
@st.cache_data(show_spinner=False)
def load_data():
    try:
        # 기존 분석 결과
        df_items = pd.read_excel('대물품목_분석결과.xlsx', sheet_name='코드 기준')
        df_center = pd.read_excel('대물품목_분석결과.xlsx', sheet_name='서비스센터 기준')
        df_type_avg = pd.read_excel('대물품목_분석결과.xlsx', sheet_name='품목 유형 기준')
        
        # 원본 데이터 (월별 정보 포함)
        df_sales_raw = pd.read_excel('25년 지역별 판매수량.xlsx')
        df_large_items = pd.read_excel('브랜드별 대물 품목.xlsx')
        df_service_center = pd.read_excel('서비스센터별 담당지역.xlsx')
        
        return df_items, df_center, df_type_avg, df_sales_raw, df_large_items, df_service_center
    except Exception as e:
        st.error(f"데이터 로딩 중 오류 발생: {str(e)}")
        return None, None, None, None, None, None

with st.spinner('데이터를 불러오는 중...'):
    df_items, df_center, df_type_avg, df_sales_raw, df_large_items, df_service_center = load_data()

if df_items is None:
    st.stop()

# 타이틀
st.markdown("""
    <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                padding: 40px; border-radius: 20px; margin-bottom: 40px;
                box-shadow: 0 8px 16px rgba(0,0,0,0.15);'>
        <h1 style='color: white; margin: 0; font-size: 48px; text-align: center;'>📊 대물 품목 분석 대시보드</h1>
        <p style='color: white; margin: 15px 0 0 0; font-size: 18px; opacity: 0.95; text-align: center;'>
            품목별 규격 분석 및 연도별 매출 시뮬레이션
        </p>
    </div>
""", unsafe_allow_html=True)

# 탭 생성
tab1, tab2 = st.tabs(["📊 데이터 분석", "📈 연도별 매출 시뮬레이션"])

# ========== 탭 1: 통합 데이터 분석 ==========
with tab1:
    st.markdown("## 📊 2025년 대물 품목 분석")
    
    # 상단 레이아웃: 필터(좌측) + 평균값 테이블(우측)
    col_left, col_right = st.columns([1, 2])
    
    with col_left:
        # 필터 섹션
        st.markdown("### 🔍 필터 설정")
        
        centers_list = ['전체'] + sorted(df_center['서비스센터'].tolist())
        selected_center = st.selectbox("서비스센터", centers_list)
        
        brands = ['전체'] + sorted(df_items['브랜드'].dropna().unique().tolist())
        selected_brand = st.selectbox("브랜드", brands)
        
        types = ['전체'] + sorted(df_items['유형'].dropna().unique().tolist())
        selected_type = st.selectbox("품목 유형", types)
    
    with col_right:
        # === 고정 영역: 품목 유형별 평균값 (필터 영향 없음) ===
        st.markdown("### 📋 품목 유형별 평균값")
        
        # 평균값과 전체 수량, 총 시공비 표시
        df_type_display = df_type_avg[['품목유형', '평균CBM', '평균중량(kg)', '평균시공비(원)', '전국판매수량', '총시공비(원)']].copy()
        df_type_display = df_type_display.sort_values('품목유형')
        
        st.dataframe(
            df_type_display.style.format({
                '평균CBM': '{:.4f}',
                '평균중량(kg)': '{:.2f}',
                '평균시공비(원)': '{:,.0f}',
                '전국판매수량': '{:,.0f}',
                '총시공비(원)': '{:,.0f}'
            }),
            use_container_width=True,
            height=300,
            hide_index=True
        )
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # === 센터별 품목 설치수량 및 시공비 ===
    st.markdown("### 🏢 센터별 품목 설치수량 및 시공비")
    
    # 판매수량 컬럼과 시공비 컬럼 분리
    qty_columns = [col for col in df_center.columns if col.endswith('_판매수량')]
    cost_columns = [col for col in df_center.columns if col.endswith('_시공비(원)')]
    
    # 품목 유형 리스트
    item_types = sorted(list(set([col.replace('_판매수량', '') for col in qty_columns])))
    
    # 브랜드 및 품목 유형 필터 적용
    if selected_brand != '전체' or selected_type != '전체':
        # 필터링할 컬럼 결정
        filtered_qty_cols = []
        filtered_cost_cols = []
        
        for item_type in item_types:
            # 품목 유형 필터
            if selected_type != '전체' and item_type != selected_type:
                continue
            
            # 브랜드 필터 (브랜드별 대물 품목 파일 참조)
            if selected_brand != '전체':
                # 해당 브랜드의 품목 유형인지 확인
                brand_types = df_large_items[df_large_items['브랜드'] == selected_brand]['유형'].dropna().unique()
                if item_type not in brand_types:
                    continue
            
            qty_col = f'{item_type}_판매수량'
            cost_col = f'{item_type}_시공비(원)'
            if qty_col in df_center.columns:
                filtered_qty_cols.append(qty_col)
            if cost_col in df_center.columns:
                filtered_cost_cols.append(cost_col)
    else:
        filtered_qty_cols = qty_columns
        filtered_cost_cols = cost_columns
    
    if selected_center == '전체':
        # 전체 센터 요약
        df_center_display = df_center.copy()
        
        # 센터별 소계 계산 (필터링된 컬럼만)
        if len(filtered_qty_cols) > 0:
            df_center_display['총설치수량'] = df_center_display[filtered_qty_cols].sum(axis=1).astype(int)
            df_center_display['총시공비(원)'] = df_center_display[filtered_cost_cols].sum(axis=1).astype(int)
        else:
            df_center_display['총설치수량'] = 0
            df_center_display['총시공비(원)'] = 0
        
        # 품목 유형별 컬럼 이름 변경 (판매→설치)
        rename_dict = {}
        for col in df_center_display.columns:
            if '_판매수량' in col:
                rename_dict[col] = col.replace('_판매수량', '_설치수량')
        df_center_display = df_center_display.rename(columns=rename_dict)
        
        # 필터링된 컬럼 이름도 변경
        filtered_qty_cols_renamed = [col.replace('_판매수량', '_설치수량') for col in filtered_qty_cols]
        
        # 표시할 컬럼 선택 (필터링된 컬럼만)
        display_cols = ['서비스센터']
        for qty_col in filtered_qty_cols_renamed:
            display_cols.append(qty_col)
            cost_col = qty_col.replace('_설치수량', '_시공비(원)')
            if cost_col in df_center_display.columns:
                display_cols.append(cost_col)
        display_cols += ['총설치수량', '총시공비(원)']
        
        # 품목 유형별 색상 매핑
        type_colors = {
            '거실장': '#4A90E2',
            '매트리스': '#F5A623',
            '모션매트리스': '#9013FE',
            '모션프레임': '#50E3C2',
            '소파': '#F8E71C',
            '식탁': '#7ED321',
            '의자': '#D0021B'
        }
        
        # HTML 테이블 생성
        html_table = '<table style="width:100%; border-collapse: collapse; font-size: 14px;">'
        
        # 헤더 행
        html_table += '<thead><tr style="position: sticky; top: 0;">'
        for col in display_cols:
            # 헤더 색상 결정
            bg_color = '#333333'  # 기본 색상
            text_color = 'white'
            
            if col != '서비스센터' and '총' not in col:
                for item_type in item_types:
                    if item_type in col:
                        bg_color = type_colors.get(item_type, '#666666')
                        break
            
            html_table += f'<th style="background-color: {bg_color}; color: {text_color}; padding: 12px; text-align: center; border: 1px solid #ddd; font-weight: bold;">{col}</th>'
        html_table += '</tr></thead>'
        
        # 데이터 행
        html_table += '<tbody>'
        for idx, row in df_center_display[display_cols].iterrows():
            html_table += '<tr>'
            for i, col in enumerate(display_cols):
                value = row[col]
                if col == '서비스센터':
                    formatted_value = str(value)
                    align = 'left'
                else:
                    formatted_value = f'{int(value):,}'
                    align = 'right'
                
                html_table += f'<td style="padding: 8px; text-align: {align}; border: 1px solid #ddd; background-color: white;">{formatted_value}</td>'
            html_table += '</tr>'
        html_table += '</tbody></table>'
        
        # HTML 테이블 표시
        st.markdown(html_table, unsafe_allow_html=True)
    else:
        # 특정 센터 상세
        center_data = df_center[df_center['서비스센터'] == selected_center].iloc[0]
        
        # 품목 유형 리스트 추출
        item_types = sorted(list(set([col.replace('_판매수량', '') for col in qty_columns])))
        
        center_type_data = []
        for item_type in item_types:
            qty_col = f'{item_type}_판매수량'
            cost_col = f'{item_type}_시공비(원)'
            
            qty = center_data[qty_col] if qty_col in center_data.index else 0
            cost = center_data[cost_col] if cost_col in center_data.index else 0
            
            if qty > 0 or cost > 0:
                center_type_data.append({
                    '품목유형': item_type,
                    '설치수량': int(qty),
                    '시공비(원)': int(cost)
                })
        
        df_center_type = pd.DataFrame(center_type_data)
        
        # 품목 유형별 색상 매핑
        type_colors = {
            '거실장': '#4A90E2',
            '매트리스': '#F5A623',
            '모션매트리스': '#9013FE',
            '모션프레임': '#50E3C2',
            '소파': '#F8E71C',
            '식탁': '#7ED321',
            '의자': '#D0021B'
        }
        
        if len(df_center_type) > 0:
            df_center_type = df_center_type.sort_values('설치수량', ascending=False)
            
            # 각 품목 유형에 색상 추가
            df_center_type['색상'] = df_center_type['품목유형'].map(type_colors)
            
            col_chart1, col_chart2 = st.columns(2)
            
            with col_chart1:
                fig_center_qty = go.Figure()
                fig_center_qty.add_trace(go.Bar(
                    x=df_center_type['품목유형'],
                    y=df_center_type['설치수량'],
                    marker=dict(color=df_center_type['색상']),
                    text=df_center_type['설치수량'].apply(lambda x: f'{x:,}'),
                    textposition='outside'
                ))
                fig_center_qty.update_layout(
                    title=dict(text=f'<b>{selected_center} - 품목 유형별 설치수량</b>', font=dict(size=18)),
                    xaxis_title='품목 유형',
                    yaxis_title='설치수량 (개)',
                    height=400,
                    showlegend=False,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='white'
                )
                st.plotly_chart(fig_center_qty, use_container_width=True)
            
            with col_chart2:
                fig_center_cost = go.Figure()
                fig_center_cost.add_trace(go.Bar(
                    x=df_center_type['품목유형'],
                    y=df_center_type['시공비(원)'],
                    marker=dict(color=df_center_type['색상']),
                    text=df_center_type['시공비(원)'].apply(lambda x: f'{x:,.0f}'),
                    textposition='outside'
                ))
                fig_center_cost.update_layout(
                    title=dict(text=f'<b>{selected_center} - 품목 유형별 시공비</b>', font=dict(size=18)),
                    xaxis_title='품목 유형',
                    yaxis_title='시공비 (원)',
                    height=400,
                    showlegend=False,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='white'
                )
                st.plotly_chart(fig_center_cost, use_container_width=True)
            
            # 테이블에서 색상 컬럼 제거
            df_center_type_display = df_center_type[['품목유형', '설치수량', '시공비(원)']].copy()
            
            st.dataframe(
                df_center_type_display.style.format({
                    '설치수량': '{:,.0f}',
                    '시공비(원)': '{:,.0f}'
                }),
                use_container_width=True,
                height=300,
                hide_index=True
            )
        else:
            st.info("해당 센터의 데이터가 없습니다.")
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # === 변동 영역: 필터에 따른 월별 설치수량 ===
    st.markdown("### 📈 월별 설치수량")
    
    # 대물 품목 코드 추출
    large_set_codes = set(df_large_items['세트코드'].dropna().unique())
    large_item_codes = set(df_large_items['단품코드'].dropna().unique())
    
    # 유형 매핑
    type_map = {}
    for _, row in df_large_items.iterrows():
        if pd.notna(row['세트코드']):
            type_map[('set', row['세트코드'])] = row['유형']
        if pd.notna(row['단품코드']):
            type_map[('item', row['단품코드'])] = row['유형']
    
    # 서비스센터 매핑
    sc_map = dict(zip(df_service_center['담당지역'], df_service_center['서비스센터']))
    region_columns = [col for col in df_sales_raw.columns if col not in ['브랜드', '세트코드', '세트명칭', '단품코드', '단품명칭', '2025년']]
    
    # 필터링된 데이터 생성
    filtered_sales = df_sales_raw[
        (df_sales_raw['세트코드'].isin(large_set_codes)) | 
        (df_sales_raw['단품코드'].isin(large_item_codes))
    ].copy()
    
    # 브랜드 필터
    if selected_brand != '전체':
        filtered_sales = filtered_sales[filtered_sales['브랜드'] == selected_brand]
    
    # 유형 매핑 추가
    filtered_sales['유형'] = filtered_sales.apply(
        lambda row: type_map.get(('set', row['세트코드'])) or type_map.get(('item', row['단품코드'])),
        axis=1
    )
    
    # 시디즈, 알로소, 일룸 처리
    filtered_sales.loc[(filtered_sales['유형'].isna()) & (filtered_sales['브랜드'] == '시디즈'), '유형'] = '의자'
    filtered_sales.loc[(filtered_sales['유형'].isna()) & (filtered_sales['브랜드'].isin(['알로소', '일룸'])), '유형'] = '소파'
    
    # 유형 필터
    if selected_type != '전체':
        filtered_sales = filtered_sales[filtered_sales['유형'] == selected_type]
    
    # 서비스센터 필터 (지역별 합산)
    if selected_center != '전체':
        # 해당 센터의 담당 지역 찾기
        center_regions = df_service_center[df_service_center['서비스센터'] == selected_center]['담당지역'].tolist()
        # 해당 지역 컬럼만 선택
        valid_regions = [col for col in region_columns if col in center_regions]
    else:
        valid_regions = region_columns
    
    # 월별 유형별 설치수량 집계
    monthly_data = []
    month_order = ['1월', '2월', '3월', '4월', '5월', '6월', '7월', '8월', '9월', '10월', '11월', '12월']
    
    for month in month_order:
        month_sales = filtered_sales[filtered_sales['2025년'] == month]
        
        if selected_type == '전체':
            # 유형별로 집계
            for item_type in month_sales['유형'].dropna().unique():
                type_sales = month_sales[month_sales['유형'] == item_type]
                total_qty = 0
                
                for region in valid_regions:
                    if region in type_sales.columns:
                        total_qty += type_sales[region].sum()
                
                monthly_data.append({
                    '월': month,
                    '유형': item_type,
                    '설치수량': total_qty
                })
        else:
            # 선택된 유형만
            total_qty = 0
            for region in valid_regions:
                if region in month_sales.columns:
                    total_qty += month_sales[region].sum()
            
            monthly_data.append({
                '월': month,
                '유형': selected_type,
                '설치수량': total_qty
            })
    
    df_monthly = pd.DataFrame(monthly_data)
    
    # 품목 유형별 색상 매핑 (전역 사용)
    type_colors = {
        '거실장': '#4A90E2',
        '매트리스': '#F5A623',
        '모션매트리스': '#9013FE',
        '모션프레임': '#50E3C2',
        '소파': '#F8E71C',
        '식탁': '#7ED321',
        '의자': '#D0021B'
    }
    
    if len(df_monthly) > 0:
        # 월별 설치 추이 그래프
        fig_monthly = go.Figure()
        
        if selected_type == '전체':
            # 유형별로 라인 추가 (색상 적용)
            for item_type in df_monthly['유형'].unique():
                type_data = df_monthly[df_monthly['유형'] == item_type]
                color = type_colors.get(item_type, '#666666')
                fig_monthly.add_trace(go.Scatter(
                    x=type_data['월'],
                    y=type_data['설치수량'],
                    mode='lines+markers',
                    name=item_type,
                    line=dict(width=3, color=color),
                    marker=dict(size=10, color=color)
                ))
        else:
            # 단일 유형
            fig_monthly.add_trace(go.Scatter(
                x=df_monthly['월'],
                y=df_monthly['설치수량'],
                mode='lines+markers',
                name=selected_type,
                line=dict(width=4, color='#667eea'),
                marker=dict(size=12),
                fill='tozeroy',
                fillcolor='rgba(102, 126, 234, 0.2)'
            ))
        
        fig_monthly.update_layout(
            title=dict(text='<b>월별 설치 추이</b>', font=dict(size=24)),
            xaxis_title='월',
            yaxis_title='설치수량',
            height=500,
            hovermode='x unified',
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='white',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        st.plotly_chart(fig_monthly, use_container_width=True)
        
        # 월별 데이터 테이블
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("### 📋 월별 상세 데이터")
        
        # 피벗 테이블로 변환
        if selected_type == '전체':
            df_monthly_pivot = df_monthly.pivot(index='월', columns='유형', values='설치수량').fillna(0)
            df_monthly_pivot = df_monthly_pivot.astype(int)
            # 월 순서 정렬
            df_monthly_pivot = df_monthly_pivot.reindex(month_order, fill_value=0)
            df_monthly_pivot['합계'] = df_monthly_pivot.sum(axis=1)
            
            # 행과 열 전치 (품목 유형이 행, 월이 열)
            df_monthly_transposed = df_monthly_pivot.T
            
        else:
            df_monthly_pivot = df_monthly.set_index('월')[['설치수량']]
            df_monthly_pivot = df_monthly_pivot.astype(int)
            # 월 순서 정렬
            df_monthly_pivot = df_monthly_pivot.reindex(month_order, fill_value=0)
            
            # 행과 열 전치
            df_monthly_transposed = df_monthly_pivot.T
        
        st.dataframe(
            df_monthly_transposed.style.format('{:,.0f}'),
            use_container_width=True,
            hide_index=False  # 품목 유형 인덱스는 표시
        )
        
        # 엑셀 다운로드 버튼
        st.markdown("<br>", unsafe_allow_html=True)
        
        # 엑셀 파일 생성
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # 평균값 테이블
            df_type_avg[['품목유형', '평균CBM', '평균중량(kg)', '평균시공비(원)']].to_excel(writer, sheet_name='유형별_평균규격', index=False)
            # 월별 데이터 (전치된 것을 다시 원래대로)
            df_monthly_transposed.T.to_excel(writer, sheet_name='월별_설치추이')
        
        excel_data = output.getvalue()
        
        st.download_button(
            label="📥 데이터 엑셀 다운로드",
            data=excel_data,
            file_name=f"대물품목_분석_{selected_center}_{selected_brand}_{selected_type}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.info("선택한 필터 조건에 해당하는 데이터가 없습니다.")

# ========== 탭 2: 연도별 매출 시뮬레이션 ==========
with tab2:
    st.markdown("### 📈 연도별 매출 시뮬레이션")
    
    # 설정 패널
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        growth_rate = st.number_input("전년대비 매출 상승률 (%)", value=20.0, step=1.0, min_value=-50.0, max_value=200.0)
    with col2:
        num_years = st.number_input("시뮬레이션 기간 (년)", value=5, step=1, min_value=1, max_value=10)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 2025년 기준 데이터 (설치수량만 계산)
    qty_columns_sim = [col for col in df_center.columns if col.endswith('_판매수량')]
    total_sales_2025 = df_center[qty_columns_sim].sum().sum()
    total_cost_2025 = df_type_avg['총시공비(원)'].sum()
    
    # 연도별 시뮬레이션 데이터 생성
    simulation_data = []
    
    for year_offset in range(num_years + 1):
        year = 2025 + year_offset
        growth_factor = (1 + growth_rate / 100) ** year_offset
        
        projected_sales = total_sales_2025 * growth_factor
        projected_cost = total_cost_2025 * growth_factor
        
        simulation_data.append({
            '연도': f'{year}년',
            '예상설치수량': int(projected_sales),
            '예상시공비(원)': int(projected_cost),
            '전년대비증가율(%)': 0 if year_offset == 0 else growth_rate
        })
    
    df_simulation = pd.DataFrame(simulation_data)
    
    # 시뮬레이션 결과 테이블
    st.markdown("### 📋 연도별 예측 결과")
    st.dataframe(
        df_simulation.style.format({
            '예상설치수량': '{:,.0f}',
            '예상시공비(원)': '{:,.0f}',
            '전년대비증가율(%)': '{:.1f}'
        }),
        use_container_width=True,
        height=min(400, (num_years + 2) * 40),
        hide_index=True
    )
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 설치수량 추이 그래프
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        fig_sales = go.Figure()
        fig_sales.add_trace(go.Scatter(
            x=df_simulation['연도'],
            y=df_simulation['예상설치수량'],
            mode='lines+markers',
            name='예상설치수량',
            line=dict(width=4, color='#667eea'),
            marker=dict(size=12),
            fill='tozeroy',
            fillcolor='rgba(102, 126, 234, 0.2)'
        ))
        fig_sales.update_layout(
            title=dict(text='<b>연도별 예상 설치수량</b>', font=dict(size=20)),
            xaxis_title='연도',
            yaxis_title='설치수량 (개)',
            height=400,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='white'
        )
        st.plotly_chart(fig_sales, use_container_width=True)
    
    with col_chart2:
        fig_cost = go.Figure()
        fig_cost.add_trace(go.Scatter(
            x=df_simulation['연도'],
            y=df_simulation['예상시공비(원)'],
            mode='lines+markers',
            name='예상시공비',
            line=dict(width=4, color='#f093fb'),
            marker=dict(size=12),
            fill='tozeroy',
            fillcolor='rgba(240, 147, 251, 0.2)'
        ))
        fig_cost.update_layout(
            title=dict(text='<b>연도별 예상 시공비</b>', font=dict(size=20)),
            xaxis_title='연도',
            yaxis_title='시공비 (원)',
            height=400,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='white'
        )
        st.plotly_chart(fig_cost, use_container_width=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 품목 유형별 시뮬레이션
    st.markdown("### 📦 품목 유형별 연도별 예측")
    
    type_simulation_data = []
    
    for _, type_row in df_type_avg.iterrows():
        type_name = type_row['품목유형']
        sales_2025 = type_row['전국판매수량']
        cost_2025 = type_row['총시공비(원)']
        
        for year_offset in range(num_years + 1):
            year = 2025 + year_offset
            growth_factor = (1 + growth_rate / 100) ** year_offset
            
            type_simulation_data.append({
                '품목유형': type_name,
                '연도': f'{year}년',
                '예상설치수량': int(sales_2025 * growth_factor),
                '예상시공비(원)': int(cost_2025 * growth_factor)
            })
    
    df_type_simulation = pd.DataFrame(type_simulation_data)
    
    # 품목 유형별 색상 매핑
    type_colors = {
        '거실장': '#4A90E2',
        '매트리스': '#F5A623',
        '모션매트리스': '#9013FE',
        '모션프레임': '#50E3C2',
        '소파': '#F8E71C',
        '식탁': '#7ED321',
        '의자': '#D0021B'
    }
    
    # 품목 유형 선택
    selected_sim_type = st.selectbox("품목 유형 선택", df_type_avg['품목유형'].tolist())
    
    df_selected_type = df_type_simulation[df_type_simulation['품목유형'] == selected_sim_type]
    selected_color = type_colors.get(selected_sim_type, '#666666')
    
    col_type1, col_type2 = st.columns(2)
    
    with col_type1:
        fig_type_sales = go.Figure()
        fig_type_sales.add_trace(go.Bar(
            x=df_selected_type['연도'],
            y=df_selected_type['예상설치수량'],
            marker=dict(color=selected_color),
            text=df_selected_type['예상설치수량'].apply(lambda x: f'{x:,}'),
            textposition='outside'
        ))
        fig_type_sales.update_layout(
            title=dict(text=f'<b>{selected_sim_type} - 연도별 설치수량</b>', font=dict(size=18)),
            xaxis_title='연도',
            yaxis_title='설치수량 (개)',
            height=400,
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='white'
        )
        st.plotly_chart(fig_type_sales, use_container_width=True)
    
    with col_type2:
        fig_type_cost = go.Figure()
        fig_type_cost.add_trace(go.Bar(
            x=df_selected_type['연도'],
            y=df_selected_type['예상시공비(원)'],
            marker=dict(color=selected_color),
            text=df_selected_type['예상시공비(원)'].apply(lambda x: f'{x:,}'),
            textposition='outside'
        ))
        fig_type_cost.update_layout(
            title=dict(text=f'<b>{selected_sim_type} - 연도별 시공비</b>', font=dict(size=18)),
            xaxis_title='연도',
            yaxis_title='시공비 (원)',
            height=400,
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='white'
        )
        st.plotly_chart(fig_type_cost, use_container_width=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 전체 품목 유형별 비교 테이블
    st.markdown("### 📊 전체 품목 유형별 최종년도 예측")
    
    final_year = 2025 + num_years
    df_final_year = df_type_simulation[df_type_simulation['연도'] == f'{final_year}년'].copy()
    df_final_year = df_final_year.sort_values('예상설치수량', ascending=False).reset_index(drop=True)
    df_final_year.insert(0, '순위', range(1, len(df_final_year) + 1))
    
    st.dataframe(
        df_final_year.style.format({
            '순위': '{:d}',
            '예상설치수량': '{:,.0f}',
            '예상시공비(원)': '{:,.0f}'
        }),
        use_container_width=True,
        height=300,
        hide_index=True
    )
