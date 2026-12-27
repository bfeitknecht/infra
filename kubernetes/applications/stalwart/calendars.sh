#!/bin/sh
# Create the owner's calendars and set who can read them. Runs in the configure
# init container against the loopback recovery listener, on every start.
# An existing calendar keeps its events, name and color. The ACL is replaced.
# A failure does not stop the server. It goes to Alertmanager (Discord #alerts).
# On a new volume the owner account does not exist before the first sign-in:
# the script then does nothing.
set -eu

url=http://127.0.0.1:8080
home=$url/dav/cal/io%400xbf.ch
family='<ace><principal><href>/dav/pal/family%400xbf.ch/</href></principal><grant><privilege><read/></privilege></grant></ace>'
alertmanager=${ALERTMANAGER_URL:-http://monitoring-kube-prometheus-alertmanager.monitoring:9093}
failed=''

dav() {
  curl -sS -o /dev/null -w '%{http_code}' -u "io@0xbf.ch%admin:$STALWART_PASSWORD" \
    -H 'Content-Type: application/xml' "$@" || true
}

# calendar <path> <name> <color> <access entries>
calendar() {
  made=$(dav -X MKCALENDAR "$home/$1/" --data "<C:mkcalendar xmlns=\"DAV:\" xmlns:C=\"urn:ietf:params:xml:ns:caldav\" xmlns:A=\"http://apple.com/ns/ical/\"><set><prop><displayname>$2</displayname><A:calendar-color>$3</A:calendar-color></prop></set></C:mkcalendar>")
  shared=$(dav -X ACL "$home/$1/" --data "<acl xmlns=\"DAV:\">$4</acl>")
  case "$made $shared" in
  "201 200" | "405 200") echo "calendar $1: ok" ;;
  *)
    echo "calendar $1: FAILED (create $made, access $shared)" >&2
    failed="$failed $1 (create $made, access $shared)"
    ;;
  esac
}

# alert <text>: active for a day. The next start repeats it if it still fails.
alert() {
  curl -fsS -m 10 --retry 3 -H 'Content-Type: application/json' "$alertmanager/api/v2/alerts" --data "[{
    \"labels\": {\"alertname\": \"StalwartCalendarsFailed\", \"namespace\": \"stalwart\", \"severity\": \"warning\"},
    \"annotations\": {\"summary\": \"Stalwart calendar setup failed\", \"description\": \"$1. Sharing can be wrong. kubectl -n stalwart logs deploy/stalwart -c configure\"},
    \"endsAt\": \"$(date -u -d '+1 day' +%Y-%m-%dT%H:%M:%SZ)\"
  }]" || echo "calendars: the alert was not sent" >&2
}

# A missing account and a wrong password both answer 401 over DAV. Ask the
# management API.
if ! accounts=$(/tools/stalwart-cli --url "$url" --user admin query Account --json); then
  echo "calendars: FAILED (account query)" >&2
  alert "The account query failed"
  exit 0
fi
case "$accounts" in
*'"emailAddress":"io@0xbf.ch"'*) ;;
*)
  echo "calendars: skipped, io@0xbf.ch has not signed in yet"
  exit 0
  ;;
esac

# Personal is first: Stalwart puts invitations in the oldest calendar.
calendar personal Personal '#0A84FF' ''
calendar academia Academia '#FF9500' "$family"
calendar social Social '#34C759' "$family"
[ -z "$failed" ] || alert "Failed:$failed"
