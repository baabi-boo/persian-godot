#!/usr/bin/env python3
"""Package a built Persian editor with a portable profile and source provenance."""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def git_output(*arguments):
    return subprocess.check_output(["git", "-C", str(ROOT), *arguments], text=True).strip()


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def version_config():
    spec = importlib.util.spec_from_file_location("godot_package_version", ROOT / "version.py")
    version = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(version)
    return version


def engine_version():
    version = version_config()
    number = f"{version.major}.{version.minor}"
    if version.patch:
        number += f".{version.patch}"
    if version.status != "stable":
        number += f"-{version.status}"
    return number


def require_binary_version(binary, commit):
    """Reject a stale executable instead of attributing it to the current source."""
    output = subprocess.check_output(
        [str(binary), "--version"], text=True, encoding="utf-8", errors="replace", timeout=30
    )
    versions = [
        line.strip() for line in output.splitlines() if re.fullmatch(r"\d+\.\d+\..*\.[0-9a-f]{9}", line.strip())
    ]
    if len(versions) != 1:
        raise ValueError(f"Executable did not report one Godot version with an embedded source commit: {binary}")
    reported = versions[0]
    version = version_config()
    number = f"{version.major}.{version.minor}"
    if version.patch:
        number += f".{version.patch}"
    if not reported.startswith(f"{number}.{version.status}."):
        raise ValueError(f"Executable version {reported!r} does not match source version {engine_version()!r}")
    if reported.rsplit(".", 1)[1] != commit[:9]:
        raise ValueError(
            f"Executable source hash in {reported!r} does not match HEAD {commit}; rebuild before packaging"
        )
    return reported


def require_binary(path, platform):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Missing regular editor executable: {path}")
    with path.open("rb") as source:
        magic = source.read(4)
    if platform == "linux" and magic != b"\x7fELF":
        raise ValueError(f"Not an ELF executable: {path}")
    if platform == "windows" and magic[:2] != b"MZ":
        raise ValueError(f"Not a Windows executable: {path}")


def add_file(archive, path, name, executable=False):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Missing regular package input: {path}")
    info = zipfile.ZipInfo(name)
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | (0o755 if executable else 0o644)) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    with path.open("rb") as source, archive.open(info, "w", force_zip64=True) as destination:
        while chunk := source.read(1024 * 1024):
            destination.write(chunk)


def package(platform, bin_dir, output_dir, require_clean=False):
    commit = git_output("rev-parse", "HEAD")
    source_status = git_output("status", "--porcelain", "--untracked-files=normal")
    dirty = bool(source_status)
    if require_clean and dirty:
        raise ValueError(
            "The source tree is modified or has untracked files; commit it before packaging a release.\n"
            + source_status
        )

    version = engine_version()
    platform_name = "linuxbsd" if platform == "linux" else "windows"
    filename = f"godot.{platform_name}.editor.x86_64.persian"
    if platform == "windows":
        filename += ".exe"
    binary = bin_dir / filename
    require_binary(binary, platform)

    files = [(binary, filename, True)]
    version_binary = binary
    if platform == "windows":
        console = bin_dir / filename.replace(".exe", ".console.exe")
        require_binary(console, platform)
        version_binary = console
        files.append((console, console.name, True))
        # SCons emits the redistributable Direct3D/PIX DLLs here. Never recurse
        # into build_deps or include intermediate files/debugging libraries.
        for directory in (bin_dir, bin_dir / "x86_64"):
            if directory.is_dir():
                for library in sorted(directory.glob("*.dll")):
                    files.append((library, library.relative_to(bin_dir).as_posix(), False))

    binary_version = require_binary_version(version_binary, commit)

    for name in ("_sc_", "README.fa.md"):
        files.append((ROOT / "misc/dist/persian" / name, name, False))
    for name in ("LICENSE.txt", "COPYRIGHT.txt"):
        files.append((ROOT / name, name, False))

    for license_file in sorted((ROOT / "misc/dist/persian/licenses").glob("*.txt")):
        files.append((license_file, "licenses/" + license_file.name, False))

    # Validate every input before writing an archive, so a missing README or
    # license cannot leave behind a plausible-looking incomplete release ZIP.
    for path, _, _ in files:
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing regular package input: {path}")

    manifest = {
        "engine": "Godot Persian",
        "version": version,
        "platform": platform,
        "architecture": "x86_64",
        "source_commit": commit,
        "source_modified": dirty,
        "binary_version": binary_version,
        "source_repository": "https://github.com/baabi-boo/godot",
        "executable": filename,
        "default_locale": "fa",
        "portable_profile": "_sc_",
        "files": {},
    }
    for path, name, _ in files:
        manifest["files"][name] = file_sha256(path)

    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / f"godot-persian-{version}-{platform}-x86_64.zip"
    temporary_path = archive_path.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(temporary_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path, name, executable in files:
                add_file(archive, path, name, executable)
            manifest_info = zipfile.ZipInfo("build-info.json")
            manifest_info.create_system = 3
            manifest_info.external_attr = (stat.S_IFREG | 0o644) << 16
            manifest_info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(manifest_info, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        with zipfile.ZipFile(temporary_path) as archive:
            broken = archive.testzip()
            if broken:
                raise ValueError(f"Archive verification failed for {broken}")
        os.replace(temporary_path, archive_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    digest = file_sha256(archive_path)
    archive_path.with_suffix(".zip.sha256").write_text(f"{digest}  {archive_path.name}\n", encoding="utf-8")
    print(archive_path)
    print(f"SHA-256: {digest}")
    return archive_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", required=True, choices=("linux", "windows"))
    parser.add_argument("--bin-dir", type=Path, default=ROOT / "bin")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist/persian")
    parser.add_argument("--require-clean", action="store_true", help="Reject modified or untracked source files.")
    args = parser.parse_args()
    try:
        package(args.platform, args.bin_dir.resolve(), args.output_dir.resolve(), args.require_clean)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Packaging failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
