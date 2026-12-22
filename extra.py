"""Yogas, today's transits and Shadbala."""
from datetime import datetime, timedelta, timezone
from jhora import utils
from jhora.panchanga import drik
from jhora.horoscope.chart import strength

NAMES = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke"]

def yogas(rows):
    s = {r["body"]: r["sign"] for r in rows}
    house = lambda body, ref="As": (s[body] - s[ref]) % 12 + 1
    found = []
    for body, name, signs in [("Ma", "Ruchaka", (0, 7, 9)), ("Me", "Bhadra", (2, 5)), ("Ju", "Hamsa", (8, 11, 3)),
                              ("Ve", "Malavya", (1, 6, 11)), ("Sa", "Sasa", (9, 10, 6))]:
        if s[body] in signs and house(body) in (1, 4, 7, 10):
            found.append([name, body + " in own or exaltation sign, in a kendra from lagna"])
    if house("Ju", "Mo") in (1, 4, 7, 10):
        found.append(["Gajakesari", "Ju in a kendra from Mo"])
    if s["Su"] == s["Me"]:
        found.append(["Budha-Aditya", "Su and Me in one sign"])
    if s["Mo"] == s["Ma"]:
        found.append(["Chandra-Mangala", "Mo and Ma in one sign"])
    near = {house(b, "Mo") for b in ("Ma", "Me", "Ju", "Ve", "Sa")}
    name = "Durudhara" if {2, 12} <= near else "Sunapha" if 2 in near else "Anapha" if 12 in near else "Kemadruma"
    found.append([name, "From planets in the 2nd and 12th from Mo (basic rule, no cancellations)"])
    if any(house(b, ref) == 10 for b in ("Ju", "Ve", "Me") for ref in ("As", "Mo")):
        found.append(["Amala", "Ju, Ve or Me in the 10th from lagna or Mo"])
    return found

def transits(rows, place):
    s = {r["body"]: r["sign"] for r in rows}
    now = datetime.now(timezone.utc) + timedelta(hours=place.timezone)
    jd = utils.julian_day_number(drik.Date(now.year, now.month, now.day), (now.hour, now.minute, 0))
    out = [{"body": NAMES[p], "sign": int(r), "deg": float(g), "fromAs": (r - s["As"]) % 12 + 1,
            "fromMo": (r - s["Mo"]) % 12 + 1} for p, (r, g) in drik.dhasavarga(jd, place, divisional_chart_factor=1)[:9]]
    return {"date": now.strftime("%Y-%m-%d"), "rows": out, "sadeSati": out[6]["fromMo"] in (12, 1, 2)}

def shadbala(jd, place):
    rows = strength.shad_bala(jd, place)
    labels = ["Sthana", "Kala", "Dig", "Cheshta", "Naisargika", "Drik", "Total", "Rupas", "Ratio"]
    return [[NAMES[i]] + [[labels[k], float(rows[k][i])] for k in range(9)] for i in range(7)]

def other_dashas(y, m, d, t, place):
    """Ashtottari and Chara dasha from PyJHora, grouped as maha > antar."""
    from jhora.horoscope.dhasa.graha import ashtottari
    from jhora.horoscope.dhasa.raasi import chara
    signs = "Aries,Taurus,Gemini,Cancer,Leo,Virgo,Libra,Scorpio,Sagittarius,Capricorn,Aquarius,Pisces".split(",")
    birth = datetime(y, m, d, t[0], t[1], t[2])
    out = {}
    for title, module, names in [("Ashtottari", ashtottari, NAMES), ("Chara", chara, signs)]:
        rows = module.get_dhasa_antardhasa(drik.Date(y, m, d), (t[0], t[1], t[2]), place)
        mahas, last = [], None
        for (md, ad), s, years in rows:
            start = datetime(s[0], s[1], s[2]) + timedelta(hours=s[3])
            end = start + timedelta(days=years * 365.24219)
            if end <= birth:
                continue
            a, b = max(start, birth).strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
            if md != last:
                mahas.append({"lord": names[md], "start": a, "end": b, "sub": []})
                last = md
            mahas[-1]["end"] = b
            mahas[-1]["sub"].append({"lord": names[ad], "start": a, "end": b})
        out[title] = mahas
    return out

def day_periods(birth, rise, sset):
    """Rahu kalam, Yamaganda and Gulika for the daytime of the birth date."""
    wd = (birth.weekday() + 1) % 7  # Sunday = 0
    part = (sset - rise) / 8
    clock = lambda h: "%02d:%02d" % divmod(round(h * 60), 60)
    return {name: clock(rise + (seg[wd] - 1) * part) + " to " + clock(rise + seg[wd] * part)
            for name, seg in [("Rahu kalam", [8, 2, 7, 5, 6, 4, 3]), ("Yamaganda", [5, 4, 3, 2, 1, 7, 6]),
                              ("Gulika kalam", [7, 6, 5, 4, 3, 2, 1])]}

def points(rows, birth, jd, place):
    """Solar upagrahas, special lagnas and common sahams, as [name, longitude]."""
    lon = {r["body"]: r["sign"] * 30 + r["deg"] for r in rows}
    hour = birth.hour + birth.minute / 60 + birth.second / 3600
    rise, sset = drik.sunrise(jd, place)[0], drik.sunset(jd, place)[0]
    night = hour < rise or hour > sset
    # sunrise that started this Vedic day
    day = birth - timedelta(days=1) if hour < rise else birth
    rjd = utils.julian_day_number(drik.Date(day.year, day.month, day.day), (6, 0, 0))
    r = drik.sunrise(rjd, place)[0]
    at_rise = utils.julian_day_number(drik.Date(day.year, day.month, day.day), (0, 0, 0)) + r / 24
    sun_rise = drik.sidereal_longitude(at_rise - place.timezone / 24, 0)
    mins = (hour - r + (24 if hour < rise else 0)) * 60
    dhuma = (lon["Su"] + 400 / 3) % 360
    vyati = (360 - dhuma) % 360
    parivesha = (vyati + 180) % 360
    indra = (360 - parivesha) % 360
    upa = [["Dhuma", dhuma], ["Vyatipata", vyati], ["Parivesha", parivesha], ["Indrachapa", indra],
           ["Upaketu", (indra + 50 / 3) % 360]]
    lagnas = [[n, (sun_rise + mins * speed) % 360] for n, speed in
              [("Bhava lagna", .25), ("Hora lagna", .5), ("Ghati lagna", 1.25)]]

    def saham(a, b, c, reverse=True):
        if night and reverse:
            a, b = b, a
        value = a - b + c
        if (c - b) % 360 > (a - b) % 360:  # c is not between b and a
            value += 30
        return value % 360

    asc = lon["As"]
    punya = saham(lon["Mo"], lon["Su"], asc)
    sahams = [["Punya", punya], ["Vidya", saham(lon["Su"], lon["Mo"], asc)], ["Yasas", saham(lon["Ju"], punya, asc)],
              ["Vivaha", saham(lon["Ve"], lon["Sa"], asc, False)], ["Karma", saham(lon["Ma"], lon["Me"], asc)]]
    return {"Special lagnas": lagnas, "Upagrahas": upa, "Sahams": sahams}

def kp(rows):
    """KP star lord, sub lord and sub-sub lord for each body."""
    lords = [("Ke", 7), ("Ve", 20), ("Su", 6), ("Mo", 10), ("Ma", 7), ("Ra", 18), ("Ju", 16), ("Sa", 19), ("Me", 17)]
    out = []
    for r in rows:
        n, rest = divmod((r["sign"] * 30 + r["deg"]) % 360, 360 / 27)
        first, frac, chain = int(n) % 9, rest / (360 / 27), []
        chain.append(lords[first][0])
        for _ in range(2):
            done = 0
            for i in range(9):
                k = (first + i) % 9
                share = lords[k][1] / 120
                if frac < done + share or i == 8:
                    break
                done += share
            chain.append(lords[k][0])
            first, frac = k, (frac - done) / share
        out.append([r["body"]] + chain)
    return out

def end_times(jd, place):
    """When the current tithi, nakshatra, yoga and karana end (local time)."""
    start = jd - place.timezone / 24
    lon = lambda u, p: drik.sidereal_longitude(u, p)
    kinds = {"Tithi": lambda u: (lon(u, 1) - lon(u, 0)) % 360 // 12,
             "Nakshatra": lambda u: lon(u, 1) // (360 / 27),
             "Yoga": lambda u: (lon(u, 1) + lon(u, 0)) % 360 // (360 / 27),
             "Karana": lambda u: (lon(u, 1) - lon(u, 0)) % 360 // 6}
    y, m, d, h = utils.jd_to_gregorian(jd)
    local = datetime(y, m, d) + timedelta(hours=h)
    out = {}
    for name, index in kinds.items():
        first, lo, hi = index(start), start, start + 1 / 24
        while index(hi) == first and hi - start < 3:
            lo, hi = hi, hi + 1 / 24
        for _ in range(20):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if index(mid) == first else (lo, mid)
        out[name + " ends"] = (local + timedelta(days=hi - start)).strftime("%d %b, %H:%M")
    return out

def kp_cusps(jd, place):
    """Placidus house cusps in the selected ayanamsa, with KP lords."""
    import swisseph as swe
    try:
        cusps = swe.houses_ex(jd - place.timezone / 24, place.latitude, place.longitude, b"P", swe.FLG_SIDEREAL)[0]
    except swe.Error:
        return []  # Placidus is undefined near the poles
    return kp([{"body": "H%d" % (i + 1), "sign": int(c // 30), "deg": c % 30} for i, c in enumerate(cusps[:12])])