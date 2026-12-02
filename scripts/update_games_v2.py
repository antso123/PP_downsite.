#!/usr/bin/env python3
"""Mise a jour incrementale du JSON des jeux (apkvision ports).
- ajoute seulement les NOUVEAUX jeux (catalogue parcouru jusqu'aux jeux deja connus)
- --recheck : reverifie lentement les liens de telechargement existants
- --full : accepte pour compatibilite (c'est le mode par defaut)
- --normalize : remet le JSON au format de reference (size, data_links complets, has_data_files), sans reseau
- --check : verifie le format sans rien ecrire (code 1 s'il y a des ecarts)
Chaque ecriture passe par normalize_game() puis problems() : un JSON hors format n'est jamais ecrit.
Regles de securite : ne jamais reduire le nombre de jeux, ne rien ecrire si trop d'echecs."""
import argparse, json, os, re, sys, time
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

JSON_PATH = Path(os.environ.get("JSON_PATH", "data/apkvision7.json"))
CATALOG = "https://apkvision.org/ports/"
HEAD = {"Referer": "https://apkvision.org/"}
session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
                        "Accept-Language": "en-US,en;q=0.9"})
DL = re.compile(r"https?://dl2?\.apkvision\.(?:org|net)/[^\s\"'<>\\)]+", re.I)
SIZE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(KB|MB|GB)\b", re.I)
ARCH = {"arm64-v8a", "armeabi-v7a", "x86", "x86_64"}
PAUSE = float(os.environ.get("PAUSE", "2.0"))

# ------------------------------------------------- format de reference du JSON
# Meme format que les jeux deja presents (ex. Naruto Storm 4 Evolution) : chaque lien a un "size",
# data_links a role/bytes/mirror/label, et chaque jeu a "has_data_files".
GAME_KEYS = ["thumbnail", "id", "title", "url", "genre", "edition", "version", "description", "short_description",
             "rating", "works_percent", "developer", "min_config", "images", "download_links", "emu_link", "direct_apk",
             "obb_link", "data_links", "size_candidates", "download_size", "obb_expected", "obb_missing", "has_data_files"]
LINK_KEYS = ["label", "url", "type", "file", "button", "verified", "status", "bytes", "size"]
DATA_KEYS = ["type", "role", "size", "bytes", "url", "mirror", "verified", "label"]
DATA_TYPES = ("obb", "zip", "7z", "rar")        # iso / exe / ipa ne sont PAS des fichiers de donnees

def fmt_bytes(b):
    for unit, div in (("GB", 1024 ** 3), ("MB", 1024 ** 2), ("KB", 1024)):
        if b >= div: return f"{b / div:.2f} {unit}"
    return f"{b} B"

def link_size(l):
    """taille affichee : celle ecrite par le site (label, puis bouton), sinon calculee depuis les octets"""
    for txt in (l.get("label") or "", l.get("button") or ""):
        m = SIZE.search(txt)
        if m: return m.group(0)
    return fmt_bytes(l["bytes"]) if l.get("bytes") else None

def build_data_links(links):
    """fichiers de donnees (obb/zip/7z/rar) ; le meme fichier sur le serveur 2 devient "mirror" """
    out, by_path = [], {}
    for l in links:
        if l.get("type") not in DATA_TYPES: continue
        path = urlparse(l["url"]).path
        if path in by_path:
            d = by_path[path]
            if d["mirror"] is None and l["url"] != d["url"]: d["mirror"] = l["url"]
            continue
        d = {"type": l.get("file"), "role": "obb" if l["type"] == "obb" else "data", "size": l.get("size") or link_size(l),
             "bytes": l.get("bytes"), "url": l["url"], "mirror": None, "verified": l.get("verified", False), "label": l.get("label")}
        by_path[path] = d; out.append(d)
    return out

def ordered(d, keys):
    return {**{k: d[k] for k in keys if k in d}, **{k: v for k, v in d.items() if k not in keys}}

def normalize_game(g, force=False):
    """Met un jeu au format de reference. force=False : ne remplit que ce qui manque (anciens jeux et
    corrections manuelles intacts). force=True : tout recalcule (nouveaux jeux). Retourne (jeu, modifie)."""
    before = json.dumps(g, ensure_ascii=False)
    links = g.get("download_links", [])
    for l in links:
        if force or "size" not in l: l["size"] = link_size(l)
    if force or "has_data_files" not in g or any(set(d) != set(DATA_KEYS) for d in g.get("data_links", [])):
        g["data_links"] = build_data_links(links)
        if force or "has_data_files" not in g: g["has_data_files"] = bool(g["data_links"])
    changed = force or json.dumps(g, ensure_ascii=False) != before
    if changed:
        g = ordered(g, GAME_KEYS)
        if force: g["download_links"] = [ordered(l, LINK_KEYS) for l in g["download_links"]]
    return g, changed

def problems(data):
    """liste des ecarts au format de reference (vide = tout est bon)"""
    out, seen, games = [], set(), data.get("games", [])
    if data.get("total_games") != len(games): out.append(f"total_games={data.get('total_games')} mais {len(games)} jeux")
    for g in games:
        t = g.get("title") or g.get("url")
        miss = [k for k in GAME_KEYS if k not in g]
        if miss: out.append(f"{t} : champs manquants {miss}")
        if g.get("url") in seen: out.append(f"{t} : doublon")
        seen.add(g.get("url"))
        if not isinstance(g.get("has_data_files"), bool): out.append(f"{t} : has_data_files doit etre true/false")
        for l in g.get("download_links", []):
            if "size" not in l: out.append(f"{t} : lien sans size ({l.get('url')})")
        for d in g.get("data_links", []):
            if set(d) != set(DATA_KEYS): out.append(f"{t} : data_links incomplet, manque {sorted(set(DATA_KEYS) - set(d))}")
    return out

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

def new_games(known_urls, max_pages=25):
    found = []
    for page in range(1, max_pages + 1):
        html = get(CATALOG if page == 1 else f"{CATALOG}page/{page}/")
        if not html: break
        cards = BeautifulSoup(html, "html.parser").select("a.apk-games-card")
        if not cards: break
        fresh = [card_info(a) for a in cards if a.get("href") and a["href"] not in known_urls
                 and all(a["href"] != f["url"] for f in found)]
        found += fresh
        print(f"Catalogue page {page} : {len(cards)} cartes, {len(fresh)} nouvelles", flush=True)
        if not fresh: break                 # page sans nouveaute : on s'arrete
        time.sleep(PAUSE)
    return found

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

def ftype(label, url=""):
    m = re.search(r"[·\s]([A-Za-z0-9]{2,4})\s*$", label.strip())
    t = m.group(1).upper() if m else ""
    if t not in {"APK", "XAPK", "OBB", "ZIP", "7Z", "RAR"}:
        m = re.search(r"\.(apk|xapk|obb|zip|7z|rar)(\?|$)", url, re.I); t = m.group(1).upper() if m else "OTHER"
    return t

def download_files(btns):
    """boutons de la fiche -> pages /download/ -> liens dl.apkvision (serveur 1 en premier)"""
    links = []
    for u, txt in btns:
        time.sleep(PAUSE); h = get(u)
        if not h: continue
        h = h.replace("\\/", "/").replace("&amp;", "&"); found = {}
        for a in BeautifulSoup(h, "html.parser").find_all("a", href=True):
            hu = urljoin(u, a["href"])
            if DL.match(hu): found[hu] = a.get_text(" ", strip=True)
        for hu in DL.findall(h): found.setdefault(hu.rstrip(".,;"), "")
        btn_kind = "OBB" if re.search(r"obb|cache", txt, re.I) else None
        for hu, lab in found.items():
            full = lab or txt
            t = ftype(full, hu)
            lk = {"label": full, "url": hu, "type": "obb" if (btn_kind and t in ("OBB", "ZIP", "RAR", "7Z", "OTHER")) else t.lower(),
                  "file": t, "button": txt, **check(hu)}
            lk["size"] = link_size(lk)
            links.append(lk)
    return links

def build_game(base_game):
    g = dict(base_game); html = get(g["url"])
    if not html: return None
    det, btns = parse_fiche(html, g["url"]); g.update(det); g["images"] = [g["thumbnail"]] if g.get("thumbnail") else []
    time.sleep(PAUSE); links = download_files(btns); g["download_links"] = links
    apk = next((l for l in links if l["verified"] and l["type"] in ("apk", "xapk")), None)
    obb = next((l for l in links if l["verified"] and l["type"] == "obb"), None)
    g["emu_link"] = apk["url"] if apk else None; g["direct_apk"] = g["emu_link"]
    g["obb_link"] = obb["url"] if obb else None
    sc = []
    for u, txt in btns:
        m = SIZE.search(txt)
        if m: sc.append({"text-obb": txt, "size-obb": m.group(0)} if re.search(r"obb|cache", txt, re.I) else {"text": txt, "size": m.group(0)})
    g["size_candidates"] = sc
    g["download_size"] = next((s["size"] for s in sc if "size" in s), None)
    g["obb_expected"] = any("text-obb" in s for s in sc); g["obb_missing"] = bool(g["obb_expected"] and not obb)
    g, _ = normalize_game(g, force=True)          # size, data_links complets, has_data_files, ordre des champs
    return g

# ------------------------------------------------------------------- modes
def recheck(data):
    n = 0
    for g in data["games"]:
        for l in g.get("download_links", []):
            time.sleep(0.4); info = check(l["url"]); n += 1
            if info["status"] == 200: l.update(info)
            elif info["status"] in (404, 410): l.update(info)          # 429/erreur : on garde l'ancien etat
        apk = next((l for l in g.get("download_links", []) if l["verified"] and l["type"] in ("apk", "xapk")), None)
        obb = next((l for l in g.get("download_links", []) if l["verified"] and l["type"] == "obb"), None)
        g["emu_link"] = apk["url"] if apk else None; g["direct_apk"] = g["emu_link"]; g["obb_link"] = obb["url"] if obb else None
        by_url = {l["url"]: l for l in g.get("download_links", [])}
        for d in g.get("data_links", []):                      # data_links suit l'etat reverifie des liens
            l = by_url.get(d.get("url"))
            if l: d["verified"] = l["verified"]; d["bytes"] = l.get("bytes") or d.get("bytes")
    print(f"{n} liens reverifies", flush=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recheck", action="store_true", help="reverifier les liens existants")
    ap.add_argument("--full", action="store_true", help="mode par defaut (accepte pour compatibilite)")
    ap.add_argument("--normalize", action="store_true", help="remet le JSON au format de reference (sans reseau)")
    ap.add_argument("--check", action="store_true", help="verifie le format du JSON sans rien modifier (sans reseau)")
    a = ap.parse_args()
    data = json.loads(JSON_PATH.read_text(encoding="utf-8")); old = len(data["games"])
    if a.check:
        errs = problems(data)
        for e in errs[:30]: print(" -", e)
        print("Format OK" if not errs else f"{len(errs)} ecart(s) au format de reference")
        sys.exit(1 if errs else 0)
    if a.recheck:
        recheck(data)
    elif a.normalize:
        pass
    else:
        known = {g["url"] for g in data["games"]}
        fresh = new_games(known); print(f"{len(fresh)} nouveau(x) jeu(x)", flush=True)
        built, failed = [], 0
        for f in fresh:
            time.sleep(PAUSE); g = build_game(f)
            if g: built.append(g); print(f"  + {g['title']}", flush=True)
            else: failed += 1; print(f"  ! echec : {f['title']}", flush=True)
        if fresh and failed / len(fresh) > 0.5 and len(fresh) >= 3:
            print("Trop d'echecs : le site a peut-etre change. Rien n'est ecrit."); sys.exit(1)
        data["games"] = built + data["games"]          # nouveaux jeux en tete
    if len(data["games"]) < old:
        print("Moins de jeux qu'avant : rien n'est ecrit."); sys.exit(1)
    games, fixed = [], 0                                  # toujours au format de reference avant d'ecrire
    for g in data["games"]:
        g, changed = normalize_game(g); games.append(g); fixed += changed
    data["games"] = games
    if fixed: print(f"{fixed} jeu(x) remis au format de reference", flush=True)
    data["total_games"] = len(data["games"])
    errs = problems(data)
    if errs:
        print("Format invalide, rien n'est ecrit :")
        for e in errs[:30]: print(" -", e)
        sys.exit(1)
    JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK : {old} -> {len(data['games'])} jeux", flush=True)

if __name__ == "__main__":
    main()
