# Finance Tracker

A personal spending + investing tracker. Flask + Postgres (Supabase) backend, React (Vite) PWA frontend.

## 1. Set up your database (Supabase)

1. Go to https://supabase.com and create a free account/project.
2. In your project, go to **Project Settings → Database → Connection string** and copy the
   **URI** (it looks like `postgresql://postgres:[password]@db.xxxxx.supabase.co:5432/postgres`).
   Use the pooled "Transaction" connection string if offered — it's better suited to a
   web app that opens/closes connections per request.
3. That's it — the app creates its own tables automatically the first time it runs
   (see `init_db()` in `app.py`), and applies every file in `backend/migrations/` on
   startup. Those files are idempotent, so you can also paste them into the Supabase
   SQL editor yourself.

## 2. Run the backend locally

```bash
cd backend
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
export DATABASE_URL="your Supabase connection string"   # Windows: set DATABASE_URL=...
export COOKIE_SECURE=0        # local dev runs over plain http; never set this on Render
python app.py
```

This starts the Flask API on `http://0.0.0.0:5000`.

Optional: for live stock prices, get a free key from https://www.alphavantage.co/support/#api-key
and set `ALPHAVANTAGE_API_KEY` the same way. Crypto prices (via CoinGecko) work with no key
needed — use CoinGecko's *id* as the symbol, e.g. `bitcoin`, not the ticker `BTC`.

Optional: `APP_TIMEZONE` (default `Europe/Skopje`) decides what "today" means for bill
due dates and overdue checks.

### Running the backend tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest                                   # pure-logic tests only
TEST_DATABASE_URL="postgresql://postgres@localhost:5432/finance_test" pytest   # + API tests
```

API tests **truncate tables**, so `TEST_DATABASE_URL` must be a throwaway local database,
never Supabase.

## 3. Run the frontend locally

```bash
cd frontend
npm install
npm run dev
```

Starts Vite on `http://0.0.0.0:5173` and proxies `/api` to the Flask API on port 5000
(override with `API_PROXY_TARGET`). To use it from your phone on the same WiFi, open
`http://<your-computer's-local-IP>:5173` in Safari, then Share → Add to Home Screen.

## 4. Deploy to Render

The repo includes `render.yaml`, so the easiest path is:

1. Push this project to a GitHub repo.
2. On Render, click **New → Blueprint**, connect the repo, and Render will read
   `render.yaml` and set up both services (`finance-tracker-api` and
   `finance-tracker-frontend`) automatically.
3. In the Render dashboard, open `finance-tracker-api → Environment` and set:
   - `DATABASE_URL` → your Supabase connection string
   - `ALPHAVANTAGE_API_KEY` → your key (optional, for stock prices)
4. Once the backend deploys, note its URL (e.g. `https://finance-tracker-api.onrender.com`).
   If it doesn't match the `destination` of the `/api/*` rewrite in `render.yaml`, update it
   and redeploy the frontend. The frontend calls `/api` on its own address and Render
   forwards it to the backend, which keeps the login cookie first-party (Safari blocks
   third-party cookies).
5. Open the frontend's Render URL on your iPhone in Safari → Share → **Add to Home Screen**.

No local computer needs to stay on — everything runs on Render + Supabase.

### If you'd rather set services up manually instead of via Blueprint
- **Backend**: New → Web Service → Runtime: Python → root dir `backend` →
  build command `pip install -r requirements.txt` → start command `gunicorn app:app`.
- **Frontend**: New → Static Site → root dir `frontend` →
  build command `npm install && npm run build` → publish directory `dist` →
  under **Redirects/Rewrites** add a *Rewrite* from `/api/*` to `https://<your-backend-url>/api/*`.

## Bill reminder notifications (optional)

Push notifications for bills that are due soon or overdue. One-time setup:

1. Generate a key: `cd backend && python push.py` and set the output as `VAPID_PRIVATE_KEY`
   on the API service in Render.
2. Pick a random secret (e.g. `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`)
   and set it both as `PUSH_CRON_SECRET` on the API service in Render and as a repository
   secret `PUSH_CRON_SECRET` on GitHub (Settings → Secrets and variables → Actions).
3. On your phone, open the app from the Home Screen (required on iPhone, iOS 16.4+), go to
   Bills → "Reminders on this device" → Turn on reminders, then "Send a test".

`.github/workflows/bill-reminders.yml` runs once a day (around 7–8am Skopje time) and the API
sends each device one notification listing bills that need attention: a one-time heads-up when
a bill is 7 days from due (the per-bill "Remind me" setting, default 7), again on the due date,
and daily while overdue — names and due dates only, never amounts. You can also run it from the repo's Actions tab ("Run workflow").

## Notes

- Render's **free web services spin down after ~15 min without requests** and take up to a
  minute to wake, so the first visit after a quiet spell is slow. This app is fine with that and
  isn't kept awake. If you ever want it always-on, point a free pinger (cron-job.org or
  UptimeRobot, not GitHub Actions, whose schedules run late) at `/api/health` every 10 minutes;
  it's public and returns only `{"ok": true}`. Mind Render's 750 free instance-hours per
  workspace per month: one always-on service uses ~744, so two can't both stay awake.
- The daily bill-reminder workflow queries the database every morning, which keeps Supabase's
  free project from pausing. GitHub disables scheduled workflows after 60 days without repo
  activity; re-enable it under Actions → Bill reminders if you get that email.
- Supabase's free tier project pauses after 1 week of inactivity too — opening the app
  occasionally keeps both sides awake, or you can manually unpause it in the Supabase
  dashboard if it happens.
- The frontend always calls `/api` on its own origin (Vite proxy locally, Render rewrite in
  production). Signing in sets an HttpOnly, SameSite=Strict cookie; the page never sees the
  token. Five wrong passwords for a username lock that username out for 15 minutes.

