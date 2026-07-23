# Deploy (Railway) — one-time

1. Create the public repo and push (from this folder):
   git init && git add . && git commit -m "Panjika engine (AGPL) — calibrated"
   gh repo create vastu-panchang-engine --public --source=. --push

2. Railway → New Project → Deploy from GitHub → pick `vastu-panchang-engine`.
   - Railway auto-detects Python + Procfile. No extra config needed.
   - After deploy, copy the service URL (e.g. https://vastu-panchang-engine-production.up.railway.app).

3. Health check: open  <url>/health   → {"ok": true}
   Sample:  <url>/panchang?year=2026&month=7&day=16&lat=22.5726&lon=88.3639&tz=5.5&reckoning=surya_siddhanta

4. Give that URL back to wire the main app (it becomes PANCHANG_ENGINE_URL).
