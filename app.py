from flask import Flask, request, jsonify, send_from_directory, Response
from jhora import utils
from jhora.panchanga import drik
from jhora.horoscope.chart import charts

app = Flask(__name__)
NAMES = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke"]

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
        lat, lon, tz = float(a["lat"]), float(a["lon"]), float(a["tz"])
        if not 1800 <= y <= 2399:
            raise ValueError("Year must be 1800-2399")
        place = drik.Place("birth", lat, lon, tz)
        jd = utils.julian_day_number(drik.Date(y, m, d), (t[0], t[1], t[2]))
        drik.set_ayanamsa_mode("TRUE_PUSHYA")
        out = {}
        for n in (1, 9):
            rows = charts.divisional_chart(jd, place, divisional_chart_factor=n)[:10]
            out["D%d" % n] = [{"body": "As" if p == "L" else NAMES[p], "sign": int(r), "deg": float(g)} for p, (r, g) in rows]
        return jsonify(out)
    except Exception as e:
        return jsonify(error=str(e)), 400
