# 部署指南 (Deployment Guide)

本看板基于 **Streamlit** 开发，建议部署在 **Streamlit Community Cloud** 上以获得最佳兼容性和稳定性。

## 为什么不能用 Vercel？
Vercel 主要用于静态网站和 Serverless 函数，而 Streamlit 需要一个持续运行的 Python 服务器（WebSocket 连接）来保持交互性。在 Vercel 上部署 Streamlit 极其复杂且容易出错（会出现 404 或连接超时）。

## ✅ 推荐部署方式：Streamlit Community Cloud

### 步骤 1: 准备代码仓库
1. 确保您的代码已推送到 GitHub 仓库。
2. 仓库中必须包含 `requirements.txt` 和 `app.py`。
3. (可选) 如果希望包含默认数据，请将 `sales_data_daily.xlsx` 也提交到仓库中。如果数据敏感，可以不提交，部署后在网页端手动上传。

### 步骤 2: 一键部署
1. 访问 [share.streamlit.io](https://share.streamlit.io/) 并登录。
2. 点击右上角 **"New app"**。
3. 选择您的 GitHub 仓库、分支（通常是 `main`）和主文件路径（`app.py`）。
4. 点击 **"Deploy!"**。

### 步骤 3: 访问应用
等待几分钟构建完成后，您将获得一个永久的访问链接（如 `https://your-app-name.streamlit.app`）。

## 📧 邮件功能配置
部署后，为了使用邮件发送功能，您需要在 Streamlit Cloud 的后台配置 Secrets（密钥），而不是将密码硬编码在代码里。

1. 在 App 页面点击右下角 **Manage app** -> **Settings** -> **Secrets**。
2. 添加以下内容：
   ```toml
   EMAIL_SENDER = "your_email@example.com"
   EMAIL_PASSWORD = "your_smtp_password"
   ```
   *(注：目前代码是通过前端输入密码，上述 Secrets 配置是进阶用法，当前版本您直接在网页侧边栏输入即可使用)*

## 📦 依赖列表 (requirements.txt)
确保包含以下核心库：
- streamlit
- pandas
- plotly
- openpyxl
- xlsxwriter
