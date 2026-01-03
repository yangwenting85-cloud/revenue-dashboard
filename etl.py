import pandas as pd
import re
from datetime import datetime

def extract_dimensions(df):
    """
    Extracts dimension tables from the source dataframe.
    """
    # 1. Dim_Region
    # RegionKey (Generated ID), 销售区域, 省区, 对接医技, 临床上量
    dim_region = df[['销售区域', '省区', '对接医技', '临床上量']].drop_duplicates().reset_index(drop=True)
    dim_region['RegionKey'] = dim_region.index + 1
    # Fill NA
    dim_region = dim_region.fillna('Unknown')
    
    # 2. Dim_Hospital
    # HospitalKey, 医院, 销售性质
    dim_hospital = df[['医院', '销售性质']].drop_duplicates().reset_index(drop=True)
    dim_hospital['HospitalKey'] = dim_hospital.index + 1
    dim_hospital = dim_hospital.fillna('Unknown')
    
    # 3. Dim_Product
    # ProductKey, 产品分类
    dim_product = df[['产品分类']].drop_duplicates().reset_index(drop=True)
    dim_product['ProductKey'] = dim_product.index + 1
    dim_product = dim_product.fillna('Unknown')
    
    return dim_region, dim_hospital, dim_product

def transform_fact(df, dim_region, dim_hospital, dim_product):
    """
    Transforms the wide source dataframe into a long Fact table.
    """
    fact_records = []
    
    # Mapping dictionaries for fast lookup
    # Using tuple of keys to map back to ID
    region_map = dim_region.set_index(['销售区域', '省区', '对接医技', '临床上量'])['RegionKey'].to_dict()
    hospital_map = dim_hospital.set_index(['医院', '销售性质'])['HospitalKey'].to_dict()
    product_map = dim_product.set_index(['产品分类'])['ProductKey'].to_dict()
    
    # Regex Patterns
    # 1. Monthly Library Quantity: 1月文库任务 / 1月文库达成
    p_lib_qty = re.compile(r'(\d+)月文库(任务|达成|调整任务)')
    # 2. Monthly Library Amount: 1月文库金额任务 / 1月文库金额达成
    p_lib_amt = re.compile(r'(\d+)月文库金额(任务|达成|调整任务)')
    # 3. Quarterly Revenue: 25年Q1收入任务 / 25年Q1收入达成
    p_rev_q = re.compile(r'(\d+)年Q(\d)收入(任务|达成)')
    # 4. Yearly Library: 全年文库(任务|达成)
    p_lib_year = re.compile(r'全年文库(任务|达成)$') # strict end to avoid "达成率"
    # 5. Yearly Revenue: 全年收入总金额 (Actual)
    p_rev_year = re.compile(r'全年收入总金额')

    # Iterate rows
    for idx, row in df.iterrows():
        # Resolve Dimension Keys
        r_key = row.get('销售区域', 'Unknown')
        p_prov = row.get('省区', 'Unknown')
        r_rep = row.get('对接医技', 'Unknown')
        r_clin = row.get('临床上量', 'Unknown')
        
        h_name = row.get('医院', 'Unknown')
        h_type = row.get('销售性质', 'Unknown')
        
        prod_cat = row.get('产品分类', 'Unknown')
        
        # Handle NaN for lookup
        r_key = r_key if pd.notna(r_key) else 'Unknown'
        p_prov = p_prov if pd.notna(p_prov) else 'Unknown'
        r_rep = r_rep if pd.notna(r_rep) else 'Unknown'
        r_clin = r_clin if pd.notna(r_clin) else 'Unknown'
        h_name = h_name if pd.notna(h_name) else 'Unknown'
        h_type = h_type if pd.notna(h_type) else 'Unknown'
        prod_cat = prod_cat if pd.notna(prod_cat) else 'Unknown'

        region_id = region_map.get((r_key, p_prov, r_rep, r_clin))
        hospital_id = hospital_map.get((h_name, h_type))
        product_id = product_map.get((prod_cat))
        
        if not all([region_id, hospital_id, product_id]):
            # Should not happen if extraction logic aligns, but safety check
            continue

        # Scan columns
        for col in df.columns:
            col_str = str(col)
            # Skip calculated fields explicitly to avoid regex over-matching
            if any(x in col_str for x in ['同比', '环比', '完成率', '达成率']):
                continue
                
            val = row[col]
            # Skip if value is 0 or NaN to save space? 
            # User wants to see gaps, but typically 0 is useful. NaN might not be.
            # Let's keep 0s for now, convert NaN to 0
            try:
                val = float(val)
                if pd.isna(val): val = 0
            except:
                val = 0
            
            # Match Logic
            
            # A. Monthly Library Amount (Priority over Quantity regex if overlap, but patterns differ by '金额')
            m_amt = p_lib_amt.search(str(col))
            if m_amt:
                month = int(m_amt.group(1))
                type_str = m_amt.group(2) # 任务 / 达成 / 调整任务
                
                # Normalize Type
                if '调整' in type_str: v_type = '调整任务'
                elif '任务' in type_str: v_type = '原始任务' # Assume standard '任务' is original
                else: v_type = '达成'
                
                fact_records.append({
                    'RegionKey': region_id,
                    'HospitalKey': hospital_id,
                    'ProductKey': product_id,
                    'Date': datetime(2025, month, 1), # Changed 2024 to 2025
                    'Metric_Category': '文库金额',
                    'Value_Type': v_type,
                    'Value': val,
                    'Period_Type': 'Month'
                })
                continue

            # B. Monthly Library Quantity
            m_qty = p_lib_qty.search(str(col))
            if m_qty:
                month = int(m_qty.group(1))
                type_str = m_qty.group(2)
                
                if '调整' in type_str: v_type = '调整任务'
                elif '任务' in type_str: v_type = '原始任务'
                else: v_type = '达成'

                fact_records.append({
                    'RegionKey': region_id,
                    'HospitalKey': hospital_id,
                    'ProductKey': product_id,
                    'Date': datetime(2025, month, 1), # Changed 2024 to 2025
                    'Metric_Category': '文库数量',
                    'Value_Type': v_type,
                    'Value': val,
                    'Period_Type': 'Month'
                })
                continue
                
            # C. Quarterly Revenue (25年Qx)
            m_rev_q = p_rev_q.search(str(col))
            if m_rev_q:
                year = int("20" + m_rev_q.group(1)) # 25 -> 2025
                q = int(m_rev_q.group(2))
                type_str = m_rev_q.group(3) # 任务 / 达成
                
                v_type = '原始任务' if '任务' in type_str else '达成'
                
                # Set Date to Quarter End or Start? Let's use Quarter Start Month
                # Q1: 1, Q2: 4, Q3: 7, Q4: 10
                month = (q - 1) * 3 + 1
                
                fact_records.append({
                    'RegionKey': region_id,
                    'HospitalKey': hospital_id,
                    'ProductKey': product_id,
                    'Date': datetime(year, month, 1),
                    'Metric_Category': '收入金额',
                    'Value_Type': v_type,
                    'Value': val,
                    'Period_Type': 'Quarter'
                })
                continue
            
            # D. Yearly Library
            # m_lib_yr = p_lib_year.search(str(col))
            # if m_lib_yr:
            #     type_str = m_lib_yr.group(1)
            #     v_type = '原始任务' if '任务' in type_str else '达成'
            #     fact_records.append({
            #         ...
            #         'Date': datetime(2024, 12, 31),
            #         'Metric_Category': '文库数量',
            #         ...
            #         'Period_Type': 'Year'
            #     })
            # Skip Yearly aggregates for now to avoid double counting in charts, 
            # unless user specifically selects "Year" view. 
            # User said "建议把...全部拆成行式结构". 
            # Let's Skip for now and rely on aggregation of Months for 2024. 
            # BUT 25 Q1 is separate.
            
            # E. Yearly Revenue (Total)
            # if p_rev_year.search(str(col)):
            #    ...
            
    fact_df = pd.DataFrame(fact_records)
    return fact_df

def run_etl(file_path):
    print("Loading data...")
    if file_path.endswith('.csv'):
        df = pd.read_csv(file_path)
    else:
        df = pd.read_excel(file_path)
    
    # Clean empty rows
    df.dropna(how='all', inplace=True)
    
    print(f"Original shape: {df.shape}")
    
    print("Extracting Dimensions...")
    dim_region, dim_hospital, dim_product = extract_dimensions(df)
    print(f"Regions: {len(dim_region)}, Hospitals: {len(dim_hospital)}, Products: {len(dim_product)}")
    
    print("Transforming Fact Table...")
    fact_df = transform_fact(df, dim_region, dim_hospital, dim_product)
    print(f"Fact Table shape: {fact_df.shape}")
    
    return dim_region, dim_hospital, dim_product, fact_df

if __name__ == "__main__":
    dim_r, dim_h, dim_p, fact = run_etl("sales_data_daily.xlsx")
    print("\nFact Sample:")
    print(fact.head())
    print("\nMetric Categories:")
    print(fact['Metric_Category'].value_counts())
    print("\nValue Types:")
    print(fact['Value_Type'].value_counts())
    print("\nDates:")
    print(fact['Date'].dt.strftime('%Y-%m').unique())
