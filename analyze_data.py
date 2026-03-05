import pandas as pd
import numpy as np
from pathlib import Path

# 데이터 로드
print("데이터 로딩 중...")
df_sales = pd.read_excel('25년 지역별 판매수량.xlsx')
df_large_items = pd.read_excel('브랜드별 대물 품목.xlsx')
df_service_center = pd.read_excel('서비스센터별 담당지역.xlsx')
df_specs = pd.read_excel('세트 및 단품코드별 부피,중량.xlsx')
df_cost = pd.read_excel('세트 및 단품코드별 지급시공비.xlsx')

print("데이터 로딩 완료!\n")

# 대물 품목 코드 추출
large_set_codes = set(df_large_items['세트코드'].dropna().unique())
large_item_codes = set(df_large_items['단품코드'].dropna().unique())

print(f"대물 세트코드 수: {len(large_set_codes)}")
print(f"대물 단품코드 수: {len(large_item_codes)}")

# 대물 품목 필터링
df_large_sales = df_sales[
    (df_sales['세트코드'].isin(large_set_codes)) | 
    (df_sales['단품코드'].isin(large_item_codes))
].copy()

print(f"대물 품목 판매 데이터 행 수: {len(df_large_sales)}")

# 유형 매핑 딕셔너리 생성 (세트코드+세트명칭 조합으로)
type_map = {}
for _, row in df_large_items.iterrows():
    if pd.notna(row['세트코드']) and pd.notna(row['세트명칭']):
        key = (row['세트코드'], row['세트명칭'])
        type_map[key] = row['유형']
    elif pd.notna(row['세트코드']):
        # 세트명칭이 없는 경우 세트코드만으로
        type_map[('set_only', row['세트코드'])] = row['유형']
    if pd.notna(row['단품코드']):
        type_map[('item', row['단품코드'])] = row['유형']

# 단품코드별 CBM, 중량 매핑
item_spec_map = {}
for _, row in df_specs.iterrows():
    if pd.notna(row['단품코드']):
        item_code = row['단품코드']
        if item_code not in item_spec_map:
            item_spec_map[item_code] = {'cbm': row['CBM'], 'weight': row['중량 (kg)']}

# 시공비 매핑 딕셔너리 생성
print("시공비 데이터 처리 중...")
cost_map = {}

# 단품코드별 시공비
for _, row in df_cost.iterrows():
    if pd.notna(row['단품코드']):
        cost_val = row['지급시공비(원)']
        # '*' 또는 문자열인 경우 0으로 처리
        if pd.isna(cost_val) or cost_val == '*' or isinstance(cost_val, str):
            cost_val = 0
        else:
            try:
                cost_val = float(cost_val)
            except:
                cost_val = 0
        cost_map[('item', row['단품코드'])] = cost_val

# 세트코드+세트명칭별 시공비 계산 (구성 단품들의 합산)
for (set_code, set_name), group in df_cost[df_cost['세트코드'].notna()].groupby(['세트코드', '세트명칭']):
    total_cost = 0
    for _, item_row in group.iterrows():
        if pd.notna(item_row['단품코드']):
            cost_val = item_row['지급시공비(원)']
            if pd.isna(cost_val) or cost_val == '*' or isinstance(cost_val, str):
                cost_val = 0
            else:
                try:
                    cost_val = float(cost_val)
                except:
                    cost_val = 0
            total_cost += cost_val
    cost_map[('set', set_code, set_name)] = total_cost

print(f"시공비 데이터 처리 완료")

# 세트코드+세트명칭별 CBM, 중량 계산 (구성 단품들의 합산)
print("\n세트별 CBM, 중량 계산 중 (세트코드+세트명칭 조합)...")
set_spec_map = {}

# df_specs에서 세트코드+세트명칭별로 그룹화하여 단품들의 CBM, 중량 합산
for (set_code, set_name), group in df_specs[df_specs['세트코드'].notna()].groupby(['세트코드', '세트명칭']):
    # 해당 세트를 구성하는 단품들의 CBM, 중량 합산
    total_cbm = 0
    total_weight = 0
    
    for _, item_row in group.iterrows():
        if pd.notna(item_row['단품코드']):
            total_cbm += item_row['CBM'] if pd.notna(item_row['CBM']) else 0
            total_weight += item_row['중량 (kg)'] if pd.notna(item_row['중량 (kg)']) else 0
    
    # 세트코드와 세트명칭을 함께 키로 사용
    key = (set_code, set_name)
    set_spec_map[key] = {'cbm': total_cbm, 'weight': total_weight}

print(f"세트 규격 계산 완료: {len(set_spec_map)}개 (세트코드+세트명칭 조합)")

# 서비스센터 매핑 딕셔너리
sc_map = dict(zip(df_service_center['담당지역'], df_service_center['서비스센터']))

# 지역 컬럼 추출
region_columns = [col for col in df_sales.columns if col not in ['브랜드', '세트코드', '세트명칭', '단품코드', '단품명칭', '2025년']]

print("\n데이터 처리 중...")

# 결과 리스트
results = []

for idx, row in df_large_sales.iterrows():
    if idx % 1000 == 0:
        print(f"  처리 중: {idx}/{len(df_large_sales)}")
    
    brand = row['브랜드']
    set_code = row['세트코드']
    set_name = row['세트명칭']
    item_code = row['단품코드']
    item_name = row['단품명칭']
    
    # 유형 찾기 (세트코드+세트명칭 조합으로)
    item_type = None
    if pd.notna(set_code) and pd.notna(set_name):
        item_type = type_map.get((set_code, set_name))
        if item_type is None:
            item_type = type_map.get(('set_only', set_code))
    elif pd.notna(set_code):
        item_type = type_map.get(('set_only', set_code))
    
    if item_type is None and pd.notna(item_code):
        item_type = type_map.get(('item', item_code))
    
    # 시디즈 브랜드에서 유형이 없는 경우 의자로 분류
    if item_type is None and brand == '시디즈':
        item_type = '의자'
    
    # 알로소, 일룸 브랜드에서 유형이 없는 경우 소파로 분류
    if item_type is None and brand in ['알로소', '일룸']:
        item_type = '소파'
    
    # CBM, 중량 찾기
    cbm = None
    weight = None
    cost = 0
    
    # 세트코드+세트명칭이 있으면 세트 규격 사용 (단품들의 합산값)
    if pd.notna(set_code) and pd.notna(set_name):
        key = (set_code, set_name)
        if key in set_spec_map:
            cbm = set_spec_map[key]['cbm']
            weight = set_spec_map[key]['weight']
        # 시공비
        cost_key = ('set', set_code, set_name)
        if cost_key in cost_map:
            cost = cost_map[cost_key]
    
    # 세트 규격을 못 찾았고 단품코드가 있으면 단품 규격 사용
    if (cbm is None or cbm == 0) and pd.notna(item_code) and item_code in item_spec_map:
        cbm = item_spec_map[item_code]['cbm']
        weight = item_spec_map[item_code]['weight']
    
    # 시공비 (단품)
    if cost == 0 and pd.notna(item_code):
        cost_key = ('item', item_code)
        if cost_key in cost_map:
            cost = cost_map[cost_key]
    
    # 각 지역별 판매수량 확인
    for region in region_columns:
        qty = row[region]
        if pd.notna(qty) and qty > 0:
            service_center = sc_map.get(region)
            if service_center:
                results.append({
                    '서비스센터': service_center,
                    '브랜드': brand,
                    '유형': item_type,
                    '세트코드': set_code,
                    '세트명칭': set_name,
                    '단품코드': item_code,
                    '단품명칭': item_name,
                    'CBM': cbm,
                    '중량(kg)': weight,
                    '지급시공비(원)': cost,
                    '판매수량': qty
                })

print(f"\n집계 완료! 총 {len(results)} 건의 데이터")

df_result = pd.DataFrame(results)

# ========== 시트 1: 대물 품목별 CBM, KG, 시공비, 전국 판매수량 ==========
print("\n시트 1 생성 중: 대물 품목별 CBM, KG, 시공비, 전국 판매수량...")
df_sheet1 = df_result.groupby(
    ['브랜드', '유형', '세트코드', '세트명칭', '단품코드', '단품명칭', 'CBM', '중량(kg)', '지급시공비(원)'], 
    dropna=False
).agg({'판매수량': 'sum'}).reset_index()

df_sheet1 = df_sheet1.rename(columns={'판매수량': '전국판매수량'})
df_sheet1['총시공비(원)'] = df_sheet1['지급시공비(원)'] * df_sheet1['전국판매수량']
df_sheet1 = df_sheet1.sort_values(['브랜드', '유형'])

# ========== 시트 2: 각 서비스센터의 대물 유형별 판매수량 및 시공비 ==========
print("시트 2 생성 중: 서비스센터별 대물 유형별 판매수량 및 시공비...")

# 판매수량 집계
df_sheet2_qty = df_result.groupby(['서비스센터', '유형'], dropna=False).agg({
    '판매수량': 'sum'
}).reset_index()

# 시공비 합계 집계
df_result['총시공비'] = df_result['지급시공비(원)'] * df_result['판매수량']
df_sheet2_cost = df_result.groupby(['서비스센터', '유형'], dropna=False).agg({
    '총시공비': 'sum'
}).reset_index()

# 피벗 테이블로 변환 (서비스센터를 행, 유형을 열로)
df_sheet2_qty_pivot = df_sheet2_qty.pivot(index='서비스센터', columns='유형', values='판매수량').fillna(0)
df_sheet2_cost_pivot = df_sheet2_cost.pivot(index='서비스센터', columns='유형', values='총시공비').fillna(0)

# 컬럼명 변경 (판매수량과 시공비 구분)
df_sheet2_qty_pivot.columns = [f'{col}_판매수량' for col in df_sheet2_qty_pivot.columns]
df_sheet2_cost_pivot.columns = [f'{col}_시공비(원)' for col in df_sheet2_cost_pivot.columns]

# 두 데이터프레임 병합
df_sheet2_pivot = pd.concat([df_sheet2_qty_pivot, df_sheet2_cost_pivot], axis=1)
df_sheet2_pivot = df_sheet2_pivot.reset_index()
df_sheet2_pivot = df_sheet2_pivot.sort_values('서비스센터')

# 컬럼 순서 정렬 (유형별로 판매수량, 시공비 순서로)
type_list = sorted(df_result['유형'].dropna().unique())
ordered_columns = ['서비스센터']
for item_type in type_list:
    qty_col = f'{item_type}_판매수량'
    cost_col = f'{item_type}_시공비(원)'
    if qty_col in df_sheet2_pivot.columns:
        ordered_columns.append(qty_col)
    if cost_col in df_sheet2_pivot.columns:
        ordered_columns.append(cost_col)

df_sheet2_pivot = df_sheet2_pivot[ordered_columns]

# ========== 시트 3: 대물 유형별 평균 CBM, 평균 KG, 평균 시공비, 전국 판매수량 ==========
print("시트 3 생성 중: 대물 유형별 평균 CBM, 평균 KG, 평균 시공비, 전국 판매수량...")
type_stats = []

for item_type in df_result['유형'].dropna().unique():
    type_data = df_result[df_result['유형'] == item_type]
    
    # 품목별로 고유한 CBM, 중량, 시공비 추출 (세트코드+세트명칭+단품코드 조합으로 중복 제거)
    unique_items = type_data.groupby(['세트코드', '세트명칭', '단품코드']).agg({
        'CBM': 'first',
        '중량(kg)': 'first',
        '지급시공비(원)': 'first'
    }).reset_index()
    
    # 평균 CBM 계산
    avg_cbm = unique_items['CBM'].mean()
    
    # 평균 중량 계산 (100kg 초과 제외)
    valid_weights = unique_items[unique_items['중량(kg)'] <= 100]['중량(kg)']
    avg_weight = valid_weights.mean() if len(valid_weights) > 0 else None
    
    # 평균 시공비 계산 (0 또는 빈 값 제외)
    valid_costs = unique_items[unique_items['지급시공비(원)'] > 0]['지급시공비(원)']
    avg_cost = valid_costs.mean() if len(valid_costs) > 0 else 0
    
    # 전국 판매수량
    total_sales = type_data['판매수량'].sum()
    
    # 총 시공비
    total_cost = (type_data['지급시공비(원)'] * type_data['판매수량']).sum()
    
    type_stats.append({
        '품목유형': item_type,
        '평균CBM': round(avg_cbm, 4) if pd.notna(avg_cbm) else None,
        '평균중량(kg)': round(avg_weight, 2) if pd.notna(avg_weight) else None,
        '평균시공비(원)': int(avg_cost) if pd.notna(avg_cost) else 0,
        '전국판매수량': int(total_sales),
        '총시공비(원)': int(total_cost)
    })

df_sheet3 = pd.DataFrame(type_stats)
df_sheet3 = df_sheet3.sort_values('품목유형')

# 엑셀 저장
print("\n엑셀 파일 저장 중...")
output_file = '대물품목_분석결과.xlsx'
with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
    df_sheet1.to_excel(writer, sheet_name='코드 기준', index=False)
    df_sheet2_pivot.to_excel(writer, sheet_name='서비스센터 기준', index=False)
    df_sheet3.to_excel(writer, sheet_name='품목 유형 기준', index=False)

print(f"\n결과 파일 저장 완료: {output_file}")

print("\n" + "="*80)
print("시트 1: 대물 품목별 CBM, KG, 시공비, 전국 판매수량 (상위 10개)")
print("="*80)
print(df_sheet1.head(10).to_string(index=False))
print(f"\n총 {len(df_sheet1):,} 건")

print("\n" + "="*80)
print("시트 2: 서비스센터별 대물 유형별 판매수량 및 시공비")
print("="*80)
print(df_sheet2_pivot.to_string(index=False))

print("\n" + "="*80)
print("시트 3: 대물 유형별 평균 CBM, 평균 KG, 평균 시공비, 전국 판매수량")
print("="*80)
print(df_sheet3.to_string(index=False))

print("\n분석 완료!")
