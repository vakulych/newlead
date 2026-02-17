# 🚀 Deployment Guide - Lead Injector System

This guide will walk you through deploying the Lead Injector System on your server **step by step**, even if you're not technical.

---

## 📋 Prerequisites

You need:
- ✅ Server with Ubuntu (already have: `81.90.30.84`)
- ✅ Root access (already have: `ssh root@81.90.30.84`)
- ✅ Facebook App credentials (already have)
- ✅ Telegram Bot (already have)
- ✅ CRM API key (already have)

---

## 🔧 Step 1: Connect to Server

```bash
ssh root@81.90.30.84
# Password: 73898d1Off7P
```

---

## 📦 Step 2: Install Docker

```bash
# Update system
apt update && apt upgrade -y

# Install required packages
apt install -y curl git

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Install Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Verify installation
docker --version
docker-compose --version
```

**Expected output:**
```
Docker version 24.0.x
Docker Compose version 2.x.x
```

---

## 📥 Step 3: Download Project

```bash
# Go to root directory
cd /root

# Create project directory
mkdir -p lead_injector_system
cd lead_injector_system

# For now, we'll create files manually
# (Later you can use git clone when repo is ready)
```

---

## ⚙️ Step 4: Configure Environment

```bash
# Create .env file
nano .env
```

**Paste this content:**

```bash
# ==========================================
# DATABASE
# ==========================================
POSTGRES_PASSWORD=YourSecurePass123!

# ==========================================
# REDIS
# ==========================================
REDIS_PASSWORD=YourRedisPass123!

# ==========================================
# FACEBOOK
# ==========================================
FB_APP_ID=1425191295731237
FB_APP_SECRET=98381527e24bb7cfb5bf90ea08b09bb7
FB_ACCESS_TOKEN=EAAUQNDTrRiUBQkSJKhDbWz7ERZB857vognPO4RlPdZBwIhTlfh130mzxneqrBcxKQRZBBVMzrvd14PcF55YQlPFvMEj4xp3rhjsJB6ZCbetFB6GGmViCSFyMkKFhuSA2ENZCoWIu6eBQfLvd387aSptBeGFQDZBlSgZBJDUEbRHmDFoLeyuSwL1FkZABHzfOSs250Oha9kL7UJPzUp6IRzc03ZACKArF9Xa4CQFWlpLNk
FB_VERIFY_TOKEN=my_secure_verify_token_12345

# ==========================================
# CRM
# ==========================================
CRM_API_KEY=cSGSQcwDF1181KOy

# ==========================================
# TELEGRAM
# ==========================================
TELEGRAM_BOT_TOKEN=8578200238:AAGWSCDVc7riudfU1fA2Q2qiJ3_5LHwT-gA
TELEGRAM_CHAT_ID=-5241533205

# ==========================================
# SECURITY
# ==========================================
SECRET_KEY=super-secret-key-change-in-production-$(openssl rand -hex 16)
ENCRYPTION_KEY=$(openssl rand -hex 16)

# ==========================================
# MODE
# ==========================================
DEBUG=false
```

**Save:** Press `Ctrl+X`, then `Y`, then `Enter`

---

## 🏗️ Step 5: Create Project Structure

The project files are already created in `/home/claude/lead_injector_system`.

**Copy them to server:**

```bash
# Upload all files from /home/claude/lead_injector_system to your server
# Use SCP or SFTP

# Example using SCP from your local machine:
scp -r /home/claude/lead_injector_system/* root@81.90.30.84:/root/lead_injector_system/
```

**OR** manually create the structure following the file tree shown in README.md.

---

## 🚀 Step 6: Start Services

```bash
cd /root/lead_injector_system

# Build and start all services
docker-compose up -d

# This will:
# 1. Download Docker images
# 2. Build backend image
# 3. Create database tables
# 4. Start all services
```

**Expected output:**
```
Creating lead_injector_db ... done
Creating lead_injector_redis ... done
Creating lead_injector_backend ... done
Creating lead_injector_nginx ... done
Creating lead_injector_celery ... done
Creating lead_injector_beat ... done
```

---

## ✅ Step 7: Verify Installation

### 7.1 Check Services

```bash
docker-compose ps
```

**Expected:** All services should show `Up`

### 7.2 Check Logs

```bash
# Backend logs
docker-compose logs backend

# Look for:
# ✅ Database tables created successfully
# ✅ Redis connection successful
# ✅ Telegram bot working
# ✅ Lead Injector System is ready!
```

### 7.3 Test Health Endpoint

```bash
curl http://localhost/health
```

**Expected response:**
```json
{
  "app": "healthy",
  "database": "healthy",
  "redis": "healthy"
}
```

### 7.4 Test from Outside

```bash
# From your local machine:
curl http://81.90.30.84/health
```

---

## 🔧 Step 8: Create First FB App

```bash
curl -X POST http://81.90.30.84/api/admin/fb-apps \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test_Campaign",
    "app_id": "1425191295731237",
    "app_secret": "98381527e24bb7cfb5bf90ea08b09bb7",
    "access_token": "EAAUQNDTrRiUBQkSJKhDbWz7ERZB857vognPO4RlPdZBwIhTlfh130mzxneqrBcxKQRZBBVMzrvd14PcF55YQlPFvMEj4xp3rhjsJB6ZCbetFB6GGmViCSFyMkKFhuSA2ENZCoWIu6eBQfLvd387aSptBeGFQDZBlSgZBJDUEbRHmDFoLeyuSwL1FkZABHzfOSs250Oha9kL7UJPzUp6IRzc03ZACKArF9Xa4CQFWlpLNk",
    "verify_token": "my_secure_verify_token_12345"
  }'
```

**Save the webhook_url from response!**

Example response:
```json
{
  "id": 1,
  "name": "Test_Campaign",
  "app_id": "1425191295731237",
  "webhook_url": "http://81.90.30.84/webhook/fb/a1b2c3d4e5f6",
  "is_active": true,
  "total_leads": 0
}
```

---

## 📘 Step 9: Configure Facebook Webhook

1. Go to https://developers.facebook.com/
2. Select your App (ID: 1425191295731237)
3. Left menu: **Products** → **Webhooks**
4. Click **Configure** for Page
5. Click **Add Subscription**
6. Enter:
   - **Callback URL:** `http://81.90.30.84/webhook/fb/a1b2c3d4e5f6` (from Step 8)
   - **Verify Token:** `my_secure_verify_token_12345`
7. Click **Verify and Save**
8. Subscribe to: **leadgen** event
9. Save

---

## 🎯 Step 10: Create Funnel

```bash
curl -X POST http://81.90.30.84/api/admin/funnels \
  -H "Content-Type: application/json" \
  -d '{
    "fb_app_id": 1,
    "form_id": "YOUR_FB_FORM_ID",
    "offer_name": "Investment_Pro_Test",
    "funnel_url": "https://investment-pro.com",
    "referer_mask": "https://investment-pro.com",
    "default_language": "EN"
  }'
```

**Replace `YOUR_FB_FORM_ID`** with your actual Facebook Lead Form ID.

---

## 🌐 Step 11: Deploy White Page

You have 2 options:

### Option A: Use Demo White Page

```bash
# Demo page is available at:
http://81.90.30.84/demo/index.html
```

Use this URL in Facebook Form's "Go to Website" button.

### Option B: Use Custom White Page

Create your own HTML page and include:

```html
<script src="http://81.90.30.84/api/js/loader.js"></script>
```

---

## 🧪 Step 12: Test the System

See [TESTING.md](TESTING.md) for detailed testing procedures.

### Quick Test:

1. **Create test lead in Facebook Lead Form**
2. **Check Telegram** - Should receive notification about new lead
3. **Click "Go to Website"** in Facebook form
4. **Wait 15 seconds** on White Page
5. **Check Telegram** - Should receive success notification
6. **Check CRM** - Lead should appear in broker dashboard

---

## 📊 Step 13: Monitor System

### View Logs

```bash
# All logs
docker-compose logs -f

# Backend only
docker-compose logs -f backend

# Last 100 lines
docker-compose logs --tail=100 backend
```

### Check Queue

```bash
curl http://81.90.30.84/api/admin/queue-status
```

### Check Stats

```bash
curl http://81.90.30.84/api/admin/stats
```

---

## 🔄 Step 14: Manage Services

### Stop Services

```bash
docker-compose down
```

### Restart Services

```bash
docker-compose restart
```

### Update Configuration

```bash
# Edit .env
nano .env

# Restart services to apply changes
docker-compose down
docker-compose up -d
```

### View Specific Service Logs

```bash
docker-compose logs -f backend
docker-compose logs -f redis
docker-compose logs -f postgres
```

---

## 🔐 Step 15: Security (Important!)

### 15.1 Change Default Passwords

```bash
nano .env

# Change:
POSTGRES_PASSWORD=<your-strong-password>
REDIS_PASSWORD=<your-strong-password>
SECRET_KEY=<generate-new-with-openssl-rand-hex-32>
ENCRYPTION_KEY=<generate-new-with-openssl-rand-hex-16>
```

### 15.2 Setup Firewall

```bash
# Allow SSH, HTTP, HTTPS
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp

# Enable firewall
ufw enable

# Check status
ufw status
```

### 15.3 Enable SSL (Optional but Recommended)

```bash
# Install Certbot
apt install -y certbot python3-certbot-nginx

# Get SSL certificate
certbot --nginx -d your-domain.com

# Auto-renew
certbot renew --dry-run
```

---

## 🎉 Done!

Your Lead Injector System is now fully deployed and running!

**Next steps:**
1. Run test leads (see TESTING.md)
2. Monitor Telegram for notifications
3. Check CRM for leads
4. Scale up by adding more FB Apps and Funnels

---

## 🆘 Troubleshooting

If something goes wrong, check:

1. **Logs:** `docker-compose logs backend`
2. **Services status:** `docker-compose ps`
3. **Health check:** `curl http://localhost/health`
4. **Telegram bot:** Should receive startup message

For more help, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

---

**Deployment complete! 🚀**
