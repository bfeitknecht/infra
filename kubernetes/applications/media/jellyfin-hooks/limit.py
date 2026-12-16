"""Screen time: a daily play budget for one Jellyfin user.

Jellyfin has no daily budget, only access schedules (time windows). Every
minute this counts the wall time in which the user plays something (paused
does not count). Some minutes before the end it shows a message. At the end
it stops the playback and sets an access schedule that allows every day
except today: Jellyfin then rejects each API call of the user, so nothing
plays until midnight. The next day it puts the old schedules back. If this
pod is down at midnight, the schedule still opens the new day.

State (day, seconds, saved schedules) is in STATE_FILE on a PVC, so a
restart does not give extra time.
"""

import json
import os
import time
import urllib.request
from datetime import date

URL = os.environ.get("JELLYFIN_URL", "http://jellyfin.media.svc.cluster.local")
KEY = os.environ.get("JELLYFIN_API_KEY", "")
USER = os.environ["LIMIT_USER"].lower()
LIMIT = int(os.environ["LIMIT_MINUTES"]) * 60
WARN = int(os.environ.get("WARN_MINUTES", "5")) * 60
STATE_FILE = os.environ.get("STATE_FILE", "/state/limit.json")
TICK = 60
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def log(msg):
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}", flush=True)


def api(method, path, body=None):
    req = urllib.request.Request(
        URL + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": f'MediaBrowser Token="{KEY}"',
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        data = r.read()
    return json.loads(data) if data else None


def load():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return {"day": "", "seconds": 0, "warned": False, "blocked": False, "saved": []}


def save(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, STATE_FILE)


def find_user():
    for u in api("GET", "/Users"):
        if u["Name"].lower() == USER:
            return u
    raise RuntimeError(f"no Jellyfin user {USER}")


def set_schedules(user, schedules):
    policy = user["Policy"]
    policy["AccessSchedules"] = schedules
    api("POST", f"/Users/{user['Id']}/Policy", policy)


def tell(sessions, text):
    for s in sessions:
        api(
            "POST",
            f"/Sessions/{s['Id']}/Message",
            {"Header": "Screen time", "Text": text, "TimeoutMs": 15000},
        )


def tick(state, elapsed):
    today = date.today()
    user = find_user()
    if user["Policy"].get("IsAdministrator"):
        log(f"{USER} is an administrator: Jellyfin ignores access schedules")

    if state["day"] != today.isoformat():
        if state["blocked"]:
            set_schedules(user, state["saved"])
            log(f"new day: {USER} unblocked")
        state.update(day=today.isoformat(), seconds=0, warned=False, blocked=False)

    uid = user["Id"].replace("-", "").lower()
    playing = [
        s
        for s in api("GET", "/Sessions")
        if (s.get("UserId") or "").replace("-", "").lower() == uid
        and s.get("NowPlayingItem")
        and not s.get("PlayState", {}).get("IsPaused")
    ]

    if state["blocked"]:
        # A direct stream can outlive the block: stop it again.
        for s in playing:
            api("POST", f"/Sessions/{s['Id']}/Playing/Stop")
        return

    if playing:
        before = state["seconds"]
        state["seconds"] += elapsed
        if before // 1800 != state["seconds"] // 1800:
            log(f"{USER}: {state['seconds'] // 60} of {LIMIT // 60} min")
    left = LIMIT - state["seconds"]

    if playing and 0 < left <= WARN and not state["warned"]:
        tell(playing, f"{-(-left // 60)} minutes of screen time left today.")
        state["warned"] = True

    if left <= 0:
        tell(playing, "Screen time is over for today. See you tomorrow.")
        for s in playing:
            api("POST", f"/Sessions/{s['Id']}/Playing/Stop")
        saved = [
            {k: a[k] for k in ("DayOfWeek", "StartHour", "EndHour")}
            for a in user["Policy"].get("AccessSchedules", [])
        ]
        other_days = [d for d in DAYS if d != DAYS[today.weekday()]]
        set_schedules(
            user,
            [{"DayOfWeek": d, "StartHour": 0, "EndHour": 24} for d in other_days],
        )
        state.update(blocked=True, saved=saved)
        log(f"{USER}: {LIMIT // 60} min reached, blocked until midnight")


def main():
    if not KEY:
        log("no JELLYFIN_API_KEY (Secret jellyfin-hooks-secrets): idle")
        while True:
            time.sleep(3600)
    log(f"limit {USER} to {LIMIT // 60} min per day")
    state = load()
    last = time.monotonic()
    while True:
        now = time.monotonic()
        # Time while this pod was down or Jellyfin did not answer is not counted.
        elapsed = min(round(now - last), 2 * TICK)
        last = now
        try:
            tick(state, elapsed)
        except Exception as e:  # noqa: BLE001 (keep running: Jellyfin restarts, network)
            log(f"error: {e!r}")
        save(state)
        time.sleep(TICK)


if __name__ == "__main__":
    main()
