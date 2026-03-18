# Telegram Quiz Bot

Ko'p tilli (O'zbek, Rus, Ingliz) Telegram Quiz Bot. Foydalanuvchilar test yechishlari, o'z testlarini yaratishlari va reytingni ko'rishlari mumkin.

## O'rnatish (Installation)

1. Repozitoriyni klonlang:
```bash
git clone <repo-url>
cd Quiz
```

2. Virtual muhit yarating va faollashtiring:
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

3. Kerakli kutubxonalarni o'rnating:
```bash
pip install -r requirements.txt
```

4. `.env.example` faylidan nusxa olib `.env` faylini yarating va bot tokenini kiriting:
```bash
cp .env.example .env
```
`.env` faylining ichiga tokeningizni yozing:
```env
BOT_TOKEN=sizning_bot_tokeningiz_shu_yerda
```

5. Botni ishga tushiring:
```bash
python main.py
```

## Funksiyalar
* Ko'p tilli interfeys
* Tayyor testlarni yechish
* Foydalanuvchilar o'z testlarini yaratishi
* Reyting tizimi
