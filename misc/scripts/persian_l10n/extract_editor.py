#!/usr/bin/env python3

import os
import os.path
import sys

import polib
from common import Message, get_source_files
from cpp_translation import translation_calls
from locale_names import collect_locale_names
from visual_shader_labels import collect_visual_shader_labels

messages_map: dict[tuple[str, str], Message] = {}  # (id, context) -> Message.

line_nb = False

for arg in sys.argv[1:]:
    if arg == "--with-line-nb":
        print("Enabling line numbers in the context locations.")
        line_nb = True
    else:
        sys.exit("Non supported argument '" + arg + "'. Aborting.")


if not os.path.exists("editor"):
    sys.exit("ERROR: This script should be started from the root of the Godot git repo.")

main_po = """
# LANGUAGE translation of the Godot Engine editor interface.
# Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md).
# Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.
# This file is distributed under the same license as the Godot source code.
#
# FIRST AUTHOR <EMAIL@ADDRESS>, YEAR.
#
#, fuzzy
msgid ""
msgstr ""
"Project-Id-Version: Godot Engine editor interface\\n"
"Report-Msgid-Bugs-To: https://github.com/godotengine/godot\\n"
"MIME-Version: 1.0\\n"
"Content-Type: text/plain; charset=UTF-8\\n"
"Content-Transfer-Encoding: 8-bit\\n"\n
"""


def process_file(f, fname):
    for call in translation_calls(f.read()):
        location = os.path.relpath(fname).replace("\\", "/")
        if line_nb:
            location += ":" + str(call.line)
        comment = "TRANSLATORS: " + call.comment if call.comment else ""
        _add_message(call.message, call.plural, call.context, location, comment)


def _add_message(msg, msg_plural, msgctx, location, translator_comment):
    key = (msg, msgctx)
    message = messages_map.get(key)
    if not message:
        message = Message()
        message.msgid = msg
        message.msgid_plural = msg_plural
        message.msgctxt = msgctx
        message.locations = []
        message.comments = []
        messages_map[key] = message
    if location not in message.locations:
        message.locations.append(location)
    if translator_comment and translator_comment not in message.comments:
        message.comments.append(translator_comment)


print("Updating the editor.pot template...")

for fname in get_source_files():
    with open(fname, "r", encoding="utf8") as f:
        process_file(f, fname)

# Locale selectors display names from core tables through the editor domain.
for label in collect_locale_names():
    _add_message(label, "", "", "core/string/locales.h", "Locale display name; ISO codes are not translated.")

# Native Visual Shader captions are stored separately from their display text.
for label, location in collect_visual_shader_labels():
    _add_message(
        label,
        "",
        "",
        location,
        "Built-in Visual Shader display label; source identifiers and user labels remain unchanged.",
    )

# The scanner returns decoded C++ string values. Let polib escape them for PO
# output rather than interpolating arbitrary source text into quoted PO lines.
catalog = polib.pofile(main_po, wrapwidth=80)
for message in messages_map.values():
    occurrences = []
    for location in message.locations:
        filename, separator, number = location.rpartition(":")
        occurrences.append((filename, number) if separator and number.isdigit() else (location, ""))
    catalog.append(
        polib.POEntry(
            msgid=message.msgid,
            msgid_plural=message.msgid_plural,
            msgctxt=message.msgctxt or None,
            msgstr_plural={0: "", 1: ""} if message.msgid_plural else {},
            comment="\n".join(message.comments),
            occurrences=occurrences,
        )
    )

output_directory = os.environ.get("GODOT_PERSIAN_TEMPLATE_DIR", ".")
os.makedirs(output_directory, exist_ok=True)
output_path = os.path.join(output_directory, "editor.pot")
catalog.save(output_path)
print(output_path)
