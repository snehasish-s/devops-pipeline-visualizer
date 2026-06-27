# ⚡ DevOps Pipeline Visualizer

> **A real-time GitHub webhook event dashboard** — receives push, PR, and deployment events, and displays everything on a brutalist dark-themed live dashboard. 

![Flask](https://img.shields.io/badge/Flask-3.1-blue?logo=flask)
![Python](https://img.shields.io/badge/Python-3.12-yellow?logo=python)
![Docker](https://img.shields.io/badge/Docker-Ready-blue?logo=docker)

---

## 🎨 The Dashboard (Brutalist UI)

The frontend features a **Maximalist / Brutalist** design:
- CRT Scanlines and noise overlays
- High-contrast neon colors (Yellow, Green, Pink, Blue)
- Glitch hover effects and hard box-shadows
- Live-updating event table (auto-refreshes every 10s)
- Animated stat counters

---

## 🏗 Architecture (Simplified)

The backend is designed to be a "black box" that seamlessly processes events behind the scenes. 
- **GitHub Webhooks** trigger the backend on code pushes, PRs, and deployments.
- The **Flask Backend** securely verifies the payload signature and extracts the vital information.
- Data is stored swiftly in an internal **SQLite Database**.
- The **Frontend Dashboard** pulls this data in real-time.

*(Note: The codebase contains optional AWS S3/SNS integrations, but this guide focuses on the standalone SQLite deployment).*

---

## 🚀 How to Deploy on Render (Free)

You can deploy this entire application for **free** on Render using the provided Dockerfile.

### Step 1: Upload to GitHub
1. Fork or clone this repository.
2. Push the complete code to your own GitHub account.

### Step 2: Deploy to Render
1. Go to [Render.com](https://render.com) and create a free account.
2. Click **New +** and select **Web Service**.
3. Connect your GitHub account and select your `devops-pipeline-visualizer` repository.
4. **Configuration:**
   - **Name:** `my-devops-dashboard` (or whatever you prefer)
   - **Runtime:** `Docker` (Render will automatically detect the `Dockerfile` in the repo)
   - **Plan:** `Free`
5. **Environment Variables:**
   Scroll down and click "Advanced", then add these two variables:
   - `SECRET_KEY` : *(Click the "Generate" button next to it)*
   - `GITHUB_WEBHOOK_SECRET` : *(Type a secure random password, e.g., `my-super-secret-123`. Save this somewhere, you need it for Step 3).*
   - *(Note: Do not add any AWS environment variables).*
6. Click **Create Web Service**. Wait a few minutes for Render to build and deploy your Docker container.
7. Copy your live URL (e.g., `https://my-devops-dashboard.onrender.com`).

---

## 🔗 Step 3: Connect Your GitHub Webhook

Now you need to tell your GitHub repositories to send data to your live Render app.

1. Go to any GitHub repository you want to monitor.
2. Click **Settings** → **Webhooks** → **Add webhook**.
3. **Payload URL**: Paste your Render URL and add `/webhook` at the end.
   - Example: `https://my-devops-dashboard.onrender.com/webhook`
4. **Content type**: Select `application/json`.
5. **Secret**: Paste the `GITHUB_WEBHOOK_SECRET` you created in Step 2.
6. **Which events would you like to trigger this webhook?**
   - Select **Let me select individual events.**
   - Check the boxes for: **Pushes**, **Pull requests**, and **Deployments**.
7. Click **Add webhook**.

---

## 🎉 Test it out!

Make a test commit and push it to your GitHub repository. 
Open your live Render URL in your browser, and you will see your Brutalist dashboard update with the new event within 10 seconds!

---

## 💰 Cost: $0

| Service | Cost |
| :--- | :--- |
| **Render** (Free Tier Web Service) | $0 / month |
| **GitHub Webhooks** | $0 / month |
| **Total** | **$0** |
