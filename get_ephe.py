# Runs once during the Render build: downloads planet data files PyJHora needs
import os, urllib.request, jhora
d = os.path.join(os.path.dirname(jhora.__file__), "data", "ephe")
for f in ["sepl_18.se1", "semo_18.se1", "seas_18.se1"]:
    urllib.request.urlretrieve("https://raw.githubusercontent.com/aloistr/swisseph/master/ephe/" + f, os.path.join(d, f))
    print("got", f, os.path.getsize(os.path.join(d, f)))
