# ⚡ ШВИДКИЙ СТАРТ
## Для vakkulych - Перед здачею замовнику

**МЕТА**: Запустити та протестувати систему за 15 хвилин.

---

## 🚀 КРОК 1: ПІДКЛЮЧЕННЯ ДО СЕРВЕРА (1 хв)

```bash
ssh root@81.90.30.84
# Пароль: 73898d1Off7P

cd /root/lead_injector_system
```

---

## 🐳 КРОК 2: ЗАПУСК СИСТЕМИ (2 хв)

```bash
# Якщо вперше запускаєш:
docker-compose up -d

# Якщо вже працює - перезапустити:
docker-compose restart

# Перевірити статус:
docker-compose ps

# Повинно бути 4 контейнери "Up":
# lead_injector_backend
# lead_injector_db
# lead_injector_redis  
# lead_injector_nginx
```

---

## ✅ КРОК 3: HEALTH CHECK (1 хв)

```bash
# Перевірити що API працює:
curl http://81.90.30.84/api/health

# Очікуваний результат:
# {"status":"healthy"}
```

---

## 🧪 КРОК 4: ШВИДКИЙ MOCK TEST (5 хв)

### 4.1. Створити тестовий лід

```bash
# Підключитися до Redis:
docker exec -it lead_injector_redis redis-cli -a SecureRedisPass123!

# Створити лід для iOS Швейцарії:
LPUSH lead:1:iOS:CH '{"lead_id":"quick_test","firstname":"Test","lastname":"User","email":"test@test.com","phone":"+41791234567","geo":"CH","lang":"EN","os":"iOS"}'

# Перевірити:
LRANGE lead:1:iOS:CH 0 -1

# Вийти:
EXIT
```

### 4.2. Відкрити White Page на мобільному

**На телефоні**:
1. Відкрити Facebook
2. Створити пост з посиланням: `http://81.90.30.84/white-page/`
3. Натиснути на посилання В ДОДАТКУ Facebook
4. Почекати 15 секунд

**Результат**: Форма заповниться автоматично!

---

## 🔬 КРОК 5: IP PERSISTENCE TEST (5 хв)

### 5.1. Створити webhook.site

1. Відкрити: https://webhook.site
2. Скопіювати URL (наприклад: `https://webhook.site/abc123`)

### 5.2. Тимчасово змінити CRM URL

```bash
nano .env

# Знайти:
# CRM_API_URL=https://traffic-karat.online/api/get-form

# Змінити на свій webhook.site URL:
# CRM_API_URL=https://webhook.site/abc123

# Зберегти: Ctrl+O, Enter, Ctrl+X

# Перезапустити:
docker-compose restart backend
```

### 5.3. Дізнатися свій IP

На телефоні відкрити: https://whoer.net  
Записати IP (наприклад: 178.45.67.89)

### 5.4. Створити лід для свого GEO

```bash
# Для України (якщо IP Український):
docker exec -it lead_injector_redis redis-cli -a SecureRedisPass123!

LPUSH lead:1:iOS:UA '{"lead_id":"ip_test","firstname":"IP","lastname":"Test","email":"ip@test.com","phone":"+380671234567","geo":"UA","lang":"UK","os":"iOS"}'

EXIT
```

### 5.5. Відкрити White Page та перевірити

1. Відкрити `http://81.90.30.84/white-page/` з Facebook на телефоні
2. Почекати 15 сек
3. Зайти на webhook.site на ПК
4. **КРИТИЧНА ПЕРЕВІРКА**:

```
ip2=178.45.67.89  <-- Це МАЄ БУТИ ВАШ IP!
(НЕ 81.90.30.84)
```

### 5.6. Повернути правильний CRM URL

```bash
nano .env

# Повернути:
# CRM_API_URL=https://traffic-karat.online/api/get-form

# Зберегти та перезапустити:
docker-compose restart backend
```

---

## ✅ ЯКЩО ВСЕ ПРАЦЮЄ - ГОТОВО ДО ЗДАЧІ!

### Перевір фінальний чеклист:

- [ ] `docker-compose ps` - всі "Up"
- [ ] `curl http://81.90.30.84/api/health` - "healthy"
- [ ] Mock Test - форма заповнилась автоматично
- [ ] IP Test - webhook.site показав ТВІЙ IP (не сервера)
- [ ] Логи чисті (немає помилок)

### Якщо все ✅ - дивись:

📄 **HANDOVER.md** - як передати проект замовнику  
🧪 **TESTING_FULL.md** - повне тестування  
🚀 **DEPLOY.md** - якщо потрібно передеплоїти

---

## 🆘 ЩО РОБИТИ ЯКЩО ЩОСЬ НЕ ПРАЦЮЄ

### Контейнери не запускаються

```bash
# Подивитися логи:
docker-compose logs

# Пересобрати:
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Форма не заповнюється

```bash
# Перевірити логи:
docker-compose logs backend | grep "Lead requested"

# Перевірити чи є лід:
docker exec -it lead_injector_redis redis-cli -a SecureRedisPass123!
KEYS lead:*
```

### IP неправильний в webhook.site

```bash
# Перевірити CRM Proxy код:
cat backend/app/services/crm_proxy.py | grep "X-Forwarded-For"

# Повинно бути:
# headers["X-Forwarded-For"] = donor_ip
```

### Telegram не працює

```bash
# Перевірити вручну:
curl "https://api.telegram.org/bot8578200238:AAGWSCDVc7riudfU1fA2Q2qiJ3_5LHwT-gA/sendMessage?chat_id=-5241533205&text=Test"
```

---

## 📞 ГОТОВИЙ ДО ЗДАЧІ?

1. ✅ Все працює
2. ✅ Пройшов Mock Test
3. ✅ Пройшов IP Test
4. ✅ Записав відео
5. ✅ Прочитав HANDOVER.md

**Напиши Tomas в Telegram та призначте час для демонстрації!**

---

**УДАЧІ! 🚀**