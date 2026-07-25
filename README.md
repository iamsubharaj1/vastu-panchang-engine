# vastu-panchang-engine

Isolated panchang compute service for vastu.one. **Public / AGPL-3.0 by design.**

- **Method:** Drik Ganita (observational) via Swiss Ephemeris.
- **Ayanamsa:** Lahiri (Chitrapaksha) — Rashtriya Panchang standard.
- **Boundary:** main app calls this over HTTP only. No business logic here → AGPL stays contained to this repo.

## Run
```bash
pip install -r requirements.txt
python -m engine.panchang          # prints sample (Kolkata, 05 Feb 2023)
uvicorn engine.api:app --port 8088 # HTTP: GET /panchang?year=2023&month=2&day=5&lat=22.57&lon=88.36&tz=5.5
python -m pytest tests/            # smoke test
```

## Accuracy & validation
drikpanchang blocks automated fetching (403), so accuracy is proven by
**cross-validating against a second, independent ephemeris** (`pyephem`,
VSOP87/ELP) in `tests/validate.py`:

- **Sun/Moon longitude agreement: ≤ 25.7 arcsec** across 10 cities × 5 dates
  (a tithi is 12° wide → anga boundary times are exact).
- **Sunrise/sunset agreement: ≤ 1 minute** (standard upper-limb + refraction).
- Result: `CHECKS: 110  PASS: 110  FAIL: 0`.

Because two independent ephemerides agree to arcseconds, the **Moshier**
ephemeris (no data files) is production-accurate for panchang. Bundling Swiss
`.se1` files and flipping `USE_MOSHIER=False` is optional (sub-arcsecond gain).
Run: `python -m tests.validate`

## Roadmap (engine only)
- [x] Sunrise-anchored angas + transition (end) times.
- [x] Rahu Kalam / Yamaganda / Gulika / Abhijit / Choghadiya.
- [x] Calendar: paksha, amanta+purnimanta masa, Bengali month + Bangabda, samvat, ritu, ayana.
- [x] Reckoning profiles: `drik` (validated) and `surya_siddhanta` (traditional).
- [x] Festival rule engine + Sankranti detection.
- [x] Vakya reckoning (Tamil) — model implemented (`engine/vakya.py`). **UNCALIBRATED.**
- [ ] Bundle `.se1` files (optional; Moshier already arcsec-accurate).

## Reckoning & calibration
- `compute(..., reckoning="drik")` = observational, **validated to arcsec** (see validation above).
- `compute(..., reckoning="surya_siddhanta")` = traditional (Gupta Press / **Beni Madhab Seal** school).
  Sun matches drik to ~0.4° (the true traditional offset); Moon differs up to ~5°
  (SS omits evection/variation) — this is what shifts some festival dates by a day.
  **Final fit to a specific printed panjika:** feed a few sample dates from the physical
  book into `surya_siddhanta.calibrate(...)` and lock the constants per profile.
- `compute(..., reckoning="vakya")` = Tamil Vakya, i.e. the **Aryabhatan / Parahita**
  system that Vararuci's 248 candravakyas tabulate — *not* Surya Siddhanta.
  Different civil-days/yuga, epicycles, apogee revolutions and epoch (Kali **sunrise**,
  not midnight). See the header of `engine/vakya.py` for the constant-by-constant diff.
  **Status: UNCALIBRATED** (`vakya.CALIBRATED = False`, biases 0.0). Uncalibrated it
  runs ~4-5 deg behind Drik on the Moon, which is the accumulated Aryabhatan drift the
  per-almanac bias fit is there to absorb. Transcribe days from a printed Vakya
  panchangam into `tests/calibration_vakya.py`, run `--fit`, lock the biases, then flip
  `CALIBRATED = True`. **Do not enable a public region on `vakya` before that.**

## What must NEVER go in this repo
Business logic, AI prompts, Vastu rules, CRM, pricing, customer data, secrets.
Keep it dumb: in = date + place, out = numbers.
