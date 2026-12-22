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
