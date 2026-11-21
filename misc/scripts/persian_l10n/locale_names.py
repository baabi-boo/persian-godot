"""Collect editor-visible locale display names without changing locale codes."""

import re
from pathlib import Path


def collect_locale_names():
    source = Path("core/string/locales.h").read_text(encoding="utf-8")
    for table, reverse in [("country_names", False), ("language_list", False), ("script_list", True)]:
        match = re.search(r"\b" + table + r"\[.*?=\s*\{(.*?)\n\};", source, re.DOTALL)
        if match is None:
            raise ValueError("Locale name table is missing: " + table)
        for first, second in re.findall(r'\{\s*"([^"]*)",\s*"([^"]*)"', match.group(1)):
            yield first if reverse else second
