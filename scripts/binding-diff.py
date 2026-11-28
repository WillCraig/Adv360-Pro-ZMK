#!/usr/bin/env python3
"""Compare Advantage 360 keymap bindings.

Exits 0 when every non-mouse binding is identical. Mouse behaviors
(&mkp, &mmv, &msc) may replace &trans. Any other change is an error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MOUSE_BEHAVIORS = {"mkp", "mmv", "msc"}
ZERO_ARG = {"none", "trans", "bootloader", "studio_unlock", "macro_ver"}
ONE_ARG = {"kp", "tog", "mo", "stp", "bl", "mkp", "mmv", "msc"}


class ParseError(Exception):
    pass


def strip_comments(text: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(text):
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                raise ParseError("unterminated block comment")
            out.append("\n" * text.count("\n", i, end))
            i = end + 2
            continue
        if text.startswith("//", i):
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
            continue
        if text[i] == '"':
            end = i + 1
            while end < len(text) and text[end] != '"':
                if text[end] == "\\":
                    end += 2
                    continue
                end += 1
            if end >= len(text):
                raise ParseError("unterminated string")
            out.append(text[i : end + 1])
            i = end + 1
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def match_brace(text: str, open_at: int) -> tuple[str, int]:
    if text[open_at] != "{":
        raise ParseError("expected '{'")
    depth = 0
    i = open_at
    while i < len(text):
        char = text[i]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[open_at : i + 1], i + 1
        i += 1
    raise ParseError("unterminated brace block")


def parse_nodes(text: str, start: int, end: int) -> list[tuple[str, str]]:
    nodes: list[tuple[str, str]] = []
    i = start
    while i < end:
        while i < end and text[i].isspace():
            i += 1
        if i >= end or text[i] == "}":
            break
        name_at = i
        while i < end and (text[i].isalnum() or text[i] == "_"):
            i += 1
        name = text[name_at:i]
        if not name:
            raise ParseError(f"expected node name near {text[name_at:name_at + 40]!r}")
        while i < end and text[i].isspace():
            i += 1
        if i < end and text[i] == "=":
            semi = text.find(";", i)
            if semi < 0 or semi > end:
                raise ParseError(f"unterminated property {name}")
            i = semi + 1
            continue
        if i >= end or text[i] != "{":
            raise ParseError(f"expected '{{' after {name}")
        body, i = match_brace(text, i)
        nodes.append((name, body))
        while i < end and text[i].isspace():
            i += 1
        if i < end and text[i] == ";":
            i += 1
    return nodes


def bindings_blob(body: str) -> str | None:
    marker = "bindings"
    at = body.find(marker)
    if at < 0:
        return None
    eq = body.find("=", at)
    if eq < 0:
        return None
    # Homeroom-style cells are `bindings = <&kp>, <&kp>;`, not one key list.
    if ">, <" in body[eq : eq + 80]:
        return None
    open_at = body.find("<", eq)
    close_at = body.find(">", open_at)
    if open_at < 0 or close_at < 0:
        raise ParseError("malformed bindings list")
    return body[open_at + 1 : close_at]


def tokenize(blob: str) -> list[tuple[str, tuple[str, ...]]]:
    tokens = blob.split()
    bindings: list[tuple[str, tuple[str, ...]]] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if not token.startswith("&"):
            raise ParseError(f"unexpected token {token}")
        behavior = token[1:]
        i += 1
        if behavior in ZERO_ARG:
            args: list[str] = []
        elif behavior == "bt":
            if i >= len(tokens):
                raise ParseError("bt binding is missing an argument")
            if tokens[i] == "BT_SEL":
                if i + 1 >= len(tokens):
                    raise ParseError("BT_SEL is missing a profile number")
                args = tokens[i : i + 2]
                i += 2
            else:
                args = [tokens[i]]
                i += 1
        elif behavior == "rgb_ug":
            if i >= len(tokens):
                raise ParseError("rgb_ug binding is missing an argument")
            args = [tokens[i]]
            i += 1
            if i < len(tokens) and tokens[i][:1].isdigit():
                args.append(tokens[i])
                i += 1
        elif behavior in ONE_ARG:
            if i >= len(tokens) or tokens[i].startswith("&"):
                raise ParseError(f"{behavior} binding is missing an argument")
            args = [tokens[i]]
            i += 1
        else:
            raise ParseError(f"unknown behavior &{behavior}")
        bindings.append((behavior, tuple(args)))
    return bindings


def canonical(binding: tuple[str, tuple[str, ...]]) -> str:
    behavior, args = binding
    if not args:
        return behavior
    return behavior + " " + " ".join(args)


def parse_keymap(path: Path) -> list[tuple[str, list[tuple[str, tuple[str, ...]]]]]:
    text = strip_comments(path.read_text())
    marker = 'compatible = "zmk,keymap"'
    at = text.find(marker)
    if at < 0:
        raise ParseError(f"{path}: no zmk,keymap node")
    keymap_open = text.rfind("keymap", 0, at)
    brace = text.find("{", keymap_open)
    if keymap_open < 0 or brace < 0:
        raise ParseError(f"{path}: keymap node not found")
    body, _ = match_brace(text, brace)
    layers: list[tuple[str, list[tuple[str, tuple[str, ...]]]]] = []
    for name, node in parse_nodes(body, 1, len(body) - 1):
        blob = bindings_blob(node)
        if blob is None:
            continue
        layers.append((name, tokenize(blob)))
    if not layers:
        raise ParseError(f"{path}: no keymap layers with bindings")
    return layers


def load_labels(path: Path | None) -> list[str] | None:
    if path is None or not path.is_file():
        return None
    data = json.loads(path.read_text())
    layout = data.get("layouts", {}).get("LAYOUT", {}).get("layout", [])
    labels = [str(item.get("label", "")) for item in layout]
    return labels or None


def label_for(labels: list[str] | None, index: int, count: int) -> str:
    if labels is None or count != len(labels) or index >= len(labels):
        return ""
    return labels[index]


def compare(
    baseline: list[tuple[str, list[tuple[str, tuple[str, ...]]]]],
    branch: list[tuple[str, list[tuple[str, tuple[str, ...]]]]],
    labels: list[str] | None,
) -> tuple[list[str], list[str]]:
    mouse: list[str] = []
    other: list[str] = []
    base_names = [name for name, _ in baseline]
    branch_names = [name for name, _ in branch]
    if base_names != branch_names:
        other.append(
            "layer set changed: "
            + " ".join(base_names)
            + " -> "
            + " ".join(branch_names)
        )
        return mouse, other
    for (name, base_keys), (_, branch_keys) in zip(baseline, branch):
        if len(base_keys) != len(branch_keys):
            other.append(
                f"{name}: key count {len(base_keys)} -> {len(branch_keys)}"
            )
            continue
        for index, (base_binding, branch_binding) in enumerate(
            zip(base_keys, branch_keys)
        ):
            if base_binding == branch_binding:
                continue
            where = f"{name}[{index}]"
            key_label = label_for(labels, index, len(base_keys))
            if key_label:
                where += f" {key_label}"
            change = (
                f"{where}: {canonical(base_binding)} -> {canonical(branch_binding)}"
            )
            base_behavior = base_binding[0]
            branch_behavior = branch_binding[0]
            if branch_behavior in MOUSE_BEHAVIORS and base_behavior == "trans":
                mouse.append(change)
            else:
                other.append(change)
    return mouse, other


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("branch", type=Path)
    parser.add_argument(
        "--labels",
        type=Path,
        default=None,
        help="info.json used to print key labels when a layer has the same length",
    )
    args = parser.parse_args(argv)
    try:
        baseline = parse_keymap(args.baseline)
        branch = parse_keymap(args.branch)
        labels = load_labels(args.labels)
        mouse, other = compare(baseline, branch, labels)
    except (OSError, ParseError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"baseline: {args.baseline}")
    print(f"branch:   {args.branch}")
    print(f"layers:   {' '.join(name for name, _ in branch)}")
    print(f"mouse changes: {len(mouse)}")
    for line in mouse:
        print(f"  {line}")
    print(f"non-mouse changes: {len(other)}")
    for line in other:
        print(f"  {line}")
    if other:
        print("FAIL")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
