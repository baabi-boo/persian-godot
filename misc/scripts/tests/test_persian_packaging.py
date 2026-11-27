"""Regression checks for release provenance and packaged runtime verification."""

import contextlib
import importlib
import io
import json
import plistlib
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
packager = importlib.import_module("package_persian")
smoke = importlib.import_module("smoke_persian_package")
macos = importlib.import_module("configure_persian_macos")


COMMIT = "0123456789abcdef0123456789abcdef01234567"
VERSION = "4.8.beta.persian.012345678"


class BinaryProvenanceTests(unittest.TestCase):
    def setUp(self):
        config = patch.object(
            packager, "version_config", return_value=SimpleNamespace(major=4, minor=8, patch=0, status="beta")
        )
        config.start()
        self.addCleanup(config.stop)

    def test_matching_embedded_commit_is_recorded(self):
        with patch.object(packager.subprocess, "check_output", return_value=VERSION + "\n"):
            self.assertEqual(packager.require_binary_version(Path("godot"), COMMIT), VERSION)

    def test_stale_binary_is_rejected(self):
        with patch.object(packager.subprocess, "check_output", return_value="4.8.beta.persian.aaaaaaaaa\n"):
            with self.assertRaisesRegex(ValueError, "does not match HEAD"):
                packager.require_binary_version(Path("godot"), COMMIT)

    def test_different_engine_version_is_rejected(self):
        with patch.object(packager.subprocess, "check_output", return_value="4.7.beta.persian.012345678\n"):
            with self.assertRaisesRegex(ValueError, "does not match source version"):
                packager.require_binary_version(Path("godot"), COMMIT)

    def test_missing_commit_is_rejected(self):
        with patch.object(packager.subprocess, "check_output", return_value="4.8.beta.persian\n"):
            with self.assertRaisesRegex(ValueError, "embedded source commit"):
                packager.require_binary_version(Path("godot"), COMMIT)


class PackagedContentTests(unittest.TestCase):
    def test_cache_manifest_can_stay_outside_source_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkout = root / "checkout"
            checkout.mkdir()
            cache = root / "cache/00"
            cache.mkdir(parents=True)
            redundant = cache / "old-object"
            redundant.write_bytes(b"obsolete cached object")
            retained = cache / "current-object"
            retained.write_bytes(b"object still needed")
            # A stale default manifest must not override the explicit runner path.
            (checkout / "redundant.txt").write_text(str(retained) + "\n", encoding="utf-8")
            manifest = root / "runner-temporary-list.txt"
            manifest.write_text(str(redundant) + "\n", encoding="utf-8")
            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "purge_cache.py"),
                    "0",
                    str(cache.parent),
                    "--redundant-file",
                    str(manifest),
                ],
                cwd=checkout,
                check=True,
                capture_output=True,
            )
            self.assertFalse(redundant.exists())
            self.assertTrue(retained.exists())
            self.assertEqual(sorted(path.name for path in checkout.iterdir()), ["redundant.txt"])

    def test_round_trip_hashes_permissions_and_clean_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary_dir = root / "bin"
            binary_dir.mkdir()
            (binary_dir / "godot.linuxbsd.editor.x86_64.persian").write_bytes(b"\x7fELFfixture")
            dist = root / "misc/dist/persian"
            dist.mkdir(parents=True)
            (dist / "_sc_").write_text('[presets]\ninterface/editor/localization/editor_language = "fa"\n')
            (dist / "README.fa.md").write_text("راهنمای فارسی", encoding="utf-8")
            (root / "LICENSE.txt").write_text("License fixture")
            (root / "COPYRIGHT.txt").write_text("Copyright fixture")
            (root / "version.py").write_text('major=4\nminor=8\npatch=0\nstatus="beta"\n')
            with (
                patch.object(packager, "ROOT", root),
                patch.object(packager, "git_output", side_effect=[COMMIT, ""]),
                patch.object(packager, "require_binary_version", return_value=VERSION),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                archive = packager.package("linux", binary_dir, root / "output", require_clean=True)
            target = root / "unpacked"
            target.mkdir()
            smoke.unpack(archive, target)
            manifest = json.loads((target / "build-info.json").read_text(encoding="utf-8"))
            smoke.verify_manifest(target, manifest)
            self.assertEqual(manifest["binary_version"], VERSION)
            self.assertEqual(manifest["source_repository"], "https://github.com/baabi-boo/persian-godot")
            self.assertFalse((target / "editor_data").exists())
            self.assertEqual(archive.with_suffix(".zip.sha256").read_text().split()[0], packager.file_sha256(archive))
            if sys.platform != "win32":
                self.assertEqual((target / manifest["executable"]).stat().st_mode & 0o777, 0o755)
            (target / "README.fa.md").write_text("Corrupted after packaging")
            with self.assertRaisesRegex(ValueError, "does not match manifest"):
                smoke.verify_manifest(target, manifest)

    def test_release_rejects_modified_source_before_writing_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(packager, "git_output", side_effect=[COMMIT, " M README.md"]):
                with self.assertRaisesRegex(ValueError, r"(?s)source tree is modified.* M README.md"):
                    packager.package("linux", root, root / "output", require_clean=True)
            self.assertFalse((root / "output").exists())


class MacOSPackageTests(unittest.TestCase):
    @staticmethod
    def universal_header(architectures=(0x01000007, 0x0100000C)):
        return (
            b"\xca\xfe\xba\xbe"
            + struct.pack(">I", len(architectures))
            + b"".join(struct.pack(">IIIII", cpu, 0, 0, 0, 0) for cpu in architectures)
        )

    def test_incomplete_or_wrong_mac_architectures_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "Godot"
            for content in (
                b"\xcf\xfa\xed\xfethin ARM build",
                b"\xca\xfe\xba\xbe",
                self.universal_header((0x01000007,)),
                self.universal_header((0x01000007, 0x01000007)),
            ):
                with self.subTest(content=content):
                    binary.write_bytes(content)
                    with self.assertRaises(ValueError):
                        packager.require_binary(binary, "macos")
            binary.write_bytes(self.universal_header())
            packager.require_binary(binary, "macos")

    def test_mac_bundle_round_trip_keeps_signature_and_external_portable_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary_dir = root / "bin"
            bundle = binary_dir / "godot_macos_editor_persian.app"
            contents = bundle / "Contents"
            (contents / "MacOS").mkdir(parents=True)
            binary = contents / "MacOS/Godot"
            binary.write_bytes(self.universal_header())
            binary.chmod(0o755)
            with (contents / "Info.plist").open("wb") as output:
                plistlib.dump(
                    {
                        "CFBundleExecutable": "Godot",
                        "CFBundlePackageType": "APPL",
                        "LSMinimumSystemVersion": "11.0",
                    },
                    output,
                )
            # The real SCons template includes these unused architecture plists.
            # A signed ZIP must not depend on extended attributes for either one.
            for name in ("Info_arm64.plist", "Info_x86_64.plist"):
                (contents / name).write_bytes(b"unused architecture template")
            macos.configure(bundle)
            for name in ("Info_arm64.plist", "Info_x86_64.plist"):
                self.assertFalse((contents / name).exists())
            with (contents / "Info.plist").open("rb") as source:
                info = plistlib.load(source)
            self.assertEqual(info["LSMinimumSystemVersion"], "11.0")
            self.assertEqual(info["CFBundleDevelopmentRegion"], "fa")
            self.assertEqual(info["CFBundleIdentifier"], "org.godotengine.godot.persian")
            signature = contents / "_CodeSignature/CodeResources"
            signature.parent.mkdir()
            signature.write_bytes(b"signature fixture")
            dist = root / "misc/dist/persian"
            dist.mkdir(parents=True)
            (dist / "_sc_").write_text('[presets]\ninterface/editor/localization/editor_language = "fa"\n')
            (dist / "README.fa.md").write_text("راهنمای فارسی", encoding="utf-8")
            (root / "LICENSE.txt").write_text("License fixture")
            (root / "COPYRIGHT.txt").write_text("Copyright fixture")
            (root / "version.py").write_text('major=4\nminor=8\npatch=0\nstatus="beta"\n')
            with (
                patch.object(packager, "ROOT", root),
                patch.object(packager, "git_output", side_effect=[COMMIT, ""]),
                patch.object(packager, "require_binary_version", return_value=VERSION),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                archive = packager.package("macos", binary_dir, root / "output", require_clean=True)
            self.assertEqual(archive.name, "godot-persian-4.8-beta-macos-universal.zip")
            target = root / "unpacked"
            target.mkdir()
            smoke.unpack(archive, target)
            manifest = json.loads((target / "build-info.json").read_text(encoding="utf-8"))
            smoke.verify_manifest(target, manifest)
            self.assertEqual(manifest["architecture"], "universal")
            for name in ("Info_arm64.plist", "Info_x86_64.plist"):
                self.assertNotIn("Godot-Persian.app/Contents/" + name, manifest["files"])
            self.assertEqual(manifest["executable"], "Godot-Persian.app/Contents/MacOS/Godot")
            self.assertTrue((target / "_sc_").is_file())
            self.assertFalse((target / "Godot-Persian.app/Contents/MacOS/_sc_").exists())
            self.assertIn("Godot-Persian.app/Contents/_CodeSignature/CodeResources", manifest["files"])
            self.assertIn("Godot-Persian.app/Contents/Resources/fa.lproj/InfoPlist.strings", manifest["files"])
            self.assertEqual((target / manifest["executable"]).stat().st_mode & 0o777, 0o755)


class RuntimeGateTests(unittest.TestCase):
    def test_zero_selected_tests_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "at least 8"):
            smoke.require_test_count("[doctest] test cases: 0 | 0 passed | 0 failed | 500 skipped")

    def test_all_expected_tests_must_pass(self):
        smoke.require_test_count("[doctest] test cases: 8 | 8 passed | 0 failed | 500 skipped")
        with self.assertRaises(ValueError):
            smoke.require_test_count("[doctest] test cases: 7 | 7 passed | 0 failed | 500 skipped")
        with self.assertRaises(ValueError):
            smoke.require_test_count("[doctest] test cases: 8 | 7 passed | 1 failed | 500 skipped")

    def test_timeout_preserves_engine_diagnostics(self):
        for output in ("Parse Error: پیام آزمایشی", "Parse Error: پیام آزمایشی".encode()):
            with self.subTest(output_type=type(output).__name__):
                captured = io.StringIO()
                with (
                    patch.object(sys, "argv", ["smoke_persian_package.py", "--binary", "godot"]),
                    patch.object(
                        smoke,
                        "check_regressions",
                        side_effect=subprocess.TimeoutExpired("godot", 120, output=output),
                    ),
                    contextlib.redirect_stderr(captured),
                ):
                    self.assertEqual(smoke.main(), 1)
                self.assertIn("Parse Error: پیام آزمایشی", captured.getvalue())
                self.assertIn("timed out", captured.getvalue())

    def test_missing_settings_are_not_assumed_to_match_defaults(self):
        with self.assertRaisesRegex(ValueError, "Missing saved portable setting"):
            smoke.setting_value('[gd_resource type="EditorSettings"]', "interface/editor/localization/editor_language")


if __name__ == "__main__":
    unittest.main()
