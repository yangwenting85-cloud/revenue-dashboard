import pandas as pd
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import io
from datetime import datetime

def generate_excel_report(filtered_df):
    """
    Generates a multi-sheet Excel report from the filtered dataframe.
    Returns a BytesIO object.
    """
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        # Sheet 1: Summary Data (Raw Filtered)
        filtered_df.to_excel(writer, sheet_name='原始数据', index=False)
        
        # Sheet 2: Region Summary
        region_summ = filtered_df.groupby('销售区域').apply(
            lambda x: pd.Series({
                '达成金额': x[x['Value_Type']=='达成']['Value'].sum(),
                '目标金额': x[x['Value_Type'].isin(['原始任务', '调整任务'])]['Value'].sum()
            })
        ).reset_index()
        region_summ['达成率'] = region_summ['达成金额'] / region_summ['目标金额']
        region_summ.to_excel(writer, sheet_name='区域汇总', index=False)
        
        # Sheet 3: Hospital Ranking
        hosp_summ = filtered_df.groupby('医院').apply(
            lambda x: pd.Series({
                '达成金额': x[x['Value_Type']=='达成']['Value'].sum(),
                '目标金额': x[x['Value_Type'].isin(['原始任务', '调整任务'])]['Value'].sum()
            })
        ).reset_index().sort_values('达成金额', ascending=False)
        hosp_summ.to_excel(writer, sheet_name='医院排名', index=False)
        
    output.seek(0)
    return output

def send_email_report(
    sender_email, 
    sender_password, 
    recipient_email, 
    smtp_server, 
    smtp_port, 
    excel_buffer,
    subject="[自动发送] 销售收入数据日报",
    body="附件为最新的销售收入数据报表，请查收。"
):
    """
    Sends an email with the Excel attachment.
    """
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg['Subject'] = subject
    
    # Body
    msg.attach(MIMEText(body, 'plain'))
    
    # Attachment
    part = MIMEApplication(excel_buffer.read(), Name="Sales_Report.xlsx")
    part['Content-Disposition'] = 'attachment; filename="Sales_Report.xlsx"'
    msg.attach(part)
    
    # SMTP Send
    try:
        # Detect SSL vs StartTLS based on port
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_server, smtp_port)
        else:
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, recipient_email, msg.as_string())
        server.quit()
        return True, "发送成功"
    except Exception as e:
        return False, str(e)
