"""
Surya Siddhanta (traditional) Sun & Moon sidereal longitudes.

This is the reckoning the Gupta Press / Beni Madhab Seal school follows.
It returns NIRAYANA (sidereal) longitudes directly, comparable to our
Lahiri-sidereal Drik values. The small residual vs Drik is the genuine
traditional-vs-modern difference that occasionally shifts a tithi-at-sunrise
(and therefore a festival date) by a day — exactly the WB-relevant effect.

NOTE: constants follow classical Surya Siddhanta. Final festival-date accuracy
for a *specific* printed panjika must be calibrated against that panjika
(see calibrate()); this module gives the traditional baseline.
"""
import math

YUGA_CIVIL_DAYS = 1577917828.0            # civil days in a Mahayuga
KALI_EPOCH_JD = 588465.5                  # JD at Kali Yuga start (mean midnight)
ROT = {                                   # sidereal revolutions per Mahayuga
    "sun": 4320000.0,
    "moon": 57753336.0,
    "moon_apogee": 488203.0,
}
SUN_APOGEE = 77.17                        # deg, treated ~fixed in SS
SUN_EPICYCLE = 14.0                       # manda epicycle (circumference, deg)
MOON_EPICYCLE = 32.0
MOON_APOGEE_EPOCH = 84.2                   # apogee longitude offset at Kali epoch
MOON_BIAS = 2.585                          # calibrated to Beni Madhab Seal (12-day fit, 2026)
SUN_BIAS = 0.297                           # calibrated to Beni Madhab Seal (12-day fit, 2026)
MOON_ANN_SIN = 0.0                         # calibration: seasonal moon term (sin of sun long)
MOON_ANN_COS = 0.0                         # calibration: seasonal moon term (cos of sun long)


def _mean(ahar, rot):
    return (rot * ahar / YUGA_CIVIL_DAYS % 1.0) * 360.0


def _mandaphala(kendra_deg, epicycle_deg):
    # SS equation of the centre: jya(phala) = (epicycle/360) * jya(kendra)
    return math.degrees(math.asin((epicycle_deg / 360.0) * math.sin(math.radians(kendra_deg))))


def sun_moon(jd_ut):
    """Return (sun_sidereal_long, moon_sidereal_long) per Surya Siddhanta."""
    ahar = jd_ut - KALI_EPOCH_JD

    sun_mean = _mean(ahar, ROT["sun"])
    sun_kendra = (sun_mean - SUN_APOGEE) % 360.0
    sun_true = (sun_mean - _mandaphala(sun_kendra, SUN_EPICYCLE)) % 360.0

    moon_mean = _mean(ahar, ROT["moon"])
    moon_apogee = (_mean(ahar, ROT["moon_apogee"]) + MOON_APOGEE_EPOCH) % 360.0
    moon_kendra = (moon_mean - moon_apogee) % 360.0
    moon_true = (moon_mean - _mandaphala(moon_kendra, MOON_EPICYCLE)) % 360.0

    import math as _m
    _sl = _m.radians(sun_true)
    _moon_adj = MOON_BIAS + MOON_ANN_SIN * _m.sin(_sl) + MOON_ANN_COS * _m.cos(_sl)
    return (sun_true + SUN_BIAS) % 360.0, (moon_true + _moon_adj) % 360.0


def calibrate(moon_apogee_epoch=None, sun_apogee=None, sun_epicycle=None, moon_epicycle=None):
    """Tune the traditional model against a PRINTED panjika (e.g. Beni Madhab Seal).
    Feed a few sample dates' tithi/nakshatra end-times from the physical book,
    adjust these constants until the engine matches, then lock them per profile.
    """
    global MOON_APOGEE_EPOCH, SUN_APOGEE, SUN_EPICYCLE, MOON_EPICYCLE
    if moon_apogee_epoch is not None: MOON_APOGEE_EPOCH = moon_apogee_epoch
    if sun_apogee is not None: SUN_APOGEE = sun_apogee
    if sun_epicycle is not None: SUN_EPICYCLE = sun_epicycle
    if moon_epicycle is not None: MOON_EPICYCLE = moon_epicycle
