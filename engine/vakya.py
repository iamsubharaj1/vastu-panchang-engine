"""
Vakya (Tamil) Sun & Moon sidereal longitudes.

WHAT VAKYA ACTUALLY IS
----------------------
The Tamil "Vakya Panchangam" does not use Surya Siddhanta. It uses the
Aryabhatan (audayika / sunrise) system as transmitted through Haridatta's
Parahita school, in which the Moon's true longitude is looked up from
Vararuci's 248 *candravakyas* — mnemonic verses tabulating the Moon's
longitude for each day of the 248-day (9 anomalistic month) cycle.

Those vakyas are not an independent theory: they are a *tabulation* of the
Aryabhatan mean-element + manda-equation computation. So we compute the
underlying model analytically instead of shipping the 248-entry table. This
reproduces vakya values to within a few arcminutes, and the residual is then
absorbed by a per-almanac bias fit (exactly as done for the WB profile).

DIFFERENCES FROM surya_siddhanta.py (this is the whole point):
  civil days/yuga  1577917500  (Aryabhata)   vs  1577917828 (SS)
  moon apogee rev  488219      (Aryabhata)   vs  488203     (SS)
  sun epicycle     13.5 deg    (Aryabhata)   vs  14.0       (SS)
  moon epicycle    31.5 deg    (Aryabhata)   vs  32.0       (SS)
  sun mandocca     78.0 deg    (Aryabhata)   vs  77.17      (SS)
  epoch            Kali SUNRISE at Lanka     vs  Kali mean MIDNIGHT

CALIBRATION STATUS: UNCALIBRATED. Biases are 0.0 until fit against a printed
Vakya panchangam (see tests/calibration_vakya.py). Do not enable a public
region on this reckoning before that fit passes.
"""
import math

# --- Aryabhatan (audayika) constants ---------------------------------------
YUGA_CIVIL_DAYS = 1577917500.0            # civil days in a Mahayuga (Aryabhata)
KALI_EPOCH_JD = 588465.5                  # JD at Kali Yuga start, 00:00 UT
# Aryabhata's audayika epoch is mean SUNRISE at Lanka (Ujjain meridian 75.7683 E):
#   06:00 local mean time = 00:56.9 UT = 0.03953 d after the midnight epoch.
EPOCH_SHIFT_DAYS = 0.25 - (75.7683 / 360.0)

ROT = {                                   # sidereal revolutions per Mahayuga
    "sun": 4320000.0,
    "moon": 57753336.0,
    "moon_apogee": 488219.0,              # Aryabhata (SS uses 488203)
}
SUN_APOGEE = 78.0                         # deg, Aryabhata mandocca
SUN_EPICYCLE = 13.5                       # manda epicycle circumference, deg
MOON_EPICYCLE = 31.5
MOON_APOGEE_EPOCH = 0.0                   # apogee offset at epoch (calibration handle)

# --- Parahita / calibration handles ----------------------------------------
# Haridatta's sakabda-samskara (bija) is a slow rate correction applied from
# Saka 444. Modelled here as deg/century terms so a fit can recover it.
SAKA444_JD = 1964031.0                    # ~522 CE, start of the bija correction
MOON_BIJA_PER_CENT = 0.0                  # deg per Julian century since Saka 444
SUN_BIJA_PER_CENT = 0.0

MOON_BIAS = 0.0                           # UNCALIBRATED — fit to printed vakya panchangam
SUN_BIAS = 0.0                            # UNCALIBRATED
MOON_ANN_SIN = 0.0                        # seasonal moon term (sin of sun long)
MOON_ANN_COS = 0.0                        # seasonal moon term (cos of sun long)

CALIBRATED = False                        # flip to True only after the fit passes


def _mean(ahar, rot):
    return (rot * ahar / YUGA_CIVIL_DAYS % 1.0) * 360.0


def _mandaphala(kendra_deg, epicycle_deg):
    # equation of the centre: jya(phala) = (epicycle/360) * jya(kendra)
    return math.degrees(math.asin((epicycle_deg / 360.0) * math.sin(math.radians(kendra_deg))))


def sun_moon(jd_ut):
    """Return (sun_sidereal_long, moon_sidereal_long) per the Vakya/Aryabhatan model."""
    ahar = jd_ut - (KALI_EPOCH_JD + EPOCH_SHIFT_DAYS)
    cent = (jd_ut - SAKA444_JD) / 36525.0

    sun_mean = _mean(ahar, ROT["sun"]) + SUN_BIJA_PER_CENT * cent
    sun_kendra = (sun_mean - SUN_APOGEE) % 360.0
    sun_true = (sun_mean - _mandaphala(sun_kendra, SUN_EPICYCLE)) % 360.0

    moon_mean = _mean(ahar, ROT["moon"]) + MOON_BIJA_PER_CENT * cent
    moon_apogee = (_mean(ahar, ROT["moon_apogee"]) + MOON_APOGEE_EPOCH) % 360.0
    moon_kendra = (moon_mean - moon_apogee) % 360.0
    moon_true = (moon_mean - _mandaphala(moon_kendra, MOON_EPICYCLE)) % 360.0

    _sl = math.radians(sun_true)
    _moon_adj = MOON_BIAS + MOON_ANN_SIN * math.sin(_sl) + MOON_ANN_COS * math.cos(_sl)
    return (sun_true + SUN_BIAS) % 360.0, (moon_true + _moon_adj) % 360.0


def calibrate(moon_bias=None, sun_bias=None, moon_ann_sin=None, moon_ann_cos=None,
              moon_apogee_epoch=None, moon_bija=None, sun_bija=None, calibrated=None):
    """Fit the model to a PRINTED Vakya panchangam.

    Feed tithi/nakshatra names + end-times for a spread of dates into
    tests/calibration_vakya.py, grid-search these handles, then lock the values
    here and set calibrated=True.
    """
    global MOON_BIAS, SUN_BIAS, MOON_ANN_SIN, MOON_ANN_COS
    global MOON_APOGEE_EPOCH, MOON_BIJA_PER_CENT, SUN_BIJA_PER_CENT, CALIBRATED
    if moon_bias is not None: MOON_BIAS = moon_bias
    if sun_bias is not None: SUN_BIAS = sun_bias
    if moon_ann_sin is not None: MOON_ANN_SIN = moon_ann_sin
    if moon_ann_cos is not None: MOON_ANN_COS = moon_ann_cos
    if moon_apogee_epoch is not None: MOON_APOGEE_EPOCH = moon_apogee_epoch
    if moon_bija is not None: MOON_BIJA_PER_CENT = moon_bija
    if sun_bija is not None: SUN_BIJA_PER_CENT = sun_bija
    if calibrated is not None: CALIBRATED = calibrated
