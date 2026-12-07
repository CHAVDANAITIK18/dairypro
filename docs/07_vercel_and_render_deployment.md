# 07 – Deploying DairyPro on Vercel (Frontend) & Render (Backend + PostgreSQL)

## 1. Backend + PostgreSQL on Render (`render.yaml`)

1. Push your GitHub repository (`CHAVDANAITIK18/dairypro`) — `render.yaml` is already at the repo root.
2. Open [dashboard.render.com](https://dashboard.render.com) → **New +** → **Blueprint** → select your `dairypro` repo.
3. Render automatically provisions:
   - **`dairypro-db`** (Managed PostgreSQL)
   - **`dairypro-api`** (Python FastAPI service running `alembic upgrade head && uvicorn app.main:app`)
4. Update `CORS_ORIGINS` in Render Environment Variables to your Vercel frontend URL (e.g. `https://dairypro.vercel.app`).
5. *(Optional)* Add `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_MAPS_API_KEY`, `SMS_PROVIDER` / `SMS_API_KEY` in Render Environment Variables.
6. Verify live API health at `https://<your-render-service>.onrender.com/api/v1/health`.

---

## 2. Frontend PWA on Vercel (`frontend/vercel.json`)

1. Open [vercel.com/new](https://vercel.com/new) and import your `dairypro` GitHub repository.
2. Set **Root Directory** to **`frontend`**.
3. Framework Preset: **Vite** (`npm run build`, output `dist`). `frontend/vercel.json` automatically configures SPA routing for `/login`, `/animals`, `/card/:qrToken`, etc.
4. Add Environment Variables on Vercel:
   - `VITE_API_BASE_URL` = `https://<your-render-service>.onrender.com/api/v1`
   - *(Optional)* `VITE_GOOGLE_CLIENT_ID` = `<your-google-oauth-web-client-id>`
5. Click **Deploy**.
6. After deploy, add your Vercel URL to `CORS_ORIGINS` on Render and to **Authorized JavaScript origins** in Google Cloud Console (if using Google Sign-In).
