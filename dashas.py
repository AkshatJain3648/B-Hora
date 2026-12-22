"""Extra dasha systems from PyJHora, loaded only when asked for."""
import importlib
from datetime import datetime, timedelta
from jhora.panchanga import drik

PLANETS = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke"]
SIGNS = "Aries,Taurus,Gemini,Cancer,Leo,Virgo,Libra,Scorpio,Sagittarius,Capricorn,Aquarius,Pisces".split(",")
GRAHA = ("shodasottari dwadasottari dwisaptati panchottari sataatbika chathuraaseethi_sama karana_chathuraaseethi_sama "
         "shastihayani shattrimsa_sama yoga_vimsottari tara buddhi_gathi kaala moola naisargika "
         "tithi_ashtottari tithi_yogini ashtaka_varga")
RAASI = ("narayana kalachakra sudasa drig shoola niryaana_shoola brahma sthira mandooka navamsa lagnamsaka padhanadhamsa "
         "trikona yogardha paryaaya chakra chathurvidha_utthara karaka_kendraadhi kendradhi_rasi lagna_kendraadhi "
         "nirayana raashiyanka sandhya tara_lagna varnada")
SYSTEMS = {name: (kind, names) for kind, names_, names in [("graha", GRAHA, PLANETS), ("raasi", RAASI, SIGNS)]
           for name in names_.split()}

def get(system, birth, place):
    kind, names = SYSTEMS[system]
    module = importlib.import_module("jhora.horoscope.dhasa.%s.%s" % (kind, system))
    rows = module.get_dhasa_antardhasa(drik.Date(birth.year, birth.month, birth.day),
                                       (birth.hour, birth.minute, birth.second), place)
    if isinstance(rows, tuple):
        rows = rows[-1]
    starts = [datetime(s[0], s[1], s[2]) + timedelta(hours=s[3]) for _, s, _ in rows]
    name = lambda i: "Lagna" if i == "L" else names[int(i)]
    mahas, last = [], None
    for i, (lords, _, years) in enumerate(rows):
        start = starts[i]
        end = starts[i + 1] if i + 1 < len(rows) else start + timedelta(days=float(years) * 365.24219)
        if end <= birth:
            continue
        a, b = max(start, birth).strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
        if lords[0] != last:
            mahas.append({"lord": name(lords[0]), "start": a, "end": b, "sub": []})
            last = lords[0]
        mahas[-1]["end"] = b
        mahas[-1]["sub"].append({"lord": name(lords[1]), "start": a, "end": b})
    return mahas