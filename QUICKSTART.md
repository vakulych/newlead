# ⚡ Quick Start Guide

Get the system running in 10 minutes.

---

## 🚀 Prerequisites

- Server with Ubuntu (already have: 81.90.30.84)
- Docker installed
- Root access

---

## 📦 Installation (5 minutes)

### 1. Upload Project

```bash
# Connect to server
ssh root@81.90.30.84

# Upload project files to /root/lead_injector_system
# (use SCP, SFTP, or Git)
```

### 2. Configure

```bash
cd /root/lead_injector_system

# Copy environment template
cp .env.example .env

# Edit with your credentials
nano .env
```

**Required changes in .env:**
- Keep all Facebook credentials (already filled)
- Keep Telegram credentials (already filled)
- Keep CRM API key (already filled)
- Generate new SECRET_KEY: `openssl rand -hex 32`
- Generate new ENCRYPTION_KEY: `openssl rand -hex 16`

Save: `Ctrl+X`, `Y`, `Enter`

### 3. Start System

```bash
docker-compose up -d
```

Wait 2 minutes for all services to start.

### 4. Verify

```bash
curl http://localhost/health
```

Should return:
```json
{
  "app": "healthy",
  "database": "healthy",
  "redis": "healthy"
}
```

---

## ⚙️ Setup (5 minutes)

### 1. Create FB App

```bash
curl -X POST http://81.90.30.84/api/admin/fb-apps \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Buyer1_Campaign",
    "app_id": "1425191295731237",
    "app_secret": "98381527e24bb7cfb5bf90ea08b09bb7",
    "access_token": "EAAUQNDTrRiUBQkSJKhDbWz7ERZB857vognPO4RlPdZBwIhTlfh130mzxneqrBcxKQRZBBVMzrvd14PcF55YQlPFvMEj4xp3rhjsJB6ZCbetFB6GGmViCSFyMkKFhuSA2ENZCoWIu6eBQfLvd387aSptBeGFQDZBlSgZBJDUEbRHmDFoLeyuSwL1FkZABHzfOSs250Oha9kL7UJPzUp6IRzc03ZACKArF9Xa4CQFWlpLNk",
    "verify_token": "my_secure_verify_token_12345"
  }'
```

**Copy the `webhook_url` from response!**

### 2. Configure Facebook Webhook

1. Go to https://developers.facebook.com/
2. Select App (ID: 1425191295731237)
3. Products → Webhooks → Configure
4. Paste webhook URL from step 1
5. Verify Token: `my_secure_verify_token_12345`
6. Subscribe to: **leadgen**

### 3. Create Funnel

```bash
curl -X POST http://81.90.30.84/api/admin/funnels \
  -H "Content-Type: application/json" \
  -d '{
    "fb_app_id": 1,
    "form_id": "YOUR_FACEBOOK_FORM_ID",
    "offer_name": "Investment_Pro",
    "funnel_url": "https://investment-pro.com",
    "referer_mask": "https://investment-pro.com"
  }'
```

Replace `YOUR_FACEBOOK_FORM_ID` with actual form ID.

---

## 🧪 Test (2 minutes)

### 1. Submit Test Lead

In Facebook:
1. Open your Lead Form
2. Fill it out
3. Submit

### 2. Check Telegram

Should receive: "📥 NEW LEAD FROM FACEBOOK"

### 3. Visit White Page

Use demo: `http://81.90.30.84/demo/index.html`

Or set your own White Page with:
```html
<script src="http://81.90.30.84/api/js/loader.js"></script>
```

### 4. Complete Flow

1. Open White Page from Facebook app
2. Wait 15 seconds
3. Form auto-fills
4. Submits to CRM
5. Redirects to broker

---

## ✅ You're Done!

System is now running and ready for traffic.

**Next steps:**
- Read [README.md](README.md) for full documentation
- Read [TESTING.md](TESTING.md) for comprehensive testing
- Read [TROUBLESHOOTING.md](TROUBLESHOOTING.md) if issues arise

---

## 📊 Monitor

### View Logs
```bash
docker-compose logs -f backend
```

### Check Stats
```bash
curl http://81.90.30.84/api/admin/stats
```

### View Leads
```bash
curl http://81.90.30.84/api/admin/leads?limit=10
```

---

## 🆘 Quick Troubleshooting

**System not starting?**
```bash
docker-compose logs
```

**No leads received?**
- Check form_id matches
- Check webhook in Facebook
- Check logs: `docker-compose logs backend | grep webhook`

**CRM rejecting leads?**
- Check Telegram for error details
- Verify credentials
- Test with fresh data (no duplicates)

---

**For detailed help, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md)**

---

🚀 **Happy arbitrage!**
