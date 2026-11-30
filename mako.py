"""Holt die Live-Streams von mako (Keshet 12, Channel 24, Themenkanaele) und schreibt je eine .m3u8.

mako gibt die Hauptliste nur mit Ticket heraus (15 Minuten gueltig). Die
Varianten darin tragen einen 24-Stunden-Schluessel, der an den User-Agent
gebunden ist. Deshalb holt das Skript sie mit dem User-Agent, den die Apps fuer
diese Sender senden (#EXTVLCOPT:http-user-agent in der Senderliste), und
schreibt sie mit vollen Adressen in eigene Listen. Die Automation erneuert sie
alle paar Stunden. Scheitert ein Sender, bleibt seine alte Datei stehen.
"""
import json, re, sys, urllib.parse, urllib.request

UA = "Zapper/1.0"
BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"
# Datei, Stream-Adresse, Seite (nennt die aktuelle Adresse, falls mako sie aendert)
SENDER = [
    ("keshet12.m3u8", "https://mako-streaming.akamaized.net/stream/hls/live/20000821/k12rh-dvr/index.m3u8",
     "https://www.mako.co.il/mako-vod-live-tv/VOD-6540b8dcb64fd31006.htm"),
    ("channel24.m3u8", "https://mako-streaming.akamaized.net/evrideo/hls/live/20001278/ch24live/index.m3u8", None),
] + [(f"{name}.m3u8", f"https://mako-streaming.akamaized.net/evrideo/hls/live/20001278/{pfad}/index.m3u8", None) for name, pfad in (
    # Themenkanaele von Keshet/FreeTV (ohne eigene Seite bei mako)
    ("eretz_nehederet", "erets"), ("sabri_maranan", "savri"), ("free_comedy", "free_comedy"),
    ("free_drama", "free_drama"), ("free_music", "free_music"), ("free_food", "free_food"))]


def hole(url, ua, n=-1):
    anfrage = urllib.request.Request(url, headers={"User-Agent": ua, "Referer": "https://www.mako.co.il/"})
    with urllib.request.urlopen(anfrage, timeout=30) as r:
        return r.read(n).decode("utf-8", "replace")


def schreibe(datei, adresse, seite):
    if seite:
        try:        # die Seite bricht manchmal mitten in der Antwort ab - dann gilt die bekannte Adresse
            treffer = re.search(r'"contentUrl":"(https://[^"]+akamaized\.net/[^"?]+\.m3u8)', hole(seite, BROWSER))
            adresse = treffer[1] if treffer else adresse
        except Exception as e:
            print(datei, "Seite nicht gelesen, bekannte Adresse:", e)
    pfad = urllib.parse.urlsplit(adresse).path
    antwort = json.loads(hole("https://mass.mako.co.il/ClicksStatistics/entitlementsServicesV2.jsp?et=ngt&rv=AKAMAI&lp="
                              + urllib.parse.quote(pfad), BROWSER))
    liste = hole(f"{adresse}?{antwort['tickets'][0]['ticket']}", UA)
    # Kommentare wie „# variants“ weglassen, nur #EXT-Zeilen und Adressen behalten
    zeilen = [urllib.parse.urljoin(adresse, z) if not z.startswith("#") else z for z in liste.splitlines()
              if z and (not z.startswith("#") or z.startswith("#EXT"))]
    varianten = [z for z in zeilen if z.startswith("http")]
    if not varianten:
        raise ValueError("keine Varianten in der Antwort")
    # Wirft bei 403. Nur der Anfang: Keshets DVR-Liste ist ueber 400 KB, beim
    # ganzen Laden brach die Verbindung manchmal ab (IncompleteRead)
    hole(varianten[-1], UA, 2048)
    with open(datei, "w", encoding="utf-8") as f:
        f.write("\n".join(zeilen) + "\n")
    print(datei, len(varianten), "Varianten,", adresse)


fehler = 0
for datei, adresse, seite in SENDER:
    try:
        schreibe(datei, adresse, seite)
    except Exception as e:
        print(datei, "nicht erneuert:", e); fehler += 1
sys.exit(1 if fehler == len(SENDER) else 0)
