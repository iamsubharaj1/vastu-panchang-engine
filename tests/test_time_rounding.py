"""Minutes that round up to 60 must carry into the hour."""
from engine.panchang import _hm, compute


def _jd(hours):
    """A Julian day whose clock time (tz 0) is `hours`."""
    return 2461400.5 + hours / 24.0


def test_minutes_carry_into_the_hour():
    assert _hm(_jd(16 + 59.6 / 60), 0) == "17:00"
    assert _hm(_jd(16 + 59.4 / 60), 0) == "16:59"
    assert _hm(_jd(9 + 59.7 / 60), 0) == "10:00"


def test_carry_past_midnight():
    assert _hm(_jd(23 + 59.6 / 60), 0) == "00:00"


def test_ordinary_times_and_missing():
    assert _hm(_jd(6 + 14.2 / 60), 0) == "06:14"
    assert _hm(_jd(0), 0) == "00:00"
    assert _hm(None, 0) is None


def test_kolkata_sunset_26_dec_2026():
    r = compute(2026, 12, 26, 22.5726, 88.3639, 5.5)
    assert r["sunset"] == "17:00"
    assert r["choghadiya_day"][-1]["end"] == "17:00"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("PASS")
