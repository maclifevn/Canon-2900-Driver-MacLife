#!/usr/bin/env python3
import hashlib
import json
import os
import pathlib
import stat
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET

project = pathlib.Path(__file__).resolve().parent.parent
expanded = pathlib.Path(sys.argv[1])
root = expanded / "OpenCAPT-component.pkg/Payload"
support = root / "Library/Application Support/Canon LBP2900 OpenCAPT"
manifest = json.loads((support / "BUILD-MANIFEST.json").read_text())
version = (project / "VERSION").read_text().strip()
assert manifest["version"] == version and manifest["deployment_target"] == "15.0"
paths = {
    "canon2900-rastertocapt": "usr/libexec/cups/filter/canon2900-rastertocapt",
    "canon2900usb": "usr/libexec/cups/backend/canon2900usb",
    "Canon-LBP2900-OpenCAPT.ppd": "Library/Printers/PPDs/Contents/Resources/Canon-LBP2900-OpenCAPT.ppd",
}
for name, relative in paths.items():
    path = root / relative
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest["sha256"][name], name
    assert not path.is_symlink(), name
    if name.endswith(".ppd"):
        continue
    assert (path.stat().st_mode & 0o777) == 0o555, name
    assert subprocess.check_output(["/usr/bin/lipo", "-archs", str(path)], text=True).strip() == "arm64"
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", str(path)], check=True)
    if manifest.get("signing"):
        details = subprocess.run(["/usr/bin/codesign", "--display", "--verbose=4", str(path)],
                                 capture_output=True, text=True, check=True).stderr
        assert "Authority=" + manifest["signing"]["developer_id_application"] in details, name
        assert "(runtime)" in details and "Timestamp=" in details, name
    lines = subprocess.check_output(["/usr/bin/otool", "-L", str(path)], text=True).splitlines()[1:]
    dependencies = [line.strip().split(" (", 1)[0] for line in lines]
    assert "/usr/lib/libcups.2.dylib" in dependencies, name
    assert all(p.startswith(("/usr/lib/", "/System/Library/Frameworks/")) for p in dependencies), dependencies
    minimum = subprocess.check_output(["/usr/bin/vtool", "-show-build", str(path)], text=True)
    assert "minos 15.0" in minimum, minimum

dist = pathlib.Path(os.environ.get("OPENCAPT_DIST_DIR", str(project / "dist")))
with tarfile.open(dist / ("Canon-LBP2900-OpenCAPT-" + version + "-source.tar.gz")) as archive:
    members = archive.getmembers()
    assert all(m.isfile() and not m.name.startswith("/") and ".." not in pathlib.PurePosixPath(m.name).parts for m in members)
    names = [m.name for m in members]
    for suffix in ["/LICENSE", "/scripts/build.sh", "/third_party/source/cups-4bd119b.tar.gz",
                   "/third_party/captdriver/src/rastertocapt.c", "/backend/usb-session-darwin.c"]:
        assert any(name.endswith(suffix) for name in names), suffix

allowed_files = set(paths.values())
for service_name in ["org.opencapt.lbp2900.usb.plist", "org.opencapt.lbp2900.queuefix.plist",
                     "org.opencapt.lbp2900.airprint.plist"]:
    service = root / "Library/LaunchDaemons" / service_name
    assert service.read_bytes() == (project / "package" / service_name).read_bytes()
    subprocess.run(["/usr/bin/plutil", "-lint", str(service)], check=True)
    allowed_files.add(str(service.relative_to(root)))
for script in ["fix-queues.sh", "airprint.sh"]:
    assert (support / script).read_bytes() == (project / "package" / script).read_bytes(), script
allowed_files.update("Library/Application Support/Canon LBP2900 OpenCAPT/" + name for name in [
    "BUILD-MANIFEST.json", "LICENSE-GPL-3.0.txt", "CUPS-LICENSE.txt", "CUPS-NOTICE.txt",
    "README.md", "SOURCE.md", "THIRD_PARTY_NOTICES.md", "INSTALL.md", "uninstall.sh", "fix-queues.sh", "airprint.sh",
])
actual_files = {str(path.relative_to(root)) for path in root.rglob("*") if path.is_file() or path.is_symlink()}
assert actual_files == allowed_files, actual_files.symmetric_difference(allowed_files)
bom = expanded / "OpenCAPT-component.pkg/Bom"
bom_lines = subprocess.check_output(["/usr/bin/lsbom", "-f", "-p", "fmug", str(bom)], text=True).splitlines()
bom_files = set()
for line in bom_lines:
    relative, mode, uid, gid = line.split("\t")
    relative = relative.removeprefix("./")
    assert relative in allowed_files, f"Unexpected BOM file: {relative}"
    assert uid == "0" and gid == "0", f"BOM ownership: {line}"
    expected_mode = 0o644
    if relative in [paths["canon2900-rastertocapt"], paths["canon2900usb"]]:
        expected_mode = 0o555
    elif relative.endswith(("/uninstall.sh", "/fix-queues.sh", "/airprint.sh")):
        expected_mode = 0o755
    assert int(mode, 8) == stat.S_IFREG | expected_mode, f"BOM mode: {line}"
    bom_files.add(relative)
assert bom_files == allowed_files, bom_files.symmetric_difference(allowed_files)
info = ET.parse(expanded / "OpenCAPT-component.pkg/PackageInfo").getroot()
assert info.attrib["identifier"] == "org.opencapt.lbp2900.macos"
assert info.attrib["version"] == version
for name in ["preinstall", "postinstall"]:
    assert (expanded / "OpenCAPT-component.pkg/Scripts" / name).read_bytes() == (project / "package/scripts" / name).read_bytes()
template = (project / "package/language/postinstall.in").read_text()
for lang in ["vi", "en"]:
    component = expanded / ("Language-" + lang + ".pkg")
    info = ET.parse(component / "PackageInfo").getroot()
    assert info.attrib["identifier"] == "org.opencapt.lbp2900.language." + lang
    assert info.attrib["version"] == version
    assert not (component / "Payload").exists(), "language components carry no files"
    assert (component / "Scripts/postinstall").read_text() == template.replace("@LANG@", lang)
template = (project / "package/airprint/postinstall.in").read_text()
for state in ["on", "off"]:
    component = expanded / ("AirPrint-" + state + ".pkg")
    info = ET.parse(component / "PackageInfo").getroot()
    assert info.attrib["identifier"] == "org.opencapt.lbp2900.airprint." + state
    assert info.attrib["version"] == version
    assert not (component / "Payload").exists(), "AirPrint components carry no files"
    assert (component / "Scripts/postinstall").read_text() == template.replace("@STATE@", state)
distribution = (expanded / "Distribution").read_text()
for needle in ['selected="!choices.airprint.selected"', "AirPrint-on.pkg", "AirPrint-off.pkg",
               'choice id="lang_vi" start_selected="true"', 'selected="!choices.lang_vi.selected"',
               "Language-vi.pkg", "Language-en.pkg"]:
    assert needle in distribution, needle
assert not any(path.name.startswith("._") for path in expanded.rglob("*"))
print("Payload verified: ARM64, min macOS 15.0, signatures, system libraries, exact files, scripts and corresponding source.")
