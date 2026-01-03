import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

def generate_mock_data(num_rows=1000):
    # Setup data
    start_date = datetime(2024, 1, 1)
    customers = [f"Hospital {chr(65+i)}" for i in range(10)] + [f"Lab {chr(65+i)}" for i in range(5)]
    products = {
        "Reagent Kit A": {"price": 500, "line": "Reagents"},
        "Reagent Kit B": {"price": 800, "line": "Reagents"},
        "Analyzer X": {"price": 50000, "line": "Instruments"},
        "Analyzer Y": {"price": 80000, "line": "Instruments"},
        "Service Contract": {"price": 2000, "line": "Services"}
    }
    sales_reps = {
        "North": ["Alice", "David"],
        "South": ["Bob", "Eve"],
        "East": ["Charlie", "Frank"],
        "West": ["Grace", "Helen"]
    }
    regions = list(sales_reps.keys())
    
    data = []
    
    for _ in range(num_rows):
        date = start_date + timedelta(days=random.randint(0, 365))
        region = random.choice(regions)
        rep = random.choice(sales_reps[region])
        customer = random.choice(customers)
        product_name = random.choice(list(products.keys()))
        product_info = products[product_name]
        
        quantity = random.randint(1, 20)
        if product_info["line"] == "Instruments":
            quantity = random.randint(1, 3)
            
        unit_price = product_info["price"] * random.uniform(0.9, 1.1) # Some price variation
        revenue = quantity * unit_price
        
        source = "CRM"
        if random.random() < 0.1: # 10% manual adjustments
            source = "Manual_Adjustment"
            
        status = "Completed"
        if random.random() < 0.05:
            status = "Pending"
            
        data.append({
            "Date": date,
            "Region": region,
            "Sales_Rep": rep,
            "Customer": customer,
            "Product_Line": product_info["line"],
            "Product_Name": product_name,
            "Quantity": quantity,
            "Unit_Price": round(unit_price, 2),
            "Revenue": round(revenue, 2),
            "Source": source,
            "Status": status
        })
        
    df = pd.DataFrame(data)
    
    # Introduce some "dirty" data for realism
    # Missing Region for some manual adjustments
    mask = (df["Source"] == "Manual_Adjustment") & (df.index % 5 == 0)
    df.loc[mask, "Region"] = np.nan
    
    return df

if __name__ == "__main__":
    print("Generating mock data...")
    df = generate_mock_data(2000)
    output_file = "sales_data_daily.xlsx"
    df.to_excel(output_file, index=False)
    print(f"Data saved to {output_file}")
    print(df.head())
