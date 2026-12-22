import os
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import jhora
from flask import Flask, request, jsonify, send_from_directory, Response
from jhora import utils
import extra
from jhora.panchanga import drik
from jhora.horoscope.chart import charts, ashtakavarga

def fetch_planet_files():
    folder = os.path.join(os.path.dirname(jhora.__file__), "data", "ephe")
    for name in ["sepl_18.se1", "semo_18.se1", "seas_18.se1"]:
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            urllib.request.urlretrieve("https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/" + name, path + ".part")
            os.replace(path + ".part", path)

fetch_planet_files()

app = Flask(__name__)
NAMES = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke"]
NAKS = ("Ashwini,Bharani,Krittika,Rohini,Mrigashira,Ardra,Punarvasu,Pushya,Ashlesha,Magha,Purva Phalguni,"
        "Uttara Phalguni,Hasta,Chitra,Swati,Vishakha,Anuradha,Jyeshtha,Mula,Purva Ashadha,Uttara Ashadha,"
        "Shravana,Dhanishta,Shatabhisha,Purva Bhadrapada,Uttara Bhadrapada,Revati").split(",")
DASHA = [("Ke", 7), ("Ve", 20), ("Su", 6), ("Mo", 10), ("Ma", 7), ("Ra", 18), ("Ju", 16), ("Sa", 19), ("Me", 17)]
YEAR = 365.24219  # days; matches PyJHora dasha dates

def nakshatra(lon):
    n, rest = divmod(lon % 360, 360 / 27)
    return int(n), int(rest // (360 / 108)) + 1, rest / (360 / 27)

TITHI="Pratipada,Dwitiya,Tritiya,Chaturthi,Panchami,Shashthi,Saptami,Ashtami,Navami,Dashami,Ekadashi,Dwadashi,Trayodashi,Chaturdashi".split(",")
YOGA="Vishkambha,Priti,Ayushman,Saubhagya,Shobhana,Atiganda,Sukarma,Dhriti,Shula,Ganda,Vriddhi,Dhruva,Vyaghata,Harshana,Vajra,Siddhi,Vyatipata,Variyana,Parigha,Shiva,Siddha,Sadhya,Shubha,Shukla,Brahma,Indra,Vaidhriti".split(",")
KARANA="Bava,Balava,Kaulava,Taitila,Garaja,Vanija,Vishti".split(",")

def panchanga(sun, moon, birth, place, jd):
    diff = (moon - sun) % 360
    t, k = int(diff // 12), int(diff // 6)
    tithi = "Purnima" if t == 14 else "Amavasya" if t == 29 else ("Shukla " if t < 15 else "Krishna ") + TITHI[t % 15]
    karana = "Kimstughna" if k == 0 else ["Shakuni", "Chatushpada", "Naga"][k - 57] if k >= 57 else KARANA[(k - 1) % 7]
    rise, sset = drik.sunrise(jd, place), drik.sunset(jd, place)
    day = birth - timedelta(days=1) if birth.hour + birth.minute / 60 < rise[0] else birth
    n, pada, _ = nakshatra(moon)
    return {"Tithi": tithi, "Vara": day.strftime("%A"), "Nakshatra": "%s, pada %d" % (NAKS[n], pada),
            "Yoga": YOGA[int(((sun + moon) % 360) // (360 / 27))], "Karana": karana,
            "Sunrise": str(rise[1]), "Sunset": str(sset[1])}

YOGINI = ["Mangala", "Pingala", "Dhanya", "Bhramari", "Bhadrika", "Ulka", "Siddha", "Sankata"]

def yogini(moon, birth):
    n, _, done = nakshatra(moon)
    first = (n + 3) % 8
    start = birth - timedelta(days=done * (first + 1) * YEAR)
    out = []
    for i in range(24):  # three 36-year cycles
        k = (first + i) % 8
        end = start + timedelta(days=(k + 1) * YEAR)
        if end > birth:
            out.append([YOGINI[k], max(start, birth).strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")])
        start = end
    return out

def arudhas(rows):
    sign = {r["body"]: r["sign"] for r in rows}
    lords = ["Ma", "Ve", "Me", "Mo", "Su", "Me", "Ve", "Ma", "Ju", "Sa", "Sa", "Ju"]
    out = []
    for i in range(12):
        house = (sign["As"] + i) % 12
        lord = sign[lords[house]]
        a = (2 * lord - house) % 12
        if (a - house) % 12 in (0, 6):
            a = (a + 9) % 12
        out.append(a)
    return out

def ashtaka(rows):
    houses = [[] for _ in range(12)]
    for r in rows:
        houses[r["sign"]].append("L" if r["body"] == "As" else str(NAMES.index(r["body"])))
    bav, sav, _ = ashtakavarga.get_ashtaka_varga(["/".join(h) for h in houses])
    return {"bav": [[int(v) for v in row] for row in bav], "sav": [int(v) for v in sav]}

def vimshottari(moon, birth):
    n, _, done = nakshatra(moon)
    start = birth - timedelta(days=done * DASHA[n % 9][1] * YEAR)
    out = []
    for i in range(9):
        k = (n + i) % 9
        lord, years = DASHA[k]
        sub, parts = start, []
        for j in range(9):
            l2, y2 = DASHA[(k + j) % 9]
            end = sub + timedelta(days=years * y2 / 120 * YEAR)
            if end > birth:
                p, third = sub, []
                for x in range(9):
                    l3, y3 = DASHA[(k + j + x) % 9]
                    stop = p + timedelta(days=years * y2 * y3 / 14400 * YEAR)
                    if stop > birth:
                        third.append({"lord": l3, "start": max(p, birth).strftime("%Y-%m-%d"), "end": stop.strftime("%Y-%m-%d")})
                    p = stop
                parts.append({"lord": l2, "start": max(sub, birth).strftime("%Y-%m-%d"), "end": end.strftime("%Y-%m-%d"), "sub": third})
            sub = end
        out.append({"lord": lord, "start": max(start, birth).strftime("%Y-%m-%d"), "end": sub.strftime("%Y-%m-%d"), "sub": parts})
        start = sub
    return out

@app.get("/")
def home():
    return send_from_directory(".", "index.html")

@app.get("/manifest.json")
def manifest():
    return send_from_directory(".", "manifest.json")

@app.get("/sw.js")
def sw():
    return send_from_directory(".", "sw.js")

@app.get("/icon-<int:s>.png")
def icon(s):
    return send_from_directory(".", "icon-192.png" if s == 192 else "icon-512.png")

@app.get("/chart")
def chart():
    try:
        a = request.args
        y, m, d = map(int, a["date"].split("-"))
        t = [int(x) for x in a["time"].split(":")] + [0]
        lat, lon = float(a["lat"]), float(a["lon"])
        if a.get("zone"):  # offset that applied on the birth date
            when = datetime(y, m, d, t[0], t[1], t[2], tzinfo=ZoneInfo(a["zone"]))
            tz = when.utcoffset().total_seconds() / 3600
        else:
            tz = float(a["tz"])
            if not -14 <= tz <= 14:
                raise ValueError("Time zone is in hours. For India type 5.5")
        if not 1800 <= y <= 2399:
            raise ValueError("Year must be 1800-2399")
        place = drik.Place("birth", lat, lon, tz)
        jd = utils.julian_day_number(drik.Date(y, m, d), (t[0], t[1], t[2]))
        ayan = a.get("ayanamsa", "LAHIRI")
        if ayan not in ("TRUE_PUSHYA", "LAHIRI", "TRUE_CITRA", "RAMAN", "KP"):
            raise ValueError("Unknown ayanamsa")
        drik.set_ayanamsa_mode(ayan)
        out = {}
        for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 16, 20, 24, 27, 30, 40, 45, 60, 81, 108, 144):
            rows = charts.divisional_chart(jd, place, divisional_chart_factor=n)[:10]
            out["D%d" % n] = [{"body": "As" if p == "L" else NAMES[p], "sign": int(r), "deg": float(g)} for p, (r, g) in rows]
        for r in out["D1"]:
            n, pada, _ = nakshatra(r["sign"] * 30 + r["deg"])
            r["nak"], r["pada"] = NAKS[n], pada
        moon = next(r for r in out["D1"] if r["body"] == "Mo")
        out["dasha"] = vimshottari(moon["sign"] * 30 + moon["deg"], datetime(y, m, d, t[0], t[1], t[2]))
        lon_of = {r["body"]: r["sign"] * 30 + r["deg"] for r in out["D1"]}
        out["panchanga"] = panchanga(lon_of["Su"], lon_of["Mo"], datetime(y, m, d, t[0], t[1], t[2]), place, jd)
        seven = sorted(out["D1"][1:8], key=lambda r: -r["deg"])
        out["karakas"] = [[k, r["body"]] for k, r in zip(["Atma", "Amatya", "Bhratri", "Matri", "Putra", "Gnati", "Dara"], seven)]
        out["yogini"] = yogini(lon_of["Mo"], datetime(y, m, d, t[0], t[1], t[2]))
        out["arudha"] = arudhas(out["D1"])
        out["ashtaka"] = ashtaka(out["D1"])
        out["yogas"] = extra.yogas(out["D1"])
        out["transits"] = extra.transits(out["D1"], place)
        out["shadbala"] = extra.shadbala(jd, place)
        resp = jsonify(out)
        resp.headers["X-TZ"] = str(round(tz, 4))
        return resp
    except Exception as e:
        return jsonify(error=str(e)), 400