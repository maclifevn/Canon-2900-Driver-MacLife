#!/bin/sh
# Advertise this driver's shared printer to iPhone and iPad (AirPrint).
#
# macOS shares the queue over IPP but leaves out the "_universal" Bonjour
# subtype and the URF key that iOS looks for, because the queue does not use
# an AirPrint driver. CUPS itself accepts the PDF and image jobs iOS sends, so
# registering the missing advertisement is enough; jobs still go through the
# normal queue, filter and USB session.
#
# launchd (org.opencapt.lbp2900.airprint) runs this while the airprint-enabled
# file exists. It exits when sharing is off or the queue is gone, and launchd
# starts it again later. The CANON2900_* variables are for tests.
set -u
PPD_DIR="${CANON2900_PPD_DIR:-/private/etc/cups/ppd}"
LPSTAT="${CANON2900_LPSTAT:-/usr/bin/lpstat}"
LPOPTIONS="${CANON2900_LPOPTIONS:-/usr/bin/lpoptions}"
CUPSCTL="${CANON2900_CUPSCTL:-/usr/sbin/cupsctl}"
IPPTOOL="${CANON2900_IPPTOOL:-/usr/bin/ipptool}"
DNSSD="${CANON2900_DNSSD:-/usr/bin/dns-sd}"
LPADMIN="${CANON2900_LPADMIN:-/usr/sbin/lpadmin}"
INTERVAL="${CANON2900_AIRPRINT_INTERVAL:-60}"
NAME="Canon LBP2900 AirPrint"

# The first shared queue that carries this package's PPD and uses canon2900usb.
shared_queue() {
    LANG=C "$CUPSCTL" 2>/dev/null | /usr/bin/grep -qx '_share_printers=1' || return 1
    for ppd_file in "$PPD_DIR"/*.ppd; do
        [ -f "$ppd_file" ] || continue
        /usr/bin/grep -q '^\*% OpenCAPT-Package: org.opencapt.lbp2900.macos$' "$ppd_file" || continue
        queue="$(/usr/bin/basename "$ppd_file" .ppd)"
        case "$(LANG=C "$LPSTAT" -v "$queue" 2>/dev/null | /usr/bin/awk -F': ' 'NR == 1 {print $2}')" in
            canon2900usb://*) ;;
            *) continue ;;
        esac
        LANG=C "$LPOPTIONS" -p "$queue" 2>/dev/null | /usr/bin/tr ' ' '\n' \
            | /usr/bin/grep -qx 'printer-is-shared=true' || continue
        echo "$queue"
        return 0
    done
    return 1
}

attribute() {
    "$IPPTOOL" -tv "ipp://localhost/printers/$queue" get-printer-attributes.test 2>/dev/null \
        | /usr/bin/sed -n "s/^ *$1 ([^)]*) = //p" | /usr/bin/head -n 1
}

# "Everyone" in System Settings > Sharing is stored as the local group
# everyone plus _lpadmin. CUPS checks those against Mac accounts, so it
# refuses iOS jobs ("Not allowed to print"), and macOS restores that list on
# its own. Turn exactly that list into "all users"; leave any other list.
everyone_for_ios() {
    case "$(attribute requesting-user-name-allowed)" in
        '@#ABCDEFAB-CDEF-ABCD-EFAB-CDEF0000000C,@_lpadmin'|'@_lpadmin,@#ABCDEFAB-CDEF-ABCD-EFAB-CDEF0000000C')
            "$LPADMIN" -p "$queue" -u allow:all ;;
    esac
}

queue="$(shared_queue)" || { sleep "$INTERVAL"; exit 0; }
everyone_for_ios
uuid="$(attribute printer-uuid | /usr/bin/sed 's/^urn:uuid://')"

"$DNSSD" -R "$NAME" _ipp._tcp,_universal local 631 \
    txtvers=1 qtotal=1 "rp=printers/$queue" "ty=Canon LBP2900" "product=(Canon LBP2900)" \
    note= priority=0 kind=document papermax=legal-A4 \
    pdl=application/pdf,image/urf,image/jpeg URF=W8,SRGB24,CP1,RS600,DM1 \
    Color=F Duplex=F Copies=T Transparent=T Binary=T ${uuid:+"UUID=$uuid"} >/dev/null 2>&1 &
advert=$!
trap 'kill "$advert" 2>/dev/null; exit 0' TERM INT HUP

# Withdraw the advertisement as soon as the printer is no longer shared.
# (sleep in the background so a TERM from launchd is handled at once)
while kill -0 "$advert" 2>/dev/null; do
    sleep "$INTERVAL" &
    wait $!
    [ "$(shared_queue)" = "$queue" ] || break
    everyone_for_ios
done
kill "$advert" 2>/dev/null
exit 0
