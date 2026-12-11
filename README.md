# Cureeya Insight

A Flask + SQLite administrative dashboard prototype for research publication tracking and financial collections. **All seeded data is synthetic.**

## Features
- Dashboard KPI cards and Chart.js monthly/status charts
- Keyboard-driven workspace search for authors and manuscripts (Ctrl/Cmd+K)
- Author directory with create/edit/delete (linked records are protected from deletion)
- Publication create, search/filter and status update/delete
- Author-wise agreed fees, payments and outstanding balances
- Payment recording with server-side validation against outstanding amount
- CSV payment export
- Activity log
- CSRF protection via Flask-WTF

## Setup (Windows)
```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -c "from app import app; from models import db; app.app_context().push(); db.create_all()"
python seed.py
python app.py
```
Open http://127.0.0.1:5000

If you want to seed via Flask CLI:
```bat
flask --app app seed
```

## Demo financial totals
- Confirmed sales: ₹2,00,000
- Payments: ₹1,36,000
- Outstanding: ₹64,000
- Collection rate: 68%

Sales are based on agreed fees and sale dates. Collections are based on actual Payment rows and payment dates. The dashboard distinguishes the two.

## Rate formulas
- Acceptance = accepted / (accepted + rejected) × 100
- Rejection = rejected / (accepted + rejected) × 100
- Review rate = under-review / all tracked manuscripts × 100
- Collection rate = payment sum / agreed-fee sum × 100

## Important prototype notes
- This is a local assessment demo, not production-ready.
- Change `SECRET_KEY` through an environment variable before deployment.
- For production, add authentication/authorization, migrations, PostgreSQL, audit retention, rate limiting, backups and secure deployment settings.
- Chart.js and Google Fonts load from CDNs.
