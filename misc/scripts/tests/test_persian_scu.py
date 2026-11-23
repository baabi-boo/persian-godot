"""Keep generated SCU sources consistent with the test archive's force-link hooks."""

import contextlib
import glob
import importlib
import importlib.util
import io
import os
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
scu = importlib.import_module("scu_builders")
spec = importlib.util.spec_from_file_location("persian_scu_test_builders", ROOT / "tests/test_builders.py")
assert spec is not None and spec.loader is not None
test_builders = importlib.util.module_from_spec(spec)
spec.loader.exec_module(test_builders)


class PersianSCUTests(unittest.TestCase):
    def test_generated_sources_supply_every_force_link_hook_once(self):
        """Missing tests/editor files previously caused three undefined symbols."""
        test_calls = []

        def capture_tests(folders, *args, **kwargs):
            if folders[0] == "tests":
                test_calls.append((folders, args, kwargs))

        with (
            patch.object(scu, "process_folder", side_effect=capture_tests),
            patch.object(scu, "_max_includes_per_scu", 1024),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            scu.generate_scu_files(1024)
        self.assertEqual(len(test_calls), 1)

        # Match tests/SCsub's recursive discovery rather than duplicating the
        # manually maintained SCU folder list under test.
        linked = glob.glob("*/**/*.cpp", root_dir=ROOT / "tests", recursive=True)
        expected = [(Path("tests") / name).as_posix() for name in linked]
        expected += [path.relative_to(ROOT).as_posix() for path in (ROOT / "tests").glob("*.cpp")]
        expected = [name for name in expected if not name.endswith(".gen.cpp")]
        self.assertIn("tests/editor/test_property_option_translation.cpp", expected)
        self.assertIn("tests/editor/test_gdscript_localization.cpp", expected)
        self.assertIn("tests/editor/test_gdscript_vm_localization.cpp", expected)

        # Generate real SCU files in an isolated filename-only fixture; do not
        # rewrite the checkout's build outputs while running Python tests.
        previous_directory = Path.cwd()
        with tempfile.TemporaryDirectory(prefix="godot-persian-scu-") as temporary:
            root = Path(temporary)
            for name in expected:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            folders, args, kwargs = test_calls[0]
            try:
                with (
                    patch.object(scu, "base_folder_path", str(root) + "/"),
                    patch.object(scu, "base_folder_only", root.name),
                    patch.object(scu, "_scu_folders", set()),
                    patch.object(scu, "_max_includes_per_scu", 1024),
                ):
                    scu.process_folder(folders, *args, **kwargs)
            finally:
                os.chdir(previous_directory)

            included = []
            for path in (root / "tests/.scu").glob("*.gen.cpp"):
                included.extend(re.findall(r'^#include "([^"]+)"$', path.read_text(), flags=re.MULTILINE))
            included = [Path(name).as_posix() for name in included]
            self.assertEqual(Counter(included), Counter(expected))

            header = root / "force_link.gen.h"
            test_builders.force_link_builder([header], [SimpleNamespace(read=lambda: linked)], {})
            calls = header.read_text().split("void ForceLink::force_link_tests() {", 1)[1]
            required = re.findall(r"force_link_(\w+)\(\);", calls)
            supplied = []
            for name in included:
                source = (ROOT / name).read_text(encoding="utf-8")
                supplied.extend(re.findall(r"^TEST_FORCE_LINK\((\w+)\)", source, flags=re.MULTILINE))
            self.assertEqual(Counter(supplied), Counter(required))


if __name__ == "__main__":
    unittest.main()
