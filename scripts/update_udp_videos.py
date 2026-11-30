#!/usr/bin/env python3
"""Genera udp-videos.json con los vídeos del canal Un Dato Pixelado y sus
visualizaciones. Sin claves: feed público del canal (lista de vídeos) y el
HTML público de cada vídeo (viewCount). Si algo falla, sale con error y no
toca el JSON anterior: la web se queda con el último dato bueno."""
import json, os, re, sys, time, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone

CHANNEL_ID = "UCHnzgxhGpffE2asgX_tNLlA"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
NS = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}

def get(url, tries=3):
    """Descarga con hasta 3 intentos (espera 5 s y 10 s entre ellos)."""
    for n in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as exc:
            if n == tries:
                sys.exit(f"fallo al descargar {url} tras {tries} intentos: {exc}")
            print(f"intento {n} fallido ({exc}); reintentando", file=sys.stderr)
            time.sleep(5 * n)

feed = ET.fromstring(get(FEED))
entries = feed.findall("atom:entry", NS)
if not entries:
    sys.exit("feed sin vídeos; no se actualiza")

videos = []
for e in entries:
    vid = e.find("yt:videoId", NS).text
    title = e.find("atom:title", NS).text
    published = e.find("atom:published", NS).text
    html = get(f"https://www.youtube.com/watch?v={vid}").decode("utf-8", "replace")
    m = re.search(r'"viewCount":"(\d+)"', html)
    if not m:
        sys.exit(f"sin viewCount para {vid}; no se actualiza")
    videos.append({
        "id": vid,
        "title": title,
        "views": int(m.group(1)),
        "published": published,
        "url": f"https://www.youtube.com/shorts/{vid}",
        "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
    })

videos.sort(key=lambda v: v["views"], reverse=True)
out = {
    "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "channel": "https://www.youtube.com/@undatopixelado",
    "videos": videos,
}
# Escritura atómica: nunca queda un JSON a medias.
with open("udp-videos.json.tmp", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
os.replace("udp-videos.json.tmp", "udp-videos.json")
print(f"ok: {len(videos)} vídeos")
