# 🧪 ПОВНА ІНСТРУКЦІЯ ТЕСТУВАННЯ
## Lead Injector System - Testing Guide для vakkulych

**МЕТА**: Перевірити що система працює ПЕРЕД здачею замовнику.

**СТРУКТУРА ТЕСТІВ**:
1. ✅ Mock Test (5 хв) - перевірка базової роботи БЕЗ брокера
2. ✅ Lab Test (10 хв) - перевірка IP Persistence через webhook.site
3. ✅ Live Test (15 хв) - боєве тестування з traffic-karat.online

---

## 📱 ПІДГОТОВКА

### Що потрібно:

1. **Сервер запущено**:
```bash
ssh root@81.90.30.84
cd /root/lead_injector_system
docker-compose ps
# Всі сервіси повинні бути "Up"
```

2. **Мобільний телефон** (iPhone або Android) з доступом до Facebook

3. **Браузер на ПК** для перевірки webhook.site

---

## 🧪 ТЕСТ 1: MOCK TEST (Без брокера)

**Мета**: Перевірити що:
- Redis працює
- JS інжектор завантажується
- Форма заповнюється автоматично
- Не буде помилок в консолі

### Крок 1: Створити тестовий лід в Redis

```bash
# Підключитися до сервера
ssh root@81.90.30.84

# Підключитися до Redis
docker exec -it lead_injector_redis redis-cli -a SecureRedisPass123!

# Створити тестовий лід для iOS Швейцарії:
LPUSH lead:1:iOS:CH '{"lead_id":"mock_test_001","firstname":"John","lastname":"Doe","email":"john.doe@test.com","phone":"+41791234567","geo":"CH","lang":"EN","os":"iOS"}'

# Перевірити що лід є:
LRANGE lead:1:iOS:CH 0 -1

# Вийти з Redis:
EXIT
```

**Очікуваний результат**:
```json
{"lead_id":"mock_test_001","firstname":"John","lastname":"Doe",...}
```

### Крок 2: Відкрити White Page на МОБІЛЬНОМУ

**ВАЖЛИВО**: Відкривати ТІЛЬКИ з Facebook WebView або емулювати його!

#### Варіант А: Через Facebook (рекомендовано)

1. Відкрити Facebook на телефоні
2. Створити пост з посиланням: `http://81.90.30.84/white-page/`
3. Натиснути на посилання **в Facebook додатку**
4. Сторінка відкриється в FB WebView

#### Варіант Б: Через Chrome DevTools (для швидкого тесту)

1. Відкрити Chrome на ПК
2. F12 → Device Toolbar (Ctrl+Shift+M)
3. Вибрати iPhone або Android
4. **ВАЖЛИВО**: Змінити User Agent:
   - F12 → Network conditions → User agent
   - Вставити: `Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 [FBAN/FBIOS;FBAV/400.0.0.21.99;]`
5. Відкрити: `http://81.90.30.84/white-page/`

### Крок 3: Спостерігати за роботою

**Що повинно статися**:

1. **0-2 секунди**: Сторінка завантажилася, форма пуста
2. **3-5 секунд**: JS loader завантажився (перевірити в Network tab)
3. **15 секунд**: АВТОМАТИЧНО почалося заповнення полів:
   - First Name: `John` (з затримками між літерами!)
   - Last Name: `Doe`
   - Email: `john.doe@test.com`
   - Phone: `+41791234567`

4. **20-25 секунд**: Форма повністю заповнена

### Крок 4: Перевірити консоль браузера

**Відкрити консоль** (F12 → Console):

**Хороші повідомлення** (це норма):
```
Loaded
Initializing injector...
Lead loaded
Lead received
```

**ПОГАНІ повідомлення** (це проблема!):
```
❌ Error getting lead
❌ Form fields not found
❌ CORS error
❌ Failed to fetch
```

### Крок 5: Перевірити логи на сервері

```bash
# На сервері:
docker-compose logs --tail=50 backend

# Шукати рядки:
# "📥 Lead requested by donor"
# "✅ Lead matched and returned"
```

### ✅ УСПІХ Mock Test якщо:
- [x] Форма заповнилася автоматично
- [x] Затримки між символами були (імітація людини)
- [x] Немає помилок в консолі
- [x] В логах бекенду є "Lead matched"

---

## 🔬 ТЕСТ 2: LAB TEST (IP Persistence)

**Мета**: Перевірити що брокер отримає IP ДОНОРА, а не IP сервера.

### Крок 1: Створити webhook.site

1. Відкрити: https://webhook.site
2. Скопіювати **Your unique URL** (наприклад: `https://webhook.site/a1b2c3d4-...`)

### Крок 2: Тимчасово змінити CRM URL

```bash
# На сервері:
cd /root/lead_injector_system
nano .env

# Знайти рядок:
# CRM_API_URL=https://traffic-karat.online/api/get-form

# Змінити на (вставити СВІЙ URL з webhook.site!):
# CRM_API_URL=https://webhook.site/a1b2c3d4-YOUR-UNIQUE-ID

# Зберегти: Ctrl+O, Enter, Ctrl+X

# Перезапустити backend:
docker-compose restart backend
```

### Крок 3: Дізнатися СВІЙ IP

На мобільному телефоні відкрити: https://whoer.net

Записати свій IP, наприклад: `178.45.67.89`

### Крок 4: Створити лід в Redis

```bash
# Визначити свою країну за IP
# Наприклад, якщо IP 178.45.67.89 = Україна = UA

# Створити лід для свого GEO та OS:
docker exec -it lead_injector_redis redis-cli -a SecureRedisPass123!

# Для iOS в Україні:
LPUSH lead:1:iOS:UA '{"lead_id":"lab_test_001","firstname":"Test","lastname":"User","email":"test@example.com","phone":"+380671234567","geo":"UA","lang":"UK","os":"iOS"}'

# АБО для Android в Україні:
LPUSH lead:1:Android:UA '{"lead_id":"lab_test_001","firstname":"Test","lastname":"User","email":"test@example.com","phone":"+380671234567","geo":"UA","lang":"UK","os":"Android"}'

EXIT
```

### Крок 5: Відкрити White Page з ТЕЛЕФОНУ

**ВАЖЛИВО**: З Facebook WebView!

1. Facebook → створити пост → вставити `http://81.90.30.84/white-page/`
2. Натиснути посилання
3. Почекати 15 секунд
4. Форма заповниться

### Крок 6: Перевірити webhook.site

1. Відкрити webhook.site на ПК
2. В списку запитів знайти останній POST
3. **КРИТИЧНА ПЕРЕВІРКА**:

Відкрити **Query String** або **Body** запиту.

**Шукати поле `ip2`**:

```
ip2=178.45.67.89  <-- Це МАЄ БУТИ ВАШ РЕАЛЬНИЙ IP З ТЕЛЕФОНУ!
```

**Також перевірити Headers:**

```
User-Agent: Mozilla/5.0 (iPhone...) [FBAN/FBIOS...]  <-- Ваш реальний UA
X-Forwarded-For: 178.45.67.89  <-- Ваш IP
X-Real-IP: 178.45.67.89  <-- Ваш IP
```

### Крок 7: Повернути правильний CRM URL

```bash
nano .env

# Повернути:
# CRM_API_URL=https://traffic-karat.online/api/get-form

# Зберегти та перезапустити:
docker-compose restart backend
```

### ✅ УСПІХ Lab Test якщо:
- [x] В webhook.site прилетів запит
- [x] `ip2` = ВАШ реальний IP телефону (НЕ 81.90.30.84!)
- [x] `User-Agent` = ваш реальний мобільний UA
- [x] Всі дані ліда передані правильно

---

## 🚀 ТЕСТ 3: LIVE TEST (Боєвий з брокером)

**Мета**: Реальна перевірка з traffic-karat.online

**УВАГА**: Цей тест створить РЕАЛЬНИЙ лід у брокера!

### Крок 1: Переконатися що CRM URL правильний

```bash
cat .env | grep CRM_API_URL
# Повинно бути:
# CRM_API_URL=https://traffic-karat.online/api/get-form
```

### Крок 2: Підготувати РЕАЛЬНІ тестові дані

**Використовуй СВОЇ реальні дані** (або фейкові але валідні):

- Ім'я: `Oleg`
- Прізвище: `Ivanov`
- Email: `oleg.test@gmail.com` (існуючий email!)
- Телефон: `+380671234567` (валідний формат)
- Країна: `UA` (по номеру телефону)

### Крок 3: Створити Facebook Lead Form (якщо ще немає)

1. Іди в Facebook Ads Manager
2. Створи тестову Lead Ad кампанію
3. В формі додай поля:
   - First Name
   - Last Name
   - Email
   - Phone
4. В "Thank You" screen додай кнопку:
   - Текст: "Перейти на платформу"
   - URL: `http://81.90.30.84/white-page/`
5. Опублікувати форму (можна на $1 бюджет для тесту)

### Крок 4: Налаштувати Webhook в FB

1. https://developers.facebook.com → Ваш додаток
2. Webhooks → leadgen
3. Callback URL: `http://81.90.30.84/api/webhook/facebook`
4. Verify Token: `my_secret_verify_token_2026`
5. Subscribe to: `leadgen`

### Крок 5: Заповнити форму на Facebook

1. Відкрити свою Lead Ad
2. Заповнити форму РЕАЛЬНИМИ даними
3. Натиснути Submit
4. Натиснути "Перейти на платформу"

### Крок 6: Спостерігати за процесом

**Що повинно статися**:

1. **Webhook прилетів** (перевірити логи):
```bash
docker-compose logs -f backend | grep "FB Webhook"
# Повинно з'явитися:
# 📩 FB Webhook received: lead_id=...
```

2. **Лід оброблено** (автоматично):
```bash
# В логах:
# 🔍 Processing lead...
# 📞 Phone: +380671234567 → Country: UA
# 🍎 OS detected: iOS (or Android)
# ✅ Lead stored in Redis: lead:1:iOS:UA
```

3. **White Page відкрилась** в FB WebView

4. **Через 15 секунд** форма заповнилася

5. **Запит пішов до CRM**:
```bash
# В логах:
# 🔄 Submitting lead to CRM...
# 📥 CRM Response: status=1, autologin=1
```

6. **Автологін спрацював**:
```bash
# В логах:
# 🔗 Autologin URL received
# 🚀 Redirecting donor to broker cabinet
```

7. **Telegram повідомлення**:
   - В групі `-5241533205` прийшло:
   - ✅ **Success**: Lead submitted, autologin executed

8. **Браузер автоматично перенаправився** в ЛК брокера

### Крок 7: Перевірити в CRM брокера

1. Зайти в CRM: https://traffic-karat.online
2. Login: `xkillertest` / Password: `cSGSQcwDF1181KOy`
3. Знайти свій лід
4. **КРИТИЧНА ПЕРЕВІРКА**:
   - Sending IP = ВАШ мобільний IP (НЕ 81.90.30.84!)
   - User Agent = мобільний UA
   - Fingerprint IP = той самий IP
   - Device = iOS/Android (правильно)

### ✅ УСПІХ Live Test якщо:
- [x] Лід з'явився в CRM
- [x] IP в CRM = ваш мобільний IP
- [x] Autologin спрацював (відкрився ЛК)
- [x] Telegram повідомлення отримано
- [x] В CRM немає ознак фроду

---

## 🔴 ТЕСТ 4: DUPLICATE TEST (Перевірка дублів)

### Крок 1: Спробувати відправити той самий лід ще раз

1. Створити в Redis ТОЧНО ТАКИЙ САМИЙ лід
2. Відкрити White Page
3. Почекати відправки

### Очікуваний результат:

**В логах**:
```
❌ CRM Response: status=0, errors=2
🔴 Lead rejected: DUPLICATE
```

**В Telegram**:
```
❌ Error: Lead rejected - duplicate (ID: ...)
```

**В Redis**:
Лід має бути видалений з черги (не висить вічно)

### ✅ УСПІХ Duplicate Test якщо:
- [x] CRM повернула error=2
- [x] Telegram повідомлення про дублікат
- [x] Лід видалено з Redis
- [x] НЕМАЄ спроб повторної відправки

---

## 🎯 ФІНАЛЬНИЙ ЧЕКЛИСТ ДЛЯ ЗДАЧІ

Перед здачею замовнику переконайся що ВСЕ працює:

### Backend:
- [ ] Docker containers всі "Up"
- [ ] Facebook webhook приймає ліди
- [ ] Meta Graph API працює (визначає OS)
- [ ] Phone parser працює (визначає країну)
- [ ] Redis queue працює
- [ ] CRM Proxy відправляє з правильним IP

### Frontend:
- [ ] JS Loader завантажується
- [ ] Визначає FB WebView
- [ ] Блокує десктоп браузери
- [ ] Typing simulation працює
- [ ] Touch events працюють
- [ ] sendBeacon працює (ghost send)

### Security:
- [ ] IP Persistence: донор IP = CRM IP
- [ ] User-Agent прокидається
- [ ] sec-ch-ua headers передаються
- [ ] Referer mask працює (null або funnel name)
- [ ] Немає витоку домену системи

### Telegram:
- [ ] Success notifications працюють
- [ ] Error notifications працюють
- [ ] Duplicate notifications працюють
- [ ] Autologin confirmations працюють

### CRM Integration:
- [ ] Ліди приймаються
- [ ] Autologin URL парситься
- [ ] Redirect працює
- [ ] Postback відправляється (якщо налаштовано)

---

## 📹 ЗРОБИ ВІДЕО ТЕСТУ

**ДЛЯ ЗАМОВНИКА** запиши screen recording:

1. **Mock Test**: Показати як форма заповнюється сама
2. **Lab Test**: Показати webhook.site з правильним IP
3. **Live Test**: Показати весь процес від FB форми до autologin

**Як записати**:
- iOS: Штатний запис екрану
- Android: AZ Screen Recorder
- PC: OBS Studio або Windows Game Bar

**Що показати**:
- [x] Заповнення форми в Facebook
- [x] Перехід на White Page
- [x] Автоматичне заповнення (з typing animation!)
- [x] Редірект на ЛК брокера
- [x] Telegram повідомлення
- [x] Запис в CRM з правильним IP

---

## 🆘 ЯКщо ЩОСь НЕ ПРАЦЮЄ

### Проблема: Форма не заповнюється

**Діагностика**:
```bash
# 1. Перевірити чи є лід в Redis:
docker exec -it lead_injector_redis redis-cli -a SecureRedisPass123!
KEYS lead:*
LRANGE lead:1:iOS:UA 0 -1

# 2. Перевірити логи:
docker-compose logs backend | grep "Lead requested"

# 3. Перевірити консоль браузера (F12)
```

**Можливі причини**:
- Немає ліда в Redis для потрібного GEO/OS
- JS не завантажився (перевірити Network tab)
- Неправильний User Agent (не FB WebView)
- Селектори форми не підходять

### Проблема: IP в CRM = 81.90.30.84 (IP сервера)

**Це КРИТИЧНА помилка!**

**Діагностика**:
```bash
# Перевірити CRM Proxy код:
cat backend/app/services/crm_proxy.py | grep "X-Forwarded-For"

# Повинно бути:
# headers["X-Forwarded-For"] = donor_ip
# headers["X-Real-IP"] = donor_ip
```

**Рішення**:
Перевірити що в `/api/v1/submit-lead` endpoint правильно передається `donor.ip`

### Проблема: Duplicate не детектиться

**Діагностика**:
```bash
# Перевірити відповідь CRM:
docker-compose logs backend | grep "CRM Response"

# Шукати: errors=2
```

**Рішення**:
В `crm_proxy.py` перевірити парсинг:
```python
is_duplicate = (errors == 2)
```

---

## 📊 МЕТРИКИ УСПІХУ

**Для замовника система УСПІШНА якщо**:

| Метрика | Цільове значення |
|---------|------------------|
| Mock Test | 100% pass |
| Lab Test (IP Match) | 100% match |
| Live Test (Acceptance Rate) | >90% |
| Duplicate Detection | 100% |
| Autologin Redirect | >95% |
| Telegram Notifications | 100% |
| JS Load Time | <3 seconds |
| Form Fill Time | 15-25 seconds |

---

**ГОТОВО ДО ЗДАЧІ** якщо всі тести пройшли! 🎉

Далі дивись [HANDOVER.md](HANDOVER.md) для процесу здачі замовнику.