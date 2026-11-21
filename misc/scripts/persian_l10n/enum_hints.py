"""Extract display labels from built-in enum/flags hints, preserving saved values.

Upstream's property extractor collects names but not enum option labels. These
labels are rendered by the Persian fork through the property translation domain.
This scanner reads balanced C++ call arguments; it does not rewrite C++ source.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

CALL = re.compile(r"\b(PropertyInfo|EDITOR_SETTING(?:_BASIC|_USAGE)?)\s*\(")
TOKEN = re.compile(
    r'//[^\n]*|/\*.*?\*/|(?:u8|[uUL])?"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[(){}\[\],]|[^(){}\[\],"\'/]+|.', re.DOTALL
)
STRINGS = re.compile(r'(?:u8|[uUL])?("(?:\\.|[^"\\])*")')
ASSIGN = re.compile(r'\b(?:const\s+)?String\s+(\w+)\s*=\s*([^;\n]*(?:"(?:\\.|[^"\\])*"[^;\n]*)?);')
APPEND = re.compile(r"\b(\w+)\s*\+=\s*([^;\n]+);")


def arguments(text: str, start: int) -> list[str]:
    """Return top-level arguments after the opening parenthesis at start-1."""
    values = []
    segment = start
    depth = 0
    for match in TOKEN.finditer(text, start):
        token = match.group()
        if token.startswith(('"', "'", "//", "/*", 'u"', 'U"', 'L"', 'u8"')):
            continue
        if token in "([{":
            depth += 1
        elif token in ")]}":
            if token == ")" and depth == 0:
                values.append(text[segment : match.start()].strip())
                return values
            depth -= 1
        elif token == "," and depth == 0:
            values.append(text[segment : match.start()].strip())
            segment = match.end()
    return []


def literal_values(expression: str, variables: dict[str, list[str]], seen: set[str] | None = None) -> list[str]:
    seen = set() if seen is None else seen
    result = []
    for match in STRINGS.finditer(expression):
        try:
            result.append(ast.literal_eval(match.group(1)))
        except (ValueError, SyntaxError):
            continue
    # Follow named hint-string initializers/append expressions in the same file.
    for name in re.findall(r"\b[A-Za-z_]\w*\b", STRINGS.sub("", expression)):
        if name in variables and name not in seen:
            for value in variables[name]:
                result.extend(literal_values(value, variables, seen | {name}))
    return result


def collect_enum_labels(paths: list[str]):
    for filename in paths:
        text = Path(filename).read_text(encoding="utf-8")
        # Comments must not contribute inactive/test examples to the catalog.
        text = re.sub(
            r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"',
            lambda m: m.group() if m.group().startswith('"') else " " * len(m.group()),
            text,
            flags=re.DOTALL,
        )
        variables: dict[str, list[str]] = {}
        for pattern in (ASSIGN, APPEND):
            for match in pattern.finditer(text):
                variables.setdefault(match.group(1), []).append(match.group(2))
        for match in CALL.finditer(text):
            args = arguments(text, match.end())
            kind = match.group(1)
            hint_index, label_index = (2, 3) if kind == "PropertyInfo" else (1, 4)
            if len(args) <= label_index or not re.search(
                r"\bPROPERTY_HINT_(?:ENUM(?:_SUGGESTION)?|FLAGS)\b", args[hint_index]
            ):
                continue
            for value in literal_values(args[label_index], variables):
                # Semicolon names are the explicit locale display/value mapping.
                if value.startswith(";"):
                    continue
                for item in value.split(","):
                    label = re.sub(r":-?\d+$", "", item.strip())
                    if label and re.search(r"[A-Za-z]", label) and not re.fullmatch(r"%[sdif]", label):
                        yield label, Path(filename).as_posix().removeprefix("./")
