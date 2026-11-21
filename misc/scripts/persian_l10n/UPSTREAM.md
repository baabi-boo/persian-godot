# Translation extractor provenance

The extraction logic in this directory comes from the Godot project:

- Source: https://github.com/godotengine/godot-editor-l10n/tree/8d45a203b1bc1ef0d50ba26823064102cc6825ba/scripts
- Snapshot: 21 November 2026
- License: Godot source license (MIT; see the repository LICENSE.txt).

The Persian fork adapts only output handling: catalogs are written to an explicit temporary directory, wrapped with polib rather than an unchecked shell invocation of msgmerge, and generated build directories are excluded. Extraction retains upstream source-location, plural, property-name normalization, and context handling. The validator regenerates templates from the current checkout rather than trusting the subset of messages already present in a language catalog.

Install the validation dependency with `python -m pip install polib==1.2.0`.
