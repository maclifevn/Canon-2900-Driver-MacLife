#!/bin/sh
# Repair printer queues that use this package's PPD on Apple's usb:// backend.
#
# macOS's makequeuesagent creates such a queue every time the LBP2900 is
# connected or switched on, because it only recognises usb:// queues as
# "already set up". Apple's usb backend cannot keep the CAPT session, so the
# filter refuses to print through it. For each such queue:
#   - if a canon2900usb queue for the same printer already exists and the new
#     queue holds no job, delete the duplicate;
#   - otherwise point it at canon2900usb (keeping the serial) and resume it,
#     so a held job prints.
# Run by postinstall and by launchd (org.opencapt.lbp2900.queuefix) whenever
# the CUPS configuration changes. The CANON2900_* variables are for tests.
set -u
PPD_DIR="${CANON2900_PPD_DIR:-/private/etc/cups/ppd}"
LPSTAT="${CANON2900_LPSTAT:-/usr/bin/lpstat}"
LPADMIN="${CANON2900_LPADMIN:-/usr/sbin/lpadmin}"
CUPSENABLE="${CANON2900_CUPSENABLE:-/usr/sbin/cupsenable}"
LOG="${CANON2900_LOG:-/var/tmp/canon2900-opencapt-install.log}"

queue_uri() {
    LANG=C "$LPSTAT" -v "$1" 2>/dev/null | /usr/bin/awk -F': ' 'NR == 1 {print $2}'
}

# Queues carrying this package's PPD marker.
ours=""
for ppd_file in "$PPD_DIR"/*.ppd; do
    [ -f "$ppd_file" ] || continue
    /usr/bin/grep -q '^\*% OpenCAPT-Package: org.opencapt.lbp2900.macos$' "$ppd_file" || continue
    ours="$ours $(/usr/bin/basename "$ppd_file" .ppd)"
done

# True if another queue already drives this printer through canon2900usb.
has_dedicated_queue() {
    for other in $ours; do
        [ "$other" != "$1" ] || continue
        case "$(queue_uri "$other")" in
            "canon2900usb://Canon/LBP2900$2"|canon2900usb://Canon/LBP2900) return 0 ;;
        esac
    done
    return 1
}

for queue in $ours; do
    uri="$(queue_uri "$queue")"
    case "$uri" in
        usb://Canon/LBP2900|usb://Canon/LBP2900\?*) ;;
        *) continue ;;
    esac
    query="${uri#usb://Canon/LBP2900}"
    if has_dedicated_queue "$queue" "$query" && [ -z "$(LANG=C "$LPSTAT" -o "$queue" 2>/dev/null)" ]; then
        if "$LPADMIN" -x "$queue"; then
            echo "$(/bin/date -u) Removed duplicate queue $queue ($uri) added by macOS" >> "$LOG"
            continue
        fi
    fi
    new="canon2900usb://${uri#usb://}"
    if "$LPADMIN" -p "$queue" -v "$new"; then
        echo "$(/bin/date -u) Queue $queue used $uri; switched to $new" >> "$LOG"
        "$CUPSENABLE" "$queue" || true
    else
        echo "$(/bin/date -u) Could not switch queue $queue from $uri" >> "$LOG"
    fi
done
exit 0
