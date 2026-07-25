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
GROUND_TRUTH = {
    # (2026, 4, 14): ("Shukla Dwitiya", "07:12", "Bharani", "23:40"),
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
        if r["tithi"]["name"] != ti_n:
            bad += 1
            if verbose:
                print(f"  {y}-{m:02d}-{d:02d} tithi  got {r['tithi']['name']!r} want {ti_n!r}")
        if r["nakshatra"]["name"] != na_n:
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
    """Coarse-to-fine grid search over MOON_BIAS / SUN_BIAS."""
    best = None
    for step, span in ((0.25, 6.0), (0.05, 0.5), (0.01, 0.1)):
        centre = (best[1], best[2]) if best else (0.0, 0.0)
        mb = centre[0] - span
        while mb <= centre[0] + span + 1e-9:
            sb = centre[1] - span
            while sb <= centre[1] + span + 1e-9:
                vakya.calibrate(moon_bias=round(mb, 4), sun_bias=round(sb, 4))
                bad, mean, n = score()
                if n:
                    key = (bad, mean)
                    if best is None or key < (best[0], best[3]):
                        best = (bad, round(mb, 4), round(sb, 4), mean)
                sb += step
            mb += step
    return best


if __name__ == "__main__":
    if not GROUND_TRUTH:
        print("NO GROUND TRUTH YET — transcribe days from the printed Vakya panchangam first.")
        sys.exit(1)
    if "--fit" in sys.argv:
        b = fit()
        print(f"BEST  name_mismatches={b[0]}  MOON_BIAS={b[1]}  SUN_BIAS={b[2]}  mean_err={b[3]:.1f} min")
    else:
        bad, mean, n = score(verbose=True)
        print(f"name_mismatches={bad}  mean_err={mean:.1f} min over {n} time fields")
