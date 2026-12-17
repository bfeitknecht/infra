"""
End-to-end test for the Allowance plugin against a real, throwaway Jellyfin server.

Run a fresh Jellyfin (12.4 or later) with the plugin installed and its startup wizard NOT done,
with a TV library folder and a second "free" library folder, then:

    python integration.py http://127.0.0.1:18096 <tv-folder> <free-folder>

It plays the part of a kid's TV: signs in, opens the remote-control socket, reports playback the
way Jellyfin's own apps do, and checks the messages and stop commands the plugin sends.
"""
import json
import sys
import threading
import time
import uuid

import requests
import websocket

BASE = sys.argv[1].rstrip("/")
TV_DIR = sys.argv[2]
FREE_DIR = sys.argv[3]
PLUGIN = "078c36dc-46c0-4fa4-b9ff-b8d2a6387caa"
TICKS = 10_000_000
results = []


def auth_header(device_id, token=None):
    h = f'MediaBrowser Client="AllowanceTest", Device="{device_id}", DeviceId="{device_id}", Version="1.0.0"'
    if token:
        h += f', Token="{token}"'
    return {"Authorization": h}


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)


class Client:
    """A pretend Jellyfin app on one device."""

    def __init__(self, user, password, device):
        self.device = device
        r = requests.post(f"{BASE}/Users/AuthenticateByName", headers=auth_header(device),
                          json={"Username": user, "Pw": password})
        r.raise_for_status()
        self.token = r.json()["AccessToken"]
        self.user_id = r.json()["User"]["Id"]
        self.messages = []
        self.stops = []
        self.lock = threading.Lock()
        self.ws = websocket.WebSocketApp(
            f"{BASE.replace('http', 'ws')}/socket",
            header=[k + ": " + v for k, v in auth_header(device, self.token).items()],
            on_message=self._on_message)
        threading.Thread(target=self.ws.run_forever, daemon=True).start()
        time.sleep(1.5)
        self.post("/Sessions/Capabilities/Full", {
            "PlayableMediaTypes": ["Video", "Audio"],
            "SupportedCommands": ["DisplayMessage", "Play"],
            "SupportsMediaControl": True,
        })
        self.item = None
        self.pos = 0

    def _on_message(self, _ws, raw):
        msg = json.loads(raw)
        t = msg.get("MessageType")
        with self.lock:
            if t == "GeneralCommand" and msg["Data"].get("Name") == "DisplayMessage":
                self.messages.append((time.time(), msg["Data"]["Arguments"].get("Text", "")))
            elif t == "Playstate" and msg["Data"].get("Command") == "Stop":
                self.stops.append(time.time())
            elif t == "ForceKeepAlive":
                # Real Jellyfin apps answer with KeepAlive, or the server drops the socket.
                self._keepalive(max(5, int(msg.get("Data") or 60) // 2))

    def _keepalive(self, every):
        if getattr(self, "_ka", False):
            return
        self._ka = True

        def loop():
            while True:
                try:
                    self.ws.send(json.dumps({"MessageType": "KeepAlive"}))
                except Exception:
                    return
                time.sleep(every)
        threading.Thread(target=loop, daemon=True).start()

    def post(self, path, body=None):
        r = requests.post(BASE + path, headers=auth_header(self.device, self.token), json=body)
        return r

    def get(self, path):
        return requests.get(BASE + path, headers=auth_header(self.device, self.token))

    def play(self, item_id):
        self.item = item_id
        self.pos = 0
        return self.post("/Sessions/Playing", {"ItemId": item_id, "PositionTicks": 0, "IsPaused": False,
                                               "PlayMethod": "DirectPlay", "CanSeek": True,
                                               "PlaySessionId": uuid.uuid4().hex})

    def progress(self, paused=False, step=5):
        if not paused:
            self.pos += step * TICKS
        return self.post("/Sessions/Playing/Progress", {"ItemId": self.item, "PositionTicks": self.pos,
                                                        "IsPaused": paused, "PlayMethod": "DirectPlay",
                                                        "CanSeek": True, "EventName": "timeupdate"})

    def stop(self):
        r = self.post("/Sessions/Playing/Stopped", {"ItemId": self.item, "PositionTicks": self.pos})
        self.item = None
        return r

    def clear(self):
        with self.lock:
            self.messages.clear()
            self.stops.clear()

    def wait_for(self, what, seconds, keep_playing=True, paused=False, contains=None):
        """Keeps reporting progress every 5 s until a message or stop arrives."""
        end = time.time() + seconds
        next_report = time.time()
        while time.time() < end:
            with self.lock:
                if what == "stop" and self.stops:
                    return True
                if what == "message" and any(contains is None or contains in m for _, m in self.messages):
                    return True
            if keep_playing and self.item and time.time() >= next_report:
                self.progress(paused=paused)
                next_report = time.time() + 5
            time.sleep(0.2)
        return False

    def texts(self):
        with self.lock:
            return [m for _, m in self.messages]


def admin_post(token, path, body=None, params=None):
    return requests.post(BASE + path, headers=auth_header("admin-pc", token), json=body, params=params)


def admin_get(token, path):
    return requests.get(BASE + path, headers=auth_header("admin-pc", token))


def status(token, name):
    r = admin_get(token, "/Allowance/Status?days=7")
    r.raise_for_status()
    return next(u for u in r.json() if u["Name"] == name)


def set_rule(token, rule_by_user, day_start=4):
    cfg = admin_get(token, f"/Plugins/{PLUGIN}/Configuration").json()
    cfg["DayStartsAtHour"] = day_start
    cfg["Rules"] = list(rule_by_user.values())
    r = admin_post(token, f"/Plugins/{PLUGIN}/Configuration", cfg)
    assert r.status_code in (200, 204), r.text


def rule(user_id, minutes=30, **kw):
    r = {"UserId": user_id, "Enabled": True, "MinutesByDay": [minutes] * 7, "BedtimeEnabled": False,
         "BedtimeByDay": [-1] * 7, "WakeMinutes": 420, "WarnAtMinutes": [10, 2], "Grace": "FinishCurrent",
         "GraceCapMinutes": 1, "CountMusic": False, "FreeLibraryIds": [], "ShowLeftOnStart": True,
         "SignOutIfIgnored": False}
    r.update(kw)
    return r


def setup():
    h = auth_header("setup")
    for _ in range(60):  # the server answers 503 until it has finished starting
        if requests.get(f"{BASE}/Startup/Configuration", headers=h).status_code != 503:
            break
        time.sleep(2)
    requests.post(f"{BASE}/Startup/Configuration", headers=h, json={"UICulture": "en-US", "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en"}).raise_for_status()
    requests.get(f"{BASE}/Startup/User", headers=h)
    requests.post(f"{BASE}/Startup/User", headers=h, json={"Name": "parent", "Password": "parent-test-pw"}).raise_for_status()
    requests.post(f"{BASE}/Startup/RemoteAccess", headers=h, json={"EnableRemoteAccess": False, "EnableAutomaticPortMapping": False})
    requests.post(f"{BASE}/Startup/Complete", headers=h).raise_for_status()
    r = requests.post(f"{BASE}/Users/AuthenticateByName", headers=auth_header("admin-pc"), json={"Username": "parent", "Pw": "parent-test-pw"})
    r.raise_for_status()
    token = r.json()["AccessToken"]
    cfg = admin_get(token, "/System/Configuration").json()
    cfg["ServerName"] = "Family Server"  # a neutral name, so screenshots don't show the test machine's
    admin_post(token, "/System/Configuration", cfg).raise_for_status()
    for name in ("kid", "teen"):
        admin_post(token, "/Users/New", {"Name": name, "Password": name + "-test-pw"}).raise_for_status()
    admin_post(token, "/Library/VirtualFolders", None,
               {"name": "Cartoons", "collectionType": "tvshows", "paths": TV_DIR, "refreshLibrary": "false"}).raise_for_status()
    admin_post(token, "/Library/VirtualFolders", None,
               {"name": "Nature", "collectionType": "movies", "paths": FREE_DIR, "refreshLibrary": "true"}).raise_for_status()
    for _ in range(90):
        items = admin_get(token, "/Items?Recursive=true&IncludeItemTypes=Episode,Movie").json().get("Items", [])
        if len(items) >= 4:
            break
        time.sleep(2)
    return token


def main():
    token = setup()
    users = {u["Name"]: u["Id"] for u in admin_get(token, "/Users").json()}
    items = admin_get(token, "/Items?Recursive=true&IncludeItemTypes=Episode,Movie&SortBy=SortName").json()["Items"]
    episodes = [i["Id"] for i in items if i["Type"] == "Episode"]
    movies = [i["Id"] for i in items if i["Type"] == "Movie"]
    check("library scanned (3 episodes, 1 film)", len(episodes) == 3 and len(movies) == 1, f"{len(episodes)} ep, {len(movies)} films")
    free_lib = next(f["ItemId"] for f in admin_get(token, "/Library/VirtualFolders").json() if f["Name"] == "Nature")

    rules = {"kid": rule(users["kid"], 30)}
    set_rule(token, rules)

    kid = Client("kid", "kid-test-pw", "kid-tv")
    r = kid.get("/Allowance/Status")
    check("a non-admin can't read the dashboard", r.status_code in (401, 403), str(r.status_code))

    # 1. Start: told how long is left.
    kid.play(episodes[0])
    check("start shows time left", kid.wait_for("message", 8, contains="30 minutes"), str(kid.texts()))

    # 2. Counting.
    time.sleep(0.1)
    t0 = time.time()
    kid.wait_for("never", 16)
    used = status(token, "kid")["UsedSeconds"]
    check("watching time is counted", 8 <= used <= 25, f"{used}s after {time.time() - t0:.0f}s")

    # 3. Paused time doesn't count.
    kid.progress(paused=True)
    before = status(token, "kid")["UsedSeconds"]
    kid.wait_for("never", 16, paused=True)
    after = status(token, "kid")["UsedSeconds"]
    check("paused time is not counted", after - before <= 6, f"{after - before}s while paused")

    # 4. Warnings.
    kid.clear()
    admin_post(token, "/Allowance/Bonus", params={"userId": users["kid"], "minutes": -21}).raise_for_status()
    check("10-minute warning", kid.wait_for("message", 12, contains="minutes of screen time left"), str(kid.texts()))
    kid.clear()
    admin_post(token, "/Allowance/Bonus", params={"userId": users["kid"], "minutes": -8}).raise_for_status()
    check("2-minute warning", kid.wait_for("message", 12, contains="screen time left"), str(kid.texts()))
    st = status(token, "kid")
    check("dashboard shows the bonus and time left", st["BonusMinutes"] == -29 and 0 < st["SecondsLeft"] <= 60, f"bonus {st['BonusMinutes']}, left {st['SecondsLeft']}")
    check("dashboard shows what's playing", st["NowPlaying"] and "Test Show" in st["NowPlaying"][0]["Title"], str(st["NowPlaying"]))

    # 5. Time runs out: grace lets this episode go on (cap 1 minute), then stop.
    #    Meanwhile a tablet sits paused on another episode: it must not get a grace of its own.
    tab = Client("kid", "kid-test-pw", "kid-tablet-paused")
    tab.play(episodes[1])
    tab.progress(paused=True)
    kid.clear()
    ok = kid.wait_for("message", 75, contains="finish this one")
    check("grace: told they can finish this one", ok, str(kid.texts()))
    tab.progress(paused=True)
    got_stop = tab.wait_for("stop", 12, paused=True)
    check("a paused second device gets no grace of its own", got_stop and not any("finish this one" in m for m in tab.texts()), str(tab.texts()))
    tab.stop()
    check("grace: not stopped yet", not kid.stops)
    t_grace = time.time()
    stopped = kid.wait_for("stop", 80)
    check("stopped when the grace cap ran out", stopped and 50 <= time.time() - t_grace <= 75, f"{time.time() - t_grace:.0f}s after grace")
    check("stop message says when time comes back", any("More at" in m for m in kid.texts()), str(kid.texts()))
    kid.stop()

    # 6. Starting something new with no time left stops at once.
    kid.clear()
    t = time.time()
    kid.play(episodes[1])
    ok = kid.wait_for("stop", 8, keep_playing=False)
    check("new playback with no time left is stopped at once", ok and time.time() - t < 3, f"{time.time() - t:.1f}s")
    kid.stop()

    # 7. Free library plays while out of time, and isn't counted.
    rules["kid"]["FreeLibraryIds"] = [free_lib]
    set_rule(token, rules)
    kid.clear()
    before = status(token, "kid")["UsedSeconds"]
    kid.play(movies[0])
    stopped = kid.wait_for("stop", 15)
    after = status(token, "kid")["UsedSeconds"]
    check("free library plays when out of time", not stopped)
    check("free library isn't counted", after - before <= 1, f"{after - before}s")
    kid.stop()

    # 8. Bonus brings time back; two devices at once count once.
    admin_post(token, "/Allowance/Reset", params={"userId": users["kid"]}).raise_for_status()
    kid2 = Client("kid", "kid-test-pw", "kid-tablet")
    kid.play(episodes[0])
    kid2.play(episodes[1])
    t0 = time.time()
    end = time.time() + 20
    while time.time() < end:
        kid.progress()
        kid2.progress()
        time.sleep(5)
    used = status(token, "kid")["UsedSeconds"]
    elapsed = time.time() - t0
    check("two devices at once count once", used <= elapsed + 6, f"{used}s over {elapsed:.0f}s")
    kid.stop()
    kid2.stop()

    # 9. Grace off: stops straight away; an app that ignores stop is told again, then signed out.
    rules["kid"].update({"Grace": "None", "SignOutIfIgnored": True, "FreeLibraryIds": []})
    set_rule(token, rules)
    admin_post(token, "/Allowance/Bonus", params={"userId": users["kid"], "minutes": -30}).raise_for_status()
    kid.clear()
    kid.play(episodes[2])
    ok = kid.wait_for("stop", 8)
    check("no grace: stopped at once", ok)
    t = time.time()
    while time.time() - t < 75:
        kid.progress()          # this pretend app ignores the stop
        time.sleep(5)
    with kid.lock:
        repeats = len(kid.stops)
    check("stop is sent again while ignored", repeats >= 3, f"{repeats} stops")
    r = kid.get("/Users/Me")
    check("signed out after a minute of ignoring", r.status_code == 401, str(r.status_code))

    # 10. Teen with no rule is never touched; unlimited day reports no limit.
    teen = Client("teen", "teen-test-pw", "teen-phone")
    teen.play(episodes[0])
    stopped = teen.wait_for("stop", 12)
    check("users without an allowance are left alone", not stopped and not teen.texts())
    teen.stop()
    rules["teen"] = rule(users["teen"], -1)
    set_rule(token, rules)
    st = status(token, "teen")
    check("a no-limit day shows no limit", st.get("SecondsLeft") is None and st["AllowedMinutes"] == -1, str(st))

    passed = sum(1 for _, ok in results if ok)
    print(f"\n{passed}/{len(results)} passed")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
