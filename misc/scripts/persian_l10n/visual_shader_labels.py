"""Collect built-in Visual Shader display labels without changing shader names.

These labels are translated at the editor presentation boundary. The source
values still identify add-menu options, generated-code captions and graph ports.
Only native declarations are visited; project scripts and custom-node labels are
not part of the editor catalog.
"""

from __future__ import annotations

from pathlib import Path

from cpp_translation import _arguments, _decode_string, _literal, _tokens

PORT_IDENTIFIERS = frozenset((
    "Nref",
    "a < b",
    "a == b",
    "a > b",
    "b(*)",
    "c(+)",
    "false",
    "true",
    "rgb",
    "uv",
    "uv2",
    "uvw",
    "UV",
    "UV2",
    "sampler2D",
    "sampler2DArray",
    "sampler3D",
    "samplerCube",
))
DISPLAY_METHODS = frozenset(("get_caption", "get_input_port_name", "get_output_port_name"))


def _matching(tokens, opening, left="{", right="}"):
    depth = 0
    for index in range(opening, len(tokens)):
        token = tokens[index]
        if token.kind != "punctuation":
            continue
        if token.value == left:
            depth += 1
        elif token.value == right:
            depth -= 1
            if depth == 0:
                return index
    raise ValueError(f"Unclosed {left!r} on source line {tokens[opening].line}")


def _initializer(tokens, name, owner=None):
    """Yield each exact native table initializer, excluding references to it."""
    for index, token in enumerate(tokens):
        if token.kind != "identifier" or token.value != name:
            continue
        if owner and (index < 3 or [part.value for part in tokens[index - 3 : index]] != [owner, ":", ":"]):
            continue
        end = index + 1
        if end >= len(tokens) or tokens[end].value != "[":
            continue
        end = _matching(tokens, end, "[", "]") + 1
        if end + 1 >= len(tokens) or [part.value for part in tokens[end : end + 2]] != ["=", "{"]:
            continue
        opening = end + 1
        yield tokens[opening + 1 : _matching(tokens, opening)]


def _first_row_strings(tokens):
    """Read the display-name field, never a row's shader-code/value field."""
    index = 0
    while index < len(tokens):
        if tokens[index].kind == "punctuation" and tokens[index].value == "{":
            end = _matching(tokens, index)
            for token in tokens[index + 1 : end]:
                if token.kind in ("string", "raw"):
                    yield _decode_string(token)
                    break
            index = end
        index += 1


def collect_visual_shader_labels(root: Path | str = "."):
    """Yield ``(label, relative_source_path)`` for displayed built-in strings."""
    root = Path(root)
    base = Path("modules/visual_shader")
    editor = base / "editor/visual_shader_editor_plugin.cpp"
    tokens = [token for token in _tokens((root / editor).read_text(encoding="utf-8")) if token.kind != "comment"]
    found = set()

    def add(label, path, *, port=False):
        if not label or (port and (len(label) <= 1 or label in PORT_IDENTIFIERS)):
            return
        found.add((label, path.as_posix()))

    for index, token in enumerate(tokens):
        if (
            token.kind == "identifier"
            and token.value == "AddOption"
            and index + 1 < len(tokens)
            and tokens[index + 1].value == "("
        ):
            arguments = _arguments(tokens, index + 1)
            if len(arguments) < 2:
                continue
            add(_literal(arguments[0]), editor)
            category = _literal(arguments[1])
            if category is not None:
                for label in category.split("/"):
                    add(label, editor)

    for table in _initializer(tokens, "float_constant_defs"):
        for label in _first_row_strings(table):
            add(label, editor)
    for table in _initializer(tokens, "vector_expanded_name"):
        for token in table:
            if token.kind in ("string", "raw"):
                add(_decode_string(token), editor, port=True)

    # Addons is the editor's fixed root; custom descendants are user content.
    add("Addons", editor)

    for source in sorted((root / base).rglob("*.cpp")):
        relative = source.relative_to(root)
        if "editor" in relative.parts:
            continue
        tokens = [token for token in _tokens(source.read_text(encoding="utf-8")) if token.kind != "comment"]
        for index, token in enumerate(tokens):
            if token.kind != "identifier" or token.value not in DISPLAY_METHODS or index < 3:
                continue
            if [part.value for part in tokens[index - 2 : index]] != [":", ":"] or not tokens[
                index - 3
            ].value.startswith("VisualShaderNode"):
                continue
            if index + 1 >= len(tokens) or tokens[index + 1].value != "(":
                continue
            end = _matching(tokens, index + 1, "(", ")") + 1
            if end < len(tokens) and tokens[end].value == "const":
                end += 1
            if end >= len(tokens) or tokens[end].value != "{":
                continue
            body = tokens[end + 1 : _matching(tokens, end)]
            for offset, part in enumerate(body):
                if part.kind != "identifier" or part.value != "return":
                    continue
                expression = []
                for candidate in body[offset + 1 :]:
                    if candidate.kind == "punctuation" and candidate.value == ";":
                        break
                    expression.append(candidate)
                label = _literal(expression)
                if label is not None:
                    add(label, relative, port=token.value != "get_caption")

        for table in _initializer(tokens, "ports", "VisualShaderNodeOutput"):
            for label in _first_row_strings(table):
                add(label, relative, port=True)

    yield from sorted(found)
