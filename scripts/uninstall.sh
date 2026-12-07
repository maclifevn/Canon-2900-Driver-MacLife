#!/bin/sh
set -eu

PKG_ID=org.opencapt.lbp2900.macos
QUEUE=Canon_LBP2900_OpenCAPT
SERVICE=org.opencapt.lbp2900.usb
if [ "$(/usr/bin/id -u)" -ne 0 ]; then
    echo "Run: sudo /bin/sh uninstall.sh" >&2
    exit 1
fi
if ! /usr/sbin/pkgutil --pkg-info "$PKG_ID" >/dev/null 2>&1; then
    echo "This package has no installed receipt; nothing removed." >&2
    exit 1
fi

# Stop repairing queues before removing them.
QUEUEFIX=org.opencapt.lbp2900.queuefix
if /bin/launchctl print "system/$QUEUEFIX" >/dev/null 2>&1; then
    /bin/launchctl bootout "system/$QUEUEFIX"
fi

# Printers added with "+" in Printers & Scanners also use this driver's PPD;
# without the driver they cannot print, so remove them too.
for ppd_file in /etc/cups/ppd/*.ppd; do
    [ -f "$ppd_file" ] || continue
    other="$(/usr/bin/basename "$ppd_file" .ppd)"
    [ "$other" != "$QUEUE" ] || continue
    /usr/bin/grep -q '^\*% OpenCAPT-Package: org.opencapt.lbp2900.macos$' "$ppd_file" || continue
    /usr/bin/cancel -a "$other" >/dev/null 2>&1 || true
    /usr/sbin/lpadmin -x "$other" && echo "Removed printer $other"
done

if /usr/bin/lpstat -p "$QUEUE" >/dev/null 2>&1; then
    if ! /usr/bin/grep -q '^\*% OpenCAPT-Package: org.opencapt.lbp2900.macos$' \
        "/etc/cups/ppd/$QUEUE.ppd"; then
        echo "Queue ownership changed; uninstall stopped to preserve it." >&2
        exit 1
    fi
    /usr/bin/cancel -a "$QUEUE" >/dev/null 2>&1 || true
    /usr/sbin/lpadmin -x "$QUEUE"
fi

if /bin/launchctl print "system/$SERVICE" >/dev/null 2>&1; then
    /bin/launchctl bootout "system/$SERVICE"
fi
/bin/rm -f /usr/libexec/cups/filter/canon2900-rastertocapt \
    /usr/libexec/cups/backend/canon2900usb \
    "/Library/LaunchDaemons/$SERVICE.plist" \
    "/Library/LaunchDaemons/$QUEUEFIX.plist" \
    /Library/Printers/PPDs/Contents/Resources/Canon-LBP2900-OpenCAPT.ppd
/bin/rm -rf "/Library/Application Support/Canon LBP2900 OpenCAPT"
/usr/sbin/pkgutil --forget "$PKG_ID" >/dev/null
for lang in vi en; do
    /usr/sbin/pkgutil --forget "org.opencapt.lbp2900.language.$lang" >/dev/null 2>&1 || true
done
echo "Canon LBP2900 OpenCAPT removed."
