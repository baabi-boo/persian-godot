"""Regression checks for source coverage and Persian formatting integrity."""

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import polib

SCRIPT = Path(__file__).resolve().parents[1] / "validate_persian_localization.py"
spec = importlib.util.spec_from_file_location("persian_validator", SCRIPT)
assert spec is not None and spec.loader is not None
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


class FormattingTests(unittest.TestCase):
    def test_placeholder_order_cannot_change(self):
        self.assertTrue(validator.translation_errors("Value %d in %s", "%s مقدار %d"))
        self.assertFalse(validator.translation_errors("Value %d in %s", "مقدار %d در %s"))

    def test_plain_bracketed_label_is_translatable(self):
        self.assertFalse(validator.translation_errors("[Unsaved Profile]", "[نمایهٔ ذخیره‌نشده]"))

    def test_hint_text_is_translatable_without_changing_structure(self):
        self.assertFalse(
            validator.translation_errors("[hint=Line %d, column %d]Error[/hint]", "[hint=خط %d، ستون %d]خطا[/hint]")
        )
        self.assertTrue(validator.translation_errors("[b]Error[/b]", "[i]خطا[/i]"))

    def test_code_and_reference_identifiers_are_preserved(self):
        source = "Call [method Node.add_child] with [code]child[/code]."
        self.assertFalse(
            validator.translation_errors(
                source, "متد [method Node.add_child] را با [code]child[/code] فراخوانی کنید.", documentation=True
            )
        )
        self.assertTrue(
            validator.translation_errors(
                source, "متد [method Node.add_child] را با [code]فرزند[/code] فراخوانی کنید.", documentation=True
            )
        )

    def test_direction_override_rejected(self):
        self.assertTrue(validator.translation_errors("Name", "\u202eنام"))

    def test_nonempty_english_prose_is_not_a_translation(self):
        self.assertTrue(validator.language_errors("Save", "Save"))
        self.assertTrue(validator.language_errors("Open the project.", "Load the project."))
        self.assertFalse(validator.language_errors("Open the project.", "پروژه را باز کنید."))

    def test_code_and_reviewed_identifiers_need_no_persian_prefix(self):
        self.assertFalse(validator.language_errors("Vulkan", "Vulkan"))
        self.assertFalse(validator.language_errors("Node", "Node", documentation=True))
        self.assertFalse(
            validator.language_errors("[code]get_node()[/code]", "[code]get_node()[/code]", documentation=True)
        )
        self.assertTrue(
            validator.language_errors(
                "Call [code]get_node()[/code].", "Call [code]get_node()[/code].", documentation=True
            )
        )


class SharedDomainTests(unittest.TestCase):
    def check_catalogs(self, editor_entry, common_entry):
        with tempfile.TemporaryDirectory() as directory:
            paths = {}
            for category, entry in (("editor", editor_entry), ("extractable", common_entry)):
                catalog = polib.POFile()
                catalog.append(entry)
                paths[category] = Path(directory) / f"{category}.po"
                catalog.save(str(paths[category]))
            with patch.dict(validator.CATALOGS, paths):
                return validator.shared_domain_conflicts()

    def test_shared_file_label_must_not_depend_on_catalog_load_order(self):
        conflicts = self.check_catalogs(
            polib.POEntry(msgid="File:", msgstr="فایل:"),
            polib.POEntry(msgid="File:", msgstr="پرونده:"),
        )
        self.assertEqual([entry["msgid"] for entry in conflicts], ["File:"])
        self.assertFalse(
            self.check_catalogs(
                polib.POEntry(msgid="File:", msgstr="فایل:"),
                polib.POEntry(msgid="File:", msgstr="فایل:"),
            )
        )

    def test_distinct_contexts_can_have_distinct_translations(self):
        self.assertFalse(
            self.check_catalogs(
                polib.POEntry(msgid="Space", msgctxt="physics", msgstr="فضا"),
                polib.POEntry(msgid="Space", msgctxt="keyboard", msgstr="فاصله"),
            )
        )

    def test_plural_disagreement_in_shared_domain_is_rejected(self):
        self.assertTrue(
            self.check_catalogs(
                polib.POEntry(msgid="%d file", msgid_plural="%d files", msgstr_plural={0: "%d فایل", 1: "%d فایل"}),
                polib.POEntry(msgid="%d file", msgid_plural="%d files", msgstr_plural={0: "%d فایل", 1: "%d پرونده"}),
            )
        )


class ExtractionTests(unittest.TestCase):
    def test_class_extractor_preserves_line_number_parser(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "Tiny.xml").write_text(
                '<class name="Tiny"><brief_description>A short description.</brief_description>'
                "<description>A full description.</description></class>",
                encoding="utf-8",
            )
            output = folder / "classes.pot"
            subprocess.run(
                [
                    sys.executable,
                    str(validator.EXTRACTORS / "extract_classes.py"),
                    "--path",
                    str(folder),
                    "--output",
                    str(output),
                ],
                cwd=validator.ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            catalog = polib.pofile(str(output))
            self.assertIsNotNone(catalog.find("A short description."))
            self.assertIsNotNone(catalog.find("A full description."))


class CoverageTests(unittest.TestCase):
    def test_nonempty_partial_catalog_does_not_count_as_complete(self):
        template = polib.POFile()
        template.extend([polib.POEntry(msgid="Open"), polib.POEntry(msgid="Save")])
        po = polib.POFile()
        po.metadata = {"Language": "fa", "Plural-Forms": "nplurals=2; plural=(n > 1);"}
        po.append(polib.POEntry(msgid="Open", msgstr="باز کردن"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fa.po"
            po.save(str(path))
            with patch.dict(validator.CATALOGS, {"editor": path}), patch.object(validator, "ROOT", Path(directory)):
                result = validator.validate_catalog("editor", template)
        self.assertEqual(result["source_messages"], 2)
        self.assertEqual(result["valid_translated_messages"], 1)
        self.assertEqual(result["missing_messages"], 1)
        self.assertEqual(result["coverage_percent"], 50.0)

    def test_context_is_part_of_the_lookup_key(self):
        first = polib.POEntry(msgid="Space", msgctxt="physics")
        second = polib.POEntry(msgid="Space", msgctxt="keyboard")
        self.assertNotEqual(validator.key(first), validator.key(second))


if __name__ == "__main__":
    unittest.main()
