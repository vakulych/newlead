# 🔧 Troubleshooting Guide

Common issues and their solutions.

---

## 🚨 System Won't Start

### Symptom
`docker-compose up -d` fails or services crash immediately.

### Solutions

**1. Check Docker logs:**
```bash
docker-compose logs
```

**2. Check ports:**
```bash
# See what's using port 80
lsof -i :80

# Kill process if needed
kill -9 <PID>
```

**3. Check .env file:**
```bash
cat .env
# Verify all variables are set
```

**4. Rebuild:**
```bash
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

---

## 📘 Facebook Webhook Not Working

### Symptom
Facebook says "Could not verify webhook" or no leads received.

### Check 1: Webhook URL

```bash
# Get your webhook URL
curl http://81.90.30.84/api/admin/fb-apps

# Look for "webhook_url"
```

Verify it matches what's in Facebook.

### Check 2: Verify Token

```bash
cat .env | grep FB_VERIFY_TOKEN
```

Must match what you entered in Facebook.

### Check 3: Server Reachable

```bash
# From external machine:
curl http://81.90.30.84/webhook/fb/YOUR_HASH?hub.mode=subscribe&hub.verify_token=my_secure_verify_token_12345&hub.challenge=test

# Should return: test
```

### Check 4: Logs

```bash
docker-compose logs backend | grep webhook
```

Look for verification attempts.

### Fix

1. Verify webhook URL is correct
2. Verify token matches
3. Check firewall allows port 80
4. Try re-subscribing in Facebook

---

## 📭 No Leads in Queue

### Symptom
Leads submitted in Facebook but queue empty.

### Check 1: Webhook Received

```bash
docker-compose logs backend | grep "Processing leadgen"
```

If NOT found → Webhook not reaching server.

### Check 2: Form ID

```bash
# Get your funnels
curl http://81.90.30.84/api/admin/funnels

# Verify form_id matches your Facebook form
```

### Check 3: Funnel Status

```bash
curl http://81.90.30.84/api/admin/funnels/1

# Check:
# - is_active: true
# - is_paused: false
```

### Check 4: Phone Parsing

```bash
docker-compose logs backend | grep "Could not determine country"
```

If found → Phone number format issue.

### Fix

1. Verify form_id is correct
2. Unpause funnel if needed
3. Use international phone format (+country code)

---

## 🔀 Donor Mismatch

### Symptom
Telegram shows "DONOR MISMATCH" repeatedly.

### Cause
Lead GEO/OS doesn't match donor GEO/OS.

Example:
- Lead: Switzerland (CH), iOS
- Donor: Ukraine (UA), Android

### Solution 1: Get Correct Traffic

Drive traffic from SAME GEO as leads.

Use Facebook ads targeting Switzerland if leads are from Switzerland.

### Solution 2: Test with VPN

```bash
# Use VPN with exit node in lead's country
# Then visit White Page
```

### Check Donor Detection

```bash
docker-compose logs backend | grep "donor_geo"

# Look for:
# donor_ip=X.X.X.X, donor_geo=CH, donor_os=iOS
```

---

## ❌ CRM Rejects Lead

### Symptom
Telegram shows "ERROR" or "DUPLICATE".

### Check 1: Duplicate

If error code = 2, lead already exists in CRM.

**Solution:** Use fresh test data.

### Check 2: Missing Fields

```bash
docker-compose logs backend | grep "CRM Request params"
```

Verify all required fields present:
- firstname
- lastname
- email
- phone
- geo
- funnel
- lang
- ip2

### Check 3: Phone Format

CRM expects international format: `+41791234567`

### Check 4: Raw Response

```bash
curl http://81.90.30.84/api/admin/leads/1

# Look at "crm_response_raw"
```

### Fix

1. Use unique test data (different email/phone)
2. Verify phone format
3. Check field mapping in funnel

---

## 🔴 Redis Connection Failed

### Symptom
Backend logs show "Redis connection failed".

### Check

```bash
docker-compose ps redis

# Should show "Up"
```

### Test Redis

```bash
docker-compose exec redis redis-cli
AUTH YourRedisPass123!
PING

# Should return: PONG
```

### Fix

1. Check Redis password in .env
2. Restart Redis:
   ```bash
   docker-compose restart redis
   ```
3. Check Redis logs:
   ```bash
   docker-compose logs redis
   ```

---

## 💾 Database Connection Failed

### Symptom
Backend logs show "Database connection failed".

### Check

```bash
docker-compose ps postgres

# Should show "Up"
```

### Test Database

```bash
docker-compose exec postgres psql -U injector_user -d lead_injector

# Should connect
# Type \q to exit
```

### Fix

1. Check DB password in .env
2. Restart database:
   ```bash
   docker-compose restart postgres
   ```
3. Check logs:
   ```bash
   docker-compose logs postgres
   ```

---

## 📱 Telegram Not Working

### Symptom
No notifications in Telegram.

### Check 1: Bot Token

```bash
# Test bot manually
curl https://api.telegram.org/bot8578200238:AAGWSCDVc7riudfU1fA2Q2qiJ3_5LHwT-gA/getMe

# Should return bot info
```

### Check 2: Chat ID

```bash
cat .env | grep TELEGRAM_CHAT_ID

# Should be: -5241533205
```

### Check 3: Bot in Group

1. Open Telegram
2. Check bot is in the group/channel
3. Bot needs permission to post

### Test Send

```bash
curl -X POST https://api.telegram.org/bot8578200238:AAGWSCDVc7riudfU1fA2Q2qiJ3_5LHwT-gA/sendMessage \
  -d "chat_id=-5241533205" \
  -d "text=Test message"
```

### Fix

1. Verify bot token
2. Add bot to group/channel
3. Give bot post permissions

---

## 🌐 JS Injector Not Loading

### Symptom
White Page opens but form doesn't auto-fill.

### Check 1: Script Tag

View page source, verify:
```html
<script src="http://81.90.30.84/api/js/loader.js"></script>
```

### Check 2: Console

Open DevTools (F12) → Console

Look for errors or "Loaded" message.

### Check 3: Environment

Injector ONLY works in FB WebView.

Test:
- ❌ Desktop browser → Won't work
- ❌ Mobile Safari → Won't work
- ✅ Facebook app WebView → Works

### Check 4: Network

DevTools → Network → Check if loader.js loaded (200 OK)

### Fix

1. Verify script tag correct
2. Test from Facebook app
3. Check network in mobile:
   - Connect mobile to computer
   - Use remote debugging

---

## 🔐 CORS Errors

### Symptom
Console shows: "Blocked by CORS policy"

### Check Nginx Config

```bash
docker-compose exec nginx cat /etc/nginx/nginx.conf | grep CORS
```

Should see CORS headers.

### Fix

Nginx config already includes CORS headers.

If still issues:
```bash
docker-compose restart nginx
```

---

## ⏸️ Funnel Auto-Paused

### Symptom
Leads not processing, funnel shows "paused".

### Check

```bash
curl http://81.90.30.84/api/admin/funnels/1
```

If `is_paused: true`:

### Unpause

```bash
curl -X PATCH http://81.90.30.84/api/admin/funnels/1/pause \
  -H "Content-Type: application/json" \
  -d '{"paused": false}'
```

### Find Root Cause

```bash
# Check last leads
curl http://81.90.30.84/api/admin/leads?limit=10

# Look for pattern of failures
```

Common causes:
- Duplicate leads
- Wrong CRM credentials
- Field mapping incorrect

---

## 📊 High Reject Rate

### Symptom
Most leads rejected by CRM.

### Possible Causes

**1. Duplicate Leads**
- Using same test data repeatedly
- Solution: Use unique data

**2. Bad Phone Format**
- CRM expects specific format
- Solution: Check CRM docs for format

**3. Wrong GEO**
- CRM limits certain countries
- Solution: Check accepted GEOs

**4. IP Issues**
- CRM detects datacenter IP
- Solution: Ensure using real donor IPs

### Debug

```bash
# Check raw CRM responses
curl http://81.90.30.84/api/admin/leads | jq '.leads[] | select(.status=="failed") | .crm_response_raw'
```

---

## 💥 Out of Memory

### Symptom
Services crash with OOM errors.

### Check Memory

```bash
free -h
docker stats
```

### Fix

**1. Increase server RAM** (recommended 4GB+)

**2. Limit Docker memory:**

Edit `docker-compose.yml`:
```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 512M
```

**3. Restart services:**
```bash
docker-compose down
docker-compose up -d
```

---

## 🐛 Still Having Issues?

### Collect Debug Info

```bash
# 1. Save logs
docker-compose logs > logs.txt

# 2. Check configuration
cat .env > config.txt

# 3. Check services
docker-compose ps > services.txt

# 4. Check stats
curl http://81.90.30.84/api/admin/stats > stats.json
```

### Check System Health

```bash
# Health check
curl http://81.90.30.84/health

# Queue status
curl http://81.90.30.84/api/admin/queue-status

# Recent leads
curl http://81.90.30.84/api/admin/leads?limit=5
```

---

## 🔄 Complete Reset

If all else fails, complete reset:

```bash
# 1. Stop everything
docker-compose down -v

# 2. Remove containers and volumes
docker system prune -a --volumes

# 3. Rebuild
docker-compose build --no-cache

# 4. Start fresh
docker-compose up -d

# 5. Check logs
docker-compose logs -f backend
```

---

## 📞 Getting Help

When asking for help, provide:

1. **Error message** (exact text)
2. **Logs** (`docker-compose logs backend`)
3. **Configuration** (sanitized .env)
4. **Steps to reproduce**
5. **What you've tried**

---

**Most issues are configuration-related. Double-check your .env file!**
