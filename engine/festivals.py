"""
Festival rule engine. Given a computed panchang (one day), return the festivals
that fall on it. Rules key off tithi index (1-30), paksha, lunar month, nakshatra.

These are engine DEFAULTS. In production, `festival_rules` (CRM-editable, per
panjika profile) can add/override per region — regional panjikas diverge here,
so the CRM is the source of truth; this module is the sensible baseline.

Tithi index: 1..15 = Shukla Pratipada..Purnima ; 16..30 = Krishna Pratipada..Amavasya.
So Krishna Ashtami = 23, Krishna Chaturdashi = 29, Amavasya = 30.
"""

# (lunar_month_amanta, tithi_index, festival) — major solar/lunar festivals
MAJOR = [
    ("Chaitra", 9, "Rama Navami"),
    ("Chaitra", 15, "Hanuman Jayanti"),
    ("Vaishakha", 3, "Akshaya Tritiya"),
    ("Jyeshtha", 15, "Vat Purnima / Jyeshtha Purnima"),
    ("Ashadha", 2, "Rath Yatra"),
    ("Ashadha", 11, "Devshayani Ekadashi"),
    ("Ashadha", 15, "Guru Purnima"),
    ("Shravana", 15, "Raksha Bandhan / Jhulan Purnima"),
    ("Bhadrapada", 4, "Ganesh Chaturthi"),
    ("Bhadrapada", 23, "Krishna Janmashtami"),
    ("Ashwina", 30, "Mahalaya Amavasya"),
    ("Ashwina", 15, "Kojagari Lakshmi Purnima"),
    ("Kartika", 13, "Dhanteras"),
    ("Kartika", 29, "Kali Puja / Naraka Chaturdashi"),
    ("Kartika", 30, "Diwali (Kartika Amavasya)"),
    ("Kartika", 2, "Bhai Dooj"),
    ("Margashirsha", 11, "Utpanna Ekadashi"),
    ("Pausha", 15, "Pausha Purnima"),
    ("Magha", 5, "Vasant Panchami / Saraswati Puja"),
    ("Magha", 15, "Magha Purnima"),
    ("Magha", 29, "Maha Shivaratri"),
    ("Phalguna", 15, "Holi / Dol Purnima"),
    ("Phalguna", 16, "Holika Dahan"),
]

# Durga Puja (Bengali) — Ashwina Shukla Shashthi..Dashami
DURGA = {6: "Durga Shashthi", 7: "Durga Saptami", 8: "Durga Ashtami", 9: "Durga Navami", 10: "Vijaya Dashami"}


def festivals(pan):
    t = pan["tithi"]["index"]
    am = pan["calendar"]["lunar_month_amanta"]
    out = []

    # recurring monthly observances
    if t in (11, 26):
        out.append(("Shukla" if t == 11 else "Krishna") + " Ekadashi")
    if t in (13, 28):
        out.append("Pradosh Vrat")
    if t in (4, 19):
        out.append("Vinayaka Chaturthi" if t == 4 else "Sankashti Chaturthi")
    if t == 15:
        out.append("Purnima")
    if t == 30:
        out.append("Amavasya")

    # Navaratri / Durga Puja (Ashwina Shukla)
    if am == "Ashwina":
        if 1 <= t <= 9:
            out.append("Navaratri Day %d" % t)
        if t in DURGA:
            out.append(DURGA[t])

    # major named festivals
    for month, ti, name in MAJOR:
        if am == month and t == ti:
            out.append(name)

    # sankranti (added by the engine when a solar ingress falls on the day)
    if pan.get("sankranti"):
        out.append("%s Sankranti" % pan["sankranti"])

    # de-dup, keep order
    seen, res = set(), []
    for f in out:
        if f not in seen:
            seen.add(f); res.append(f)
    return res
