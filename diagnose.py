import pandas as pd
import re
from etl import extract_dimensions, transform_fact

def diagnose_data(file_path):
    print(f"Diagnosing {file_path}...")
    df = pd.read_excel(file_path)
    df.dropna(how='all', inplace=True)
    
    print(f"Loaded Rows: {len(df)}")
    
    # Check Columns matching patterns (Simulating ETL Logic)
    p_lib_amt = re.compile(r'(\d+)月文库金额(任务|达成|调整任务)')
    p_lib_qty = re.compile(r'(\d+)月文库(任务|达成|调整任务)')
    
    matched_amt_cols = []
    matched_qty_cols = []
    
    print("\n--- Column Matching Check (After Exclusion) ---")
    for col in df.columns:
        col_str = str(col)
        if any(x in col_str for x in ['同比', '环比', '完成率', '达成率']):
            continue

        # Check Amount
        m_amt = p_lib_amt.search(col_str)
        if m_amt:
            print(f"[AMOUNT] '{col}' -> Month: {m_amt.group(1)}, Type: {m_amt.group(2)}")
            matched_amt_cols.append(col)
            continue
            
        # Check Quantity
        m_qty = p_lib_qty.search(col_str)
        if m_qty:
            print(f"[QTY   ] '{col}' -> Month: {m_qty.group(1)}, Type: {m_qty.group(2)}")
            matched_qty_cols.append(col)
    
    print(f"\nTotal Amount Columns Matched: {len(matched_amt_cols)}")
    print(f"Total Quantity Columns Matched: {len(matched_qty_cols)}")
    
    # Check Value Parsing
    print("\n--- Value Parsing Check (Sample) ---")
    sample_cols = matched_amt_cols[-3:] if matched_amt_cols else []
    
    for col in sample_cols:
        print(f"\nColumn: {col}")
        total = 0
        errors = 0
        valid_count = 0
        for x in df[col]:
            try:
                if pd.isna(x): 
                    val = 0
                else:
                    val = float(x)
                total += val
                valid_count += 1
            except:
                errors += 1
        print(f"Sum: {total:,.2f}, Valid: {valid_count}, Parse Errors: {errors}")

    # Run Full ETL
    print("\n--- Running Full ETL ---")
    dim_r, dim_h, dim_p = extract_dimensions(df)
    fact_df = transform_fact(df, dim_r, dim_h, dim_p)
    
    print("\n--- Aggregated Totals by Category & Type ---")
    agg = fact_df.groupby(['Metric_Category', 'Value_Type'])['Value'].sum().apply(lambda x: f"{x:,.2f}")
    print(agg)

if __name__ == "__main__":
    diagnose_data("sales_data_daily.xlsx")
