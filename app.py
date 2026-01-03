import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from etl import run_etl

# --- Page Configuration ---
st.set_page_config(
    page_title="销售收入数据看板",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CSS Styling ---
st.markdown("""
<style>
    .main .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    div[data-testid="stExpander"] div[role="button"] p {
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# --- Helper Functions ---
@st.cache_data
def get_data(file):
    # Determine file path or object
    if isinstance(file, str):
        path = file
    else:
        path = file # Streamlit file uploader object works with read_excel directly? 
        # Actually run_etl expects a path or logic needs adaptation.
        # Since etl.py uses pd.read_excel(path), and file uploader returns a buffer, 
        # we might need to save it to temp or adjust etl.py. 
        # For now, let's assume local file for demo or adjust etl to accept buffer.
        return None
    
    return run_etl(path)

@st.cache_data
def get_data_from_buffer(file):
    # This function adapts the ETL logic for uploaded files
    # We'll just copy the extraction logic here or modify etl.py to be importable
    # Ideally, etl.py functions should take df, not path.
    # etl.py already has extract_dimensions(df) and transform_fact(df, ...).
    # So we just load df here.
    if file.name.endswith('.csv'):
        df = pd.read_csv(file)
    else:
        df = pd.read_excel(file)
        
    from etl import extract_dimensions, transform_fact
    dim_r, dim_h, dim_p = extract_dimensions(df)
    fact_df = transform_fact(df, dim_r, dim_h, dim_p)
    return dim_r, dim_h, dim_p, fact_df

def main():
    st.title("📊 销售收入数据看板")
    
    # --- Sidebar: Data Loading ---
    st.sidebar.header("1. 数据源")
    
    # Add Refresh Button
    if st.sidebar.button("🔄 刷新数据缓存"):
        st.cache_data.clear()
        st.rerun()
        
    uploaded_file = st.sidebar.file_uploader("上传销售数据 (Excel)", type=["xlsx", "xls"])
    
    if uploaded_file:
        try:
            dim_region, dim_hospital, dim_product, fact_df = get_data_from_buffer(uploaded_file)
        except Exception as e:
            st.error(f"ETL Error: {e}")
            return
    else:
        st.sidebar.info("使用演示数据: sales_data_daily.xlsx")
        try:
            dim_region, dim_hospital, dim_product, fact_df = get_data("sales_data_daily.xlsx")
        except FileNotFoundError:
            # If demo file is missing (common in cloud deployments if not committed), warn user
            st.warning("⚠️ 未检测到默认数据文件 (sales_data_daily.xlsx)。")
            st.warning("请在左侧侧边栏上传您的 Excel 销售数据文件。")
            return
        except Exception as e:
            st.error(f"加载演示数据失败: {e}")
            return
            
    # --- Sidebar: Email Report ---
    st.sidebar.header("📧 发送日报")
    with st.sidebar.expander("邮件发送配置"):
        email_sender = st.text_input("发件人邮箱", placeholder="sender@example.com")
        email_password = st.text_input("授权码/密码", type="password", help="请使用SMTP授权码")
        smtp_server = st.text_input("SMTP服务器", value="smtp.exmail.qq.com")
        smtp_port = st.number_input("SMTP端口", value=465)
        
        recipient = st.text_input("收件人", value="wenting.yang@genskey.com")
        
        if st.button("生成并发送报表"):
            if not email_sender or not email_password:
                st.error("请填写发件人邮箱和授权码")
            else:
                with st.spinner("正在生成报表并发送..."):
                    try:
                        # 1. Prepare Data for Report (Apply current global filter logic?)
                        # Ideally report should contain full data or filtered data?
                        # Usually daily report contains current view.
                        # We need to construct the 'filtered_df' first or reuse logic.
                        # But 'filtered_df' is created later in main().
                        # Let's move filter logic up or just use full_df for now, 
                        # or better, do it after filters are applied (but Sidebar is rendered first).
                        # We can put this button at the bottom of sidebar or use session state.
                        
                        # Re-create full_df here for report generation (lightweight)
                        rpt_full_df = fact_df.merge(dim_region, on='RegionKey')\
                                             .merge(dim_hospital, on='HospitalKey')\
                                             .merge(dim_product, on='ProductKey')
                        
                        from email_service import generate_excel_report, send_email_report

                        # Generate Report
                        excel_buffer = generate_excel_report(rpt_full_df)
                        
                        # Send
                        success, msg = send_email_report(
                            email_sender, email_password, recipient, 
                            smtp_server, smtp_port, excel_buffer
                        )
                        
                        if success:
                            st.success(f"邮件已发送至 {recipient}")
                        else:
                            st.error(f"发送失败: {msg}")
                    except Exception as e:
                        st.error(f"错误: {e}")

    # --- Join Data for easier filtering ---
    # In a real BI tool we keep them separate, but for pandas filtering, joining is easier
    # Let's join Fact with Dims
    full_df = fact_df.merge(dim_region, on='RegionKey')\
                     .merge(dim_hospital, on='HospitalKey')\
                     .merge(dim_product, on='ProductKey')
    
    # --- Sidebar: Global Filters ---
    st.sidebar.header("2. 全局筛选")
    
    # Year Filter
    years = sorted(full_df['Date'].dt.year.unique())
    selected_year = st.sidebar.selectbox("年份", years, index=len(years)-1)
    
    # Quarter/Month Filter
    # Let's do a simple Month multiselect
    full_df['Month'] = full_df['Date'].dt.month
    months = sorted(full_df['Month'].unique())
    
    # Add "All" option logic for Multiselect
    # Streamlit multiselect doesn't have a built-in "All" checkbox, but we can simulate it or just default to all
    # User requested: Dropdown style, multi-select, can select single or All.
    # Multiselect is the best fit. We can add an "Select All" helper in code if needed, 
    # but standard multiselect with default=months IS "All" selected initially.
    # To make it "Dropdown style", multiselect IS a dropdown.
    
    # Let's try to implement a more explicit "All" if user wants to toggle easily?
    # Or just stick to multiselect. 
    # User said: "做成下拉菜单式的，可以多选，也可以单独选择某一个月，设置All的选项"
    
    container = st.sidebar.container()
    all_months = st.sidebar.checkbox("全选月份", value=True)
    
    if all_months:
        selected_months = months
        # Disable the multiselect or show it as disabled/full?
        # Better: If All is checked, we ignore the multiselect or set it to all.
        # But Streamlit widgets don't update state easily from other widgets without session state.
        # Let's use a simpler approach: Multiselect with default=months. 
        # If user wants "All" option inside the list:
        # Streamlit multiselect doesn't support "All" as a value that selects others.
        # We will use the checkbox above to overwrite.
        
        # Actually, let's try the `st.multiselect` with a default. 
        # If the user clears it, it's empty.
        # Let's use a callback or session state for "All".
        
        # Simpler approach matching "Dropdown style":
        ms = st.sidebar.multiselect("月份", months, default=months, disabled=True)
    else:
        selected_months = st.sidebar.multiselect("月份", months, default=months)
        if not selected_months:
             st.warning("请至少选择一个月份。")
             return
    
    # Region Filter
    regions = ["All"] + sorted(dim_region['销售区域'].unique().tolist())
    selected_region = st.sidebar.selectbox("销售区域", regions)
    
    # Product Filter
    products = ["All"] + sorted(dim_product['产品分类'].unique().tolist())
    selected_product = st.sidebar.selectbox("产品分类", products)
    
    # Metric Category Filter (User Requirement)
    metric_cats = sorted(full_df['Metric_Category'].unique().tolist())
    # Default to '文库金额' if available
    default_cat_idx = metric_cats.index('文库金额') if '文库金额' in metric_cats else 0
    selected_metric_cat = st.sidebar.selectbox("指标类型", metric_cats, index=default_cat_idx)
    
    # --- Filter Application ---
    filtered_df = full_df[
        (full_df['Date'].dt.year == selected_year) &
        (full_df['Month'].isin(selected_months)) &
        (full_df['Metric_Category'] == selected_metric_cat)
    ]
    
    if selected_region != "All":
        filtered_df = filtered_df[filtered_df['销售区域'] == selected_region]
    
    if selected_product != "All":
        filtered_df = filtered_df[filtered_df['产品分类'] == selected_product]

    if filtered_df.empty:
        st.warning("当前筛选条件下无数据。")
        return

    # --- KPI Cards ---
    # Calculate Total Target vs Actual
    # Value_Type: 原始任务, 调整任务, 达成
    # We sum up Values based on Type
    
    kpi_df = filtered_df.groupby('Value_Type')['Value'].sum()
    
    actual = kpi_df.get('达成', 0)
    original_target = kpi_df.get('原始任务', 0)
    adj_target = kpi_df.get('调整任务', 0)
    
    # Final Target Logic: If Adj exists, is it additive or replacement?
    # User said: "单列调整任务量，或合并到任务=原+调"
    # Let's assume Final Target = Original + Adjustment
    final_target = original_target + adj_target
    
    achievement_rate = (actual / final_target * 100) if final_target > 0 else 0
    
    # Layout
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"{selected_metric_cat} 总额 (实际)", f"{actual:,.0f}")
    c2.metric("目标 (原始 + 调整)", f"{final_target:,.0f}")
    c3.metric("达成率", f"{achievement_rate:.1f}%", 
              delta=f"{achievement_rate-100:.1f}%" if final_target > 0 else None)
    
    # YoY / QoQ (Placeholder logic as we might not have prev year data in filtered set)
    # But we can try to find it in full_df
    # Prev Year
    # prev_year_df = full_df[
    #     (full_df['Date'].dt.year == selected_year - 1) &
    #     (full_df['Month'].isin(selected_months)) &
    #     (full_df['Metric_Category'] == selected_metric_cat)
    # ]
    # ... logic omitted for brevity, let's show record count or simple stat
    c4.metric("数据记录数", f"{len(filtered_df)}")

    # --- Charts Row 1 ---
    st.markdown("### 📈 趋势与分析")
    col_left, col_right = st.columns([2, 1])
    
    with col_left:
        # Trend Chart: Month vs Target/Actual
        # Aggregate by Month
        trend_data = filtered_df.groupby(['Date', 'Value_Type'])['Value'].sum().reset_index()
        
        # Pivot for easier plotting
        trend_pivot = trend_data.pivot(index='Date', columns='Value_Type', values='Value').fillna(0).reset_index()
        
        # Ensure columns exist
        if '达成' not in trend_pivot: trend_pivot['达成'] = 0
        if '原始任务' not in trend_pivot: trend_pivot['原始任务'] = 0
        if '调整任务' not in trend_pivot: trend_pivot['调整任务'] = 0
        
        trend_pivot['Final_Target'] = trend_pivot['原始任务'] + trend_pivot['调整任务']
        
        fig_trend = go.Figure()
        # Bar for Target
        fig_trend.add_trace(go.Bar(
            x=trend_pivot['Date'], 
            y=trend_pivot['Final_Target'],
            name='目标',
            marker_color='lightgrey'
        ))
        # Line for Actual
        fig_trend.add_trace(go.Scatter(
            x=trend_pivot['Date'], 
            y=trend_pivot['达成'],
            name='实际',
            mode='lines+markers',
            line=dict(color='#3182bd', width=3)
        ))
        
        fig_trend.update_layout(
            title=f"月度趋势: {selected_metric_cat}",
            xaxis_title="月份",
            yaxis_title="金额",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_trend, use_container_width=True)
        
    with col_right:
        # Region Comparison (Bar Chart)
        # Group by Region (Sales Area)
        region_perf = filtered_df.groupby('销售区域').apply(
            lambda x: pd.Series({
                'Actual': x[x['Value_Type']=='达成']['Value'].sum(),
                'Target': x[x['Value_Type'].isin(['原始任务', '调整任务'])]['Value'].sum()
            })
        ).reset_index()
        
        region_perf['Rate'] = (region_perf['Actual'] / region_perf['Target'] * 100).fillna(0)
        region_perf = region_perf.sort_values('Rate', ascending=True)
        
        fig_bar = px.bar(
            region_perf, 
            y='销售区域', 
            x='Rate', 
            title="各区域达成率",
            text='Rate',
            orientation='h'
        )
        fig_bar.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig_bar.update_layout(xaxis_title="达成率 (%)", yaxis_title="")
        st.plotly_chart(fig_bar, use_container_width=True)

    # --- Top Lists & Detail ---
    st.markdown("### 🏆 业绩排名")
    
    tab1, tab2 = st.tabs(["医院排名", "产品排名"])
    
    with tab1:
        # Hospital Ranking
        hosp_perf = filtered_df.groupby('医院').apply(
            lambda x: pd.Series({
                'Actual': x[x['Value_Type']=='达成']['Value'].sum(),
                'Target': x[x['Value_Type'].isin(['原始任务', '调整任务'])]['Value'].sum()
            })
        ).reset_index()
        hosp_perf['Rate'] = (hosp_perf['Actual'] / hosp_perf['Target'] * 100).fillna(0)
        # Show ALL hospitals, sort by Actual desc
        hosp_perf = hosp_perf.sort_values('Actual', ascending=False)
        
        # Display main ranking table
        st.dataframe(
            hosp_perf.style.format({
                'Actual': '{:,.0f}', 
                'Target': '{:,.0f}', 
                'Rate': '{:.1f}%'
            }).background_gradient(subset=['Rate'], cmap='RdYlGn', vmin=0, vmax=150),
            use_container_width=True
        )
        
        # Drill-down functionality
        st.markdown("#### 🔍 医院产品明细下钻")
        # Get list of hospitals for selection, default to top 1
        hospital_list = hosp_perf['医院'].tolist()
        if hospital_list:
            selected_hospital_drill = st.selectbox("选择医院查看产品明细", hospital_list)
            
            if selected_hospital_drill:
                # Filter data for selected hospital
                drill_df = filtered_df[filtered_df['医院'] == selected_hospital_drill]
                
                # Group by Product
                prod_drill = drill_df.groupby('产品分类').apply(
                    lambda x: pd.Series({
                        'Actual': x[x['Value_Type']=='达成']['Value'].sum(),
                        'Target': x[x['Value_Type'].isin(['原始任务', '调整任务'])]['Value'].sum()
                    })
                ).reset_index()
                prod_drill['Rate'] = (prod_drill['Actual'] / prod_drill['Target'] * 100).fillna(0)
                prod_drill = prod_drill.sort_values('Actual', ascending=False)
                
                st.write(f"**{selected_hospital_drill} - 产品表现**")
                st.dataframe(
                    prod_drill.style.format({
                        'Actual': '{:,.0f}', 
                        'Target': '{:,.0f}', 
                        'Rate': '{:.1f}%'
                    }).background_gradient(subset=['Rate'], cmap='RdYlGn', vmin=0, vmax=150),
                    use_container_width=True
                )
        
    with tab2:
        prod_perf = filtered_df.groupby('产品分类').apply(
            lambda x: pd.Series({
                'Actual': x[x['Value_Type']=='达成']['Value'].sum(),
                'Target': x[x['Value_Type'].isin(['原始任务', '调整任务'])]['Value'].sum()
            })
        ).reset_index()
        prod_perf['Rate'] = (prod_perf['Actual'] / prod_perf['Target'] * 100).fillna(0)
        prod_perf = prod_perf.sort_values('Actual', ascending=False)
        
        st.dataframe(
            prod_perf.style.format({
                'Actual': '{:,.0f}', 
                'Target': '{:,.0f}', 
                'Rate': '{:.1f}%'
            }),
            use_container_width=True
        )
        
    # --- Quarterly Matrix (Heatmap) ---
    st.markdown("### 📅 季度业绩矩阵")
    
    # Need to pivot Region x Quarter
    # Add Quarter Column
    full_df['Quarter'] = full_df['Date'].dt.to_period('Q').astype(str)
    
    # Filter for Matrix (Use Global Region Filter but ignore Month/Metric filter? Or keep Metric?)
    # Usually Matrix is for "Revenue" or selected Metric. Let's use selected Metric.
    matrix_df = full_df[
        (full_df['Date'].dt.year == selected_year) &
        (full_df['Metric_Category'] == selected_metric_cat)
    ]
    
    if selected_region != "All":
        matrix_df = matrix_df[matrix_df['销售区域'] == selected_region]
        group_col = '省区' # Drill down to Province if Region selected
    else:
        group_col = '销售区域'
        
    matrix_perf = matrix_df.groupby([group_col, 'Quarter']).apply(
        lambda x: pd.Series({
            'Actual': x[x['Value_Type']=='达成']['Value'].sum(),
            'Target': x[x['Value_Type'].isin(['原始任务', '调整任务'])]['Value'].sum()
        })
    ).reset_index()
    
    matrix_perf['Rate'] = (matrix_perf['Actual'] / matrix_perf['Target'] * 100).fillna(0)
    
    # Pivot for Heatmap
    heatmap_data = matrix_perf.pivot(index=group_col, columns='Quarter', values='Rate').fillna(0)
    
    # Plotly Heatmap
    fig_heat = px.imshow(
        heatmap_data,
        labels=dict(x="季度", y=group_col, color="达成率 (%)"),
        x=heatmap_data.columns,
        y=heatmap_data.index,
        color_continuous_scale='RdYlGn',
        text_auto='.0f',
        aspect="auto"
    )
    st.plotly_chart(fig_heat, use_container_width=True)

if __name__ == "__main__":
    main()
