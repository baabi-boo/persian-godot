#!/usr/bin/env python3
"""Update bounded download sections from a published GitHub release response."""

import argparse
import json
import re
from pathlib import Path

from package_persian import engine_version

ROOT = Path(__file__).resolve().parents[2]
START = "<!-- PERSIAN_DOWNLOADS_START -->"
END = "<!-- PERSIAN_DOWNLOADS_END -->"
PAGES = ("README.md", "misc/dist/persian/release-provenance.fa.md")


def download_section(release, repository, source_commit, version):
    if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise ValueError("A full source commit is required")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Expected an owner/repository name")
    tag = f"persian-{version}-{source_commit[:12]}"
    base = f"https://github.com/{repository}"
    if release.get("draft") is not False:
        raise ValueError("Download links require a published release")
    if release.get("tag_name") != tag or release.get("target_commitish") != source_commit:
        raise ValueError("Release does not identify the expected source commit")
    if release.get("html_url") != f"{base}/releases/tag/{tag}":
        raise ValueError("Release URL does not match the expected repository and tag")

    assets = {}
    for asset in release.get("assets", []):
        name = asset.get("name")
        if name in assets:
            raise ValueError(f"Duplicate release asset: {name}")
        assets[name] = asset

    def asset_url(name):
        asset = assets.get(name, {})
        expected = f"{base}/releases/download/{tag}/{name}"
        if (
            asset.get("state") != "uploaded"
            or asset.get("size", 0) <= 0
            or asset.get("browser_download_url") != expected
        ):
            raise ValueError(f"Missing or incomplete published asset: {name}")
        return asset["browser_download_url"]

    rows = []
    platforms = (
        ("ویندوز، `x86_64`", "windows-x86_64"),
        ("لینوکس، `x86_64`", "linux-x86_64"),
        ("macOS، Intel و Apple Silicon", "macos-universal"),
    )
    for label, platform in platforms:
        name = f"godot-persian-{version}-{platform}.zip"
        archive = asset_url(name)
        checksum = asset_url(name + ".sha256")
        rows.append(f"| {label} | [دانلود ZIP]({archive}) | [SHA-256]({checksum}) |")

    return (
        "بسته‌های این انتشار آمادهٔ دانلود هستند. فایل مناسب سیستم‌عاملتان و فایل\n"
        "هم‌نام با پسوند `.sha256` را از همین انتشار بگیرید.\n\n"
        "| سیستم‌عامل | دانلود | بررسی فایل |\n"
        "| --- | --- | --- |\n"
        + "\n".join(rows)
        + f"\n\n[صفحهٔ انتشار]({release['html_url']}) · "
        + f"[کد منبع این بسته‌ها]({base}/commit/{source_commit})\n\n"
        + f"شناسهٔ کد منبع: `{source_commit}`. هر سه بسته از همین کد ساخته شده‌اند.\n"
        + "مقدار `source_commit` در فایل `build-info.json` داخل بسته هم همین شناسه است."
    )


def update_pages(root, section):
    updates = {}
    for name in PAGES:
        path = root / name
        text = path.read_text(encoding="utf-8")
        if text.count(START) != 1 or text.count(END) != 1:
            raise ValueError(f"Expected one bounded download section in {name}")
        before, remaining = text.split(START)
        _, after = remaining.split(END)
        updates[path] = before + START + "\n\n" + section + "\n\n" + END + after
    # Validate every page before writing any of them.
    for path, text in updates.items():
        path.write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-json", type=Path, required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    release = json.loads(args.release_json.read_text(encoding="utf-8"))
    section = download_section(release, args.repository, args.source_commit, engine_version())
    update_pages(ROOT, section)


if __name__ == "__main__":
    main()
