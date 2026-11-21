"""Regression fixtures for literal C++ editor-message extraction."""

import importlib.util
import sys
import unittest
from pathlib import Path

import polib

EXTRACTORS = Path(__file__).resolve().parents[1] / "persian_l10n"
spec = importlib.util.spec_from_file_location("persian_cpp_translation_test", EXTRACTORS / "cpp_translation.py")
assert spec is not None and spec.loader is not None
scanner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = scanner
spec.loader.exec_module(scanner)


class EditorTranslationExtractionTests(unittest.TestCase):
    def calls(self, source):
        return list(scanner.translation_calls(source))

    def test_adjacent_multiline_strings_preserve_runtime_message_and_location(self):
        calls = self.calls('\nlabel.set_text(TTRC(\n    "First line.\\n"\n    "Second line."));\n')
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].message, "First line.\nSecond line.")
        self.assertEqual(calls[0].line, 2)

    def test_whitespace_comments_and_literal_context_concatenation(self):
        calls = self.calls('TTR /* label */ ( U"Script" /* join */ " Name",\n "Lo" "cale" );')
        self.assertEqual([(call.message, call.context) for call in calls], [("Script Name", "Locale")])

    def test_plural_count_with_nested_calls_and_commas_keeps_context(self):
        calls = self.calls(
            'TTRN("%d item", "%d items", count(paths.size(), choose(a, b)), "List");\n'
            'RTRN("One " "file", "Many files", sizes[index(1, 2)]);'
        )
        self.assertEqual(
            [(call.message, call.plural, call.context) for call in calls],
            [("%d item", "%d items", "List"), ("One file", "Many files", "")],
        )

    def test_comments_strings_and_larger_identifiers_are_not_calls(self):
        calls = self.calls(
            '// TTR("Comment")\n'
            '/*\n TTR("Block comment");\n */\n'
            'const char *example = "TTR(\\"Quoted example\\")";\n'
            'const char *raw = R"doc(TTR("Raw example"))doc";\n'
            'NOT_TTR("Wrong name"); TTR_SUFFIX("Wrong suffix"); TTR("Actual");'
        )
        self.assertEqual([call.message for call in calls], ["Actual"])

    def test_line_comment_continuation_stays_a_comment(self):
        calls = self.calls('// example \\\nTTR("Still commented")\nTTR("Actual");')
        self.assertEqual([call.message for call in calls], ["Actual"])
        self.assertEqual(calls[0].line, 3)

    def test_only_explicit_dynamic_label_comment_markers_are_extracted(self):
        calls = self.calls(
            '// TTR("Disabled example")\n'
            'folder_colors["red"] = color; // TRANSLATORS-EXTRACT: TTR("Red")\n'
            '/* TRANSLATORS-EXTRACT: TTR("Official Releases mirror") */\n'
        )
        self.assertEqual([call.message for call in calls], ["Red", "Official Releases mirror"])
        self.assertEqual([call.line for call in calls], [2, 3])

    def test_escapes_unicode_and_raw_strings_survive_po_round_trip(self):
        calls = self.calls(
            'TTR(U"\\u0633\\u0644\\u0627\\u0645: \\"quote\\"\\tC:\\\\path");\n'
            'TTR(R"doc(Line one\nLiteral \\n and "quotes")doc");'
        )
        self.assertEqual(calls[0].message, 'سلام: "quote"\tC:\\path')
        self.assertEqual(calls[1].message, 'Line one\nLiteral \\n and "quotes"')
        catalog = polib.POFile()
        for call in calls:
            catalog.append(polib.POEntry(msgid=call.message))
        self.assertEqual([entry.msgid for entry in polib.pofile(str(catalog))], [call.message for call in calls])

    def test_line_splicing_in_a_literal_does_not_add_a_runtime_newline(self):
        calls = self.calls('TTR("Con\\\ntinued");')
        self.assertEqual(calls[0].message, "Continued")

    def test_dynamic_messages_or_contexts_are_not_guessed(self):
        calls = self.calls(
            'TTR(variable); TTR("Prefix" + variable); TTR("Caption", dynamic_context);\n'
            'TTRN("One", dynamic_plural, count); TTR("Literal");'
        )
        self.assertEqual([call.message for call in calls], ["Literal"])

    def test_translator_notes_and_continuation_lines_attach_to_the_next_call(self):
        calls = self.calls(
            "// TRANSLATORS: First sentence.\n"
            "// Second sentence.\n"
            'label.set_text(TTR("First"));\n'
            'label.set_text(TTR("Unannotated"));\n'
            "/* TRANSLATORS: Block note.\n"
            " * Continued block note.\n"
            " */\n"
            'TTRC("Last");'
        )
        self.assertEqual(calls[0].comment, "First sentence.\nSecond sentence.")
        self.assertEqual(calls[1].comment, "")
        self.assertEqual(calls[2].comment, "Block note.\nContinued block note.")

    def test_note_on_an_array_entry_does_not_leak_to_the_next_entry(self):
        calls = self.calls('// TRANSLATORS: Noun.\nTTRC("First"),\nTTRC("Second"),\n')
        self.assertEqual([call.comment for call in calls], ["Noun.", ""])

    def test_export_delta_tooltips_are_extracted_in_full(self):
        source = EXTRACTORS.parents[2] / "editor/export/project_export.cpp"
        calls = self.calls(source.read_text(encoding="utf-8"))
        messages = [call.message for call in calls]
        delta_messages = [
            message
            for message in messages
            if message.startswith((
                "If checked, any change to a file already present in the base packs",
                "The Zstandard compression level to use when generating delta-encoded patches.",
                "How much smaller, when compared to the new file, a delta-encoded patch",
            ))
        ]
        self.assertEqual(len(delta_messages), 3)
        self.assertTrue(all("\n" in message for message in delta_messages))
        zstandard = next(message for message in delta_messages if message.startswith("The Zstandard"))
        self.assertTrue(zstandard.endswith("currently level %d."))


if __name__ == "__main__":
    unittest.main()
