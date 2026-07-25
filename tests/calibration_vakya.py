"""
Vakya (Tamil) calibration harness — Srirangam.

Fills the same role calibration_bms.py plays for the WB / Surya-Siddhanta
profile: transcribe N days from a PRINTED Vakya panchangam, grid-search the
bias handles in engine/vakya.py, lock the winners, flip CALIBRATED=True.

GROUND_TRUTH rows:
    (y, m, d): (tithi_name, tithi_end "HH:MM", nakshatra_name, nak_end "HH:MM")
Use None for an end time you cannot read; names alone still constrain the fit.
End times are LOCAL clock time at PLACE, on the almanac's own convention
(if the anga runs past midnight the printed time may exceed 24:00 — normalise
to HH:MM of the following day and it still scores correctly).

Run:  python -m tests.calibration_vakya          # report current fit
      python -m tests.calibration_vakya --fit    # grid-search biases
"""
import sys

from engine import vakya
from engine.panchang import compute

# Srirangam, Tamil Nadu
PLACE = (10.8624, 78.6907, 5.5)

# --- transcribe from the printed / scanned Vakya panchangam -----------------
#
# Source: printed Vakya panchangam for Srirangam, Chithirai month of the
# Parabhava year (14 Apr - 14 May 2026), daily grid page.
#
# The printed grid states anga end times as *nazhigai-vinadi measured from
# that day's local sunrise* (1 nazhigai = 24 min, 1 vinadi = 24 s), NOT as
# clock time. They are converted here with the almanac's OWN printed sunrise
# (06:09 on Apr 14, 06:03 on Apr 24, 05:59 on May 4, linearly interpolated in
# between) so the comparison tests the Moon/Sun model only and is not polluted
# by the ~4 min difference between the almanac's sunrise convention and the
# engine's drik sunrise.
GROUND_TRUTH = {
    (2026, 4, 14): ("Krishna Dwadashi", "21:57", "Shatabhisha", "13:46"),
    (2026, 4, 15): ("Krishna Trayodashi", "20:58", "Purva Bhadrapada", "13:38"),
    (2026, 4, 16): ("Krishna Chaturdashi", "19:33", "Uttara Bhadrapada", "13:04"),
    (2026, 4, 17): ("Amavasya", "17:49", "Revati", "12:09"),
    (2026, 4, 18): ("Shukla Pratipada", "15:47", "Ashwini", "10:56"),
    (2026, 4, 19): ("Shukla Dwitiya", "13:33", "Bharani", "09:29"),
    (2026, 4, 20): ("Shukla Tritiya", "11:13", "Krittika", "07:55"),
    (2026, 4, 21): ("Shukla Chaturthi", "08:48", "Rohini", "06:16"),
    (2026, 4, 22): ("Shukla Panchami", "06:25", "Ardra", "03:06"),
    (2026, 4, 23): ("Shukla Saptami", "02:02", "Punarvasu", "01:45"),
    (2026, 4, 24): ("Shukla Ashtami", "00:12", "Pushya", "00:40"),
    (2026, 4, 25): ("Shukla Navami", "22:41", "Ashlesha", "23:53"),
    (2026, 4, 26): ("Shukla Dashami", "21:33", "Magha", "23:31"),
    (2026, 4, 27): ("Shukla Ekadashi", "20:53", "Purva Phalguni", "23:35"),
    (2026, 4, 28): ("Shukla Dwadashi", "20:42", "Uttara Phalguni", "00:09"),
    (2026, 4, 29): ("Shukla Trayodashi", "21:02", "Hasta", "01:12"),
    (2026, 4, 30): ("Shukla Chaturdashi", "21:51", "Chitra", "02:43"),
    # --- Purattasi (Kanya) page, Sep 2026 -- printed sunrise 06:08 on Sep 18.
    # Three months spread across the book (Apr / Sep / Mar) so the fit cannot
    # overfit a single lunar anomaly cycle.
    (2026, 9, 18): ("Shukla Saptami", "14:00", "Jyeshtha", "00:24"),
    (2026, 9, 19): ("Shukla Ashtami", "15:59", "Mula", "02:58"),
    (2026, 9, 20): ("Shukla Navami", "17:57", "Purva Ashadha", "05:27"),
    (2026, 9, 21): ("Shukla Dashami", "19:47", None, None),
    (2026, 9, 22): ("Shukla Ekadashi", "21:20", None, None),
    (2026, 9, 23): ("Shukla Dwadashi", "22:28", "Shravana", "09:38"),
    (2026, 9, 24): ("Shukla Trayodashi", "23:06", "Dhanishta", "11:08"),
    (2026, 9, 25): ("Shukla Chaturdashi", "23:13", "Shatabhisha", "12:07"),
    # --- Panguni (Meena) page, Mar 2027 -- printed sunrise 06:27 on Mar 15.
    (2027, 3, 15): ("Shukla Saptami", "09:31", "Rohini", "08:13"),
    (2027, 3, 16): ("Shukla Ashtami", "07:19", "Mrigashira", "06:45"),
    (2027, 3, 17): ("Shukla Dashami", "02:35", "Punarvasu", "03:28"),
    (2027, 3, 18): ("Shukla Ekadashi", "00:15", "Pushya", "01:52"),
    (2027, 3, 19): ("Shukla Dwadashi", "22:02", "Ashlesha", "00:23"),
    (2027, 3, 20): ("Shukla Trayodashi", "20:00", "Magha", "23:05"),
    (2027, 3, 21): ("Shukla Chaturdashi", "18:12", "Purva Phalguni", "22:04"),
    (2027, 3, 22): ("Purnima", "16:45", "Uttara Phalguni", "21:22"),
    (2027, 3, 23): ("Krishna Pratipada", "15:42", "Hasta", "21:06"),
}


def _mins(hhmm):
    if not hhmm:
        return None
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _err(a, b):
    """Signed minutes difference, wrapped to +-12h so midnight rollover is sane."""
    if a is None or b is None:
        return None
    d = (a - b + 720) % 1440 - 720
    return d


def score(verbose=False):
    """Return (name_mismatches, mean_abs_minutes, n_time_fields)."""
    lat, lon, tz = PLACE[0], PLACE[1], PLACE[2]
    bad, errs = 0, []
    for (y, m, d), row in sorted(GROUND_TRUTH.items()):
        ti_n, ti_e, na_n, na_e = row
        r = compute(y, m, d, lat, lon, tz, reckoning="vakya")
        if ti_n is not None and r["tithi"]["name"] != ti_n:
            bad += 1
            if verbose:
                print(f"  {y}-{m:02d}-{d:02d} tithi  got {r['tithi']['name']!r} want {ti_n!r}")
        if na_n is not None and r["nakshatra"]["name"] != na_n:
            bad += 1
            if verbose:
                print(f"  {y}-{m:02d}-{d:02d} nak    got {r['nakshatra']['name']!r} want {na_n!r}")
        for got, want in ((r["tithi"]["ends_at"], ti_e), (r["nakshatra"]["ends_at"], na_e)):
            e = _err(_mins(got), _mins(want))
            if e is not None:
                errs.append(abs(e))
    mean = sum(errs) / len(errs) if errs else float("nan")
    return bad, mean, len(errs)


def fit():
    """Coarse-to-fine grid search over MOON_APOGEE_EPOCH / MOON_BIAS / SUN_BIAS.

    MOON_APOGEE_EPOCH must be in the search: the Aryabhatan mean apogee at the
    Kali epoch sets the PHASE of the manda equation, and a wrong phase shows up
    as a +-6 deg swing over an anomalistic month that no constant bias can absorb.
    Epicycles and revolution counts are NOT fitted -- they are the canonical
    Aryabhatan constants and must stay untouched.
    """
    seed = _presolve()
    # local refinement against the real compute() pipeline (sunrise-anchored
    # anga selection, finite-difference speeds) -- small grid, cheap.
    best = None
    for step in (0.02, 0.005):
        c = (best[1], best[2], best[3]) if best else seed
        best = None
        for i in range(-10, 11):
            for j in range(-4, 5):
                for k in range(-2, 3):
                    a, m_, s_ = c[0] + step * 5 * i, c[1] + step * j, c[2] + step * k
                    vakya.calibrate(moon_apogee_epoch=round(a % 360.0, 4),
                                    moon_bias=round(m_, 4), sun_bias=round(s_, 4))
                    bad, mean, n = score()
                    if n and (best is None or (bad, mean) < (best[0], best[4])):
                        best = (bad, round(a, 4), round(m_, 4), round(s_, 4), mean)
    # leave the module holding the winner, not the last grid point
    vakya.calibrate(moon_apogee_epoch=round(best[1] % 360.0, 4),
                    moon_bias=best[2], sun_bias=best[3])
    return best


def _presolve():
    """Least-squares seed for (apogee, moon bias, sun bias) on raw longitudes.

    Solves directly against the printed anga BOUNDARY longitudes -- no calls to
    compute() -- so the expensive search runs in milliseconds. The boundary a
    printed end time refers to is exact by definition: nakshatra k ends when the
    Moon reaches (k+1)*360/27, tithi t ends when the elongation reaches t*12.
    """
    import math
    from engine.panchang import NAK, TITHI

    lat, lon, tz = PLACE
    naks, tits = [], []
    for (y, m, d), (ti_n, ti_e, na_n, na_e) in sorted(GROUND_TRUTH.items()):
        if na_n and na_e:
            naks.append((_jd(y, m, d, _mins(na_e), tz), (NAK.index(na_n) + 1) * (360.0 / 27.0)))
        if ti_n and ti_e:
            tits.append((_jd(y, m, d, _mins(ti_e), tz), (TITHI.index(ti_n) + 1) * 12.0))

    def moon(j, apo):
        ah = j - (vakya.KALI_EPOCH_JD + vakya.EPOCH_SHIFT_DAYS)
        mm = vakya._mean(ah, vakya.ROT["moon"])
        ap = (vakya._mean(ah, vakya.ROT["moon_apogee"]) + apo) % 360.0
        return (mm - vakya._mandaphala((mm - ap) % 360.0, vakya.MOON_EPICYCLE)) % 360.0

    def sun(j):
        ah = j - (vakya.KALI_EPOCH_JD + vakya.EPOCH_SHIFT_DAYS)
        sm = vakya._mean(ah, vakya.ROT["sun"])
        return (sm - vakya._mandaphala((sm - vakya.SUN_APOGEE) % 360.0, vakya.SUN_EPICYCLE)) % 360.0

    def spread(apo):
        r = [(t - moon(j, apo) + 180.0) % 360.0 - 180.0 for j, t in naks]
        mean = sum(r) / len(r)
        return math.sqrt(sum((x - mean) ** 2 for x in r) / len(r)), mean

    best = min(((spread(a * 0.1)[0], a * 0.1) for a in range(3600)))[1]
    for step in (0.02, 0.004, 0.001):
        best = min(((spread(best + step * i)[0], best + step * i) for i in range(-25, 26)))[1]
    apo = best % 360.0
    mb = spread(apo)[1]
    sr = [((mo - t) % 360.0 - sun(j) + 180.0) % 360.0 - 180.0
          for j, t in tits for mo in ((moon(j, apo) + mb) % 360.0,)]
    return round(apo, 4), round(mb, 4), round(sum(sr) / len(sr), 4)


def _jd(y, m, d, mins, tz):
    """Julian Day (UT) for local clock minutes.

    The printed grid measures every anga end as nazhigai-vinadi *forward from
    that day's sunrise*, so an end time can never fall before sunrise on the row
    date -- a clock time earlier than sunrise belongs to the following morning.
    Srirangam sunrise runs 05:59-06:27 across the year, so 06:00 separates the
    two cases for every row in this book.
    """
    if mins < 360:
        mins += 1440
    a = (14 - m) // 12
    yy, mm = y + 4800 - a, m + 12 * a - 3
    jdn = d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045
    return jdn - 0.5 + (mins / 60.0 - tz) / 24.0


if __name__ == "__main__":
    if not GROUND_TRUTH:
        print("NO GROUND TRUTH YET — transcribe days from the printed Vakya panchangam first.")
        sys.exit(1)
    if "--fit" in sys.argv:
        b = fit()
        print(f"BEST  name_mismatches={b[0]}  MOON_APOGEE_EPOCH={b[1] % 360.0:.4f}  "
              f"MOON_BIAS={b[2]}  SUN_BIAS={b[3]}  mean_err={b[4]:.1f} min")
    else:
        bad, mean, n = score(verbose=True)
        print(f"name_mismatches={bad}  mean_err={mean:.1f} min over {n} time fields")
