#!/usr/bin/env python3
"""Check selected C++ tests and a freshly unpacked Persian editor on its native OS.

These headless checks establish portable first-run settings, saved-language
persistence, runtime RTL state, translation loading, and text-server/font support.
They do not replace visual review for shaping, clipping, or interaction quality.
"""

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

import polib
from package_persian import ROOT, file_sha256

PROBE = """@tool
extends EditorPlugin

func _enter_tree() -> void:
	call_deferred("_verify")

func _verify() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	while EditorInterface.get_resource_filesystem().is_scanning():
		await get_tree().process_frame
	var expected := OS.get_cmdline_user_args()[0]
	var settings := EditorInterface.get_editor_settings()
	var base := EditorInterface.get_base_control()
	var text_server := TextServerManager.get_primary_interface()
	var font := EditorInterface.get_editor_theme().get_font("main", "EditorFonts")
	var failures: Array[String] = []
	if settings.get_setting("interface/editor/localization/editor_language") != expected:
		failures.append("saved editor locale")
	if EditorInterface.get_editor_language() != expected or TranslationServer.get_tool_locale() != expected:
		failures.append("active editor locale")
	if base.is_layout_rtl() != (expected == "fa"):
		failures.append("editor layout direction")
	if not text_server.has_feature(TextServer.FEATURE_BIDI_LAYOUT) or not text_server.has_feature(TextServer.FEATURE_SHAPING):
		failures.append("advanced text support")
	if expected == "fa":
		if base.tr("File") == "File":
			failures.append("editor translation loading")
		var catalogs: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/persian_probe/catalogs.json"))
		var checked := 0
		var mismatches := 0
		for domain_name in catalogs:
			if not TranslationServer.has_domain(domain_name):
				failures.append("missing translation domain: " + domain_name)
				continue
			var domain := TranslationServer.get_or_add_domain(domain_name)
			for item in catalogs[domain_name]:
				var matches := true
				if item.has("plural"):
					for index in range(2):
						if domain.translate_plural(item["source"], item["plural"], index + 1, item["context"]) != item["values"][index]:
							matches = false
				else:
					matches = domain.translate(item["source"], item["context"]) == item["value"]
				checked += 1
				if not matches:
					mismatches += 1
					if mismatches <= 10:
						failures.append("compiled translation catalog: " + domain_name + ": " + item["source"].left(100))
		if mismatches == 0:
			print("PERSIAN_COMPILED_CATALOGS_OK:", checked)
		else:
			failures.append("catalog mismatches: " + str(mismatches))
		for character in "فارسی":
			if not font.has_char(character.unicode_at(0)):
				failures.append("Persian font coverage")
		if font.get_string_size("فارسی", HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x <= 0:
			failures.append("Persian text measurement")
	if not failures.is_empty():
		push_error("Persian package smoke failed: " + ", ".join(failures))
		get_tree().quit(1)
		return
	print("PERSIAN_PACKAGE_SMOKE_OK:", expected)
	get_tree().quit()
"""


def run(binary, *arguments, cwd=None, timeout=120):
    result = subprocess.run(
        [str(binary), *arguments],
        cwd=cwd,
        check=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
    )
    print(result.stdout, end="")
    return result.stdout


def catalog_expectations():
    """Compare every active PO entry with the actual compiled native domains."""
    catalogs = {
        "godot.editor": ["editor/translations/editor/fa.po", "editor/translations/extractable/fa.po"],
        "godot.properties": ["editor/translations/properties/fa.po"],
        "godot.documentation": ["doc/translations/fa.po"],
    }
    result = {}
    for domain, paths in catalogs.items():
        messages = {}
        for path in paths:
            for entry in polib.pofile(ROOT / path):
                if entry.obsolete:
                    continue
                if "fuzzy" in entry.flags or not entry.translated():
                    raise ValueError(f"Cannot check incomplete catalog entry in {path}: {entry.msgid[:100]}")
                message = {"source": entry.msgid, "context": entry.msgctxt or ""}
                if entry.msgid_plural:
                    message.update(plural=entry.msgid_plural, values=[entry.msgstr_plural[index] for index in range(2)])
                else:
                    message["value"] = entry.msgstr
                key = (entry.msgctxt or "", entry.msgid)
                if key in messages and messages[key] != message:
                    raise ValueError(f"Conflicting messages in {domain}: {entry.msgid[:100]}")
                messages[key] = message
        if not messages:
            raise ValueError(f"No expected translations for {domain}")
        result[domain] = list(messages.values())
    return result


def require_test_count(output, minimum=8):
    summary = re.search(r"test cases:\s*(\d+)\s*\|\s*(\d+)\s+passed\s*\|\s*(\d+)\s+failed", output)
    if not summary:
        raise ValueError("No doctest test-case summary was emitted")
    total, passed, failed = map(int, summary.groups())
    if total < minimum or passed != total or failed:
        raise ValueError(
            f"Expected at least {minimum} passing localization tests; got {total} total, {passed} passed, {failed} failed"
        )


def check_regressions(binary):
    # Editor test fixtures can create settings markers in their working directory.
    # Keep those temporary files out of the source tree checked by the packager.
    with tempfile.TemporaryDirectory(prefix="godot-persian-tests-") as temp:
        shutil.copytree(ROOT / "tests/data", Path(temp) / "tests/data")
        output = run(binary, "--headless", "--test", "--test-case=*PropertyOptionTranslation*", "--no-colors", cwd=temp)
        require_test_count(output, minimum=8)
        output = run(binary, "--headless", "--test", "--test-case=*GDScriptLocalization*", "--no-colors", cwd=temp)
        require_test_count(output, minimum=11)
        output = run(binary, "--headless", "--test", "--test-case=*TranslationLoaderPO*", "--no-colors", cwd=temp)
        require_test_count(output, minimum=4)


def unpack(archive_path, destination):
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.infolist():
            name = PurePosixPath(member.filename)
            mode = member.external_attr >> 16
            if name.is_absolute() or ".." in name.parts or "\\" in member.filename or stat.S_ISLNK(mode):
                raise ValueError(f"Unsafe archive member: {member.filename}")
            archive.extract(member, destination)
            path = destination / member.filename
            if os.name != "nt" and path.is_file():
                path.chmod(mode & 0o777)


def verify_manifest(directory, manifest):
    if manifest.get("source_modified") is not False:
        raise ValueError("A release smoke test requires a package from clean source")
    commit = manifest.get("source_commit", "")
    reported = manifest.get("binary_version", "")
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or reported.rsplit(".", 1)[-1] != commit[:9]:
        raise ValueError("Package lacks matching source/binary version provenance")
    for name, digest in manifest["files"].items():
        path = directory / name
        if not path.is_file() or file_sha256(path) != digest:
            raise ValueError(f"Package content does not match manifest: {name}")
    if not (directory / "_sc_").is_file() or (directory / "editor_data").exists():
        raise ValueError("Package must contain a portable marker and no pre-existing editor profile")


def setting_value(text, name):
    match = re.search(rf"^{re.escape(name)}\s*=\s*(.+)$", text, re.MULTILINE)
    if not match:
        raise ValueError(f"Missing saved portable setting: {name}")
    return match.group(1).strip()


def check_package(archive_path):
    with tempfile.TemporaryDirectory(prefix="godot-persian-smoke-") as temp:
        workspace = Path(temp)
        unpacked = workspace / "editor"
        unpacked.mkdir()
        unpack(archive_path, unpacked)
        manifest = json.loads((unpacked / "build-info.json").read_text(encoding="utf-8"))
        verify_manifest(unpacked, manifest)
        binary = unpacked / manifest["executable"]
        if manifest["platform"] == "windows":
            binary = binary.with_name(binary.name.replace(".exe", ".console.exe"))
        version = run(binary, "--version", cwd=workspace).strip()
        if version != manifest["binary_version"]:
            raise ValueError("Unpacked executable version differs from the manifest")

        # No --language override: the actual first launch must choose Persian.
        run(binary, "--headless", "--project-manager", "--quit-after", "3", cwd=workspace)
        settings_files = list((unpacked / "editor_data").glob("editor_settings-*.tres"))
        if len(settings_files) != 1:
            raise ValueError("Expected exactly one new settings file beside the portable executable")
        settings_file = settings_files[0]
        settings = settings_file.read_text(encoding="utf-8")
        expected_settings = {
            "interface/editor/localization/editor_language": '"fa"',
            "interface/editor/localization/localize_settings": "true",
            "interface/editor/localization/ui_layout_direction": "0",
            "interface/inspector/default_property_name_style": "2",
            "interface/editor/appearance/use_native_file_dialogs": "false",
        }
        for name, expected in expected_settings.items():
            if setting_value(settings, name) != expected:
                raise ValueError(f"Unexpected first-launch setting: {name}")

        project = workspace / "پروژه_فارسی"
        project.mkdir()
        (project / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="آزمایش نسخهٔ فارسی"\n'
            '[editor_plugins]\nenabled=PackedStringArray("res://addons/persian_probe/plugin.cfg")\n',
            encoding="utf-8",
        )
        plugin = project / "addons/persian_probe"
        plugin.mkdir(parents=True)
        (plugin / "plugin.cfg").write_text(
            '[plugin]\nname="Persian package probe"\ndescription="Verify editor locale and text support"\n'
            'author="Godot Persian"\nversion="1.0"\nscript="probe.gd"\n',
            encoding="utf-8",
        )
        probe = plugin / "probe.gd"
        probe.write_text(PROBE, encoding="utf-8")
        (plugin / "catalogs.json").write_text(json.dumps(catalog_expectations(), ensure_ascii=False), encoding="utf-8")

        # An editor plugin that fails to parse never reaches its quit call.
        # Ask the actual packaged engine to parse it before starting the editor.
        run(
            binary,
            "--headless",
            "--path",
            str(project),
            "--script",
            str(probe),
            "--check-only",
            cwd=workspace,
            timeout=30,
        )

        def runtime_probe(locale):
            output = run(
                binary,
                "--headless",
                "--editor",
                "--path",
                str(project),
                "--max-fps",
                "60",
                "--quit-after",
                "6000",
                "--",
                locale,
                cwd=workspace,
            )
            if f"PERSIAN_PACKAGE_SMOKE_OK:{locale}" not in output:
                raise ValueError(f"Runtime locale/RTL/font probe did not complete for {locale}")

        runtime_probe("fa")

        # User choices must survive the portable _sc_ startup presets.
        settings = settings_file.read_text(encoding="utf-8")
        name = "interface/editor/localization/editor_language"
        settings, replacements = re.subn(
            rf"^{re.escape(name)}\s*=\s*.+$", f'{name} = "en"', settings, flags=re.MULTILINE
        )
        if replacements != 1:
            raise ValueError("Could not set the saved language for the persistence check")
        settings_file.write_text(settings, encoding="utf-8")
        runtime_probe("en")
        print(f"Verified portable package: {archive_path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, help="Run the compiled localization regression cases.")
    parser.add_argument("--archive", type=Path, help="Unpack and launch this native-platform release ZIP.")
    args = parser.parse_args()
    if args.binary is None and args.archive is None:
        parser.error("Provide --binary, --archive, or both")
    try:
        if args.binary:
            check_regressions(args.binary.resolve())
        if args.archive:
            check_package(args.archive.resolve())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        if isinstance(error, (subprocess.CalledProcessError, subprocess.TimeoutExpired)) and error.stdout:
            output = error.stdout
            if isinstance(output, bytes):
                output = output.decode("utf-8", errors="replace")
            print(output, file=sys.stderr)
        print(f"Persian package smoke failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
