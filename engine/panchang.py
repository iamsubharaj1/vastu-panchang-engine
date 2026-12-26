"""
vastu-panchang-engine — sunrise-anchored panchang (Drik Ganita / Swiss Ephemeris).

ISOLATED SERVICE. Input = date + geo. Output = panchang JSON. No business logic.
Ayanamsa: Lahiri (Chitrapaksha). Angas are taken AT SUNRISE (the prevailing anga
is "the day's" anga) and each carries its end time (when it transitions).
Smoke build uses Moshier (no data files); set USE_SWIEPH=True in prod after
bundling Swiss .se1 files.
"""

import threading

import swisseph as swe

USE_MOSHIER = True  # prod: bundle .se1 and flip to False for full Swiss ephemeris

TITHI = ["Shukla Pratipada","Shukla Dwitiya","Shukla Tritiya","Shukla Chaturthi","Shukla Panchami","Shukla Shashthi","Shukla Saptami","Shukla Ashtami","Shukla Navami","Shukla Dashami","Shukla Ekadashi","Shukla Dwadashi","Shukla Trayodashi","Shukla Chaturdashi","Purnima","Krishna Pratipada","Krishna Dwitiya","Krishna Tritiya","Krishna Chaturthi","Krishna Panchami","Krishna Shashthi","Krishna Saptami","Krishna Ashtami","Krishna Navami","Krishna Dashami","Krishna Ekadashi","Krishna Dwadashi","Krishna Trayodashi","Krishna Chaturdashi","Amavasya"]
NAK = ["Ashwini","Bharani","Krittika","Rohini","Mrigashira","Ardra","Punarvasu","Pushya","Ashlesha","Magha","Purva Phalguni","Uttara Phalguni","Hasta","Chitra","Swati","Vishakha","Anuradha","Jyeshtha","Mula","Purva Ashadha","Uttara Ashadha","Shravana","Dhanishta","Shatabhisha","Purva Bhadrapada","Uttara Bhadrapada","Revati"]
YOGA = ["Vishkambha","Priti","Ayushman","Saubhagya","Shobhana","Atiganda","Sukarma","Dhriti","Shula","Ganda","Vriddhi","Dhruva","Vyaghata","Harshana","Vajra","Siddhi","Vyatipata","Variyana","Parigha","Shiva","Siddha","Sadhya","Shubha","Shukla","Brahma","Indra","Vaidhriti"]
WD = ["Ravivara","Somavara","Mangalavara","Budhavara","Guruvara","Shukravara","Shanivara"]  # 0=Sun
RASHI = ["Mesha","Vrishabha","Mithuna","Karka","Simha","Kanya","Tula","Vrishchika","Dhanu","Makara","Kumbha","Meena"]
LUNAR_MONTH = ["Chaitra","Vaishakha","Jyeshtha","Ashadha","Shravana","Bhadrapada","Ashwina","Kartika","Margashirsha","Pausha","Magha","Phalguna"]
# Bengali solar months, indexed by the Sun's sidereal rashi (Mesha->Boishakh)
BENGALI_MONTH = ["Boishakh","Joishtho","Ashaerh","Shrabon","Bhadro","Ashwin","Kartik","Ogrohaeon","Poush","Magh","Falgun","Choitro"]
RITU = ["Vasanta","Grishma","Varsha","Sharad","Hemanta","Shishira"]  # by lunar-month pairs



def _karana_table():
    mv = ["Bava","Balava","Kaulava","Taitila","Gara","Vanija","Vishti"]
    t = ["Kimstughna"]
    for _ in range(8):
        t += mv
    t += ["Shakuni","Chatushpada","Naga"]
    return t


KARANA = _karana_table()  # len 60

# Rahu/Yama/Gulika: which of the 8 day-parts (1-based), indexed by weekday 0=Sun..6=Sat
RAHU = {0:8,1:2,2:7,3:5,4:6,5:4,6:3}
YAMA = {0:5,1:4,2:3,3:2,4:1,5:7,6:6}
GULIKA = {0:7,1:6,2:5,3:4,4:3,5:2,6:1}
CHOG_ORDER = ["Udveg","Chal","Labh","Amrit","Kaal","Shubh","Rog"]
CHOG_START = {0:"Udveg",1:"Amrit",2:"Rog",3:"Labh",4:"Shubh",5:"Chal",6:"Kaal"}


METHOD_LABEL = {
    "drik": "Drik (Swiss Ephemeris)",
    "surya_siddhanta": "Surya Siddhanta (traditional)",
    "vakya": "Vakya (Aryabhatan / Parahita, traditional)",
}


def _flags(speed=True):
    f = swe.FLG_SIDEREAL
    if USE_MOSHIER:
        f |= swe.FLG_MOSEPH
    else:
        f |= swe.FLG_SWIEPH
    if speed:
        f |= swe.FLG_SPEED
    return f


def _pos(jd, body):
    r = swe.calc_ut(jd, body, _flags())
    return r[0][0] % 360.0, r[0][3]  # longitude(sidereal), speed deg/day


RECKONING = "drik"  # "drik" | "surya_siddhanta" | "vakya"


def _traditional_module():
    """Return the sidereal (non-Drik) model module for the active reckoning."""
    if RECKONING == "surya_siddhanta":
        from engine import surya_siddhanta as mod
        return mod
    if RECKONING == "vakya":
        from engine import vakya as mod
        return mod
    return None


def _sm(jd):
    """(sun_lon, sun_speed, moon_lon, moon_speed) per active reckoning."""
    mod = _traditional_module()
    if mod is not None:
        dt = 1.0 / 1440.0  # 1-min finite difference for speed
        s0, m0 = mod.sun_moon(jd)
        s1, m1 = mod.sun_moon(jd + dt)
        ssp = (((s1 - s0 + 180) % 360) - 180) / dt
        msp = (((m1 - m0 + 180) % 360) - 180) / dt
        return s0, ssp, m0, msp
    s, ssp = _pos(jd, swe.SUN)
    m, msp = _pos(jd, swe.MOON)
    return s, ssp, m, msp


def _event(jd_ut_daystart, body, rise):
    # Standard almanac convention: upper limb + refraction (no DISC_CENTER bit).
    rsmi = swe.CALC_RISE if rise else swe.CALC_SET
    flg = swe.FLG_MOSEPH if USE_MOSHIER else swe.FLG_SWIEPH
    try:
        _, tret = swe.rise_trans(jd_ut_daystart, body, rsmi, GEO, 0.0, 0.0, flg)
        return tret[0]
    except Exception:
        return None


GEO = (0.0, 0.0, 0.0)  # set per call
_ONE_AT_A_TIME = threading.Lock()  # GEO, RECKONING and the ayanamsa are shared, and the API serves requests in threads


def _crossing(jd0, kind, step):
    """Find JD after jd0 when the anga phase reaches its next boundary.
    kind: 'tithi'|'karana'->(moon-sun); 'nak'->moon; 'yoga'->(moon+sun)."""
    def phase(jd):
        s, ssp, m, msp = _sm(jd)
        if kind == "nak":
            return m, msp
        if kind == "yoga":
            return (m + s) % 360.0, msp + ssp
        return (m - s) % 360.0, msp - ssp  # tithi/karana
    p0, rate = phase(jd0)
    idx = int(p0 // step)
    target = (idx + 1) * step
    jd = jd0 + ((target - p0) % 360.0) / max(rate, 0.1)
    for _ in range(40):
        p, rate = phase(jd)
        err = ((p - (target % 360.0) + 180.0) % 360.0) - 180.0
        if abs(err) < 1e-7:
            break
        jd -= err / max(rate, 0.1)
    return idx, jd


def _moon_sun(jd):
    s, ssp, m, msp = _sm(jd)
    return (m - s) % 360.0, msp - ssp


def _prev_newmoon(anchor):
    """JD of the most recent new moon (moon-sun elongation = 0) before anchor."""
    e0, _ = _moon_sun(anchor)
    jd = anchor - e0 / 12.19  # mean elongation rate deg/day
    for _ in range(40):
        p, rate = _moon_sun(jd)
        err = ((p + 180.0) % 360.0) - 180.0
        if abs(err) < 1e-7:
            break
        jd -= err / max(rate, 0.1)
    return jd


def _hm(jd_ut, tz):
    if jd_ut is None:
        return None
    frac = (jd_ut + tz / 24.0 + 0.5) % 1.0
    # Round the whole day's minutes, so 16:59.6 carries into 17:00 (and 23:59.6 into 00:00).
    return "%02d:%02d" % divmod(int(round(frac * 1440.0)) % 1440, 60)


def _seg(sr, ss, k):  # k 1-based part of 8
    d = (ss - sr) / 8.0
    return sr + (k - 1) * d, sr + k * d


def compute(year, month, day, lat, lon, tz, elevation=0.0, reckoning="drik"):
    with _ONE_AT_A_TIME:
        return _compute(year, month, day, lat, lon, tz, elevation, reckoning)


def _compute(year, month, day, lat, lon, tz, elevation, reckoning):
    global GEO, RECKONING
    GEO = (lon, lat, elevation)
    RECKONING = reckoning
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)

    jd_local_midnight = swe.julday(year, month, day, 0.0)
    jd_ut_daystart = jd_local_midnight - tz / 24.0

    sr = _event(jd_ut_daystart, swe.SUN, True)
    ss = _event(jd_ut_daystart, swe.SUN, False)
    mr = _event(jd_ut_daystart, swe.MOON, True)
    ms = _event(jd_ut_daystart, swe.MOON, False)
    anchor = sr if sr else jd_ut_daystart + 0.25

    sun_l, _, moon_l, _ = _sm(anchor)

    ti, ti_end = _crossing(anchor, "tithi", 12.0)
    na, na_end = _crossing(anchor, "nak", 360.0 / 27)
    yo, yo_end = _crossing(anchor, "yoga", 360.0 / 27)
    ka, ka_end = _crossing(anchor, "karana", 6.0)

    wd = (swe.day_of_week(swe.julday(year, month, day, 12.0)) + 1) % 7  # 0=Sun

    out = {
        "date": "%04d-%02d-%02d" % (year, month, day),
        "geo": {"lat": lat, "lon": lon, "tz": tz, "elev": elevation},
        "ayanamsa": "Lahiri", "reckoning": reckoning,
        "method": METHOD_LABEL.get(reckoning, METHOD_LABEL["drik"]) + (" [moshier]" if USE_MOSHIER and reckoning == "drik" else ""),
        "vara": {"index": wd + 1, "name": WD[wd]},
        "sunrise": _hm(sr, tz), "sunset": _hm(ss, tz),
        "moonrise": _hm(mr, tz), "moonset": _hm(ms, tz),
        "tithi": {"index": ti + 1, "name": TITHI[ti], "ends_at": _hm(ti_end, tz)},
        "nakshatra": {"index": na + 1, "name": NAK[na], "ends_at": _hm(na_end, tz)},
        "yoga": {"index": yo + 1, "name": YOGA[yo], "ends_at": _hm(yo_end, tz)},
        "karana": {"index": ka + 1, "name": KARANA[ka], "ends_at": _hm(ka_end, tz)},
        "sun_longitude": round(sun_l, 4), "moon_longitude": round(moon_l, 4),
        "sun_rashi": {"index": int(sun_l // 30) + 1, "name": RASHI[int(sun_l // 30)]},
        "moon_rashi": {"index": int(moon_l // 30) + 1, "name": RASHI[int(moon_l // 30)]},
    }

    # --- calendar (masa / paksha / samvat / bengali) ---
    paksha = "Shukla" if ti < 15 else "Krishna"
    sun_nm = _sm(_prev_newmoon(anchor))[0]
    amanta = (int(sun_nm // 30) + 1) % 12
    purnimanta = amanta if paksha == "Shukla" else (amanta + 1) % 12
    sr_idx = int(sun_l // 30)
    bangabda = year - 593 if (month > 4 or (month == 4 and day >= 15)) else year - 594
    out["paksha"] = paksha
    out["calendar"] = {
        "lunar_month_amanta": LUNAR_MONTH[amanta],
        "lunar_month_purnimanta": LUNAR_MONTH[purnimanta],
        "ritu": RITU[amanta // 2],
        "ayana": "Uttarayana" if sr_idx in (9, 10, 11, 0, 1, 2) else "Dakshinayana",
        "bengali_month": BENGALI_MONTH[sr_idx],
        "bengali_year_bangabda": bangabda,
        "vikram_samvat": year + 57,   # approx (varies by regional new-year)
        "shaka_samvat": year - 78,    # approx (Chaitra-based)
    }

    if sr and ss:
        rk = _seg(sr, ss, RAHU[wd]); ym = _seg(sr, ss, YAMA[wd]); gl = _seg(sr, ss, GULIKA[wd])
        out["rahu_kalam"] = {"start": _hm(rk[0], tz), "end": _hm(rk[1], tz)}
        out["yamaganda"] = {"start": _hm(ym[0], tz), "end": _hm(ym[1], tz)}
        out["gulika"] = {"start": _hm(gl[0], tz), "end": _hm(gl[1], tz)}
        noon = (sr + ss) / 2.0; mdur = (ss - sr) / 15.0
        out["abhijit"] = {"start": _hm(noon - mdur / 2, tz), "end": _hm(noon + mdur / 2, tz)}
        # day choghadiya (8 parts)
        start_name = CHOG_START[wd]; i0 = CHOG_ORDER.index(start_name)
        d = (ss - sr) / 8.0; chog = []
        for k in range(8):
            nm = CHOG_ORDER[(i0 + k) % 7]
            chog.append({"name": nm, "start": _hm(sr + k * d, tz), "end": _hm(sr + (k + 1) * d, tz)})
        out["choghadiya_day"] = chog

    # solar ingress (Sankranti) if the sun changes rashi during the day
    r0 = int(sun_l // 30)
    r1 = int(_sm(anchor + 1.0)[0] // 30)
    if r1 != r0:
        out["sankranti"] = RASHI[r1]

    from engine import festivals as _fest
    out["festivals"] = _fest.festivals(out)
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(compute(2023, 2, 5, 22.5726, 88.3639, 5.5), indent=2, ensure_ascii=False))
