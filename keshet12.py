"""Holt den Live-Stream von Keshet 12 (mako) und schreibt keshet12.m3u8.

mako gibt die Hauptliste nur mit Ticket heraus (15 Minuten gueltig). Die
Varianten darin tragen einen 24-Stunden-Schluessel, der an den User-Agent
gebunden ist. Deshalb holt das Skript sie mit dem User-Agent, den die Apps fuer
diesen Sender senden (#EXTVLCOPT:http-user-agent in der Senderliste), und
schreibt sie mit vollen Adressen in eine eigene Liste. Die Automation erneuert
sie alle paar Stunden.
"""
import json, re, sys, urllib.parse, urllib.request

UA = "Zapper/1.0"
SEITE = "https://www.mako.co.il/mako-vod-live-tv/VOD-6540b8dcb64fd31006.htm"
ERSATZ = "https://mako-streaming.akamaized.net/stream/hls/live/20000821/k12rh-dvr/index.m3u8"
BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"


def hole(url, ua):
    anfrage = urllib.request.Request(url, headers={"User-Agent": ua, "Referer": "https://www.mako.co.il/"})
    with urllib.request.urlopen(anfrage, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


# Die Seite nennt die aktuelle Stream-Adresse; aendert mako sie, folgt das Skript
treffer = re.search(r'"contentUrl":"(https://[^"]+akamaized\.net/[^"?]+\.m3u8)', hole(SEITE, BROWSER))
adresse = treffer[1] if treffer else ERSATZ
pfad = urllib.parse.urlsplit(adresse).path
antwort = json.loads(hole("https://mass.mako.co.il/ClicksStatistics/entitlementsServicesV2.jsp?et=ngt&rv=AKAMAI&lp="
                          + urllib.parse.quote(pfad), BROWSER))
ticket = antwort["tickets"][0]["ticket"]
liste = hole(f"{adresse}?{ticket}", UA)

zeilen = [urllib.parse.urljoin(adresse, z) if z and not z.startswith("#") else z for z in liste.splitlines()]
varianten = [z for z in zeilen if z.startswith("http")]
if not varianten:
    sys.exit("keine Varianten in der Antwort")
hole(varianten[-1], UA)          # wirft bei 403, dann bleibt die alte Datei stehen
with open("keshet12.m3u8", "w", encoding="utf-8") as f:
    f.write("\n".join(zeilen) + "\n")
print(len(varianten), "Varianten,", adresse)
