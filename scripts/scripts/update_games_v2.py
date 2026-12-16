#!/usr/bin/env python3
"""Mise a jour incrementale du JSON des jeux (apkvision ports).
- ajoute seulement les NOUVEAUX jeux (catalogue parcouru jusqu'aux jeux deja connus)
- --recheck : reverifie lentement les liens de telechargement existants
- --steam : complete les captures manquantes avec Steam (aussi utilise en secours par --repair ; STEAM=0 pour couper)
- --repair : retrouve les liens ET captures manquants ; --repair --reverify retest aussi tous les liens (Colab : sans limite)
- liens : TOUS les fichiers (apk, xapk, obb/cache, pkg, dll, zip, 7z, rar, iso, exe, ipa...) ; --links reconstruit ceux des jeux sans links_ok
- captures d'ecran : 1 a 4 images du carrousel "Screenshots" dans "images" + "shots_ok": true
  (nouveaux jeux : automatique ; anciens jeux sans shots_ok : rattrapes par --full ou --shots)
Regles de securite : ne jamais reduire le nombre de jeux, ne rien ecrire si trop d'echecs."""
import argparse, json, os, re, sys, time
from difflib import SequenceMatcher
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

JSON_PATH = Path(os.environ.get("JSON_PATH", "json/apkvision4.json"))
CATALOG = "https://apkvision.org/ports/"
HEAD = {"Referer": "https://apkvision.org/"}
session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
                        "Accept-Language": "en-US,en;q=0.9"})
DL = re.compile(r"https?://dl2?\.apkvision\.(?:org|net)/[^\s\"'<>\\)]+", re.I)
SIZE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(KB|MB|GB)\b", re.I)
ARCH = {"arm64-v8a", "armeabi-v7a", "x86", "x86_64"}
PAUSE = float(os.environ.get("PAUSE", "2.0"))
MAX_SHOTS = 4
# captures du carrousel : https://img.apkvision.org/<dossier>/<nom>-N.webp
SHOT = re.compile(r"https?://img\.apkvision\.org/([^/\"'\s<>\\)]+)/([^\"'\s<>\\),/]+?-\d+\.(?:webp|jpe?g|png|avif))(?![\w-])", re.I)

def get(url, tries=6):
    for i in range(tries):
        try:
            r = session.get(url, timeout=25, headers=HEAD)
            if r.status_code == 200:
                r.encoding = "utf-8"; return r.text
            if r.status_code == 404: return None
            wait = 10 * (i + 1) if r.status_code == 429 else 3 * (i + 1)
            print(f"  HTTP {r.status_code} sur {url} (attente {wait}s)", flush=True); time.sleep(wait)
        except requests.RequestException:
            time.sleep(3 * (i + 1))
    return None

def check(url, tries=6):
    info = {"verified": False, "status": None, "bytes": None}
    for i in range(tries):
        try:
            r = session.head(url, timeout=25, allow_redirects=True, headers=HEAD)
            if r.status_code in (403, 405, 501):
                r = session.get(url, timeout=25, stream=True, allow_redirects=True, headers=HEAD); r.close()
            info["status"] = r.status_code
            cl = r.headers.get("Content-Length"); info["bytes"] = int(cl) if cl and cl.isdigit() else None
            if r.status_code == 429: time.sleep(8 * (i + 1)); continue
            info["verified"] = r.status_code == 200; return info
        except requests.RequestException:
            info["status"] = "erreur"; time.sleep(3 * (i + 1))
    return info

# ---------------------------------------------------------------- catalogue
def card_info(a):
    t = lambda c: (a.select_one(f".apk-games-card__{c}") or None)
    href = a.get("href"); parts = href.rstrip("/").split("/"); im = a.select_one("img")
    thumb = (im.get("src") or im.get("data-src")) if im else None
    if thumb and thumb.startswith("data:"): thumb = im.get("data-src")
    g = lambda c: t(c).get_text(strip=True) if t(c) else None
    return {"thumbnail": thumb, "id": int(a["data-game-id"]) if a.get("data-game-id") else None,
            "title": g("title"), "url": href, "genre": parts[4] if len(parts) == 6 else None,
            "edition": g("edition"), "version": g("version")}

def catalogue(known_versions, full=False, max_pages=40):
    """-> (nouveaux jeux, jeux connus dont la version a change). full=True : lit TOUTES les pages."""
    new, changed, seen = [], [], set()
    for page in range(1, max_pages + 1):
        html = get(CATALOG if page == 1 else f"{CATALOG}page/{page}/")
        if not html: break
        cards = BeautifulSoup(html, "html.parser").select("a.apk-games-card")
        if not cards: break
        n_new = n_chg = 0
        for a in cards:
            href = a.get("href")
            if not href or href in seen: continue
            seen.add(href); info = card_info(a)
            if href not in known_versions: new.append(info); n_new += 1
            elif info["version"] and known_versions[href] != info["version"]: changed.append(info); n_chg += 1
        print(f"Catalogue page {page} : {len(cards)} cartes | {n_new} nouvelles | {n_chg} mises a jour", flush=True)
        if not full and n_new == 0 and n_chg == 0: break
        time.sleep(PAUSE)
    return new, changed

# ------------------------------------------------------------------- captures
def extract_shots(html):
    """-> (0 a 4 URLs, carrousel_trouve). Sans carrousel : og:image (minimum 1), shots_ok reste faux."""
    h = html.replace("\\/", "/").replace("&amp;", "&")
    hits = [(m.group(1), m.group(0)) for m in SHOT.finditer(h)]
    if hits:
        folder = Counter(f for f, _ in hits).most_common(1)[0][0]       # dossier du jeu (pas les jeux lies)
        return list(dict.fromkeys(u for f, u in hits if f == folder))[:MAX_SHOTS], True
    soup = BeautifulSoup(html, "html.parser")
    for m in soup.find_all("meta", attrs={"property": "og:image"}) + soup.find_all("meta", attrs={"name": "twitter:image"}):
        if m.get("content"): return [m["content"]], False
    return [], False

def put_shots(g, shots, ok):
    g["images"] = shots; g["shots_ok"] = ok
    if "new_game_status" in g: g["new_game_status"] = g.pop("new_game_status")   # reste le dernier champ

def backfill_shots(data):
    """jeux sans shots_ok=true -> recupere les captures. Un echec reseau laisse le jeu inchange."""
    todo = [g for g in data["games"] if g.get("url") and not g.get("shots_ok")]
    print(f"{len(todo)} jeu(x) sans captures verifiees", flush=True); ok = weak = 0
    for g in todo:
        time.sleep(PAUSE); html = get(g["url"])
        if not html: print(f"  ! fiche illisible : {g['title']}", flush=True); continue
        shots, found = extract_shots(html)
        if found: put_shots(g, shots, True); ok += 1
        elif shots and g.get("images") != shots: put_shots(g, shots, False); weak += 1
    print(f"captures : {ok} ok, {weak} image de secours", flush=True)

# ------------------------------------------------------------------- fiche
def lines_of(soup): return [l.strip() for l in soup.get_text("\n", strip=True).split("\n") if l.strip()]

def parse_fiche(html, base):
    soup = BeautifulSoup(html, "html.parser"); lines = lines_of(soup); text = "\n".join(lines); out = {}
    meta = soup.find("meta", attrs={"property": "og:description"}) or soup.find("meta", attrs={"name": "description"})
    desc = meta["content"].strip() if meta and meta.get("content") else None
    out["description"] = desc; out["short_description"] = desc
    m = re.search(r"(\d(?:[.,]\d+)?)\s*/\s*5\s*\(\s*([\d,. ]+)\s*votes?\)", text, re.I)
    out["rating"] = {"value": float(m.group(1).replace(",", ".")), "votes": int(re.sub(r"\D", "", m.group(2)) or 0) or None, "scale": 5} if m else None
    m = re.search(r"Works\?\s*([\d,]+)\s*votes?\s*(\d+)\s*%", text, re.I)
    out["works_percent"] = {"votes": int(m.group(1).replace(",", "")), "percent": int(m.group(2))} if m else None
    info = {}
    for i, l in enumerate(lines[:-1]):
        for lab, k in (("developer", "developer"), ("os version", "os_version")):
            if l.lower() == lab and k not in info: info[k] = lines[i + 1]
    out["developer"] = info.get("developer")
    archs = [l for l in lines if l.lower() in ARCH]                # lignes EXACTES : evite les commentaires
    out["min_config"] = {"os_version": info.get("os_version"), "other_requirements": list(dict.fromkeys(archs))}
    btns = []
    for a in soup.find_all("a", href=True):
        u = urljoin(base, a["href"]); txt = a.get_text(" ", strip=True)
        if re.search(r"/download/[^/]+/?$", urlparse(u).path) and re.search(r"download", txt, re.I) and u not in [b[0] for b in btns]:
            btns.append((u, txt))
    return out, btns

# ------------------------------------------------------------------- LIENS (types: apk, xapk, obb/cache, pkg, dll, zip, 7z, rar, iso, exe, ipa... : tout)
def ext_of(url):
    m = re.search(r"\.([A-Za-z0-9]{1,6})$", urlparse(url).path)
    return m.group(1).upper() if m else None

KNOWN = {"APK", "XAPK", "OBB", "PKG", "ZIP", "7Z", "RAR", "ISO", "DLL", "EXE", "IPA", "XZ", "ROMFS", "BIN", "TAR", "GZ", "NSP", "XCI"}

def is_site_file(url):
    """fichier heberge par apkvision (dl.apkvision.org/net, dl2...) ; sinon hebergeur externe (pixeldrain, gofile, drive...)."""
    return bool(re.match(r"dl2?\.apkvision\.(org|net)$", urlparse(url).netloc.lower()))

def ftype(label, url=""):
    """type du fichier : extension de l'URL (fichiers apkvision) ; hebergeurs externes : dernier mot du libelle ('... GB · ZIP')."""
    m = re.search(r"[·\s]([A-Za-z0-9]{2,5})\s*$", (label or "").strip()); tok = m.group(1).upper() if m else None
    if url and not is_site_file(url) and tok in KNOWN: return tok
    e = ext_of(url)
    return e or tok or "OTHER"

def check_any(url, tries=6):
    """fichiers apkvision : verification complete. Hebergeurs externes (page web, pas fichier) : on ne declare mort que sur 404/410."""
    if is_site_file(url): return check(url, tries)
    info = check(url, 2); info["bytes"] = None
    info["verified"] = info["status"] not in (404, 410)
    return info

def file_size(text):
    m = SIZE.search(text or ""); return m.group(0) if m else None

def fiche_buttons(html, base):
    """boutons Download de la fiche -> [(url page /download/, texte)]"""
    btns = []
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        u = urljoin(base, a["href"]); txt = a.get_text(" ", strip=True)
        if re.search(r"/download/[^/]+/?$", urlparse(u).path) and re.search(r"download", txt, re.I) and u not in [b[0] for b in btns]:
            btns.append((u, txt))
    return btns

def download_files(btns):
    """pages /download/ -> TOUS les liens dl.apkvision (serveurs 1 et 2). -> (liens, toutes_les_pages_lues)"""
    links, seen, ok = [], set(), True
    for u, txt in btns:
        time.sleep(PAUSE); h = get(u)
        if not h: ok = False; continue
        h = h.replace("\\/", "/").replace("&amp;", "&"); found = {}
        for a in BeautifulSoup(h, "html.parser").find_all("a", href=True):
            hu = urljoin(u, a["href"])
            if DL.match(hu): found[hu] = a.get_text(" ", strip=True)
        for hu in DL.findall(h): found.setdefault(hu.rstrip(".,;"), "")
        for a in BeautifulSoup(h, "html.parser").select("a.fdl-btn[href]"):      # boutons vers hebergeurs externes (pixeldrain, gofile, drive, mega...)
            hu = a["href"].strip()
            if hu.startswith("http") and not urlparse(hu).netloc.lower().endswith("apkvision.org"):
                found.setdefault(hu, a.get_text(" ", strip=True))
        is_obb = bool(re.search(r"obb|cache", txt, re.I))
        for hu, lab in found.items():
            if hu in seen: continue
            seen.add(hu); full = lab or txt; t = ftype(full, hu)
            links.append({"label": full, "url": hu, "type": "obb" if is_obb and t not in ("APK", "XAPK") else t.lower(),
                          "file": t, "button": txt, **check_any(hu), "size": file_size(full) or file_size(txt)})
    return links, ok

def size_info(g, btns):
    sc = []
    for u, txt in btns:
        s = file_size(txt)
        if s: sc.append({"text-obb": txt, "size-obb": s} if re.search(r"obb|cache", txt, re.I) else {"text": txt, "size": s})
    g["size_candidates"] = sc
    g["download_size"] = next((s["size"] for s in sc if "size" in s), None)
    g["obb_expected"] = any("text-obb" in s for s in sc)

HOST_PREF = ("pixeldrain", "mega", "mediafire", "drive.google", "gofile")
def _host_rank(u):
    if is_site_file(u): return 0 if urlparse(u).netloc.lower().startswith("dl.") else 1
    h = urlparse(u).netloc.lower()
    return 2 + next((i for i, k in enumerate(HOST_PREF) if k in h), len(HOST_PREF))
def _key(l):
    if is_site_file(l["url"]):
        p = urlparse(l["url"]); return (re.sub(r"^dl2?\.", "", p.netloc.lower()), p.path)
    return ("ext", l.get("button") or re.sub(r"\s*·\s*[^·]*?(?=\s\d)", "", l.get("label", "")), l["file"])   # miroirs d'un meme bouton
def _rank(l): return (0 if l.get("verified") else 1, _host_rank(l["url"]))

def derive(g):
    """champs derives des download_links : emu_link, obb_link, data_links (TOUT sauf apk/xapk, serveur 2 en 'mirror'), flags."""
    links = g.get("download_links") or []
    for l in links:
        if not l.get("file") or l["file"] == "OTHER": l["file"] = ftype(l.get("label", ""), l["url"])
        if l.get("type") in (None, "other"):
            l["type"] = "obb" if (re.search(r"obb|cache", (l.get("button", "") + " " + l.get("label", "")), re.I) and l["file"] not in ("APK", "XAPK")) else l["file"].lower()
    apk = next(iter(sorted([l for l in links if l["file"] in ("APK", "XAPK") and l.get("verified")], key=_rank)), None)
    groups = {}
    for l in links:
        if l["file"] not in ("APK", "XAPK"): groups.setdefault(_key(l), []).append(l)
    data = []
    for ms in groups.values():
        ms = sorted(ms, key=_rank); p = ms[0]
        d = {"type": p["file"], "role": "obb" if any(x["type"] == "obb" for x in ms) else "data", "size": p.get("size"),
             "bytes": p.get("bytes"), "url": p["url"], "mirror": ms[1]["url"] if len(ms) > 1 else None,
             "verified": any(x.get("verified") for x in ms), "label": p.get("label")}
        if len(ms) > 2: d["mirrors"] = [x["url"] for x in ms[2:]]          # autres miroirs (ex. Google Drive, Gofile)
        data.append(d)
    obb = next((d for d in data if d["role"] == "obb" and d["verified"]), None)
    g["emu_link"] = apk["url"] if apk else None; g["direct_apk"] = g["emu_link"]
    g["obb_link"] = obb["url"] if obb else None
    g["data_links"] = data; g["has_data_files"] = bool(data)
    g["obb_missing"] = bool(g.get("obb_expected") and not g["obb_link"])

def tail_fields(g):
    for k in ("shots_ok", "links_ok", "new_game_status"):       # ces champs restent a la fin, dans cet ordre
        if k in g: g[k] = g.pop(k)

def refresh_links(g, html=None):
    """relit la fiche + pages /download/ et reconstruit TOUS les liens. Ne reduit jamais les liens en cas d'echec reseau.
    -> True si tout est a jour."""
    html = html or get(g["url"])
    if not html: return False
    btns = fiche_buttons(html, g["url"]); time.sleep(PAUSE)
    links, ok = download_files(btns)
    if links and (ok or not g.get("download_links")):
        g["download_links"] = links; size_info(g, btns)
    g.setdefault("download_links", []); g.setdefault("size_candidates", []); g.setdefault("download_size", None); g.setdefault("obb_expected", False)
    derive(g); g["links_ok"] = bool(ok and links); tail_fields(g)
    return g["links_ok"]

def build_game(base_game):
    g = dict(base_game); html = get(g["url"])
    if not html: return None
    det, btns = parse_fiche(html, g["url"]); g.update(det)
    shots, found = extract_shots(html); g["images"] = shots or ([g["thumbnail"]] if g.get("thumbnail") else []); g["shots_ok"] = found
    time.sleep(PAUSE); refresh_links(g, html)       # liens apk/obb/dll/zip/7z/rar/pkg... + champs derives + links_ok
    g["new_game_status"] = True                     # ajoute ici : reste le DERNIER champ de l'objet
    return g

def backfill_links(data, limit=0):
    """jeux sans links_ok -> reconstruit leurs liens. limit>0 : au plus N jeux par passage (le reste aux passages suivants)."""
    todo = [g for g in data["games"] if g.get("url") and not g.get("links_ok")]
    if limit: todo = todo[:limit]
    print(f"{len(todo)} jeu(x) a mettre a jour (liens)", flush=True); ok = 0
    for g in todo:
        time.sleep(PAUSE); r = refresh_links(g); ok += r
        print(f"  {'OK     ' if r else 'partiel'} {g['title']}", flush=True)
    print(f"liens : {ok}/{len(todo)} complets", flush=True)

# ------------------------------------------------------------------- modes
def recheck(data):
    """retest de tous les liens (4 en parallele, progression affichee). 429/erreur : on garde l'ancien etat."""
    links = [l for g in data["games"] for l in g.get("download_links", [])]
    def one(l): time.sleep(0.2); return l, check_any(l["url"], tries=3)
    n = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for l, info in ex.map(one, links):
            n += 1
            if info["status"] in (200, 404, 410): l.update(info)
            if n % 50 == 0: print(f"  {n}/{len(links)} liens testes", flush=True)
    for g in data["games"]: derive(g)
    print(f"{n} liens reverifies", flush=True)

# ------------------------------------------------------------------- captures Steam (secours quand apkvision n'a pas de carrousel)
STEAM_ON = os.environ.get("STEAM", "1") != "0"
def _norm(s): return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", re.sub(r"[™®©]", "", s or "").lower())).strip()

EDITION_WORDS = set("classic remastered remaster definitive edition enhanced complete collection gold goty game of the year hd anniversary deluxe ultimate special directors cut".split())

def _nums(s): return {t for t in s.split() if t.isdigit() or re.fullmatch(r"[ivx]{1,4}", t)}

def steam_json(url, params, tries=5):
    for i in range(tries):
        try:
            r = session.get(url, params=params, timeout=25)
            if r.status_code == 200: return r.json()
            if r.status_code in (429, 403): time.sleep(15 * (i + 1)); continue
            return None
        except (requests.RequestException, ValueError):
            time.sleep(3 * (i + 1))
    return None

def steam_find(title):
    """-> (appid ou None, recherche_reussie). Correspondance stricte du nom pour eviter les mauvais jeux."""
    want = _norm(title); bases = [want]
    short = _norm(re.split(r"\s[:\u2013\u2014-]\s|:", title)[0])
    if short and short != want: bases.append(short)
    reached = False
    for q in dict.fromkeys([title, short]):
        if not q: continue
        time.sleep(PAUSE); js = steam_json("https://store.steampowered.com/api/storesearch/", {"term": q, "cc": "us", "l": "en"})
        if js is None: continue
        reached = True; best, score = None, 0
        for it in js.get("items", []):
            if it.get("type") not in (None, "app"): continue
            nm = _norm(it.get("name"))
            if re.search(r"soundtrack|dlc|demo|artbook|season pass|bundle|expansion", nm): continue
            s = max((SequenceMatcher(None, b, nm).ratio() for b in bases if _nums(b) == _nums(nm)), default=0)   # chiffres/romains identiques ('fifa 07' != 'fifa 17')
            for b in bases:                                         # 'mafia ii' ~ 'mafia ii classic' (mots d'edition seulement)
                for x, y in ((nm, b), (b, nm)):
                    if x.startswith(y + " ") and set(x[len(y):].split()) <= EDITION_WORDS: s = max(s, 0.9)
            if nm == short and short != want: s = max(s, 0.85)      # nom court exact (ex. 'Deus Ex' pour 'Deus Ex: GOTY')
            if s > score: best, score = it, s
        if best and score >= 0.85: return best["id"], True
    return None, reached

def steam_shots(appid):
    time.sleep(PAUSE); js = steam_json("https://store.steampowered.com/api/appdetails", {"appids": appid, "cc": "us", "l": "en"})
    d = (js or {}).get(str(appid), {}); d = d.get("data") if d.get("success") else None
    return [s["path_full"] for s in (d or {}).get("screenshots", []) if s.get("path_full")][:MAX_SHOTS]

def steam_fill(g):
    """essaie Steam pour un jeu sans carrousel apkvision. -> True si 1 a 4 captures Steam ajoutees (shots_ok=true)."""
    if "steam_appid" in g and g["steam_appid"] is None: return False        # deja cherche : pas sur Steam
    appid = g.get("steam_appid")
    if appid is None:
        appid, reached = steam_find(g["title"])
        if appid is None:
            if reached: g["steam_appid"] = None
            return False
    shots = steam_shots(appid)
    if not shots: return False
    g["steam_appid"] = appid; put_shots(g, shots, True); return True

def steam_backfill(data, save=None):
    todo = [g for g in data["games"] if not g.get("shots_ok")]; ok = 0
    print(f"Steam : {len(todo)} jeu(x) sans captures verifiees", flush=True)
    for n, g in enumerate(todo, 1):
        r = steam_fill(g); ok += r; tail_fields(g)
        print(f"  {'OK    ' if r else 'absent'} {g['title']}" + (f" (appid {g['steam_appid']})" if r else ""), flush=True)
        if save and n % 20 == 0: save()
    print(f"Steam : {ok}/{len(todo)} jeux completes", flush=True)

# ------------------------------------------------------------------- reparation
def needs_links(g):
    L = g.get("download_links") or []
    return ((not g.get("links_ok")) or not L or not g.get("emu_link") or bool(g.get("obb_missing"))
            or any(not l.get("verified") for l in L)
            or (len(g.get("size_candidates") or []) > 1 and not g.get("data_links")))   # bouton OBB/ZIP present mais aucun fichier retrouve

def repair(data, limit=0, save=None):
    """retrouve les liens manquants/casses ET les captures manquantes (une seule lecture de fiche par jeu).
    limit>0 : au plus N jeux par passage (les plus incomplets d'abord). Un echec reseau ne retire jamais rien."""
    todo = [g for g in data["games"] if g.get("url") and (needs_links(g) or not g.get("shots_ok"))]
    todo.sort(key=lambda g: (bool(g.get("links_ok") and g.get("download_links") and g.get("emu_link")), bool(g.get("shots_ok"))))
    total = len(todo)
    if limit: todo = todo[:limit]
    print(f"Reparation : {len(todo)} jeu(x) a traiter (sur {total} incomplets)", flush=True)
    fl = fs = 0
    for n, g in enumerate(todo, 1):
        try:
            time.sleep(PAUSE); html = get(g["url"])
            if not html: print(f"  ! fiche illisible : {g['title']}", flush=True); continue
            tag = []
            if needs_links(g):
                had = bool(g.get("emu_link")); ok = refresh_links(g, html); fl += ok
                tag.append("liens " + ("OK" if ok else "incomplets"))
            if not g.get("shots_ok"):
                shots, found = extract_shots(html)
                if found: put_shots(g, shots, True); fs += 1; tag.append(f"captures OK ({len(shots)})")
                elif STEAM_ON and steam_fill(g): fs += 1; tag.append(f"captures Steam ({len(g['images'])})")
                elif shots and g.get("images") != shots: put_shots(g, shots, False); tag.append("captures : image de secours")
                else: tag.append("captures : pas de carrousel")
            tail_fields(g); print(f"  {g['title']} : " + ", ".join(tag), flush=True)
        except Exception as e:
            print(f"  ! erreur sur {g.get('title')} : {e}", flush=True)
        if save and n % 20 == 0: save()
    left_l = [g["title"] for g in data["games"] if needs_links(g)]
    left_s = [g["title"] for g in data["games"] if not g.get("shots_ok")]
    print(f"Reparation terminee : {fl} liens complets, {fs} jeux avec carrousel", flush=True)
    print(f"Restent incomplets : {len(left_l)} jeu(x) (liens), {len(left_s)} jeu(x) (captures)", flush=True)
    if left_l: print("  liens :", "; ".join(left_l[:25]), flush=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--recheck", action="store_true")
    ap.add_argument("--full", action="store_true", help="lire toutes les pages du catalogue")
    ap.add_argument("--shots", action="store_true", help="seulement rattraper les captures manquantes")
    ap.add_argument("--links", action="store_true", help="reconstruire les liens des jeux sans links_ok (tous)")
    ap.add_argument("--repair", action="store_true", help="retrouver liens ET captures manquants (tous les jeux incomplets)")
    ap.add_argument("--reverify", action="store_true", help="avec --repair : retester aussi tous les liens existants")
    ap.add_argument("--steam", action="store_true", help="completer les captures manquantes avec Steam (sans lire apkvision)"); a = ap.parse_args()
    data = json.loads(JSON_PATH.read_text(encoding="utf-8")); old = len(data["games"])
    def save():
        data["total_games"] = len(data["games"])
        JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    if a.recheck:
        recheck(data); repair(data, 0, save)           # hebdo : retest de tous les liens + reparation complete
    elif a.repair:
        if a.reverify: recheck(data); save()
        repair(data, 0, save)
    elif a.steam:
        steam_backfill(data, save)
    elif a.shots:
        backfill_shots(data)
    elif a.links:
        backfill_links(data)
    else:
        known = {g["url"]: g.get("version") for g in data["games"]}
        fresh, changed = catalogue(known, full=a.full)
        print(f"{len(fresh)} nouveau(x) jeu(x) | {len(changed)} jeu(x) avec une nouvelle version", flush=True)
        built, failed = [], 0
        for f in fresh:
            time.sleep(PAUSE); g = build_game(f)
            if g: built.append(g); print(f"  + {g['title']}", flush=True)
            else: failed += 1; print(f"  ! echec : {f['title']}", flush=True)
        if fresh and failed / len(fresh) > 0.5 and len(fresh) >= 3:
            print("Trop d'echecs : le site a peut-etre change. Rien n'est ecrit."); sys.exit(1)
        index = {g["url"]: i for i, g in enumerate(data["games"])}; mises = 0
        for f in changed:
            time.sleep(PAUSE); g = build_game(f)
            if g and g.get("download_links"):
                old_g = data["games"][index[f["url"]]]
                if old_g.get("shots_ok") and not g.get("shots_ok"): g["images"] = old_g["images"]; g["shots_ok"] = True; g["new_game_status"] = g.pop("new_game_status")
                data["games"][index[f["url"]]] = g; mises += 1; print(f"  ~ {g['title']} -> {g['version']}", flush=True)
            else: print(f"  ! mise a jour ignoree (ancienne fiche gardee) : {f['title']}", flush=True)
        if built:
            for g in data["games"]:
                if g.get("new_game_status"):
                    g.pop("new_game_status")               # on l'enleve puis on le remet a la fin -> reste dernier champ
                    g["new_game_status"] = False
        data["games"] = built + data["games"]          # nouveaux jeux en tete
        print(f"{len(built)} ajoute(s), {mises} mis(es) a jour", flush=True)
        repair(data, int(os.environ.get("REPAIR_BATCH", "60")), save)   # quotidien : liens + captures manquants (60 jeux max par passage)
    if len(data["games"]) < old:
        print("Moins de jeux qu'avant : rien n'est ecrit."); sys.exit(1)
    data["total_games"] = len(data["games"])
    JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK : {old} -> {len(data['games'])} jeux", flush=True)

if __name__ == "__main__":
    main()