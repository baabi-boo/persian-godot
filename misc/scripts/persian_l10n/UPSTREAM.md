# Translation extractor provenance

The extraction logic in this directory comes from the Godot project:

- Source: https://github.com/godotengine/godot-editor-l10n/tree/8d45a203b1bc1ef0d50ba26823064102cc6825ba/scripts
- Snapshot: 21 November 2026
- License: Godot source license (MIT; see the repository LICENSE.txt).

The Persian fork adapts output handling: catalogs are written to an explicit temporary directory, wrapped with polib rather than an unchecked shell invocation of msgmerge, and generated build directories are excluded. Extraction retains upstream source-location, plural, property-name normalization, and context handling. The validator regenerates templates from the current checkout rather than trusting the subset of messages already present in a language catalog.

Install the validation dependency with `python -m pip install polib==1.2.0`.

`enum_hints.py` is a fork addition. It collects built-in enum and flag display labels that upstream does not include, following balanced C++ argument lists and local hint-string initializers. The editor translates these captions separately from the unchanged stored option values.

`cpp_translation.py` replaces the editor extractor's line-based matching with a
lexical scanner. It joins adjacent C++ literals, reads multiline calls and nested
plural-count expressions, preserves literal contexts and translator notes, and
ignores ordinary comments and quoted examples. Deliberate markers for dynamic
labels must use `TRANSLATORS-EXTRACT: TTR("Label")` inside a comment. The scanner
decodes string escapes before polib serializes the extracted message, preserving
runtime message keys and 1-based source locations. It does not evaluate macros
or preprocess platform branches.
