#!/usr/bin/env python3
"""Localize a generated macOS editor bundle before its final code signature."""

import argparse
import plistlib
from pathlib import Path


def configure(bundle):
    contents = bundle / "Contents"
    info_path = contents / "Info.plist"
    with info_path.open("rb") as source:
        info = plistlib.load(source)
    if info.get("CFBundleExecutable") != "Godot" or not (contents / "MacOS/Godot").is_file():
        raise ValueError("Expected a generated Godot editor .app bundle")
    # SCons copies these build-time plist alternatives from macos_tools.app.
    # They are not used by the generated universal bundle. At Contents root,
    # codesign treats them as nested non-Mach-O code and stores their signatures
    # in extended attributes, which a portable ZIP does not retain.
    # Remove the unused templates before the final signature, never afterwards.
    for template in ("Info_arm64.plist", "Info_x86_64.plist"):
        (contents / template).unlink(missing_ok=True)
    info["CFBundleDisplayName"] = "گودوت فارسی"
    info["CFBundleName"] = "گودوت فارسی"
    info["CFBundleDevelopmentRegion"] = "fa"
    info["CFBundleLocalizations"] = ["fa", "en"]
    # Keep this community build distinct from the official application's ID.
    info["CFBundleIdentifier"] = "org.godotengine.godot.persian"
    with info_path.open("wb") as destination:
        plistlib.dump(info, destination, sort_keys=False)
    locale = contents / "Resources/fa.lproj"
    locale.mkdir(parents=True, exist_ok=True)
    (locale / "InfoPlist.strings").write_text(
        '"CFBundleDisplayName" = "گودوت فارسی";\n'
        '"NSMicrophoneUsageDescription" = "گودوت برای ضبط صدا به میکروفون نیاز دارد.";\n'
        '"NSCameraUsageDescription" = "گودوت برای ضبط ویدیو به دوربین نیاز دارد.";\n',
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    configure(parser.parse_args().bundle)


if __name__ == "__main__":
    main()
