import pandas as pd
import streamlit as st
import plotly.graph_objects as go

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
    .main { background-color: #f8f9fa; }
    .metric-card {
        background: white;
        padding: 24px;
        border-radius: 16px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin-bottom: 16px;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 4px 16px rgba(0,0,0,0.12);
    }
    .metric-title {
        font-size: 14px;
        color: #6c757d;
        font-weight: 500;
        margin-bottom: 8px;
    }
    .metric-value {
        font-size: 32px;
        font-weight: 700;
        color: #212529;
        margin-bottom: 4px;
    }
    .metric-subtitle {
        font-size: 13px;
        color: #868e96;
    }
    .section-title {
        font-size: 20px;
        font-weight: 700;
        color: #212529;
        margin: 32px 0 16px 0;
        padding-left: 12px;
        border-left: 4px solid #667eea;
    }
    h1 { color: #212529; font-weight: 800; margin-bottom: 8px; }
    </style>
""", unsafe_allow_html=True)

# 데이터 로드
@st.cache_data(show_spinner=False)
def load_data():
    try:
        df_type_avg = pd.read_excel('대물품목_분석결과_v2.xlsx', sheet_name='품목유형별_평균값')
        
        # 구분별 월별 데이터 로드
        categories = ['거실장', '식탁', '서랍장', '소파', '매트리스', '의자', '모션베드']
        df_monthly_by_category = {}
        for category in categories:
            df_monthly_by_category[category] = pd.read_excel('대물품목_분석결과_v2.xlsx', sheet_name=f'{category}_월별건수')
        
        return df_type_avg, df_monthly_by_category
    except Exception as e:
        st.error(f"데이터 로딩 중 오류 발생: {str(e)}")
        return None, None

with st.spinner('데이터를 불러오는 중...'):
    df_type_avg, df_monthly_by_category = load_data()

if df_type_avg is None:
    st.stop()

# 타이틀
st.markdown("# 📊 2025년 대물 품목 분석")
st.markdown("<p style='color: #6c757d; font-size: 16px; margin-bottom: 32px;'>품목별 규격 분석 및 서비스센터 진행현황</p>", unsafe_allow_html=True)

# ========== 1. 품목 유형별 평균값 사분면 차트 ==========
st.markdown("<div class='section-title'>📋 품목 유형별 포지셔닝 분석</div>", unsafe_allow_html=True)

# 진행건수 데이터 추가
df_type_display = df_type_avg[['품목유형', '평균CBM', '평균중량(kg)', '평균시공비(원)']].copy()

# 각 품목의 총 진행건수 계산
for idx, row in df_type_display.iterrows():
    item_type = row['품목유형']
    total_count = 0
    
    # 품목 유형 매핑 (분석 데이터의 구분명과 매칭)
    type_mapping = {
        '거실장': '거실장',
        '식탁': '식탁',
        '서랍장': '서랍장',
        '소파': '소파',
        '매트리스': '매트리스',
        '의자': '의자',
        '모션베드': '모션베드'
    }
    
    if item_type in type_mapping:
        category = type_mapping[item_type]
        if category in df_monthly_by_category:
            total_count = df_monthly_by_category[category]['연간합계'].sum()
    
    df_type_display.loc[idx, '진행건수'] = int(total_count)

df_type_display = df_type_display.sort_values('품목유형')

# 사분면 차트 (버블 차트)
col_chart, col_table = st.columns([2, 1])

with col_chart:
    # 색상 매핑
    colors_map = {
        '거실장': '#4A90E2',
        '식탁': '#7ED321',
        '서랍장': '#BD10E0',
        '소파': '#F8E71C',
        '매트리스': '#F5A623',
        '의자': '#D0021B',
        '모션베드': '#9013FE'
    }
    
    fig_bubble = go.Figure()
    
    for _, row in df_type_display.iterrows():
        if pd.notna(row['평균CBM']) and pd.notna(row['평균중량(kg)']):
            fig_bubble.add_trace(go.Scatter(
                x=[row['평균CBM']],
                y=[row['평균중량(kg)']],
                mode='markers+text',
                name=row['품목유형'],
                marker=dict(
                    size=row['진행건수'] / 100,  # 진행건수에 비례한 크기
                    color=colors_map.get(row['품목유형'], '#666666'),
                    line=dict(width=2, color='white')
                ),
                text=row['품목유형'],
                textposition='top center',
                textfont=dict(size=12, color='#212529', family='Arial Black'),
                hovertemplate=(
                    '<b>%{text}</b><br>' +
                    f'CBM: {row["평균CBM"]:.4f}<br>' +
                    f'중량: {row["평균중량(kg)"]:.2f}kg<br>' +
                    f'시공비: {int(row["평균시공비(원)"]):,}원<br>' +
                    f'진행건수: {int(row["진행건수"]):,}건' +
                    '<extra></extra>'
                ),
                showlegend=False
            ))
    
    # 평균선 추가
    avg_cbm = df_type_display['평균CBM'].mean()
    avg_weight = df_type_display['평균중량(kg)'].mean()
    
    fig_bubble.add_hline(y=avg_weight, line_dash="dash", line_color="gray", opacity=0.5)
    fig_bubble.add_vline(x=avg_cbm, line_dash="dash", line_color="gray", opacity=0.5)
    
    fig_bubble.update_layout(
        xaxis_title='평균 CBM',
        yaxis_title='평균 중량 (kg)',
        height=500,
        plot_bgcolor='white',
        paper_bgcolor='white',
        xaxis=dict(showgrid=True, gridcolor='#f1f3f5'),
        yaxis=dict(showgrid=True, gridcolor='#f1f3f5'),
        hovermode='closest'
    )
    
    st.plotly_chart(fig_bubble, use_container_width=True)

with col_table:
    st.markdown("#### 📊 요약 표")
    
    # 요약 테이블
    df_summary = df_type_display[['품목유형', '평균CBM', '평균중량(kg)', '평균시공비(원)', '진행건수']].copy()
    df_summary = df_summary.sort_values('진행건수', ascending=False)
    
    st.dataframe(
        df_summary.style.format({
            '평균CBM': '{:.4f}',
            '평균중량(kg)': '{:.2f}',
            '평균시공비(원)': '{:,.0f}',
            '진행건수': '{:,.0f}'
        }),
        use_container_width=True,
        height=500,
        hide_index=True
    )

st.markdown("<br>", unsafe_allow_html=True)

# ========== 2. 서비스센터 월별 진행건수 ==========
st.markdown("<div class='section-title'>📈 서비스센터 월별 진행건수</div>", unsafe_allow_html=True)

# 필터
col_filter1, col_filter2, col_filter3 = st.columns(3)
with col_filter1:
    # 모든 구분의 서비스센터 목록 합치기
    all_centers = set()
    for df in df_monthly_by_category.values():
        all_centers.update(df['서비스센터'].tolist())
    centers_list = ['전체'] + sorted(list(all_centers))
    selected_center = st.selectbox("🏢 서비스센터", centers_list, key='center_select')

with col_filter2:
    categories_list = ['거실장', '식탁', '서랍장', '소파', '매트리스', '의자', '모션베드']
    selected_categories = st.multiselect(
        "📦 구분 (다중선택 가능)", 
        categories_list,
        default=['소파', '매트리스'],  # 기본값
        key='category_select'
    )

with col_filter3:
    chart_type = st.selectbox("📊 차트 유형", ['월별 추이', '품목별 비교'], key='chart_type')

month_cols = ['1월', '2월', '3월', '4월', '5월', '6월', '7월', '8월', '9월', '10월', '11월', '12월']

st.markdown("<br>", unsafe_allow_html=True)

# 필터에 따른 데이터 처리
if len(selected_categories) == 0:
    st.warning("최소 1개 이상의 구분을 선택해주세요.")
    st.stop()

# 선택된 구분들의 데이터 합산
df_combined = None
for category in selected_categories:
    df = df_monthly_by_category[category]
    if df_combined is None:
        df_combined = df[['서비스센터'] + month_cols].copy()
        df_combined['연간합계'] = df['연간합계']
    else:
        df_temp = df[['서비스센터'] + month_cols + ['연간합계']].copy()
        df_combined = df_combined.merge(df_temp, on='서비스센터', how='outer', suffixes=('', '_temp'))
        for col in month_cols + ['연간합계']:
            if f'{col}_temp' in df_combined.columns:
                df_combined[col] = df_combined[col].fillna(0) + df_combined[f'{col}_temp'].fillna(0)
                df_combined = df_combined.drop(columns=[f'{col}_temp'])

df_filtered = df_combined

if selected_center == '전체':
    # 전체 센터 표시 - 월별 값으로 표시
    st.markdown("### 📊 서비스센터별 월별 진행건수")
    
    # 월별 데이터 표시 (구분 필터에 따라 변동)
    df_display = df_filtered[['서비스센터'] + month_cols + ['연간합계']].copy()
    df_display = df_display.sort_values('연간합계', ascending=False)
    
    st.dataframe(
        df_display.style.format({col: '{:,.0f}' for col in month_cols + ['연간합계']}),
        use_container_width=True,
        height=400,
        hide_index=True
    )
    
    # 월별 추이 차트
    st.markdown("### 📈 진행건수 차트")
    
    if chart_type == '월별 추이':
        # 선택된 구분이 1개면 단일 라인, 여러 개면 다중 라인
        if len(selected_categories) == 1:
            # 단일 구분 라인 차트
            monthly_totals = df_filtered[month_cols].sum()
            
            fig_total = go.Figure()
            fig_total.add_trace(go.Scatter(
                x=month_cols,
                y=monthly_totals,
                mode='lines+markers',
                name=selected_categories[0],
                line=dict(width=3, color='#667eea'),
                marker=dict(size=10, color='#667eea'),
                fill='tozeroy',
                fillcolor='rgba(102, 126, 234, 0.1)',
                hovertemplate='%{x}<br>진행건수: %{y:,.0f}건<extra></extra>'
            ))
            fig_total.update_layout(
                xaxis_title='월',
                yaxis_title='진행건수',
                height=400,
                plot_bgcolor='white',
                paper_bgcolor='white',
                showlegend=False,
                hovermode='x unified',
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor='#f1f3f5')
            )
            st.plotly_chart(fig_total, use_container_width=True)
        else:
            # 다중 구분 라인 차트
            colors_map = {
                '거실장': '#4A90E2',
                '식탁': '#7ED321',
                '서랍장': '#BD10E0',
                '소파': '#F8E71C',
                '매트리스': '#F5A623',
                '의자': '#D0021B',
                '모션베드': '#9013FE'
            }
            
            fig_multi = go.Figure()
            
            for category in selected_categories:
                df_cat = df_monthly_by_category[category]
                if selected_center == '전체':
                    monthly_totals = df_cat[month_cols].sum()
                else:
                    center_data = df_cat[df_cat['서비스센터'] == selected_center]
                    if len(center_data) > 0:
                        monthly_totals = center_data[month_cols].iloc[0]
                    else:
                        continue
                
                fig_multi.add_trace(go.Scatter(
                    x=month_cols,
                    y=monthly_totals,
                    mode='lines+markers',
                    name=category,
                    line=dict(width=3, color=colors_map.get(category, '#666666')),
                    marker=dict(size=8, color=colors_map.get(category, '#666666')),
                    hovertemplate='%{x}<br>' + category + ': %{y:,.0f}건<extra></extra>'
                ))
            
            fig_multi.update_layout(
                xaxis_title='월',
                yaxis_title='진행건수',
                height=400,
                plot_bgcolor='white',
                paper_bgcolor='white',
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                ),
                hovermode='x unified',
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor='#f1f3f5')
            )
            st.plotly_chart(fig_multi, use_container_width=True)
    
    else:  # 품목별 비교
        # 품목별 바 차트
        # 선택된 구분들의 연간 합계 비교
        category_totals = []
        for category in selected_categories:
            df_cat = df_monthly_by_category[category]
            if selected_center == '전체':
                total = df_cat['연간합계'].sum()
            else:
                center_data = df_cat[df_cat['서비스센터'] == selected_center]
                total = center_data['연간합계'].iloc[0] if len(center_data) > 0 else 0
            category_totals.append({'품목': category, '진행건수': int(total)})
        
        df_category_totals = pd.DataFrame(category_totals)
        df_category_totals = df_category_totals.sort_values('진행건수', ascending=False)
        
        colors_map = {
            '거실장': '#4A90E2',
            '식탁': '#7ED321',
            '서랍장': '#BD10E0',
            '소파': '#F8E71C',
            '매트리스': '#F5A623',
            '의자': '#D0021B',
            '모션베드': '#9013FE'
        }
        
        fig_category = go.Figure()
        fig_category.add_trace(go.Bar(
            x=df_category_totals['품목'],
            y=df_category_totals['진행건수'],
            marker=dict(color=[colors_map.get(cat, '#666666') for cat in df_category_totals['품목']]),
            text=df_category_totals['진행건수'].apply(lambda x: f'{x:,}'),
            textposition='outside',
            hovertemplate='%{x}<br>진행건수: %{y:,.0f}건<extra></extra>'
        ))
        fig_category.update_layout(
            xaxis_title='품목',
            yaxis_title='진행건수',
            height=400,
            plot_bgcolor='white',
            paper_bgcolor='white',
            showlegend=False,
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='#f1f3f5')
        )
        st.plotly_chart(fig_category, use_container_width=True)

else:
    # 특정 센터 상세
    st.markdown(f"### 📊 {selected_center} 진행건수")
    
    if chart_type == '월별 추이':
        # 기존 월별 추이 차트
        center_data = df_filtered[df_filtered['서비스센터'] == selected_center]
        
        if len(center_data) == 0:
            st.info(f"{selected_center}의 {selected_category} 데이터가 없습니다.")
        else:
            center_data = center_data.iloc[0]
            
            # 월별 데이터 추출
            monthly_data = []
            for month in month_cols:
                monthly_data.append({
                    '월': month,
                    '진행건수': int(center_data[month])
                })
            
            df_monthly = pd.DataFrame(monthly_data)
            
            # 차트
            colors = ['#a5b4fc' if x != df_monthly['진행건수'].max() else '#667eea' for x in df_monthly['진행건수']]
            
            fig_center = go.Figure()
            fig_center.add_trace(go.Bar(
                x=df_monthly['월'],
                y=df_monthly['진행건수'],
                marker=dict(color=colors, line=dict(color='#667eea', width=1)),
                text=df_monthly['진행건수'].apply(lambda x: f'{x:,}'),
                textposition='outside',
                hovertemplate='%{x}<br>진행건수: %{y:,.0f}건<extra></extra>'
            ))
            fig_center.update_layout(
                xaxis_title='월',
                yaxis_title='진행건수',
                height=450,
                showlegend=False,
                plot_bgcolor='white',
                paper_bgcolor='white',
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor='#f1f3f5')
            )
            st.plotly_chart(fig_center, use_container_width=True)
            
            # 월별 상세 테이블
            st.markdown("### 📋 월별 상세 데이터")
            st.dataframe(
                df_monthly.style.format({'진행건수': '{:,.0f}'}),
                use_container_width=True,
                height=350,
                hide_index=True
            )
    
    else:  # 품목별 비교
        # 선택한 센터의 선택된 품목들의 월별 진행건수
        # 모든 품목의 월별 데이터 수집
        heatmap_data = []
        
        for category in selected_categories:
            df_cat = df_monthly_by_category[category]
            center_data = df_cat[df_cat['서비스센터'] == selected_center]
            
            if len(center_data) > 0:
                row_data = {'품목': category}
                for month in month_cols:
                    row_data[month] = int(center_data[month].iloc[0])
                row_data['합계'] = int(center_data['연간합계'].iloc[0])
                heatmap_data.append(row_data)
            
            df_heatmap = pd.DataFrame(heatmap_data)
            
            if len(df_heatmap) == 0:
                st.info(f"{selected_center}의 선택한 구분 데이터가 없습니다.")
            else:
                # 품목별 꺾은선 그래프 (월별 추이)
                fig_lines = go.Figure()
                
                colors_map = {
                    '거실장': '#4A90E2',
                    '식탁': '#7ED321',
                    '서랍장': '#BD10E0',
                    '소파': '#F8E71C',
                    '매트리스': '#F5A623',
                    '의자': '#D0021B',
                    '모션베드': '#9013FE'
                }
                
                # 월별 합계 계산
                monthly_totals = []
                for month in month_cols:
                    total = df_heatmap[month].sum()
                    monthly_totals.append(total)
                
                # 각 품목별 꺾은선 추가
                for category in selected_categories:
                    if category in df_heatmap['품목'].values:
                        row = df_heatmap[df_heatmap['품목'] == category].iloc[0]
                        fig_lines.add_trace(go.Scatter(
                            name=category,
                            x=month_cols,
                            y=[row[month] for month in month_cols],
                            mode='lines+markers',
                            line=dict(width=3, color=colors_map.get(category, '#666666')),
                            marker=dict(size=8, color=colors_map.get(category, '#666666')),
                            hovertemplate='%{x}<br>' + category + ': %{y:,.0f}건<extra></extra>'
                        ))
                
                # 월별 합계를 텍스트로 표시 (상단)
                fig_lines.add_trace(go.Scatter(
                    x=month_cols,
                    y=[max(monthly_totals) * 1.1] * len(month_cols),  # 그래프 상단에 위치
                    mode='text',
                    text=[f'합계: {int(t):,}건' for t in monthly_totals],
                    textposition='top center',
                    textfont=dict(size=12, color='#212529', family='Arial Black'),
                    showlegend=False,
                    hoverinfo='skip'
                ))
                
                fig_lines.update_layout(
                    xaxis_title='월',
                    yaxis_title='진행건수',
                    height=450,
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1
                    ),
                    xaxis=dict(showgrid=False),
                    yaxis=dict(showgrid=True, gridcolor='#f1f3f5'),
                    hovermode='x unified'
                )
                st.plotly_chart(fig_lines, use_container_width=True)
                
                # 품목별 합계 바 차트
                st.markdown("### 📊 품목별 연간 합계")
                
                df_category_total = df_heatmap[['품목', '합계']].sort_values('합계', ascending=False)
                
                fig_category = go.Figure()
                fig_category.add_trace(go.Bar(
                    x=df_category_total['품목'],
                    y=df_category_total['합계'],
                    marker=dict(color=[colors_map.get(cat, '#666666') for cat in df_category_total['품목']]),
                    text=df_category_total['합계'].apply(lambda x: f'{x:,}'),
                    textposition='outside',
                    hovertemplate='%{x}<br>진행건수: %{y:,.0f}건<extra></extra>'
                ))
                fig_category.update_layout(
                    xaxis_title='품목',
                    yaxis_title='진행건수',
                    height=400,
                    showlegend=False,
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    xaxis=dict(showgrid=False),
                    yaxis=dict(showgrid=True, gridcolor='#f1f3f5')
                )
                st.plotly_chart(fig_category, use_container_width=True)
                
                # 상세 테이블
                st.markdown("### 📋 품목별 월별 상세 데이터")
                st.dataframe(
                    df_heatmap.style.format({col: '{:,.0f}' for col in month_cols + ['합계']}),
                    use_container_width=True,
                    height=350,
                    hide_index=True
                )
