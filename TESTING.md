# 🧪 Testing Guide - Lead Injector System

This guide covers all testing scenarios to ensure the system works correctly before going live.

---

## 📋 Test Checklist

- [ ] **Test 1:** Basic Health Check
- [ ] **Test 2:** Facebook Webhook (without leads)
- [ ] **Test 3:** Lead Reception from Facebook
- [ ] **Test 4:** Redis Queue
- [ ] **Test 5:** JS Injector Loading
- [ ] **Test 6:** Donor Detection
- [ ] **Test 7:** Lead Matching (GEO/OS)
- [ ] **Test 8:** CRM Submission (Mock)
- [ ] **Test 9:** CRM Submission (Real)
- [ ] **Test 10:** Autologin Redirect
- [ ] **Test 11:** Telegram Notifications
- [ ] **Test 12:** Auto-Pause Logic

---

## ✅ Test 1: Basic Health Check

### Purpose
Verify all services are running.

### Steps

```bash
# 1. Check Docker containers
docker-compose ps

# Expected: All services "Up"

# 2. Check health endpoint
curl http://81.90.30.84/health

# Expected response:
# {
#   "app": "healthy",
#   "database": "healthy",
#   "redis": "healthy"
# }

# 3. Check logs
docker-compose logs --tail=50 backend

# Look for: "✅ Lead Injector System is ready!"
```

**✅ Pass if:** All services healthy, no errors in logs.

---

## 📘 Test 2: Facebook Webhook Verification

### Purpose
Verify Facebook can verify your webhook.

### Steps

1. Go to https://developers.facebook.com/
2. Select your App
3. Webhooks → Configure
4. Enter webhook URL: `http://81.90.30.84/webhook/fb/{your_hash}`
5. Enter verify token: `my_secure_verify_token_12345`
6. Click "Verify and Save"

### Expected Result

✅ Green checkmark "Verified"

### If Fails

Check backend logs:
```bash
docker-compose logs backend | grep webhook
```

Look for verification request.

---

## 📨 Test 3: Lead Reception from Facebook

### Purpose
Verify system receives leads from Facebook.

### Steps

1. **Create test lead in Facebook:**
   - Go to your Lead Form
   - Fill it out manually
   - Submit

2. **Check backend logs:**
   ```bash
   docker-compose logs backend | grep "Processing leadgen"
   ```

3. **Check Telegram:**
   - Should receive: "📥 NEW LEAD FROM FACEBOOK"

4. **Check database:**
   ```bash
   curl http://81.90.30.84/api/admin/leads?limit=5
   ```

**✅ Pass if:** Lead appears in logs, Telegram notification received, lead in database with status "queued".

---

## 🔴 Test 4: Redis Queue

### Purpose
Verify leads are stored in Redis correctly.

### Steps

```bash
# 1. Check queue status
curl http://81.90.30.84/api/admin/queue-status

# Expected response:
# {
#   "queues": [
#     {
#       "buyer_id": "1",
#       "os": "iOS",
#       "geo": "CH",
#       "size": 1,
#       "ttl": 1789
#     }
#   ]
# }

# 2. Connect to Redis directly (optional)
docker-compose exec redis redis-cli

# Inside Redis CLI:
AUTH YourRedisPass123!
KEYS lead:*
LLEN lead:1:iOS:CH
```

**✅ Pass if:** Queue contains leads with correct GEO/OS segmentation.

---

## 🌐 Test 5: JS Injector Loading

### Purpose
Verify JS loader works and detects environment.

### Steps

1. **Open demo White Page from DESKTOP browser:**
   ```
   http://81.90.30.84/demo/index.html
   ```

2. **Open DevTools (F12) → Console**

3. **Expected log:**
   ```
   Loaded
   ```
   (Should NOT load injector because not FB WebView)

4. **Open from MOBILE Facebook WebView:**
   - Create Facebook post with link to White Page
   - Click link in Facebook app
   - Wait for page to load

5. **Check backend logs:**
   ```bash
   docker-compose logs backend | grep "Get lead request"
   ```

**✅ Pass if:** Desktop does nothing, mobile WebView loads injector and requests lead.

---

## 🎯 Test 6: Donor Detection

### Purpose
Verify system correctly detects donor GEO/OS.

### Steps

1. **Visit White Page from mobile**

2. **Check backend logs:**
   ```bash
   docker-compose logs backend | grep "donor_geo"
   ```

3. **Look for:**
   ```
   donor_ip=178.x.x.x, donor_geo=CH, donor_os=iOS
   ```

**✅ Pass if:** GEO and OS detected correctly.

---

## 🔄 Test 7: Lead Matching (GEO/OS)

### Purpose
Verify system matches leads to correct donors.

### Prerequisites

- Have a lead in queue with GEO=CH, OS=iOS

### Steps

1. **Visit White Page from mobile with:**
   - Swiss IP (GEO=CH)
   - iPhone (OS=iOS)

2. **Check backend logs:**
   ```bash
   docker-compose logs backend | grep "Lead matched"
   ```

3. **Expected:**
   ```
   ✅ Lead matched: lead_id=1, email=test@example.com
   ```

### Test Mismatch

1. **Visit from different GEO (e.g., Ukraine, GEO=UA)**

2. **Expected in logs:**
   ```
   ⚠️ Lead/Donor mismatch: lead=CH/iOS, donor=UA/Android
   Lead returned to queue
   ```

**✅ Pass if:** Correct leads matched, mismatches returned to queue.

---

## 🧪 Test 8: CRM Submission (Mock Test)

### Purpose
Test entire flow WITHOUT hitting real CRM.

### Steps

1. **Setup webhook.site:**
   - Go to https://webhook.site
   - Copy your unique URL (e.g., `https://webhook.site/abc-123`)

2. **Temporarily change CRM URL:**
   ```bash
   nano .env
   
   # Change:
   CRM_API_URL=https://webhook.site/abc-123
   
   # Restart:
   docker-compose restart backend
   ```

3. **Create test lead** (see Test 3)

4. **Visit White Page from mobile**

5. **Wait 15 seconds** (passive injection)

6. **Check webhook.site:**
   - Should see POST request
   - Check query params (firstname, lastname, email, phone, etc.)
   - **IMPORTANT:** Check headers:
     - `X-Forwarded-For` = Your mobile IP
     - `User-Agent` = Your mobile UA
     - `Referer` = Empty or masked

**✅ Pass if:** Request arrives with correct donor IP and headers.

**After test:** Revert CRM URL back to real CRM!

---

## 🚀 Test 9: CRM Submission (Real Test)

### Purpose
Test with real CRM broker.

### Prerequisites

- CRM_API_URL = `https://traffic-karat.online/api/get-form`
- Real test data (use your own email/phone)

### Steps

1. **Create test lead in Facebook** with YOUR data

2. **Visit White Page from mobile**

3. **Wait 15 seconds**

4. **Check Telegram:**
   - Should receive: "✅ SUCCESS"
   - With autologin link

5. **Check CRM dashboard:**
   - Login to traffic-karat.online
   - Verify lead appears
   - Check IP matches your mobile IP

6. **Test autologin:**
   - Should redirect automatically to broker dashboard
   - Should be logged in

**✅ Pass if:** Lead in CRM, autologin works, IP matches.

---

## 📱 Test 10: Autologin Redirect

### Purpose
Verify seamless redirect to broker.

### Steps

1. **Complete Test 9**

2. **After injection, page should:**
   - NOT show any visible changes
   - Automatically redirect to broker
   - Open broker dashboard (logged in)

3. **Check browser URL:**
   - Should be broker domain
   - With autologin token

**✅ Pass if:** Redirect happens seamlessly, user logged in.

---

## 📲 Test 11: Telegram Notifications

### Purpose
Verify all notification types.

### Test Success Notification

1. **Submit successful lead**
2. **Check Telegram:**
   ```
   ✅ SUCCESS
   
   Lead ID: 1
   GEO: CH
   Funnel: Investment_Pro_Test
   Status: Registered
   Autologin: ✅ Yes
   CRM Lead ID: 12345
   ```

### Test Error Notification

1. **Submit duplicate lead** (same phone number)
2. **Check Telegram:**
   ```
   🔄 DUPLICATE
   
   Lead ID: 2
   GEO: CH
   Phone: +41...
   Reason: Already exists in CRM
   ```

### Test Auto-Pause Notification

1. **Manually trigger 5 consecutive errors**
2. **Check Telegram:**
   ```
   ⚠️ AUTO-PAUSE TRIGGERED
   
   Funnel: Investment_Pro_Test
   Reason: Consecutive rejects
   Consecutive Rejects: 5
   Action: Campaign PAUSED
   ```

**✅ Pass if:** All notification types received correctly.

---

## ⏸️ Test 12: Auto-Pause Logic

### Purpose
Verify funnel pauses on high reject rate.

### Steps

1. **Check current funnel status:**
   ```bash
   curl http://81.90.30.84/api/admin/funnels/1
   ```

2. **Submit 5 duplicate leads** (to trigger auto-pause)

3. **Check funnel status again:**
   ```bash
   curl http://81.90.30.84/api/admin/funnels/1
   ```

4. **Expected:**
   ```json
   {
     "is_paused": true,
     "pause_reason": "Auto-paused: 5 consecutive rejects",
     "consecutive_rejects": 5
   }
   ```

5. **Try to submit new lead:**
   - Should be rejected (funnel paused)

6. **Unpause funnel:**
   ```bash
   curl -X PATCH http://81.90.30.84/api/admin/funnels/1/pause \
     -H "Content-Type: application/json" \
     -d '{"paused": false}'
   ```

**✅ Pass if:** Funnel pauses automatically, can be unpaused manually.

---

## 🎯 Full Integration Test

### Purpose
Complete end-to-end test.

### Steps

1. ✅ Create FB App
2. ✅ Configure webhook in Facebook
3. ✅ Create Funnel
4. ✅ Create Lead Form in Facebook
5. ✅ Deploy White Page
6. ✅ Set "Go to Website" button in form
7. ✅ Fill form in Facebook (use YOUR data)
8. ✅ Click "Go to Website"
9. ✅ Land on White Page in FB WebView
10. ✅ Wait 15 seconds (idle)
11. ✅ Form auto-fills
12. ✅ Submits to CRM
13. ✅ Redirects to broker dashboard
14. ✅ Check Telegram notifications
15. ✅ Check CRM for lead

**✅ Pass if:** All steps completed successfully.

---

## 📊 Performance Test

### Purpose
Test system under load.

### Steps

1. **Create 10 leads rapidly** in Facebook

2. **Check queue:**
   ```bash
   curl http://81.90.30.84/api/admin/queue-status
   ```

3. **Check stats:**
   ```bash
   curl http://81.90.30.84/api/admin/stats
   ```

4. **Monitor logs:**
   ```bash
   docker-compose logs -f backend
   ```

5. **Drive traffic to White Page** (10-20 donors)

6. **Verify:**
   - All leads processed
   - No crashes
   - Telegram notifications for all
   - Correct stats

**✅ Pass if:** System handles load without errors.

---

## 🐛 Debugging Failed Tests

### Check Logs

```bash
# All logs
docker-compose logs --tail=200

# Backend only
docker-compose logs --tail=200 backend

# Follow live
docker-compose logs -f backend
```

### Check Database

```bash
# Recent leads
curl http://81.90.30.84/api/admin/leads?limit=10

# Specific lead
curl http://81.90.30.84/api/admin/leads | jq '.leads[] | select(.id==1)'
```

### Check Redis

```bash
docker-compose exec redis redis-cli
AUTH YourRedisPass123!
KEYS *
GET lead:1:iOS:CH
```

### Common Issues

**Lead not in queue:**
- Check form_id matches
- Check GEO parsing (phone number format)
- Check logs for errors

**Donor mismatch:**
- Check donor IP detection
- Check GEO from IP
- May need VPN with correct GEO

**CRM reject:**
- Check CRM logs (raw response)
- Duplicate phone?
- Missing required fields?

---

## ✅ Test Summary

After completing all tests, you should have:

- [x] All services healthy
- [x] Facebook webhook working
- [x] Leads received from Facebook
- [x] Redis queue populated
- [x] JS injector loading
- [x] Donor detection working
- [x] Lead matching (GEO/OS)
- [x] CRM submission successful
- [x] Autologin redirect working
- [x] Telegram notifications
- [x] Auto-pause logic

---

**System is ready for production! 🚀**
