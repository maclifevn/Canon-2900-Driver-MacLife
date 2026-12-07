#!/bin/sh
# Point printer queues that use this package's PPD but Apple's usb:// backend
# at the dedicated canon2900usb backend, then resume them so a held job prints.
#
# macOS creates such queues when the printer is added with "+" in Printers &
# Scanners. Apple's usb backend cannot keep the CAPT session, so the filter
# refuses to print through it. Run by postinstall and by launchd
# (org.opencapt.lbp2900.queuefix) whenever the CUPS configuration changes.
# The CANON2900_* variables exist for the offline tests only.
set -u
PPD_DIR="${CANON2900_PPD_DIR:-/private/etc/cups/ppd}"
LPSTAT="${CANON2900_LPSTAT:-/usr/bin/lpstat}"
LPADMIN="${CANON2900_LPADMIN:-/usr/sbin/lpadmin}"
CUPSENABLE="${CANON2900_CUPSENABLE:-/usr/sbin/cupsenable}"
LOG="${CANON2900_LOG:-/var/tmp/canon2900-opencapt-install.log}"

for ppd_file in "$PPD_DIR"/*.ppd; do
    [ -f "$ppd_file" ] || continue
    /usr/bin/grep -q '^\*% OpenCAPT-Package: org.opencapt.lbp2900.macos$' "$ppd_file" || continue
    queue="$(/usr/bin/basename "$ppd_file" .ppd)"
    uri="$(LANG=C "$LPSTAT" -v "$queue" 2>/dev/null | /usr/bin/awk -F': ' 'NR == 1 {print $2}')"
    case "$uri" in
        usb://Canon/LBP2900|usb://Canon/LBP2900\?*)
            # Keep the serial number so the queue stays bound to this printer.
            new="canon2900usb://${uri#usb://}"
            if "$LPADMIN" -p "$queue" -v "$new"; then
                echo "$(/bin/date -u) Queue $queue used $uri; switched to $new" >> "$LOG"
                "$CUPSENABLE" "$queue" || true
            else
                echo "$(/bin/date -u) Could not switch queue $queue from $uri" >> "$LOG"
            fi
            ;;
    esac
done
exit 0
