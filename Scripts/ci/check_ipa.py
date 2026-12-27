"""Compare a built IPA with the official one: same files, right identity, usable binary.

Usage: check_ipa.py <built.ipa> <official.ipa>
"""
import plistlib
import struct
import sys
import zipfile

APP = "Payload/FlameLauncher.app/"
# In the official IPA only: the original author's CurseForge key.
EXPECTED_MISSING = {"Secrets.plist"}


def files(z):
    return {i.filename[len(APP):]: i for i in z.infolist()
            if i.filename.startswith(APP) and not i.is_dir()}


def platform(data):
    """(cpu type, platform) of a 64-bit Mach-O; platform is None for old load commands."""
    magic, cpu = struct.unpack("<II", data[:8])
    if magic != 0xFEEDFACF:
        return None
    count, offset, found = struct.unpack("<I", data[16:20])[0], 32, None
    for _ in range(count):
        cmd, size = struct.unpack("<II", data[offset:offset + 8])
        if cmd == 0x32:
            found = struct.unpack("<I", data[offset + 8:offset + 12])[0]
        offset += size
    return cpu, found


built, official = zipfile.ZipFile(sys.argv[1]), zipfile.ZipFile(sys.argv[2])
ours, theirs = files(built), files(official)
problems = []

for name in sorted(set(theirs) - set(ours) - EXPECTED_MISSING):
    problems.append(f"missing: {name}")
print("extra files:", sorted(set(ours) - set(theirs)) or "none")
if "Secrets.plist" in ours:
    problems.append("Secrets.plist must not be in this build")

rebuilt = {"FlameLauncher", "Frameworks/libawt_xawt.dylib", "Frameworks/libtinygl4angle.dylib"}
for name in sorted(set(ours) & set(theirs)):
    prebuilt = name.startswith(("Frameworks/", "libs", "java_runtimes/")) and name not in rebuilt
    if prebuilt and ours[name].CRC != theirs[name].CRC:
        problems.append(f"changed: {name}")

for name in sorted(rebuilt & set(ours)):
    kind = platform(built.read(APP + name))
    print(f"{name}: {ours[name].file_size} bytes, cpu/platform {kind}")
    if kind != (0x0100000C, 2):
        problems.append(f"not an arm64 iOS binary: {name} {kind}")

if not (ours["FlameLauncher"].external_attr >> 16) & 0o111:
    problems.append("FlameLauncher is not executable")

info = plistlib.loads(built.read(APP + "Info.plist"))
for key in ("CFBundleIdentifier", "CFBundleDisplayName", "CFBundleExecutable", "MinimumOSVersion", "DTXcodeBuild"):
    print(key, "=", info.get(key))
if info["CFBundleExecutable"] != "FlameLauncher":
    problems.append("executable was renamed; the patched LWJGL would not find it")
if info["CFBundleIdentifier"] == "kr.co.donghyun.flamelauncher":
    problems.append("still uses the official app's ID")
official_info = plistlib.loads(official.read(APP + "Info.plist"))
for key in sorted(set(official_info) - set(info)):
    problems.append(f"Info.plist key missing: {key}")

print(f"{len(ours)} files, official has {len(theirs)}")
if problems:
    sys.exit("\n".join(problems))
print("OK")
