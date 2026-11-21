"""Read literal Godot translation calls without treating C++ as one-line text.

This is a lexical extractor, not a preprocessor: it visits every platform branch
and accepts only literal message/context arguments. Comments, character literals
and string contents cannot introduce calls. Adjacent strings are joined using
C++ escape semantics before the caller writes them with a PO-aware serializer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

CALLS = frozenset(("TTR", "TTRC", "RTR", "TTRN", "RTRN"))
TOKEN = re.compile(
    r"(?P<space>\s+)"
    r"|(?P<comment>//(?:\\\r?\n|[^\r\n])*|/\*[\s\S]*?\*/)"
    r'|(?P<raw>(?:u8|[uUL])?R"(?P<delimiter>[^ ()\\\t\r\n]{0,16})\([\s\S]*?\)(?P=delimiter)")'
    r'|(?P<string>(?:u8|[uUL])?"(?:\\[\s\S]|[^"\\])*")'
    r"|(?P<character>(?:u8|[uUL])?'(?:\\[\s\S]|[^'\\\r\n])*')"
    r"|(?P<number>\d[A-Za-z_0-9'.]*)"
    r"|(?P<identifier>[A-Za-z_][A-Za-z_0-9]*)"
    r"|(?P<punctuation>.)",
    re.DOTALL,
)
ESCAPE = re.compile(r"\\(?:\r?\n|[0-7]{1,3}|x[0-9A-Fa-f]+|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|.)", re.DOTALL)
SIMPLE_ESCAPES = {
    "a": "\a",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
    "\\": "\\",
    '"': '"',
    "'": "'",
    "?": "?",
}


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int


@dataclass(frozen=True)
class TranslationCall:
    message: str
    plural: str
    context: str
    line: int
    comment: str


def _tokens(source: str) -> list[Token]:
    tokens = []
    line = 1
    for match in TOKEN.finditer(source):
        value = match.group()
        kind = match.lastgroup
        assert kind is not None  # Every branch of TOKEN has a named outer group.
        if kind != "space":
            tokens.append(Token(kind, value, line))
        line += value.count("\n")
    return tokens


def _decode_string(token: Token) -> str:
    if token.kind == "raw":
        opening = token.value.index("(")
        delimiter = token.value[token.value.index('"') + 1 : opening]
        return token.value[opening + 1 : -(len(delimiter) + 2)]
    body = token.value[token.value.index('"') + 1 : -1]

    def replace(match: re.Match[str]) -> str:
        escape = match.group()[1:]
        if escape in ("\n", "\r\n"):
            return ""
        if escape in SIMPLE_ESCAPES:
            return SIMPLE_ESCAPES[escape]
        if escape[0] in "xXuU":
            return chr(int(escape[1:], 16))
        if escape[0] in "01234567":
            return chr(int(escape, 8))
        raise ValueError(f"Unsupported C++ escape {match.group()!r} on line {token.line}")

    return ESCAPE.sub(replace, body)


def _literal(tokens: list[Token]) -> str | None:
    tokens = [token for token in tokens if token.kind != "comment"]
    if not tokens or any(token.kind not in ("string", "raw") for token in tokens):
        return None
    return "".join(_decode_string(token) for token in tokens)


def _arguments(tokens: list[Token], opening: int) -> list[list[Token]]:
    arguments: list[list[Token]] = []
    segment: list[Token] = []
    stack: list[str] = []
    closes = {"(": ")", "[": "]", "{": "}"}
    for index in range(opening + 1, len(tokens)):
        token = tokens[index]
        if token.kind == "punctuation":
            if token.value == ")" and not stack:
                return arguments + [segment]
            if token.value == "," and not stack:
                arguments.append(segment)
                segment = []
                continue
            if token.value in closes:
                stack.append(closes[token.value])
            elif token.value in ")]}":
                if not stack or stack.pop() != token.value:
                    return []
        segment.append(token)
    return []


def _comment_text(value: str) -> str:
    body = value[2:-2] if value.startswith("/*") else value[2:]
    return "\n".join(re.sub(r"^\s*\* ?", "", line).strip() for line in body.splitlines()).strip()


def translation_calls(source: str):
    """Yield literal messages with 1-based call locations and translator notes."""
    if not re.search(r"\b(?:TTRC?|RTR|TTRN|RTRN)\b", source):
        return
    tokens = _tokens(source)
    translator_comment = ""
    extending_comment = False
    comment_call_line = None
    for index, token in enumerate(tokens):
        if comment_call_line is not None and token.line > comment_call_line:
            translator_comment = ""
            comment_call_line = None
        if token.kind == "comment":
            comment = _comment_text(token.value)
            # A few dynamic UI labels have deliberate source markers instead
            # of literal calls. Require an explicit opt-in so ordinary disabled
            # code and examples never contribute phantom coverage.
            marker = "TRANSLATORS-EXTRACT:"
            if marker in comment:
                body = comment.partition(marker)[2]
                marker_line = token.line + token.value[: token.value.index(marker)].count("\n")
                for call in translation_calls(body):
                    yield TranslationCall(
                        call.message,
                        call.plural,
                        call.context,
                        marker_line + call.line - 1,
                        "Explicit extraction marker for a dynamic UI label.",
                    )
            if "TRANSLATORS:" in comment:
                translator_comment = comment.partition("TRANSLATORS:")[2].strip()
                extending_comment = True
                comment_call_line = None
            elif extending_comment:
                translator_comment += "\n" + comment
            continue
        extending_comment = False
        if token.kind == "punctuation" and token.value == ";":
            translator_comment = ""
        if token.kind != "identifier" or token.value not in CALLS:
            continue
        opening = index + 1
        while opening < len(tokens) and tokens[opening].kind == "comment":
            opening += 1
        if opening == len(tokens) or tokens[opening].value != "(":
            continue
        arguments = _arguments(tokens, opening)
        plural_call = token.value in ("TTRN", "RTRN")
        allowed_counts = (3, 4) if plural_call else ((1,) if token.value == "TTRC" else (1, 2))
        if len(arguments) not in allowed_counts:
            continue
        message = _literal(arguments[0])
        plural = _literal(arguments[1]) if plural_call else ""
        context_index = 3 if plural_call else 1
        context = _literal(arguments[context_index]) if len(arguments) > context_index else ""
        if message is not None and plural is not None and context is not None:
            yield TranslationCall(message, plural, context, token.line, translator_comment)
            comment_call_line = token.line
