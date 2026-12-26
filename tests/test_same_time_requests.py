"""Requests for different cities and reckonings at the same moment must not mix."""
from concurrent.futures import ThreadPoolExecutor

from engine.panchang import compute

ASKS = [
    ((2026, 12, 26, 22.5726, 88.3639, 5.5), "surya_siddhanta"),
    ((2026, 12, 26, 28.6139, 77.2090, 5.5), "drik"),
    ((2026, 12, 26, 13.0827, 80.2707, 5.5), "vakya"),
]


def test_answers_do_not_mix():
    want = [compute(*a, reckoning=r) for a, r in ASKS]

    def ask(i):
        a, r = ASKS[i % 3]
        return compute(*a, reckoning=r) == want[i % 3]

    with ThreadPoolExecutor(8) as pool:
        assert all(pool.map(ask, range(3000)))


if __name__ == "__main__":
    test_answers_do_not_mix()
    print("PASS")
