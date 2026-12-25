#!/bin/sh
# Create the owner's calendars and set who can read them. Runs in the configure
# init container against the loopback recovery listener, on every start.
# An existing calendar keeps its events, name and color. The ACL is replaced.
# A failure does not stop the server: on a new volume the owner account does
# not exist before the first sign-in.
set -eu

home=http://127.0.0.1:8080/dav/cal/io%400xbf.ch
family='<ace><principal><href>/dav/pal/family%400xbf.ch/</href></principal><grant><privilege><read/></privilege></grant></ace>'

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
  *) echo "calendar $1: FAILED (create $made, access $shared)" >&2 ;;
  esac
}

# Personal is first: Stalwart puts invitations in the oldest calendar.
calendar personal Personal '#0A84FF' ''
calendar academia Academia '#FF9500' "$family"
calendar social Social '#34C759' "$family"
