"""
Beni Madhab Seal calibration (Kolkata, 2026 / Bangabda 1433).
12 days transcribed from the physical Beni Madhab Seal Full Panjika, spanning
Jul/Aug/Oct/Nov (two seasons). The surya_siddhanta profile is fit to these:
constants MOON_BIAS=2.585, SUN_BIAS=0.297 give avg ~8 min/field, 0 name mismatches.
Add more days to refine further.
"""
from engine.panchang import compute

# date -> (tithi, nakshatra) NAMES from the printed panjika
GROUND_TRUTH = {
    (2026, 7, 16): ("Shukla Dwitiya", "Ashlesha"),
    (2026, 7, 17): ("Shukla Tritiya", "Magha"),
    (2026, 7, 18): ("Shukla Chaturthi", "Purva Phalguni"),
    (2026, 8, 18): ("Shukla Shashthi", "Chitra"),
    (2026, 10, 26): ("Purnima", "Ashwini"),
    (2026, 10, 28): ("Krishna Dwitiya", "Krittika"),
    (2026, 10, 29): ("Krishna Chaturthi", "Rohini"),
    (2026, 10, 30): ("Krishna Panchami", "Mrigashira"),
    (2026, 10, 31): ("Krishna Shashthi", "Ardra"),
    (2026, 11, 1): ("Krishna Saptami", "Punarvasu"),
    (2026, 11, 2): ("Krishna Ashtami", "Pushya"),
    (2026, 11, 3): ("Krishna Navami", "Ashlesha"),
}


def test_bms_names_match():
    for (y, m, d), (ti, na) in GROUND_TRUTH.items():
        r = compute(y, m, d, 22.5726, 88.3639, 5.5, reckoning="surya_siddhanta")
        assert r["tithi"]["name"] == ti, (y, m, d, r["tithi"]["name"], ti)
        assert r["nakshatra"]["name"] == na, (y, m, d, r["nakshatra"]["name"], na)


if __name__ == "__main__":
    test_bms_names_match()
    print("PASS - SS matches Beni Madhab Seal tithi+nakshatra names on all 12 calibration days")
