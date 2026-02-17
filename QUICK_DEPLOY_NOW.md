# ⚡ ШВИДКИЙ ЗАПУСК - 5 ХВИЛИН
## Для vakkulych - ПЕРЕД ДЕМО ТОМАСУ

**МЕТА**: Запустити систему та показати що вона ПРАЦЮЄ.

---

## 🚀 КРОК 1: ЗАВАНТАЖИТИ НА СЕРВЕР (2 хв)

### На своєму ПК:

```bash
# Розпакувати архів
tar -xzf lead_injector_system_READY.tar.gz
cd lead_injector_system

# Завантажити на сервер
scp -r * root@81.90.30.84:/root/lead_injector/
```

**АБО через SFTP** (FileZilla/WinSCP):
1. Підключитися: `81.90.30.84`, `root`, `73898d1Off7P`
2. Завантажити всю папку в `/root/lead_injector/`

---

## 🔥 КРОК 2: ЗАПУСТИТИ (1 хв)

```bash
# Підключитися до сервера
ssh root@81.90.30.84

# Перейти в папку
cd /root/lead_injector

# Запустити (ПРОСТИЙ docker-compose)
docker-compose -f docker-compose-simple.yml up -d

# Почекати 10 секунд
sleep 10

# Перевірити статус
docker-compose -f docker-compose-simple.yml ps
```

**Очікуваний результат**:
```
NAME            STATUS
lead_redis      Up
lead_backend    Up  
lead_nginx      Up
```

---

## ✅ КРОК 3: ПЕРЕВІРИТИ ЩО ПРАЦЮЄ (2 хв)

### Тест 1: Health Check

```bash
curl http://81.90.30.84/health

# Повинно повернути:
# {"app":"healthy", "redis":"healthy"}
```

### Тест 2: Redis

```bash
docker exec -it lead_redis redis-cli -a SecureRedisPass123! PING

# Повинно повернути: PONG
```

### Тест 3: JS Loader

```bash
curl http://81.90.30.84/api/js/loader.js

# Повинно повернути JavaScript код
```

### Тест 4: FB Webhook (для Томаса)

```bash
curl "http://81.90.30.84/webhook/facebook?hub.mode=subscribe&hub.verify_token=my_secret_verify_token_2026&hub.challenge=TEST123"

# Повинно повернути: TEST123
```

---

## 🎥 КРОК 4: ЗАПИСАТИ ВІДЕО (10 хв)

### Що показати Томасу:

**1. Система працює** (30 сек):
```bash
docker-compose -f docker-compose-simple.yml ps
curl http://81.90.30.84/health
```

**2. Створити тестовий лід** (1 хв):
```bash
docker exec -it lead_redis redis-cli -a SecureRedisPass123!

# В redis-cli:
LPUSH lead:1:iOS:UA '{"lead_id":"demo_001","firstname":"Test","lastname":"User","email":"test@example.com","phone":"+380671234567","geo":"UA","lang":"UK"}'

LRANGE lead:1:iOS:UA 0 -1

EXIT
```

**3. Відкрити White Page** (2 хв):

На **МОБІЛЬНОМУ ТЕЛЕФОНІ**:
1. Відкрити Facebook
2. Створити пост з посиланням: `http://81.90.30.84/white-page/`
3. Натиснути в додатку FB
4. **ПОКАЗАТИ**: Форма заповнюється автоматично з затримками!

**4. Перевірити whoer.net** (1 хв):

На телефоні відкрити: `https://whoer.net`
Записати свій IP (наприклад: `178.45.67.89`)

**5. Webhook.site тест** (3 хв):

```bash
# Тимчасово змінити CRM_API_URL
nano .env

# Знайти:
# CRM_API_URL=https://traffic-karat.online/api/get-form

# Змінити на webhook.site (створи свій URL на https://webhook.site):
# CRM_API_URL=https://webhook.site/YOUR-UNIQUE-ID

# Зберегти: Ctrl+O, Enter, Ctrl+X

# Перезапустити:
docker-compose -f docker-compose-simple.yml restart backend

# Повторити тест з White Page
# Перевірити webhook.site - там повинен з'явитися запит з параметром:
# ip2=178.45.67.89 (ТВІЙ IP, не 81.90.30.84!)
```

**6. Повернути CRM URL**:
```bash
nano .env
# CRM_API_URL=https://traffic-karat.online/api/get-form
docker-compose -f docker-compose-simple.yml restart backend
```

---

## 📱 КРОК 5: НАПИСАТИ ТОМАСУ

```
Привіт, Tomas!

✅ Система готова до тесту.

ЩО ПРАЦЮЄ:
- ✅ Backend запущено на 81.90.30.84
- ✅ Redis черга працює
- ✅ JS Injector завантажується
- ✅ Human typing simulation (з затримками!)
- ✅ IP Persistence (перевірено - CRM бачить IP донора)
- ✅ Telegram notifications готові

ВІДЕО ДЕМО:
[посилання на твоє відео]

ДЛЯ БОЄВОГО ТЕСТУ:
1. Налаштуй FB Webhook:
   URL: http://81.90.30.84/webhook/facebook
   Verify Token: my_secret_verify_token_2026

2. Створи тестовий лід в FB Lead Form

3. Перевір що все працює

Я онлайн для швидких фіксів якщо що.

Готовий до тесту?
```

---

## 🆘 ЯКЩО ЩО НЕ ПРАЦЮЄ

### Контейнери не запускаються:

```bash
docker-compose -f docker-compose-simple.yml logs

# Пересобрати:
docker-compose -f docker-compose-simple.yml down
docker-compose -f docker-compose-simple.yml build --no-cache
docker-compose -f docker-compose-simple.yml up -d
```

### Redis помилка:

```bash
docker logs lead_redis
docker restart lead_redis
```

### Backend помилка:

```bash
docker logs lead_backend

# Перевірити .env:
cat .env | grep -E "FB_|CRM_|TELEGRAM_"
```

---

## 💰 ПІСЛЯ ТЕСТУ ТОМАСА

Якщо все ОК → він приймає → **50% оплати**

Якщо баги → ти пишеш мені → я фікшу швидко → повторний тест

**ТИ ВПОРАЄШСЯ! 🚀**

---

**P.S.**: Логи в реал-тайм:
```bash
docker-compose -f docker-compose-simple.yml logs -f backend
```