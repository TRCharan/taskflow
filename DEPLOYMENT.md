# Deploying TaskFlow

TaskFlow is deploy-ready: it includes a `Procfile`, `runtime.txt`, and a `config.py` that automatically switches between SQLite (local) and PostgreSQL (production) based on the `DATABASE_URL` environment variable.

---

## Option A — Railway

### Using the Railway CLI

```bash
# 1. Install CLI (one-time)
npm install -g @railway/cli

# 2. Login
railway login

# 3. From inside the taskflow/ folder
railway init

# 4. Add a PostgreSQL database
railway add --database postgresql
# Railway automatically injects DATABASE_URL into your service — no copying needed

# 5. Set required environment variables
railway variables set SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
railway variables set JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
railway variables set FLASK_ENV=production

# 6. Deploy
railway up

# 7. Initialize the database on the deployed instance
railway run flask init-db
railway run flask seed-db

# 8. Get your live URL
railway domain
```

### Using the Railway Dashboard (no CLI)

1. Push your code to GitHub first:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/TRCharan/taskflow.git
   git push -u origin main
   ```
2. Go to [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo** → select `taskflow`.
3. Click **+ New** → **Database** → **Add PostgreSQL**.
4. Click your web service → **Variables** tab → add:
   ```
   SECRET_KEY=<paste a generated secret>
   JWT_SECRET_KEY=<paste another generated secret>
   FLASK_ENV=production
   ```
5. Railway reads the `Procfile` automatically and runs `gunicorn run:app`.
6. Once the build finishes, open the service → **Settings** → **Generate Domain**.
7. Open the **Deployments** tab → click the latest deployment → **View Logs** to confirm it's running.
8. Initialize the database: open the service → **⋮** menu → connect via CLI as above, or use the web **Shell** if your plan includes it.

---

## Option B — Render

### Using the Render Dashboard

1. Push your code to GitHub (see step 1 above if not done already).
2. Go to [render.com](https://render.com) → **New +** → **Web Service** → connect your `taskflow` repo.
3. Configure:
   | Field | Value |
   |---|---|
   | **Name** | `taskflow` |
   | **Region** | closest to you |
   | **Branch** | `main` |
   | **Build Command** | `pip install -r requirements.txt` |
   | **Start Command** | `gunicorn run:app` |
   | **Instance Type** | Free |
4. Click **Advanced** → add environment variables:
   ```
   SECRET_KEY=<generated secret>
   JWT_SECRET_KEY=<generated secret>
   FLASK_ENV=production
   PYTHON_VERSION=3.11.9
   ```
5. Click **Create Web Service** — Render builds and deploys automatically.
6. Separately, create the database: **New +** → **PostgreSQL** → Free tier → **Create Database**.
7. Once provisioned, copy the **Internal Database URL** from the database's page.
8. Go back to your web service → **Environment** → add:
   ```
   DATABASE_URL=<paste the Internal Database URL>
   ```
9. This triggers a redeploy. Once live, open your web service → **Shell** tab and run:
   ```bash
   flask init-db
   flask seed-db
   ```
10. Visit the `.onrender.com` URL shown at the top of the service page.

### Using `render.yaml` (Infrastructure as Code, optional)

Create this file in the repo root if you prefer one-click reproducible deploys:

```yaml
services:
  - type: web
    name: taskflow
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn run:app
    envVars:
      - key: SECRET_KEY
        generateValue: true
      - key: JWT_SECRET_KEY
        generateValue: true
      - key: FLASK_ENV
        value: production
      - key: DATABASE_URL
        fromDatabase:
          name: taskflow-db
          property: connectionString

databases:
  - name: taskflow-db
    plan: free
```
Push this file, then on Render: **New +** → **Blueprint** → connect repo → Render reads `render.yaml` and provisions everything automatically.

---

## Post-Deployment Checklist

- [ ] Visit the live URL — should redirect to `/login`
- [ ] Register a new account, confirm it logs in
- [ ] Run through [`TESTING.md`](./TESTING.md) against the live URL instead of `localhost`
- [ ] Test the API: `curl -X POST https://<your-app-url>/api/v1/auth/token -H "Content-Type: application/json" -d '{"email":"...","password":"..."}'`
- [ ] Add the live URL to your resume/portfolio/GitHub README

## Common Issues

| Symptom | Cause | Fix |
|---|---|---|
| `relation "users" does not exist` | DB tables never created | Run `flask init-db` once on the deployed instance |
| App crashes on boot, logs show `psycopg2` error | Missing PostgreSQL system libs (rare on Railway/Render, common on raw VPS) | Ensure `psycopg2-binary` (not `psycopg2`) is in `requirements.txt` |
| 500 error, logs show `KeyError: SECRET_KEY` | Env var not set | Double-check the **Variables**/**Environment** tab on your platform |
| First request takes 20–30s | Free tier "cold start" after inactivity | Normal behavior — mention this if a recruiter is testing the link |
