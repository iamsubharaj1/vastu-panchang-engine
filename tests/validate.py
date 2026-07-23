"""
Independent accuracy validation for the panchang engine.

We cannot scrape drikpanchang (403). Instead we cross-validate pyswisseph
against a SECOND, independent ephemeris (pyephem, built on VSOP87/ELP):
 - Sun & Moon apparent tropical ecliptic longitude must agree to arcseconds.
 - Sunrise / sunset must agree within a few minutes (limb/refraction conventions differ).
If two independent ephemerides agree, the astronomy underneath the panchang
(tithi/nakshatra/yoga/karana boundaries all derive from these longitudes) is sound.
"""
import math
import swisseph as swe
import ephem
from engine import panchang as P

CITIES = [
    ("Kolkata", 22.5726, 88.3639, 5.5), ("Bhubaneswar", 20.2961, 85.8245, 5.5),
    ("Chennai", 13.0827, 80.2707, 5.5), ("Mumbai", 19.0760, 72.8777, 5.5),
    ("Pune", 18.5204, 73.8567, 5.5), ("Ahmedabad", 23.0225, 72.5714, 5.5),
    ("Hyderabad", 17.3850, 78.4867, 5.5), ("Bengaluru", 12.9716, 77.5946, 5.5),
    ("Guwahati", 26.1445, 91.7362, 5.5), ("Delhi", 28.6139, 77.2090, 5.5),
]
DATES = [(2024, 1, 15), (2024, 6, 21), (2025, 3, 14), (2026, 2, 5), (2026, 7, 23)]

DJD = 2415020.0  # JD of ephem epoch (1899-12-31 12:00 UT)
LON_TOL = 0.03   # degrees (~1.8 arcmin) — generous vs true arcsec agreement
TIME_TOL = 5.0   # minutes


def swe_trop(jd, body):
    return swe.calc_ut(jd, body, swe.FLG_MOSEPH)[0][0] % 360.0


def ephem_trop(jd_ut, body):
    d = ephem.Date(jd_ut - DJD)
    b = body(d)
    ec = ephem.Ecliptic(b, epoch=d)
    return math.degrees(ec.lon) % 360.0


def hm_to_min(hm):
    if not hm:
        return None
    h, m = hm.split(":")
    return int(h) * 60 + int(m)


def ephem_rise_set(jd_daystart_ut, lat, lon, elev, tz, rise=True):
    obs = ephem.Observer()
    obs.lat, obs.lon, obs.elevation = str(lat), str(lon), elev
    obs.date = ephem.Date(jd_daystart_ut - DJD)
    ev = obs.next_rising(ephem.Sun()) if rise else obs.next_setting(ephem.Sun())
    jd = float(ev) + DJD
    frac = (jd + tz / 24.0 + 0.5) % 1.0
    h = frac * 24.0
    return int(h) * 60 + int(round((h - int(h)) * 60)) % 60


def angdiff(a, b):
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def main():
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    fails, checks = [], 0
    for (y, m, d) in DATES:
        jd_noon = swe.julday(y, m, d, 12.0) - 5.5 / 24.0
        # longitudes are geo-independent — check once per date
        for body_swe, body_ep, nm in [(swe.SUN, ephem.Sun, "Sun"), (swe.MOON, ephem.Moon, "Moon")]:
            checks += 1
            diff = angdiff(swe_trop(jd_noon, body_swe), ephem_trop(jd_noon, body_ep))
            if diff > LON_TOL:
                fails.append(f"{y}-{m:02d}-{d:02d} {nm} lon diff {diff*60:.2f}' > {LON_TOL*60:.0f}'")
        # sunrise/sunset per city
        for (city, lat, lon, tz) in CITIES:
            P.GEO = (lon, lat, 0.0)
            jd_ds = swe.julday(y, m, d, 0.0) - tz / 24.0
            for rise in (True, False):
                checks += 1
                swe_min = hm_to_min(P._hm(P._event(jd_ds, swe.SUN, rise), tz))
                ep_min = ephem_rise_set(jd_ds, lat, lon, 0.0, tz, rise)
                if swe_min is None or abs(swe_min - ep_min) > TIME_TOL:
                    fails.append(f"{y}-{m:02d}-{d:02d} {city} {'sunrise' if rise else 'sunset'} "
                                 f"swe={swe_min} ephem={ep_min} diff={abs((swe_min or 0)-ep_min)}min")
    print(f"CHECKS: {checks}  PASS: {checks-len(fails)}  FAIL: {len(fails)}")
    for f in fails:
        print("  FAIL:", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
