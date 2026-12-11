#!/usr/bin/env python3
"""Offline validation. Never installs a package or sends a printer job."""
import os
import hashlib
import json
import pathlib
import socket
import subprocess
import sys
import tempfile
import time

root = pathlib.Path(__file__).resolve().parent.parent
out = root / "build/tests"
out.mkdir(parents=True, exist_ok=True)
src = root / "third_party/captdriver/src"
logs = []
# CAPT_LANG pins the message language; the installed language file must not leak in.
env = dict(os.environ, CAPT_LANG="en", ASAN_OPTIONS="detect_leaks=0:halt_on_error=1",
           UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")

def run(args, expected=0, timeout=60, **kwargs):
    process = subprocess.run([str(a) for a in args], stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, env=env, timeout=timeout, **kwargs)
    if process.returncode != expected:
        (out / "last-failure.log").write_bytes(process.stderr)
        raise RuntimeError("Command failed: " + str(args) + "\n" + process.stderr.decode(errors="replace")[-3000:])
    return process

def log(message):
    logs.append(message)
    print(message, flush=True)

cc = ["/usr/bin/clang", "-arch", "arm64", "-std=c99", "-O1", "-g",
      "-D_DARWIN_C_SOURCE", "-fsanitize=address,undefined", "-I", src]
run(cc + [root / "tests/compressor.c", src / "hiscoa-compress.c", src / "hiscoa-common.c",
          root / "third_party/captdriver/tests/hiscoa-decompress.c", "-o", out / "compressor"])
log(run([out / "compressor"]).stdout.decode().strip())

driver_sources = [src / (name + ".c") for name in ["capt-command", "capt-status", "generic-ops",
                  "printer", "paper", "hiscoa-common", "hiscoa-compress", "prn_lbp2900"]]
run(cc + [root / "tests/filter-unit.c"] + driver_sources + ["-lcups", "-o", out / "filter-unit"])
log(run([out / "filter-unit"]).stdout.decode().strip())

run(cc + ["-DCAPT_MAX_POLLS=2", root / "tests/status-unit.c", src / "capt-status.c", "-o", out / "status-unit"])
log(run([out / "status-unit"]).stdout.decode().strip())
failure = run([out / "status-unit", "stuck"], expected=1)
assert b"timed out waiting" in failure.stderr
log("Status polling: persistent busy returns failure instead of false success")

binary = root / "build/arm64/canon2900-rastertocapt"
for name, data in [("empty.ras", b""), ("invalid.ras", b"Not a CUPS raster file\n")]:
    fixture = out / name
    fixture.write_bytes(data)
    result = run([binary, "1", "tester", "Input rejection test", "1", "", fixture], expected=1, timeout=5)
    assert b"no pages in job" in result.stderr or b"unable to open CUPS raster" in result.stderr
log("Built filter: empty and invalid jobs fail before USB communication")

wrong_backend = subprocess.run([str(binary), "1", "tester", "Wrong backend", "1", "", str(out / "invalid.ras")],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5,
                               env=dict(env, DEVICE_URI="usb://Canon/LBP2900?serial=TEST"))
assert wrong_backend.returncode == 1 and b"DEBUG: CAPT: this queue uses usb, not canon2900usb" in wrong_backend.stderr
assert b"ERROR: This printer uses Apple's generic USB connection" in wrong_backend.stderr
log("Built filter: a queue on Apple's usb backend is refused before USB communication")

for lang, expected in [("vi", "ERROR: Máy in này đang dùng đường USB chung của Apple"),
                       ("en", "ERROR: This printer uses Apple's generic USB connection")]:
    localized = subprocess.run([str(binary), "1", "tester", "Language", "1", "", str(out / "invalid.ras")],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5,
                               env=dict(env, CAPT_LANG=lang, DEVICE_URI="usb://Canon/LBP2900"))
    assert expected.encode() in localized.stderr, (lang, localized.stderr)
    assert b"DEBUG: CAPT: this queue uses usb" in localized.stderr
empty = subprocess.run([str(binary), "1", "tester", "Language", "1", "", str(out / "empty.ras")],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5, env=dict(env, CAPT_LANG="vi"))
assert "ERROR: Dữ liệu in bị lỗi".encode() in empty.stderr or "ERROR: Tài liệu không có trang nào".encode() in empty.stderr, empty.stderr
log("Messages: Vietnamese and English user messages, technical details kept in DEBUG lines")

# A small, generated PDF checks Apple's real PDF-to-raster path with our PPD.
objects = [
    b"<< /Type /Catalog /Pages 2 0 R >>",
    b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>",
    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.276 841.89] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >>",
    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.276 841.89] /Resources << /Font << /F1 5 0 R >> >> /Contents 7 0 R >>",
    b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
]
for page in (1, 2):
    text = ("BT /F1 18 Tf 50 780 Td (Canon LBP2900 OpenCAPT - page %d) Tj ET\n" % page).encode()
    objects.append(b"<< /Length " + str(len(text)).encode() + b" >>\nstream\n" + text + b"endstream")
pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
offsets = [0]
for index, obj in enumerate(objects, 1):
    offsets.append(len(pdf))
    pdf += str(index).encode() + b" 0 obj\n" + obj + b"\nendobj\n"
xref = len(pdf)
pdf += ("xref\n0 %d\n0000000000 65535 f \n" % len(offsets)).encode()
for offset in offsets[1:]:
    pdf += ("%010d 00000 n \n" % offset).encode()
pdf += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(offsets), xref)).encode()
fixture = out / "two-pages.pdf"
fixture.write_bytes(pdf)
result = run(["/usr/sbin/cupsfilter", "-p", root / "build/arm64/Canon-LBP2900-OpenCAPT.ppd",
              "-m", "application/vnd.cups-raster", "-o", "PageSize=A4", "-o", "Resolution=600dpi", fixture])
raster = out / "two-pages.ras"
raster.write_bytes(result.stdout)
(out / "rasterization.log").write_bytes(result.stderr)
log(run([out / "filter-unit", raster]).stdout.decode().strip())

run(cc + [root / "tests/usb-session-unit.c", "-lcups", "-o", out / "usb-session-unit"])


def start_cups_process(args, backchannel, sidechannel, **kwargs):
    # Map the test pipes to the same descriptors as a real CUPS filter/backend.
    setup = """
import os, sys
sources = [int(value) for value in sys.argv[1:3]]
copies = [os.dup(fd) for fd in sources]
for source, dest in zip(copies, (3, 4)):
    os.dup2(source, dest)
    os.set_inheritable(dest, True)
for fd in set(sources + copies) - {3, 4}:
    os.close(fd)
os.execv(sys.argv[3], sys.argv[3:])
"""
    return subprocess.Popen([sys.executable, "-c", setup, str(backchannel), str(sidechannel),
                             *map(str, args)], pass_fds=(backchannel, sidechannel), env=env, **kwargs)


with tempfile.TemporaryDirectory(prefix="capt-test-", dir="/tmp") as temp, socket.socket(socket.AF_UNIX) as listener:
    path = str(pathlib.Path(temp) / "usb.sock")
    env["TMPDIR"] = temp  # where the filter remembers its reserved CAPT job
    env["CAPT_RELEASE_WAIT"] = "2"  # job 7's printer never answers ReleaseUnit
    unit_file = pathlib.Path(temp) / "canon2900-capt-unit"
    listener.bind(path)
    listener.listen()
    daemon = subprocess.Popen([out / "usb-session-unit", "serve", str(listener.fileno())],
                              pass_fds=(listener.fileno(),), env=env)
    try:
        for index in range(1, 10):
            if index == 5:
                unit_file.write_text("85\n")  # stale job 0x55 left by an interrupted run
            read_fd, write_fd = os.pipe()
            filter_side, backend_side = socket.socketpair()
            with filter_side, backend_side, tempfile.TemporaryFile() as backend_log:
                filter_process = start_cups_process(
                    [binary, index, "tester", "Sequential USB job", 1, "", raster],
                    read_fd, filter_side.fileno(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                )
                backend_process = start_cups_process(
                    [out / "usb-session-unit", "submit", path], write_fd, backend_side.fileno(),
                    stdin=filter_process.stdout, stderr=backend_log,
                )
                os.close(read_fd)
                os.close(write_fd)
                filter_process.stdout.close()
                filter_side.close()
                backend_side.close()
                try:
                    _, filter_log = filter_process.communicate(timeout=15)
                    backend_code = backend_process.wait(timeout=5)
                    backend_log.seek(0)
                    backend_output = backend_log.read()
                    expected = 1 if index == 9 else 0  # job 9: one sheet never comes out
                    assert filter_process.returncode == expected and backend_code == 0, (filter_log, backend_output)
                    assert b"PAGE: 1 1\n" in filter_log
                    assert filter_log.count(b"PAGE: ") <= 2, filter_log
                    if index not in (7, 9):
                        assert b"PAGE: 2 1\n" in filter_log and b"INFO: Pages printed: 2/2\n" in filter_log, (index, filter_log.decode(errors="replace")[-4000:])
                        assert b"2 of 2 pages counted as printed\n" in filter_log
                    if index == 9:
                        assert b"PAGE: 2 1\n" not in filter_log
                        assert b"ERROR: Only printed 1/2 pages." in filter_log, filter_log
                    assert f"Mock USB job {index}\n".encode() in backend_output
                    if index == 2:
                        assert b"discarded 3 stale USB reply bytes" in filter_log
                    if index == 3:
                        assert b"releasing stale reserved job 119" in filter_log
                        assert b"recovery 1/3" in filter_log
                    if index == 5:
                        assert b"releasing stale reserved job 85" in filter_log
                        assert b"ReserveUnit error flag" not in filter_log
                    if index == 7:
                        assert b"ReleaseUnit reply not received" in filter_log
                        assert b"(end of job not confirmed)" in filter_log
                        assert b"ERROR:" not in filter_log
                        assert unit_file.read_text().strip() == "7", "unanswered job must stay remembered"
                    else:
                        assert not unit_file.exists(), "reservation not cleared after ReleaseUnit"
                    if index == 8:
                        assert b"releasing stale reserved job 7" in filter_log
                        assert b"no reply releasing stale job 7" in filter_log
                except subprocess.TimeoutExpired as error:
                    backend_log.seek(0)
                    raise RuntimeError((error.stderr, backend_log.read())) from error
                finally:
                    for process in (filter_process, backend_process):
                        if process.poll() is None:
                            process.kill()
                            process.wait()
    finally:
        daemon.terminate()
        daemon.wait(timeout=5)
        env.pop("TMPDIR")
        env.pop("CAPT_RELEASE_WAIT")
log("USB session relay: nine consecutive two-page jobs passed with fragmented, BCD and stale replies")
log("ReserveUnit recovery: stale reservations named by the printer or remembered by the host are released")
log("ReleaseUnit: a printed job whose end is never acknowledged completes, and the next job releases it")
log("Page count: PAGE lines follow sheets leaving the printer; a job that delivers fewer sheets than pages fails")

# Queue repair. Fake CUPS tools record calls. A queue macOS added on usb:// is
# deleted when a canon2900usb queue for the same printer exists and it holds no
# job; otherwise it moves to canon2900usb (keeping the serial) and resumes.
with tempfile.TemporaryDirectory(prefix="capt-queuefix-", dir="/tmp") as temp:
    temp = pathlib.Path(temp)
    ppd_dir = temp / "ppd"
    ppd_dir.mkdir()
    marker = "*% OpenCAPT-Package: org.opencapt.lbp2900.macos\n"
    queues = {
        "Added_With_Plus": (marker, "usb://Canon/LBP2900?serial=0000A2N7LEOb"),
        "Already_Fine": (marker, "canon2900usb://Canon/LBP2900?serial=0000A2N7LEOb"),
        "Busy_Duplicate": (marker, "usb://Canon/LBP2900?serial=0000A2N7LEOb"),
        "New_Printer": (marker, "usb://Canon/LBP2900?serial=NEW"),
        "Other_Driver": ("*NickName: \"Other\"\n", "usb://Canon/LBP2900?serial=1"),
        "Wrong_Model": (marker, "usb://Brother/HL-L2320D"),
    }
    uris = temp / "uris"
    uris.write_text("".join(f"{name} {uri}\n" for name, (_, uri) in queues.items()))
    jobs = temp / "jobs"
    jobs.write_text("Busy_Duplicate-42 abc 1024 Mon Dec  7 23:10:20 2026\n")
    for name, (ppd, _) in queues.items():
        (ppd_dir / (name + ".ppd")).write_text("*PPD-Adobe: \"4.3\"\n" + ppd)
    calls = temp / "calls"
    fake_lpstat = temp / "lpstat"
    fake_lpstat.write_text(
        "#!/bin/sh\n"
        f"if [ \"$1\" = -o ]; then /usr/bin/grep \"^$2-\" {jobs}; exit 0; fi\n"
        f"/usr/bin/awk -v q=\"$2\" '$1 == q {{print \"device for \" q \": \" $2}}' {uris}\n")
    fake_record = temp / "record"
    fake_record.write_text(f"#!/bin/sh\necho \"$(basename \"$0\") $*\" >> {calls}\n")
    for tool in [fake_lpstat, fake_record]:
        tool.chmod(0o755)
    (temp / "lpadmin").symlink_to(fake_record)
    (temp / "cupsenable").symlink_to(fake_record)
    subprocess.run(["/bin/sh", str(root / "package/fix-queues.sh")], check=True, timeout=10, env=dict(env,
        CANON2900_PPD_DIR=str(ppd_dir), CANON2900_LPSTAT=str(fake_lpstat),
        CANON2900_LPADMIN=str(temp / "lpadmin"), CANON2900_CUPSENABLE=str(temp / "cupsenable"),
        CANON2900_LOG=str(temp / "log")))
    assert calls.read_text().splitlines() == [
        "lpadmin -x Added_With_Plus",
        "lpadmin -p Busy_Duplicate -v canon2900usb://Canon/LBP2900?serial=0000A2N7LEOb",
        "cupsenable Busy_Duplicate",
        "lpadmin -p New_Printer -v canon2900usb://Canon/LBP2900?serial=NEW",
        "cupsenable New_Printer",
    ], calls.read_text()
    assert "Removed duplicate queue Added_With_Plus" in (temp / "log").read_text()
log("Queue repair: duplicates macOS adds on reconnect are removed; new or busy usb:// queues move to canon2900usb")

# AirPrint advertisement. Fake CUPS tools and dns-sd: nothing is advertised
# while sharing is off; once the queue is shared, dns-sd registers it with the
# AirPrint subtype and keys, and it is withdrawn when sharing stops.
with tempfile.TemporaryDirectory(prefix="capt-airprint-", dir="/tmp") as temp:
    temp = pathlib.Path(temp)
    ppd_dir = temp / "ppd"
    ppd_dir.mkdir()
    marker = "*% OpenCAPT-Package: org.opencapt.lbp2900.macos\n"
    (ppd_dir / "Apple_USB.ppd").write_text(marker)       # still on Apple's usb://
    (ppd_dir / "Canon_LBP2900_OpenCAPT.ppd").write_text(marker)
    (ppd_dir / "Other.ppd").write_text("*NickName: \"Other\"\n")
    shared = temp / "shared"            # exists while CUPS sharing is on
    tools = {
        "lpstat": "case $2 in Apple_USB) echo \"device for $2: usb://Canon/LBP2900\";; "
                  "*) echo \"device for $2: canon2900usb://Canon/LBP2900?serial=1\";; esac",
        "lpoptions": f"[ -e {shared} ] && echo 'copies=1 printer-is-shared=true' || echo 'printer-is-shared=false'",
        "cupsctl": f"[ -e {shared} ] && echo _share_printers=1 || echo _share_printers=0",
        "ipptool": "echo '        printer-uuid (uri) = urn:uuid:1234-abcd'; "
                   f"cat {temp / 'allowed'} 2>/dev/null",
        "lpadmin": f"echo \"$@\" >> {temp / 'lpadmin-calls'}; rm -f {temp / 'allowed'}",
        "dns-sd": f"echo \"$@\" >> {temp / 'adverts'}; trap 'echo withdrawn >> {temp / 'adverts'}; exit 0' TERM; "
                  "while :; do sleep 0.1; done",
    }
    for name, body in tools.items():
        (temp / name).write_text("#!/bin/sh\n" + body + "\n")
        (temp / name).chmod(0o755)
    airprint_env = dict(env, CANON2900_PPD_DIR=str(ppd_dir), CANON2900_AIRPRINT_INTERVAL="0.2",
        **{"CANON2900_" + name.upper().replace("-", ""): str(temp / name) for name in tools})
    script = ["/bin/sh", str(root / "package/airprint.sh")]
    subprocess.run(script, check=True, timeout=10, env=airprint_env)
    assert not (temp / "adverts").exists(), "advertised while sharing was off"
    shared.touch()
    # macOS stores "Everyone" as these groups, which refuse iOS jobs.
    (temp / "allowed").write_text("        requesting-user-name-allowed (1setOf nameWithoutLanguage) = "
                                  "@#ABCDEFAB-CDEF-ABCD-EFAB-CDEF0000000C,@_lpadmin\n")
    process = subprocess.Popen(script, env=airprint_env)
    deadline = time.monotonic() + 5
    while not (temp / "adverts").exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    advert = (temp / "adverts").read_text()
    for needle in ["-R Canon LBP2900 AirPrint _ipp._tcp,_universal local 631",
                   "rp=printers/Canon_LBP2900_OpenCAPT", "URF=W8,SRGB24,CP1,RS600,DM1",
                   "pdl=application/pdf,image/urf,image/jpeg", "UUID=1234-abcd"]:
        assert needle in advert, (needle, advert)
    assert (temp / "lpadmin-calls").read_text() == "-p Canon_LBP2900_OpenCAPT -u allow:all\n"
    # macOS restores the list later: it is opened again while advertising.
    (temp / "allowed").write_text("        requesting-user-name-allowed (1setOf nameWithoutLanguage) = "
                                  "@#ABCDEFAB-CDEF-ABCD-EFAB-CDEF0000000C,@_lpadmin\n")
    deadline = time.monotonic() + 5
    while (temp / "allowed").exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not (temp / "allowed").exists(), "Everyone list not reopened"
    # A list the user chose (named accounts) is left alone.
    (temp / "allowed").write_text("        requesting-user-name-allowed (1setOf nameWithoutLanguage) = abc\n")
    time.sleep(0.6)
    assert (temp / "allowed").exists() and (temp / "lpadmin-calls").read_text().count("\n") == 2
    shared.unlink()
    assert process.wait(timeout=5) == 0
    time.sleep(0.3)
    assert (temp / "adverts").read_text().splitlines()[-1] == "withdrawn"
log("AirPrint: the shared queue is advertised to iPhone and iPad, and withdrawn when sharing stops")
log("AirPrint: macOS's 'Everyone' user list, which refuses iOS jobs, is opened to all users; other lists are kept")

log("Physical printing: NOT TESTED. No package was installed and no printer job was sent.")
(out / "RESULTS.txt").write_text("\n".join(logs) + "\n")
(out / "RESULTS.json").write_text(json.dumps({
    "filter_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
    "ppd_sha256": hashlib.sha256((root / "build/arm64/Canon-LBP2900-OpenCAPT.ppd").read_bytes()).hexdigest(),
    "sanitizers": ["address", "undefined"],
    "result": "passed",
    "physical_printing": "not tested",
}, indent=2) + "\n")
