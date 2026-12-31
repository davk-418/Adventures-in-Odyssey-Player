"""AIO Player: plays the episodes saved by AIO Downloader.

It reads catalog.json and a folder (with all its subfolders), and shows a library, playlists and an
Up Next queue. Everything stays on this computer: the page is served to this program only.
Needs mutagen (tags and covers); pywebview gives it a window, otherwise it opens in your browser."""
import base64
import html
import json
import mimetypes
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import mutagen
    from mutagen.flac import Picture
except ImportError:
    mutagen = None
try:
    import webview
except ImportError:
    webview = None

VERSION = "V2.2"
DOWNLOADER_PAGE = "https://github.com/davk-418/adventures-in-odyssey-downloader"
API_BASE = "https://fotf.my.site.com/aio/services/apexrest/v1"
BROWSER = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
           "Chrome/130.0.0.0 Safari/537.36")
AUDIO = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".m4b": "audio/mp4", ".opus": "audio/ogg"}
ROOT = Path(__file__).resolve().parent.parent


def data_folder():
    """Where your history, stats and playlists live: outside the program, so a new version keeps them."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "AIO Player"


DATA = data_folder()
BUNDLED = Path(__file__).resolve().parent / "catalog.json"     # comes with the player


def norm(text):
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower().replace("&", "and"))


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value), encoding="utf-8")
    for wait in (0.1, 0.3, 0.6, None):
        try:
            os.replace(temp, path)              # never leaves a half-written file behind
            return
        except PermissionError:                 # Windows: a virus scanner is looking at the file
            if wait is None:
                raise
            time.sleep(wait)


NUMBER_BADGE = re.compile(r"/album-[\w.]+-med\.png$", re.I)     # the Club's album art with a big number on it


def group_key(col):
    return col.get("kind"), col.get("number"), norm(str(col.get("title") or ""))


def is_bonus(rec):
    return bool(rec.get("bonus") or rec.get("suffix")) or rec.get("media") == "video" \
        or (rec.get("title") or "").upper().startswith("BONUS")


def clean_cover(recs, fallback, number):
    """Same rule as AIO Downloader: the box art (named like "71front-med.jpg"), failing that the picture
    most episodes share, else the first episode's. Never the one with the big number on it."""
    if number is not None:
        box = re.compile(rf"/{number:02d}(-|front)", re.I)
        for r in recs:
            if box.search(r.get("cover_medium") or ""):
                return r["cover_medium"]
    art = [r.get("cover_medium") for r in recs if r.get("cover_medium") and not is_bonus(r)]
    if not art:
        return fallback
    top = max(dict.fromkeys(art), key=art.count)
    return top if art.count(top) >= 3 else art[0]


def album_cover_list():
    """(number, suffix) of the episodes in album_covers.txt: they show the album's cover, not their own."""
    try:
        lines = [l for l in (BUNDLED.parent / "album_covers.txt").read_text(encoding="utf-8-sig", errors="replace")
                 .splitlines() if not l.lstrip().startswith(";")]
    except OSError:
        return set()
    found = (re.match(r"\s*#?\s*0*(\d+)([a-z]?)\b", part, re.I) for part in ",".join(lines).split(","))
    return {(int(m.group(1)), m.group(2).lower()) for m in found if m}


class Catalog:
    def __init__(self, path):
        data = read_json(path, {}) if path else {}
        records = data.get("episodes") if isinstance(data, dict) else None
        self.records = [r for r in records if isinstance(r, dict)] if isinstance(records, list) else []
        self.numbers, self.titles = {}, {}
        for r in self.records:
            if r.get("media") == "video":
                continue
            if r.get("number") is not None:
                self.numbers.setdefault((r["number"], (r.get("suffix") or "").lower()), []).append(r)
            self.titles.setdefault(norm(r.get("title")), []).append(r)
        self.list_covers = self.add_lists((data.get("lists") or []) if isinstance(data, dict) else [])
        self.members = {}                       # collection -> [(position, record)]
        for r in self.records:
            for col in [r.get("collection")] + list(r.get("also") or []):
                if col:
                    self.members.setdefault(group_key(col), []).append((col.get("track") or 0, r))

    def add_lists(self, lists):
        """The Club's series and collections are listed apart from the episodes: file the episodes under them.
        Returns {group key: that list's own picture}."""
        by_id = {r.get("id"): r for r in self.records if r.get("id")}
        covers = {}
        for group in lists:
            kind = {"series": "series", "collection": "special"}.get(group.get("kind"))
            if not kind:
                continue
            name = re.sub(r"^#\s*[\d.]+\s*½?\s*:\s*", "", str(group.get("name") or ""))
            members = [by_id[i] for i in group.get("items") or [] if i in by_id]
            for track, r in enumerate(members, 1):
                have = [c for c in [r.get("collection")] + list(r.get("also") or []) if c]
                if not any(c.get("kind") == kind and norm(c.get("title")) == norm(name) for c in have):
                    r["also"] = list(r.get("also") or []) + [
                        {"kind": kind, "number": None, "title": name, "track": track}]
            covers[group_key({"kind": kind, "title": name})] = group.get("cover") or ""
        return covers

    def group_named(self, album):
        """The album, season or other group an album tag names, however it is spelled. For files whose episode
        the catalog cannot place there: "#40 Out of Control" and "Album 40: ..." are the same shelf."""
        text = album.strip()
        season = re.fullmatch(r"(?i)(?:club\s*)?season\s*(\d+)", text)
        numbered = re.match(r"(?i)(?:#|album\s*#?)\s*0*(\d+)", text)
        name = norm(text)
        for key in self.members:
            col = next((c for _, r in self.members[key] for c in [r.get("collection")] + list(r.get("also") or [])
                        if c and group_key(c) == key), None)
            if not col:
                continue
            kind, number = col.get("kind"), col.get("number")
            if (season and kind == "club_season" and number == int(season.group(1))
                    or numbered and kind == "album" and number == int(numbered.group(1))
                    or name in (norm(col.get("title")), norm(shelf_name(col)))):
                return col
        return None

    def album_cover(self, col):
        """The web address of a collection's own picture, chosen the way AIO Downloader chooses it."""
        recs = [r for _, r in sorted(self.members.get(group_key(col), []), key=lambda m: m[0])]
        if not recs:
            return ""
        own = self.list_covers.get(group_key(col)) or recs[0].get("cover") or ""
        number = col.get("number") if col.get("kind") == "album" else None
        if col.get("kind") in ("album", "club_season") or NUMBER_BADGE.search(own):
            return clean_cover(recs, own, number)
        return own

    def match(self, stem, title, album):
        """The catalog record for a file, from its number and title. Files from other programs name things
        every which way ("#1,021 Out of the Spotlight", "05 - Whit's Flop"), so both are cleaned first."""
        keys = [norm(t) for t in (title, strip_number(title), strip_number(stem)) if norm(t)]
        by_title = next((self.titles[k] for k in keys if k in self.titles), [])
        books = [r for r in by_title if (r.get("collection") or {}).get("kind") == "audiobook"]
        if norm(album) in ("audiobook", "audiobooks"):      # an audiobook's number is not an episode number
            return books[0] if books else None
        by_title = [r for r in by_title if r not in books] or books
        m = NUMBERED.search(stem) or NUMBERED.search(title or "")
        found = self.numbers.get((int(m.group(1).replace(",", "")), m.group(2).lower())) if m else None
        if not found or (by_title and not any(r in by_title for r in found)):
            found = by_title or found                       # the title names a different episode than the number
        if not found:
            return None

        def closeness(r):
            col = r.get("collection") or {}
            return (norm(r.get("title")) in keys, bool(col.get("title")) and norm(col["title"]) in norm(album))
        return max(found, key=closeness)


NUMBERED = re.compile(r"#\s*0*(\d{1,3}(?:,\d{3})+|\d+)([a-z]?)\b", re.I)


def strip_number(text):
    """A title without the episode or track number in front of it."""
    return re.sub(r"^\s*(?:#\s*[\d,]+[a-z]?\b|\d{1,4}\s*[-–._]|0\d+\b)[\s:.\-–_]*", "", text or "").strip()


def shelf_name(col):
    """The one name a group is shown under, however the file's own tag spells it."""
    kind, number, title = col.get("kind"), col.get("number"), col.get("title")
    if kind == "album":
        return f"Album {number} - {title}" if number is not None else str(title)
    if kind == "club_season":
        return f"Club Season {number}"
    return "Audiobooks" if kind == "audiobook" else str(title)


def tags_of(path):
    """title, album, track number and length in seconds."""
    title = album = ""
    track, length = 0, 0
    try:
        f = mutagen.File(path, easy=True)
        if f is not None:
            tags = f.tags or {}
            title = (tags.get("title") or [""])[0]
            album = (tags.get("album") or [""])[0]
            number = re.match(r"\d+", (tags.get("tracknumber") or [""])[0])
            track = int(number.group()) if number else 0
            length = round(getattr(f.info, "length", 0) or 0)
    except Exception:                           # one damaged file must not stop the scan
        pass
    return title, album, track, length


def cover_of(path):
    """(picture bytes, mime type) stored inside the file, or None."""
    try:
        f = mutagen.File(path)
        tags = f.tags if f is not None else None
        if tags is None:
            return None
        if hasattr(tags, "getall"):             # mp3
            pics = tags.getall("APIC")
            return (pics[0].data, pics[0].mime) if pics else None
        if "covr" in tags:                      # m4a
            data = bytes(tags["covr"][0])
            return data, "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
        if "metadata_block_picture" in tags:    # opus
            pic = Picture(base64.b64decode(tags["metadata_block_picture"][0]))
            return pic.data, pic.mime
    except Exception:
        pass
    return None


def collection_for(rec, album):
    """The record's collection (or one it is "also" in) that the file's album tag names, or None."""
    name = norm(album)
    cols = [c for c in [rec.get("collection")] + list(rec.get("also") or []) if c]
    for col in cols:                                     # the exact name first: one name can contain another
        if name == norm(shelf_name(col)) or name == norm(col.get("title")):
            return col
    season = re.fullmatch(r"(?i)(?:club\s*)?season\s*(\d+)", album.strip())
    numbered = re.match(r"(?i)(?:#|album\s*#?)\s*0*(\d+)", album.strip())
    for col in cols:
        kind = col.get("kind")
        if season and kind == "club_season" and col.get("number") == int(season.group(1)):
            return col
        if numbered and kind == "album" and col.get("number") == int(numbered.group(1)):
            return col
    return next((c for c in cols if c.get("kind") != "club_season" and c.get("title")
                 and norm(c["title"]) in name), None)


KINDS = {"album": "album", "club_season": "season", "audiobook": "audiobook", "series": "series",
         "special": "collection"}


def kind_from_name(album):
    """For a file the catalog cannot place: what its album tag says it is."""
    if re.match(r"(?i)(album\s+\d+\s*[:\-]|#\s*\d+)", album):
        return "album"
    if re.fullmatch(r"(?i)(club\s+)?season\s+\d+", album):
        return "season"
    if re.search(r"(?i)\b(saga|series)\b", album):
        return "series"
    return "other"                                          # a playlist, or a folder of your own


COVER_PICKS = {"theleonardmeltsnersaga": (596, "")}


def audio_files(base):
    for top, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            path = Path(top) / name
            if path.suffix.lower() in AUDIO and not name.startswith("."):
                yield path


def scan(folder, catalog, cache=None, progress=None):
    """Every audio file under the folder. Returns (episodes for the page, paths in the same order).
    cache: {file: [size, time changed, title, album, track, length]}, so unchanged files are not reread."""
    items, paths, covers, fresh, groups = [], [], {}, {}, {}
    cache = {} if cache is None else cache
    base = Path(folder)
    found = list(audio_files(base))
    for count, path in enumerate(found):
        if progress:
            progress(count, len(found))
        rel = path.relative_to(base).as_posix()
        try:
            stat = path.stat()
        except OSError:
            continue
        known = cache.get(rel)
        if known and known[:2] == [stat.st_size, stat.st_mtime_ns]:
            title, album, track, length = known[2:]
        else:
            title, album, track, length = tags_of(path)
        fresh[rel] = [stat.st_size, stat.st_mtime_ns, title, album, track, length]
        rec = catalog.match(path.stem, title, album)
        number = rec.get("number") if rec else None
        tagged = bool(album) and norm(album) not in ("adventuresinodyssey", "aio", "unknownalbum")
        parent = path.parent.name if path.parent != base else ""
        first = (rec or {}).get("collection") or {}
        album = album or parent or first.get("title") or "Other"
        if first.get("kind") == "audiobook":
            album = "Audiobooks"
        # the kind of group the file sits in, told by its album tag
        col = collection_for(rec, album) if rec else None
        if rec and not col and not tagged and first:        # no useful tag: the episode's own album
            col = first
        if not col:
            col = catalog.group_named(album)
        if col:
            album = shelf_name(col)
        kind = KINDS.get((col or {}).get("kind")) or kind_from_name(album)
        # the episode's own picture, which may be a custom one
        art = (rec or {}).get("cover_medium") or (rec or {}).get("cover") or ""
        n = len(items)
        items.append({
            "n": n, "key": (rec or {}).get("id") or rel, "file": rel,
            # the catalog's spelling when the episode is known, so differently tagged files look alike
            "title": (rec or {}).get("title") or strip_number(title) or path.stem,
            "id": (rec or {}).get("id") or "",
            "number": number, "suffix": (rec or {}).get("suffix") or "",
            "album": album, "kind": kind, # a saga runs in episode-number order, so no track number: the page then sorts by number
            "track": 0 if kind == "series" else (col or {}).get("track") or track or 0,
            "order": col.get("number") if col and kind in ("album", "season") else None,
            "length": length, "art": art,
            # files with the same picture share it, so the page only has to load it once
            "cover": covers.setdefault((album, art), n) if rec else n})
        paths.append(path)
        if col and kind != "audiobook":                     # every book keeps its own cover
            groups.setdefault(album, col)
    # each album's own picture: taken from a file that carries it, else from its web address
    boxes = {}
    for album, col in groups.items():
        url = catalog.album_cover(col)
        have = next((i["n"] for i in items if i["art"] == url and i["album"] == album), None) if url else None
        if have is None and url:
            have = next((i["n"] for i in items if i["art"] == url), None)
        boxes[album] = [have, url]
    plain = album_cover_list()
    for item in items:
        item["box"] = boxes.get(item["album"])
        if (item["number"], item["suffix"].lower()) not in plain:
            continue
        rec = catalog.match(paths[item["n"]].stem, item["title"], item["album"])
        col = next((c for c in [rec.get("collection")] + list(rec.get("also") or [])
                    if c and c.get("kind") == "album"), None) if rec else None
        url = catalog.album_cover(col) if col else ""
        if url:
            have = next((i["n"] for i in items if i["art"] == url), None)
            item["plain"], item["art"] = [have, url], url
            if have is not None:
                item["cover"] = have
    for name, wanted in COVER_PICKS.items():            # lists whose picture is a particular episode's
        for album in {i["album"] for i in items if norm(i["album"]) == name}:
            pick = next((i for i in items if i["album"] == album and (i["number"], i["suffix"]) == wanted), None)
            if pick:
                for i in items:
                    if i["album"] == album:
                        i["box"] = [pick["n"], pick["art"]]
    cache.clear()
    cache.update(fresh)
    return items, paths


def downloader_root(folder):
    """AIO Downloader's own folder, or None. The folder picked may also be the "app" folder inside it."""
    if not folder:
        return None
    path = Path(folder)
    for root in (path, path.parent):
        if (root / "app" / "aio_gui.py").is_file() and (root / "AIO Downloader.pyw").is_file():
            return root
    return None


def start_downloader(root, playlist, folder):
    """Open AIO Downloader's window with a playlist file already listed, saving into the player's folder."""
    if os.name == "nt":
        command = [sys.executable, "-B", str(root / "AIO Downloader.pyw"), str(playlist), str(folder)]
    else:                                           # its start script uses its own Python packages
        system = "mac" if sys.platform == "darwin" else "linux"
        command = ["bash", str(root / system / "start.sh"), str(playlist), str(folder)]
    subprocess.Popen(command, cwd=str(root), start_new_session=True)


class Player:
    def __init__(self):
        self.lock = threading.Lock()
        self.scan_lock = threading.Lock()
        self.settings = read_json(DATA / "settings.json", {})
        self.user = read_json(DATA / "library.json", {})       # progress, favorites, ratings, playlists
        if not isinstance(self.user, dict) or (not self.user and (DATA / "library.json").exists()):
            self.user = read_json(DATA / "library.json", None)
            if not isinstance(self.user, dict):                # damaged: keep a copy before it is replaced
                try:
                    os.replace(DATA / "library.json", DATA / "library.damaged.json")
                except OSError:
                    pass
                self.user = {}
        self.items, self.paths, self.window = [], [], None
        self.catalog = Catalog(None)
        self.scanning, self.done, self.total, self.problem = False, 0, 0, ""
        self.scans = 0                                         # so the page never shows an old scan's cover
        self.rescan()

    def rescan(self):
        """Read the folder in the background, so the window opens at once."""
        with self.scan_lock:
            if self.scanning:
                return
            self.scanning, self.done, self.total, self.problem = True, 0, 0, ""
        threading.Thread(target=self.read_folder, daemon=True).start()

    def read_folder(self):
        def progress(done, total):
            self.done, self.total = done, total

        try:
            folder, catalog = self.settings.get("folder"), self.settings.get("catalog")
            if not catalog or not Path(catalog).is_file():     # no own choice, or it has gone
                catalog = BUNDLED
            self.catalog = Catalog(catalog)
            items, paths = [], []
            if folder and Path(folder).is_dir():
                saved = read_json(DATA / "scan.json", {})
                cache = saved.get("files", {}) if saved.get("folder") == folder else {}
                items, paths = scan(folder, self.catalog, cache, progress)
                try:
                    write_json(DATA / "scan.json", {"folder": folder, "files": cache})
                except OSError:
                    pass                                        # only makes the next start slower
            elif folder:
                self.problem = "Your episode folder was not found. Is its drive connected?"
            self.items, self.paths = items, paths
        except Exception as e:
            self.problem = f"The folder could not be read: {e}"
        finally:
            self.scans += 1
            self.scanning = False

    def state(self):
        if self.scanning:
            return {"scanning": True, "done": self.done, "total": self.total}
        with self.lock:
            user = dict(self.user)
        return {"version": VERSION, "settings": self.settings, "items": self.items, "user": user,
                "problem": self.problem, "scans": self.scans, "catalog_count": len(self.catalog.records),
                "downloader": downloader_root(self.settings.get("downloader")) is not None, "gaps": self.gaps(),
                "dialogs": self.window is not None}

    def setup(self, body):
        folder, catalog = str(body.get("folder", "")).strip().strip('"'), str(body.get("catalog", "")).strip().strip('"')
        if not folder or not Path(folder).is_dir():
            return {"error": "That folder was not found."}
        if catalog and Path(catalog) == BUNDLED:
            catalog = ""                        # remembered as "the included one", so the folder can move
        if not Catalog(catalog or BUNDLED).records:
            return {"error": "That is not a catalog.json from AIO Downloader."}
        downloader = str(body.get("downloader", "")).strip().strip('"')
        if downloader and not downloader_root(downloader):
            return {"error": "AIO Downloader was not found in that folder. Pick the folder that holds \"AIO Downloader.pyw\"."}
        self.settings.update(folder=folder, catalog=catalog, downloader=downloader)
        write_json(DATA / "settings.json", self.settings)
        self.rescan()
        return self.state()

    def save(self, body):
        with self.lock:
            for key in ("progress", "favorites", "ratings", "playlists", "queue", "current", "options", "stats"):
                if key in body:
                    self.user[key] = body[key]
            if isinstance(body.get("heard"), dict):     # one or a few episodes' positions
                self.user.setdefault("progress", {}).update(body["heard"])
            write_json(DATA / "library.json", self.user)
        return {}

    def about(self, body):
        """An episode's description, asked of the Club once (no sign-in) and then kept."""
        wanted = str(body.get("id", ""))
        rec = next((r for r in self.catalog.records if r.get("id") == wanted), None)
        if not rec or not re.fullmatch(r"[A-Za-z0-9]{15,18}", wanted):
            return {"error": "Only episodes listed in the catalog have a description."}
        with self.lock:
            saved = read_json(DATA / "about.json", {})
        if saved.get(wanted):
            return {"text": saved[wanted]}
        request = urllib.request.Request(f"{API_BASE}/content/{wanted}?tag=true&player=true", headers={
            "X-Experience-Name": "Adventures In Odyssey", "User-Agent": BROWSER})
        try:
            with urllib.request.urlopen(request, timeout=15) as answer:
                data = json.loads(answer.read(2_000_000))
            text = data.get("description") or ""
        except (OSError, ValueError, AttributeError):
            return {"error": "The description could not be fetched. Check your internet connection."}
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(text)))).strip()
        if not text:
            return {"error": "The Club has no description for this episode."}
        with self.lock:
            saved = read_json(DATA / "about.json", {})
            saved[wanted] = text
            write_json(DATA / "about.json", saved)
        return {"text": text}

    def pick(self, body):
        """A native Browse dialog (window version only)."""
        kind = body.get("kind")
        if not self.window:
            return {"path": ""}
        if kind == "folder":
            got = self.window.create_file_dialog(webview.FOLDER_DIALOG)
        else:
            types = ("Playlists (*.aiopl)",) if kind == "aiopl" else ("Catalog (*.json)",)
            got = self.window.create_file_dialog(webview.OPEN_DIALOG, file_types=types)
        return {"path": got[0] if got else ""}

    def import_playlist(self, body):
        """Read a .aiopl (CATEIN's format): the episodes of it that are in the library."""
        data = read_json(str(body.get("path", "")).strip().strip('"'), None)
        try:
            group = data["contentGroupings"][0]
            ids = [str(i["id"]) for i in group["contentList"]]
        except (TypeError, KeyError, IndexError):
            return {"error": "That is not a readable .aiopl playlist."}
        have = {i["key"][:15]: i["key"] for i in self.items}
        keys = [have[i[:15]] for i in ids if i[:15] in have]
        known = {r["id"][:15]: r for r in self.catalog.records if r.get("id")}
        missing = []
        for i in ids:
            if i[:15] not in have:
                rec = known.get(i[:15])
                number = f"{rec['number']}{rec.get('suffix', '')}" if rec and rec.get("number") is not None else ""
                missing.append({"number": number, "title": rec["title"] if rec else ""})
        return {"name": str(group.get("name") or "Imported playlist"), "keys": keys, "missing": missing,
                "missing_ids": [i for i in ids if i[:15] not in have]}

    def missing_from(self, album):
        """The episodes of an album, season or list that are not in the library."""
        col = self.catalog.group_named(album)
        if not col or col.get("kind") == "audiobook":
            return []
        have = {i["key"][:15] for i in self.items}
        members = sorted(self.catalog.members.get(group_key(col), []), key=lambda m: m[0])
        return [r for _, r in members
                if r.get("id") and r["id"][:15] not in have and not is_bonus(r)]

    def gaps(self):
        """{shelf name: how many of its episodes are missing}, for the album pages."""
        names = {i["album"] for i in self.items if i["kind"] in ("album", "season", "series", "collection")}
        return {n: len(m) for n in names if (m := self.missing_from(n))}

    def complete(self, body):
        """Hand missing episodes to AIO Downloader, as a .aiopl file it opens with."""
        root = downloader_root(self.settings.get("downloader"))
        if not root:
            return {"error": "AIO Downloader was not found. Check its folder on the Folders page."}
        if "AIO_OPEN_PLAYLIST" not in (root / "app" / "aio_gui.py").read_text(encoding="utf-8", errors="replace"):
            return {"error": "That AIO Downloader is too old for this. Get version 9.7 or newer."}
        if "album" in body:
            name = str(body["album"])
            ids = [r["id"] for r in self.missing_from(name)]
        else:                                       # an imported playlist
            found = self.import_playlist(body)
            if "error" in found:
                return found
            name, ids = found["name"], found["missing_ids"]
        if not ids:
            return {"error": "Nothing is missing here."}
        DATA.mkdir(parents=True, exist_ok=True)
        playlist = DATA / "missing.aiopl"
        write_json(playlist, {"contentGroupings": [{"name": name, "contentList": [{"id": i} for i in ids]}]})
        start_downloader(root, playlist, self.settings.get("folder", ""))
        return {}

    def get_downloader(self, body):
        webbrowser.open(DOWNLOADER_PAGE)                    # a fixed address, never one from the page
        return {}

    def export_playlist(self, body):
        name = str(body.get("name") or "Playlist")
        safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip(" .") or "Playlist"
        dest = DATA / "playlists" / f"{safe[:80].strip(' .')}.aiopl"
        known = {r.get("id") for r in self.catalog.records}
        ids = [{"id": k} for k in body.get("keys", []) if k in known]
        write_json(dest, {"contentGroupings": [{"name": name, "contentList": ids}]})
        return {"path": str(dest), "count": len(ids)}


def make_server(player, token):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def route(self):
            """The part of the address after the secret, or None (and a refusal)."""
            host = (self.headers.get("Host") or "").split(":")[0]
            parts = self.path.split("?")[0].split("/", 2)
            if host != "127.0.0.1" or len(parts) < 3 or not secrets.compare_digest(parts[1], token):
                self.reply(403, b"", "text/plain")
                return None
            return parts[2]

        def reply(self, status, data, kind, extra=()):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def json(self, value):
            self.reply(200, json.dumps(value).encode(), "application/json", [("Cache-Control", "no-store")])

        def file_at(self, number):
            return player.paths[int(number)] if number.isdecimal() and int(number) < len(player.paths) else None

        def send_audio(self, path):
            size = path.stat().st_size
            start, end, status = 0, size - 1, 200
            m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start, end = int(m.group(1)), min(int(m.group(2) or end), end)
                else:
                    start = max(0, size - int(m.group(2)))
                if start > end:
                    return self.reply(416, b"", "text/plain", [("Content-Range", f"bytes */{size}")])
                status = 206
            self.send_response(status)
            self.send_header("Content-Type", AUDIO[path.suffix.lower()])
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(left, 65536))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)

        def do_GET(self):
            route = self.route()
            if route is None:
                return
            try:
                if route == "":
                    return self.reply(200, PAGE.encode(), "text/html; charset=utf-8")
                if route == "state":
                    return self.json(player.state())
                kind, _, number = route.partition("/")
                path = self.file_at(number)
                if kind == "audio" and path and path.is_file():
                    return self.send_audio(path)
                if kind == "cover" and path:
                    pic = cover_of(path)
                    if pic:
                        return self.reply(200, pic[0], pic[1] if pic[1].startswith("image/") else "image/jpeg",
                                          [("Cache-Control", "max-age=86400")])
                self.reply(404, b"", "text/plain")
            except (ConnectionError, TimeoutError):
                pass                             # the page skipped elsewhere
            except OSError:
                self.close_connection = True

        def do_POST(self):
            route = self.route()
            if route is None:
                return
            actions = {"downloader": player.get_downloader, "complete": player.complete, "about": player.about, "setup": player.setup, "save": player.save, "pick": player.pick,
                       "import": player.import_playlist, "export": player.export_playlist,
                       "rescan": lambda b: (player.rescan(), player.state())[1]}
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                self.json(actions[route](body))
            except (ConnectionError, TimeoutError):
                pass
            except Exception as e:
                self.json({"error": f"Something went wrong: {e}"})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    return server


PAGE = (Path(__file__).parent / "page.html").read_text(encoding="utf-8")


def move_old_data():
    """Versions before 1.6 kept everything in a "data" folder next to the program. Copy it over once."""
    old = ROOT / "data"
    if old.is_dir() and not (DATA / "library.json").exists() and not (DATA / "settings.json").exists():
        shutil.copytree(old, DATA, dirs_exist_ok=True)      # the old folder stays, as a backup


def main():
    if mutagen is None:
        print("This needs mutagen:   pip install mutagen pywebview")
        return 1
    token = secrets.token_urlsafe(18)
    move_old_data()
    player = Player()
    server = make_server(player, token)
    address = f"http://127.0.0.1:{server.server_port}/{token}/"
    if webview is None or "--browser" in sys.argv:
        print(f"AIO Player is running. Close this window to stop it.\n{address}")
        webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        return 0
    threading.Thread(target=server.serve_forever, daemon=True).start()
    player.window = webview.create_window("AIO Player", address, width=1200, height=820, min_size=(560, 560),
                                          background_color="#131519",
                                          text_select=True)
    webview.start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
