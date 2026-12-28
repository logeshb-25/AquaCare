# AquaCare — Water Purifier Service Management System

A Flask full-stack project with separate customer and service-provider dashboards, purifier catalogue, service booking, internal messaging, booking status management, and an automatic 90-day maintenance cycle.

## Features

### Customer
- Register and sign in securely.
- Add one or more water purifiers.
- Book a service with problem type, description, date, and preferred time slot.
- View booking status and provider notes/costs (provider-entered cost is stored).
- Send messages to the service provider.
- See days remaining until the next general service.

### Service provider
- Separate role-protected dashboard.
- Today's service count and schedule.
- Pending and completed booking indicators.
- Accept, start, complete, or cancel bookings.
- Add an estimated service cost and provider note.
- View customer messages and mark messages as read.
- Add catalogue products and indicative prices.

### 90-day maintenance logic
- A cycle starts only when a provider changes a booking to `completed`.
- The completion timestamp is stored in `completed_at`.
- The next due date is calculated as completion date + 90 days.
- The remaining days are calculated at page request time; no daily cron job is needed.
- Completing a later service starts a new 90-day cycle.
- The app intentionally does not start the countdown when a customer merely books or when a provider accepts a booking.

## Tech stack
- Python 3.11+
- Flask
- Flask-SQLAlchemy
- Flask-Login
- Flask-WTF / CSRF protection
- SQLite for local development; PostgreSQL recommended for production
- Gunicorn for deployment

## Run locally

```bash
# 1. Create and activate a virtual environment
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set environment variables
# Windows PowerShell:
$env:SECRET_KEY = "replace-with-a-long-random-secret"
$env:PROVIDER_SETUP_KEY = "one-time-provider-setup-key"

# macOS / Linux:
export SECRET_KEY="replace-with-a-long-random-secret"
export PROVIDER_SETUP_KEY="one-time-provider-setup-key"

# 4. Start
python run.py
```

Open http://127.0.0.1:5000

## Create the first provider account
1. Set `PROVIDER_SETUP_KEY` in your environment.
2. Visit `/setup-provider`.
3. Enter provider details and the exact setup key.
4. After the first provider account is created, `/setup-provider` returns 404.
5. Sign in at `/login`.

Customer accounts are created at `/register`. Do not expose the provider setup key or use the development secret in production.

## Important project notes / next improvements
- This is a learning-project starter, not a certified production service platform.
- Booking slot capacity is currently a simple maximum of three active bookings per date/time slot across the service business. A production system should assign technicians and enforce capacity per technician using a database transaction/unique scheduling strategy.
- Provider messages are routed to the first provider account. For multiple providers, add a provider assignment / conversation model.
- Add email/SMS/WhatsApp notifications through a verified provider before production.
- Add pagination, audit logs, password reset, rate limiting, account verification, automated tests, and backups before handling real customer data.
- Product imagery is represented by a clean abstract visual treatment; replace with licensed product photos if desired.
- The product rates seeded in the database are illustrative demo prices. Update them to your real catalogue and pricing.
- Service costs are estimates entered by the provider; payment collection is not implemented.

## GitHub

```bash
git init
git add .
git commit -m "Build AquaCare water purifier service management system"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/aquacare-water-service.git
git push -u origin main
```

Create an empty GitHub repository first. Never commit `.env`, secrets, database files containing customer data, or production credentials.

## Deploy to Render

1. Push the project to GitHub.
2. In Render, create a new **Web Service** and connect the repository.
3. Set:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn run:app`
4. Add environment variables:
   - `SECRET_KEY`: a long random secret
   - `DATABASE_URL`: your managed PostgreSQL connection string
   - `PROVIDER_SETUP_KEY`: a one-time secret used to create the first provider
5. Create/attach a persistent managed PostgreSQL database and use its internal connection string as `DATABASE_URL`.
6. Deploy. Visit `/setup-provider` once to create the provider, then remove `PROVIDER_SETUP_KEY` from the service environment after setup.
7. Test customer registration, provider login, booking, provider status update, messages, and the 90-day countdown.

### Production database migration
This starter calls `db.create_all()` on startup, which creates missing tables but does not migrate existing schemas. If you change models after launch, add Flask-Migrate/Alembic migrations rather than relying on `create_all()`.

## Suggested demo flow
1. Create provider at `/setup-provider`.
2. Register a customer in a second browser/incognito session.
3. Add a purifier.
4. Book a future service.
5. Sign in as provider and accept it.
6. Mark it completed.
7. Return to customer dashboard: a 90-day maintenance cycle appears.
8. Send a customer message and review it in provider inbox.
