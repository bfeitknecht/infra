"""Delete receiver: a movie or show deleted in Jellyfin leaves Radarr, Sonarr
and Seerr too, so it does not come back.

The Jellyfin Webhook plugin posts ItemDeleted for movies and series (all
properties as JSON). Jellyfin also sends ItemDeleted when a scan drops an
item (an upgrade with a new file name, a rename). So this acts only when
the folder in Radarr or Sonarr has no video file left on disk. Then it
deletes the movie in Radarr or the series in Sonarr (with the leftover
files: subtitles, folders) and the media in Seerr (its requests go with it).

Only the Jellyfin pod can reach this port (CiliumNetworkPolicy).
"""

import json
import os
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

RADARR = ("http://radarr.media.svc.cluster.local", os.environ.get("RADARR_API_KEY", ""))
SONARR = ("http://sonarr.media.svc.cluster.local", os.environ.get("SONARR_API_KEY", ""))
SEERR = ("http://seerr.media.svc.cluster.local", os.environ.get("SEERR_API_KEY", ""))
VIDEO = (
    ".mkv",
    ".mp4",
    ".m4v",
    ".avi",
    ".mov",
    ".ts",
    ".m2ts",
    ".webm",
    ".wmv",
    ".mpg",
)


def log(msg):
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}", flush=True)


def api(app, method, path):
    url, key = app
    req = urllib.request.Request(url + path, method=method, headers={"X-Api-Key": key})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return json.loads(data) if data else None


def has_video(path):
    for _, _, files in os.walk(path):
        if any(f.lower().endswith(VIDEO) for f in files):
            return True
    return False


def match(entries, ev, ids):
    """First entry whose provider id equals the event's (in the given order)."""
    for field, provider in ids:
        want = str(ev.get(f"Provider_{provider}") or "")
        if want:
            for e in entries:
                if str(e.get(field) or "") == want:
                    return e
    return None


def seerr_delete(kind, tmdb, name):
    if not SEERR[1] or not tmdb:
        log(f"{name}: Seerr skipped (no API key or TMDB id)")
        return
    try:
        info = api(SEERR, "GET", f"/api/v1/{kind}/{tmdb}").get("mediaInfo")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            info = None
        else:
            raise
    if not info:
        log(f"{name}: not in Seerr")
        return
    api(SEERR, "DELETE", f"/api/v1/media/{info['id']}")
    log(f"{name}: deleted in Seerr (media {info['id']})")


def handle(ev):
    kind, name = ev.get("ItemType"), ev.get("Name", "?")
    if ev.get("NotificationType") != "ItemDeleted" or kind not in ("Movie", "Series"):
        return
    if kind == "Movie":
        app, path, ids = (
            RADARR,
            "/api/v3/movie",
            [("tmdbId", "tmdb"), ("imdbId", "imdb")],
        )
        query = "deleteFiles=true&addImportExclusion=false"
    else:
        app, path = SONARR, "/api/v3/series"
        ids = [("tvdbId", "tvdb"), ("tmdbId", "tmdb"), ("imdbId", "imdb")]
        query = "deleteFiles=true&addImportListExclusion=false"
    entry = match(api(app, "GET", path), ev, ids)
    if entry is None:
        log(f"{kind} {name}: not in {'Radarr' if kind == 'Movie' else 'Sonarr'}")
    elif has_video(entry["path"]):
        log(
            f"{kind} {name}: video files still in {entry['path']} (scan, not a delete): skipped"
        )
        return
    else:
        api(app, "DELETE", f"{path}/{entry['id']}?{query}")
        log(
            f"{kind} {name}: deleted in {'Radarr' if kind == 'Movie' else 'Sonarr'} ({entry['path']})"
        )
    tmdb = ev.get("Provider_tmdb") or (entry or {}).get("tmdbId")
    seerr_delete("movie" if kind == "Movie" else "tv", tmdb, f"{kind} {name}")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if size > 1 << 20:
            self.send_response(413)
            self.end_headers()
            return
        try:
            handle(json.loads(self.rfile.read(size)))
            self.send_response(204)
        except Exception as e:  # noqa: BLE001 (answer 500, keep serving)
            log(f"error: {e!r}")
            self.send_response(500)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    if not (RADARR[1] and SONARR[1]):
        log("no RADARR_API_KEY or SONARR_API_KEY (Secret media-secrets)")
    log("listening on :8080")
    HTTPServer(("", 8080), Handler).serve_forever()
