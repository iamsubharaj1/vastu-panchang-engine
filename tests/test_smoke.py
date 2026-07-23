"""Smoke test: known-good facts for 05 Feb 2023, Kolkata."""
from engine.panchang import compute


def test_known_date_kolkata():
    r = compute(2023, 2, 5, 22.5726, 88.3639, 5.5)
    assert r["vara"]["name"] == "Ravivara"        # 05 Feb 2023 was Sunday
    assert r["tithi"]["name"] == "Purnima"         # Maghi Purnima
    assert 1 <= r["nakshatra"]["index"] <= 27
    assert r["sunrise"] is not None
    assert r["sunset"] is not None


if __name__ == "__main__":
    test_known_date_kolkata()
    print("PASS")
