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
- [x] Vakya reckoning (Tamil) — model implemented (`engine/vakya.py`) and **CALIBRATED**
  against a printed Srirangam vakya panchangam (mean 5.1 min, max 14 min, 0 name errors).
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
  **Status: CALIBRATED** (`vakya.CALIBRATED = True`).

### Vakya calibration (Srirangam profile)
- **Basis:** 34 days transcribed from a printed Tamil vakya panchangam for Srirangam,
  deliberately spread across the whole almanac year (Chithirai 2026 / Purattasi 2026 /
  Panguni 2027) so the fit cannot overfit one anomalistic cycle. Ground truth and the
  harness live in `tests/calibration_vakya.py`; run `python -m tests.calibration_vakya`.
- **Result:** 66 anga end times — **mean |error| 5.1 min, max 14 min, 0 anga-name
  mismatches.** Fitted constants: `MOON_APOGEE_EPOCH = 79.5350`, `MOON_BIAS = -2.2068`,
  `SUN_BIAS = 0.0070`.
- **The handle was apogee phase, not bias.** The Aryabhatan mean apogee at the Kali
  epoch sets the *phase* of the manda equation; a wrong phase shows up as a ±6° swing
  over an anomalistic month that no constant bias can absorb. With the phase right,
  one constant `MOON_BIAS` covers the whole book and `SUN_BIAS` lands at ~0 — the
  Aryabhatan Sun is already exact for this almanac.
- **Bija stays 0.0 on purpose.** The leftover month-to-month wobble is ~7 arcmin and
  **non-linear in time** (Apr −128′ → Sep −133′ → Mar −135′, rates differing 2.6×), so
  it is 248-day candravakya *table granularity*, not mean-motion drift. Fitting a bija
  to it would need −12°/century — 67× the real Aryabhata-vs-modern difference.
- **Not fitted, on principle:** epicycles and revolutions/yuga stay at their canonical
  Aryabhatan values. A 2-D fit preferred a moon epicycle of 31.45 vs canonical 31.5 for
  a 0.007° sd gain; that was rejected so a canonical constant does not absorb noise.
- **Transcription validated before fitting** by comparing the printed book against
  **Drik**, not against this model: residual ±2°, sd 1.28° — exactly the evection
  (1.27°) + variation (0.66°) that Vakya omits. That proved the nazhigai→clock
  conversion correct before any parameter was touched.
- **Convention:** the printed grid states anga ends as *nazhigai–vinadi forward from
  that day's local sunrise* (1 nazhigai = 24 min, 1 vinadi = 24 s), not clock time.
  Conversions use the almanac's **own printed sunrise**, so the fit tests the Sun/Moon
  model only and is not polluted by the ~4 min sunrise-convention difference.
- **Re-calibrating for another region:** transcribe that book's days into
  `tests/calibration_vakya.py`, run `--fit`, lock the constants, keep `CALIBRATED = True`.
  **Do not enable a public region on `vakya` against an uncalibrated profile.**

## What must NEVER go in this repo
Business logic, AI prompts, Vastu rules, CRM, pricing, customer data, secrets.
Keep it dumb: in = date + place, out = numbers.
