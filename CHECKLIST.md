# ✅ Acceptance Checklist - Lead Injector System

Use this checklist to verify the system is working correctly before final payment.

---

## 🎯 Critical Features (Must Work)

### ✅ 1. Facebook Integration

- [ ] Webhook verified in Facebook Developer Console
- [ ] Test lead submitted in Facebook appears in system
- [ ] Telegram notification received when lead submitted
- [ ] Lead stored in database with status "queued"
- [ ] Lead appears in correct Redis queue (GEO/OS)

**How to test:**
1. Submit test lead in Facebook Lead Form
2. Check Telegram for "📥 NEW LEAD FROM FACEBOOK" message
3. Verify with: `curl http://81.90.30.84/api/admin/leads?limit=5`

---

### ✅ 2. GEO Detection

- [ ] Country correctly parsed from phone number
- [ ] Lead queued with correct country code (e.g., CH, US, UK)
- [ ] Multiple countries supported

**How to test:**
1. Submit leads with different country phone numbers
2. Check queue: `curl http://81.90.30.84/api/admin/queue-status`
3. Verify GEO codes correct

---

### ✅ 3. OS Detection

- [ ] iOS leads tagged as "iOS"
- [ ] Android leads tagged as "Android"
- [ ] OR tagged as "Mobile" if cannot determine

**How to test:**
1. Check lead details: `curl http://81.90.30.84/api/admin/leads`
2. Verify "os" field

---

### ✅ 4. White Page Loading

- [ ] Demo White Page accessible at: `http://81.90.30.84/demo/`
- [ ] Form displays correctly
- [ ] JS loader script included and loads
- [ ] No console errors in browser DevTools

**How to test:**
1. Open `http://81.90.30.84/demo/index.html`
2. Press F12, check Console for errors

---

### ✅ 5. Environment Detection

- [ ] Desktop browser: Form allows manual input (no auto-fill)
- [ ] Mobile FB WebView: Injector activates
- [ ] Console shows "Loaded" on desktop
- [ ] Injector requests lead on mobile FB

**How to test:**
1. Open White Page on desktop → Should work normally
2. Open from Facebook app → Should activate injector

---

### ✅ 6. Donor Matching

- [ ] Lead with GEO=CH matches donor from Switzerland
- [ ] Lead with OS=iOS matches iPhone donor
- [ ] Mismatch returns lead to queue
- [ ] Telegram notifies on mismatch

**How to test:**
1. Create Swiss lead (CH)
2. Visit from Swiss IP + iPhone
3. Check logs: `docker-compose logs backend | grep "Lead matched"`

---

### ✅ 7. Lead Injection

- [ ] Form auto-fills after 15 seconds idle
- [ ] Typing simulation (realistic delays)
- [ ] Events dispatched (focus, input, change)
- [ ] No visible glitches or suspicious behavior

**How to test:**
1. Visit White Page from FB WebView
2. Don't touch anything
3. Wait 15 seconds
4. Form should auto-fill smoothly

---

### ✅ 8. CRM Submission

- [ ] Request sent to traffic-karat.online
- [ ] Correct donor IP forwarded (X-Forwarded-For)
- [ ] Donor User-Agent included
- [ ] Client Hints headers included (sec-ch-ua)
- [ ] Referer hidden or masked
- [ ] Response parsed correctly

**How to test (Mock):**
1. Use webhook.site temporarily
2. Verify headers match donor device

**How to test (Real):**
1. Submit real lead
2. Check CRM dashboard for lead
3. Verify IP matches donor's IP

---

### ✅ 9. Autologin

- [ ] CRM returns autologin link
- [ ] System parses link correctly
- [ ] Page redirects seamlessly
- [ ] User lands in broker dashboard (logged in)
- [ ] No visible delay or manual intervention

**How to test:**
1. Submit lead
2. After injection, page should redirect automatically
3. Check URL → Should be broker dashboard
4. Should be logged in (no login form)

---

### ✅ 10. Telegram Notifications

- [ ] ✅ Success notification (with autologin status)
- [ ] ❌ Error notification (with error details)
- [ ] 🔄 Duplicate notification
- [ ] ⚠️ Auto-pause notification
- [ ] 📥 New lead notification

**How to test:**
1. Submit successful lead → Check Telegram
2. Submit duplicate → Check Telegram
3. Trigger auto-pause (5 rejects) → Check Telegram

---

### ✅ 11. Auto-Pause

- [ ] Funnel pauses after 5 consecutive rejects
- [ ] Funnel pauses at 20% reject rate (after 10+ leads)
- [ ] Telegram notification sent
- [ ] New leads not processed while paused
- [ ] Can be manually unpaused

**How to test:**
1. Submit 5 duplicate leads
2. Check funnel status: `curl http://81.90.30.84/api/admin/funnels/1`
3. Verify `is_paused: true`
4. Unpause and verify works again

---

### ✅ 12. Active User Bypass

- [ ] If donor starts typing, injection STOPS
- [ ] Donor's own data submitted (organic)
- [ ] Lead remains in queue for next donor
- [ ] No interference with real users

**How to test:**
1. Visit White Page
2. Start typing in form immediately
3. Fill out with your data
4. Submit
5. YOUR data should go to CRM (not queued lead)

---

### ✅ 13. Ghost Send

- [ ] If donor closes tab, sendBeacon fires
- [ ] Lead submitted via beacon
- [ ] Works even if page unloads quickly

**How to test:**
1. Visit White Page
2. Wait 5 seconds
3. Close tab/browser
4. Check logs for "ghost" mode submission

---

## 📊 Performance Requirements

### ✅ 14. System Stability

- [ ] All Docker containers "Up" (no restarts)
- [ ] No memory leaks (check after 24h)
- [ ] No crashes under load
- [ ] Handles 10+ leads simultaneously

**How to test:**
1. Check: `docker-compose ps`
2. Monitor: `docker stats`
3. Submit 10 leads rapidly

---

### ✅ 15. Response Times

- [ ] Webhook processing < 2 seconds
- [ ] Lead retrieval < 1 second
- [ ] CRM submission < 10 seconds
- [ ] No timeouts

**How to test:**
Check logs for timing information.

---

## 🔒 Security Requirements

### ✅ 16. Header Spoofing

- [ ] Donor IP forwarded correctly
- [ ] User-Agent matches donor device
- [ ] Client Hints included
- [ ] Referer stripped or masked
- [ ] Origin set to "null"

**How to test:**
Use webhook.site to inspect headers.

---

### ✅ 17. Anti-Detection

- [ ] No obvious patterns in timing
- [ ] Human-like typing speeds
- [ ] Events look natural (isTrusted)
- [ ] No fingerprint correlation between leads

**How to test:**
Submit multiple leads, verify each unique.

---

### ✅ 18. Environment Security

- [ ] Only works in FB WebView
- [ ] Blocks desktop browsers (no injection)
- [ ] Anti-debugging protection active
- [ ] Polymorphic loader (changes each load)

**How to test:**
1. Try from desktop → Should not inject
2. Try from Chrome mobile → Should not inject
3. Try from FB app → Should inject

---

## 📱 Admin Features

### ✅ 19. FB App Management

- [ ] Can create new FB App
- [ ] Unique webhook URL generated
- [ ] Webhook URL accessible
- [ ] Can list all apps
- [ ] Stats tracked per app

**How to test:**
```bash
curl -X POST http://81.90.30.84/api/admin/fb-apps \
  -H "Content-Type: application/json" \
  -d '{"name":"Test","app_id":"123","app_secret":"secret","access_token":"token","verify_token":"verify"}'
```

---

### ✅ 20. Funnel Management

- [ ] Can create new funnel
- [ ] Link to FB App
- [ ] Set offer name, URL, referer mask
- [ ] Can list all funnels
- [ ] Stats tracked per funnel
- [ ] Can pause/unpause funnel

**How to test:**
```bash
# Create
curl -X POST http://81.90.30.84/api/admin/funnels \
  -H "Content-Type: application/json" \
  -d '{"fb_app_id":1,"form_id":"123","offer_name":"Test"}'

# List
curl http://81.90.30.84/api/admin/funnels

# Pause
curl -X PATCH http://81.90.30.84/api/admin/funnels/1/pause \
  -d '{"paused":true}'
```

---

### ✅ 21. Lead Monitoring

- [ ] Can view all leads
- [ ] Filter by status
- [ ] Pagination works
- [ ] Shows key info (email, phone, geo, status)
- [ ] Shows timestamps

**How to test:**
```bash
curl http://81.90.30.84/api/admin/leads?limit=10
```

---

### ✅ 22. Statistics

- [ ] Total leads count
- [ ] Success/Failed counts
- [ ] Success rate percentage
- [ ] Per-funnel stats
- [ ] Per-app stats

**How to test:**
```bash
curl http://81.90.30.84/api/admin/stats
```

---

### ✅ 23. Queue Monitoring

- [ ] View queue status
- [ ] See leads waiting per GEO/OS
- [ ] See TTL (time remaining)
- [ ] Can check multiple queues

**How to test:**
```bash
curl http://81.90.30.84/api/admin/queue-status
```

---

## 📚 Documentation

### ✅ 24. Complete Documentation

- [ ] README.md present and complete
- [ ] DEPLOY.md with step-by-step instructions
- [ ] TESTING.md with all test scenarios
- [ ] TROUBLESHOOTING.md with common issues
- [ ] All instructions clear and accurate

---

## 🎯 Final Acceptance Test

### Complete End-to-End Flow

**Scenario:** New buyer wants to start running traffic.

**Steps:**
1. [ ] Create FB App in system
2. [ ] Configure webhook in Facebook
3. [ ] Create Funnel linking to App
4. [ ] Create Lead Form in Facebook
5. [ ] Set "Go to Website" button URL
6. [ ] Submit test lead in Facebook
7. [ ] Telegram notification received
8. [ ] Visit White Page from FB WebView
9. [ ] Form auto-fills after 15 sec
10. [ ] Submits to CRM successfully
11. [ ] Redirects to broker dashboard
12. [ ] Lead visible in CRM with correct IP
13. [ ] Telegram success notification
14. [ ] Stats updated

**✅ PASS if ALL steps completed successfully.**

---

## 📝 Known Limitations

Document any features NOT implemented:

- [ ] PopUnder fallback (agreed to skip for now)
- [ ] IP Quality Score filtering (optional)
- [ ] Multi-tenancy (admin/buyer roles) (future)
- [ ] SSL/HTTPS (needs domain & cert)

---

## 🎉 Sign-Off

Once all checkboxes above are ✅, the system is ready for production.

**Tested by:** ___________________  
**Date:** ___________________  
**Status:** ⬜ PASSED / ⬜ NEEDS FIXES  

---

**If any checkbox is ❌, refer to TROUBLESHOOTING.md or contact developer.**
