# 🎛️ ADMIN PANEL - ДОСТУП

## 📍 URL АДМІНКИ:

```
http://[IP_СЕРВЕРА]/admin
```

**Наприклад**: `http://81.90.30.84/admin`

---

## 🔐 ДОСТУПИ:

**Немає паролю!** Це проста HTML адмінка без авторизації.

**ВАЖЛИВО**: В продакшні треба додати базову авторизацію через Nginx!

---

## 📄 ЩО Є В АДМІНЦІ:

### 1. **Dashboard** (`/admin`)
- Загальна статистика
- Total Leads, Success, Failed, Pending
- Останні 10 лідів

### 2. **Leads** (`/admin/leads.html`)
- Повний список всіх лідів
- Фільтри: Status, GEO, Search
- Детальна інформація по кожному ліду
- Auto-refresh кожні 30 сек

### 3. **Settings** (`/admin/settings.html`)
- FB App info
- Active Funnels
- System config
- Actions (Clear Redis)

### 4. **Logs** (`/admin/logs.html`)
- Системні події
- Real-time monitoring

---

## 🚀 ЩО ПОКАЗУЄ:

### На Dashboard:
```
📊 СТАТИСТИКА:
Total Leads: 125
Success: 89
Failed: 24
Pending: 12

📋 RECENT LEADS:
ID  Name         Email              Phone           GEO  Status    Date
1   John Doe     john@test.com      +380671234567   UA   success   14:23:45
2   Jane Smith   jane@test.com      +48123456789    PL   pending   14:22:11
...
```

### На Leads:
```
Повний список з фільтрами:
- Filter by Status: All / Pending / Success / Failed
- Filter by GEO: UA, PL, etc
- Search: email, phone, name

Кнопка "Details" → Full lead info:
- Lead ID
- Name, Email, Phone
- GEO, Status
- Donor IP ⚡ (критично!)
- User Agent
- CRM Lead ID
- Injection Mode
- Created timestamp
```

### На Settings:
```
📱 FB APP:
- Status: Active ✅
- App ID: 1425191295731237
- Webhook: http://81.90.30.84/webhook/facebook
- Total Leads: 125

🎯 FUNNELS:
- Default Offer (Active)
  Stats: 100 total | 75 success | 25 failed

⚙️ SYSTEM:
- CRM: traffic-karat.online
- Backend: http://81.90.30.84
- Telegram: ✅ Configured
- Keitaro: http://91.215.87.5
```

---

## 💡 FEATURES:

1. **Auto-Refresh**
   - Dashboard: кожні 30 сек
   - Leads: кожні 30 сек
   - Logs: кожні 10 сек

2. **Filters**
   - Status (Pending/Success/Failed)
   - GEO (UA/PL/...)
   - Search (email, phone, name)

3. **Details Modal**
   - Повна інфо по ліду
   - Donor IP ⚡
   - User Agent
   - CRM response

4. **Actions**
   - Refresh data
   - Clear Redis queue

---

## 🔒 БЕЗПЕКА (TODO в продакшні):

### Додати базову авторизацію:

В `nginx.conf` додати:
```nginx
location /admin {
    auth_basic "Admin Area";
    auth_basic_user_file /etc/nginx/.htpasswd;
    ...
}
```

Створити пароль:
```bash
htpasswd -c /etc/nginx/.htpasswd admin
```

---

## 📱 СКРІНШОТИ ДЛЯ ТОМАСА:

Зроби скріншоти:
1. Dashboard з статистикою
2. Leads list з фільтрами
3. Lead Details modal (з Donor IP!)
4. Settings page

---

## ✅ ЩО СКАЗАТИ ТОМАСУ:

```
Tomas,

Адмінка готова!

URL: http://[IP]/admin

ЩО Є:
✅ Dashboard - статистика в реал-тайм
✅ Leads - повний список з фільтрами
✅ Settings - FB App, Funnels, System
✅ Logs - системні події

FEATURES:
✅ Auto-refresh (30 сек)
✅ Lead Details modal
✅ Filters (Status, GEO, Search)
✅ Clean UI

Поки без паролю (simple HTML).
В продакшні додамо Nginx auth.

Заходь і дивись!
```

---

**ГОТОВО! АДМІНКА ПРАЦЮЄ!** 🎉