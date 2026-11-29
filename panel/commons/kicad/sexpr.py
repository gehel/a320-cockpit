"""Minimal S-expression reader and writer for KiCad files.

Atoms are kept as text, so numbers round-trip exactly as KiCad wrote them.
Quoted strings are `QStr`, bare atoms plain `str`, lists Python lists.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TypeAlias


class QStr(str):
    """A quoted string atom."""


Node: TypeAlias = str | list['Node']  # QStr is a str


def _tokens(source: str) -> Iterator[str | QStr]:
    i, n = 0, len(source)
    while i < n:
        c = source[i]
        if c in ' \t\r\n':
            i += 1
        elif c in '()':
            yield c
            i += 1
        elif c == '"':
            i += 1
            chars = []
            while source[i] != '"':
                if source[i] == '\\':
                    i += 1
                    chars.append({'n': '\n', 't': '\t'}.get(source[i], source[i]))
                else:
                    chars.append(source[i])
                i += 1
            i += 1
            yield QStr(''.join(chars))
        else:
            start = i
            while i < n and source[i] not in ' \t\r\n()"':
                i += 1
            yield source[start:i]


def parse(source: str) -> list[Node]:
    """Parse one top-level expression."""
    stack: list[list[Node]] = [[]]
    for token in _tokens(source):
        if token == '(' and not isinstance(token, QStr):
            stack.append([])
        elif token == ')' and not isinstance(token, QStr):
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(token)
    (top,) = stack[0]
    assert isinstance(top, list)
    return top


def text(node: Node) -> str:
    """An atom's text."""
    if isinstance(node, list):
        raise TypeError(f'expected an atom, got {node!r}')
    return str(node)


def number(node: Node) -> float:
    return float(text(node))


def _atom(node: Node) -> str:
    node_text = text(node)
    if isinstance(node, QStr):
        escaped = node_text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
        return f'"{escaped}"'
    return node_text


def dumps(node: Node, indent: int = 0) -> str:
    """Serialize in KiCad's layout: one list per line, nested lists indented with tabs."""
    if not isinstance(node, list):
        return _atom(node)
    if all(not isinstance(child, list) for child in node):
        return '(' + ' '.join(_atom(child) for child in node) + ')'
    pad = '\t' * (indent + 1)
    parts = ['(' + ' '.join(_atom(child) for child in _leading_atoms(node))]
    for child in node[len(_leading_atoms(node)) :]:
        parts.append('\n' + pad + dumps(child, indent + 1))
    parts.append('\n' + '\t' * indent + ')')
    return ''.join(parts)


def _leading_atoms(node: list[Node]) -> list[Node]:
    atoms: list[Node] = []
    for child in node:
        if isinstance(child, list):
            break
        atoms.append(child)
    return atoms


def head(node: Node) -> str | None:
    """The name of a list node: `symbol` for `(symbol ...)`."""
    if isinstance(node, list) and node and not isinstance(node[0], list):
        return str(node[0])
    return None


def children(node: list[Node], name: str) -> list[list[Node]]:
    """Direct children named `name`."""
    return [child for child in node if isinstance(child, list) and head(child) == name]


def child(node: list[Node], name: str) -> list[Node] | None:
    found = children(node, name)
    return found[0] if found else None
