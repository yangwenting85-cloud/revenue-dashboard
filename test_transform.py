import pandas as pd
import re

def transform_wide_to_long(df):
    revenue_pattern = re.compile(r'(\d+)月文库金额达成') # Removed $ anchor just in case of trailing spaces
    
    melted_data = []
    
    print("Scanning columns for pattern 'X月文库金额达成'...")
    matched_cols = []
    for col in df.columns:
        if revenue_pattern.search(str(col)):
            matched_cols.append(col)
    print(f"Found {len(matched_cols)} revenue columns: {matched_cols}")

    if not matched_cols:
        return pd.DataFrame()

    for idx, row in df.iterrows():
        region = row.get('销售区域', 'Unknown')
        province = row.get('省区', 'Unknown')
        rep = row.get('对接医技', 'Unknown')
        hospital = row.get('医院', 'Unknown')
        product = row.get('产品分类', 'Unknown')
        
        for col in matched_cols:
            match = revenue_pattern.search(str(col))
            month = int(match.group(1))
            
            # Handle potential non-numeric data
            try:
                revenue = float(row[col])
            except:
                revenue = 0
                
            target_col = f"{month}月文库金额任务"
            try:
                target = float(row.get(target_col, 0))
            except:
                target = 0
            
            melted_data.append({
                "Date": f"2024-{month:02d}-01",
                "Region": region,
                "Province": province,
                "Sales_Rep": rep,
                "Hospital": hospital,
                "Product": product,
                "Revenue": revenue,
                "Target": target
            })
            
    return pd.DataFrame(melted_data)

if __name__ == "__main__":
    try:
        df = pd.read_excel('sales_data_daily.xlsx')
        long_df = transform_wide_to_long(df)
        if not long_df.empty:
            print(long_df.head())
            print(f"Total rows: {len(long_df)}")
        else:
            print("No data transformed.")
    except Exception as e:
        print(f"Error: {e}")
