# SPDX-License-Identifier: MIT
"""Editions: one source, several readers, chosen by block role.

A block is marked with a pandoc fenced div or a heading attribute, using a closed
vocabulary of roles (``detail``, ``agent-only``, ``human-only``) and layout classes
(``callout``, ``pullquote``, ``margin``) that never filter::

    ::: {.detail title="How the check was made"}
    The records were split by year...
    :::

    ## Checklist for reuse {.agent-only}

A role on a heading applies to its whole section (up to the next heading of the same
or a higher level). Untagged text is in every edition. What each edition does with
each role lives in one mapping (``editions.yaml``), outside the content. A class that
is not in the vocabulary stops the build: an unknown name is an error, never ignored.

>>> src = '''Body.
...
... ::: {.detail title="Method"}
... How it was done.
... :::
...
... ## For agents {.agent-only}
... A checklist.
... '''
>>> print(select_edition(src, "agent", fmt="markdown"))
Body.
<BLANKLINE>
**Method**
<BLANKLINE>
How it was done.
<BLANKLINE>
## For agents
A checklist.
<BLANKLINE>
>>> 'A checklist' in select_edition(src, "human")
False
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from functools import lru_cache
from html import escape
from importlib.resources import files
from pathlib import Path
from typing import Mapping, Optional, Union

import yaml
from markdown.extensions.toc import slugify

from bindmark.source import Line, iter_lines

ACTIONS = ("include", "exclude", "inline", "collapse", "endnotes")
FIGURE_ACTIONS = ("show", "describe", "exclude")
FORMATS = ("html", "markdown")

EditionsSpec = Union[Mapping, str, Path, None]


class EditionError(ValueError):
    """An unknown role or class, a malformed block, or an unknown edition."""


# --------------------------------------------------------------------------- config


@lru_cache(maxsize=1)
def default_editions_text() -> str:
    """The package's default ``editions.yaml``, as text: a starting point for a project's own."""
    return (
        files("bindmark").joinpath("data", "editions.yaml").read_text(encoding="utf-8")
    )


def _validate_editions(cfg: dict) -> dict:
    for key in ("roles", "layout", "classes"):
        cfg[key] = list(cfg.get(key) or [])
    vocab = set(cfg["roles"])
    if not cfg.get("editions"):
        raise EditionError("editions config has no 'editions' mapping")
    for name, actions in cfg["editions"].items():
        for role, action in (actions or {}).items():
            if role == "figures":
                if action not in FIGURE_ACTIONS:
                    raise EditionError(
                        f"edition {name!r}: figures action {action!r} not in {FIGURE_ACTIONS}"
                    )
            elif role not in vocab:
                raise EditionError(
                    f"edition {name!r}: unknown role {role!r} (roles: {sorted(vocab)})"
                )
            elif action not in ACTIONS:
                raise EditionError(
                    f"edition {name!r}: action {action!r} for {role!r} not in {ACTIONS}"
                )
    for name, out in (cfg.get("outputs") or {}).items():
        if (out or {}).get("edition") not in cfg["editions"]:
            raise EditionError(f"output {name!r} names no known edition")
    cfg.setdefault("outputs", {})
    return cfg


def load_editions(editions: EditionsSpec = None) -> dict:
    """Load and validate an editions mapping.

    ``None`` is the package default; a mapping is validated and used; a path is read
    as YAML.
    """
    if editions is None:
        cfg = yaml.safe_load(default_editions_text())
    elif isinstance(editions, Mapping):
        cfg = copy.deepcopy(dict(editions))
    else:
        cfg = yaml.safe_load(Path(editions).read_text(encoding="utf-8"))
    return _validate_editions(cfg)


def resolve_actions(edition: str, editions: EditionsSpec = None) -> dict:
    """The role-to-action mapping (plus ``figures``) for an edition or a named output."""
    cfg = load_editions(editions)
    if edition in cfg["outputs"]:
        out = dict(cfg["outputs"][edition])
        base = dict(cfg["editions"][out.pop("edition")])
        base.update(out)
    elif edition in cfg["editions"]:
        base = dict(cfg["editions"][edition])
    else:
        known = sorted(set(cfg["editions"]) | set(cfg["outputs"]))
        raise EditionError(f"unknown edition {edition!r} (known: {', '.join(known)})")
    actions = {role: base.get(role, "include") for role in cfg["roles"]}
    actions["figures"] = base.get("figures", "show")
    return actions


# --------------------------------------------------------------------------- parse


@dataclass
class Block:
    """A fenced div (``kind='div'``) or a heading's section (``kind='section'``)."""

    classes: tuple = ()
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)
    kind: str = "div"
    lineno: int = 0
    role: Optional[str] = None

    @property
    def title(self) -> Optional[str]:
        """The block's ``title`` attribute (a section's title is its heading text)."""
        return self.attrs.get("title")

    @property
    def anchor(self) -> Optional[str]:
        """The id links use to reach this block.

        An explicit ``{#id}``; for a section without one, the id the HTML build gives
        its heading (:func:`heading_id`), so a link to the section still lands when the
        heading itself is collapsed or moved to the notes.
        """
        if self.attrs.get("id"):
            return self.attrs["id"]
        if self.kind == "section" and self.title:
            return heading_id(self.title)
        return None


_FENCE_OPEN = re.compile(
    r"^(:{3,})\s*(?:\{(?P<attrs>[^}]*)\}|(?P<cls>[A-Za-z][\w-]*))\s*:*\s*$"
)
_FENCE_CLOSE = re.compile(r"^:{3,}\s*$")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)(?:\s*\{(?P<attrs>[^}]*)\})?\s*$")
_ATTR = re.compile(r"""\.([\w-]+)|#([\w-]+)|([\w-]+)=(?:"([^"]*)"|'([^']*)'|(\S+))""")


def parse_attrs(s: str) -> tuple[list, Optional[str], dict]:
    """Parse ``{.cls #id key="v"}`` contents into ``(classes, id, attrs)``."""
    classes, ident, kv = [], None, {}
    for m in _ATTR.finditer(s or ""):
        if m.group(1):
            classes.append(m.group(1))
        elif m.group(2):
            ident = m.group(2)
        else:
            kv[m.group(3)] = next(g for g in m.group(4, 5, 6) if g is not None)
    return classes, ident, kv


def _format_attrs(classes, ident, kv) -> str:
    parts = [f"#{ident}"] if ident else []
    parts += [f".{c}" for c in classes]
    parts += [f'{k}="{v}"' for k, v in kv.items()]
    return "{" + " ".join(parts) + "}" if parts else ""


class _Vocab:
    def __init__(self, cfg: dict):
        self.roles = set(cfg["roles"])
        self.allowed = self.roles | set(cfg["layout"]) | set(cfg["classes"])

    def role_of(self, classes, where: str) -> Optional[str]:
        unknown = [c for c in classes if c not in self.allowed]
        if unknown:
            raise EditionError(
                f"{where}: unknown class {', '.join(unknown)!s} (roles: {sorted(self.roles)}; "
                "add styling classes to 'classes' in editions.yaml)"
            )
        roles = [c for c in classes if c in self.roles]
        if len(roles) > 1:
            raise EditionError(
                f"{where}: more than one role ({', '.join(roles)}); a block has one"
            )
        return roles[0] if roles else None


def heading_id(text: str) -> str:
    """The id the HTML build gives a heading with this text (Python-Markdown's ``toc``).

    >>> heading_id("How the *test* was run: `step 2`")
    'how-the-test-was-run-step-2'
    """
    plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return slugify(re.sub(r"[*`]", "", plain), "-")


def heading_of(line: Line) -> Optional[tuple[int, str, list, Optional[str], dict]]:
    """``(level, text, classes, id, attrs)`` if the line is an ATX heading outside code."""
    if line.code:
        return None
    m = _HEADING.match(line.text)
    if not m:
        return None
    classes, ident, kv = parse_attrs(m.group("attrs") or "")
    return len(m.group(1)), m.group(2), classes, ident, kv


def _group_sections(nodes: list, vocab: _Vocab, source: str) -> list:
    out, i = [], 0
    while i < len(nodes):
        n = nodes[i]
        if isinstance(n, Block):
            n.children = _group_sections(n.children, vocab, source)
            out.append(n)
            i += 1
            continue
        h = heading_of(n)
        role = vocab.role_of(h[2], f"{source}:{n.lineno}") if h else None
        if not role:
            out.append(n)
            i += 1
            continue
        level, text, classes, ident, kv = h
        j = i + 1
        while j < len(nodes):
            m = nodes[j]
            hh = heading_of(m) if isinstance(m, Line) else None
            if hh and hh[0] <= level:
                break
            j += 1
        rest = [c for c in classes if c != role]
        head = Line(
            f"{'#' * level} {text} {_format_attrs(rest, ident, kv)}".rstrip(),
            False,
            n.lineno,
        )
        body = _group_sections(nodes[i + 1 : j], vocab, source)
        attrs = {"title": text, **({"id": ident} if ident else {})}
        out.append(Block((role,), attrs, [head] + body, "section", n.lineno, role))
        i = j
    return out


def parse_blocks(
    text: str, *, editions: EditionsSpec = None, source: str = "<text>"
) -> list:
    """Parse Markdown into lines and role blocks, validating every class against the vocabulary."""
    cfg = load_editions(editions)
    vocab = _Vocab(cfg)
    root = Block(kind="root")
    stack = [root]
    for line in iter_lines(text):
        raw, no = line.text, line.lineno
        if line.code:
            stack[-1].children.append(line)
            continue
        if _FENCE_CLOSE.match(raw):
            if len(stack) == 1:
                raise EditionError(f"{source}:{no}: closing ':::' with no open block")
            stack.pop()
            continue
        om = _FENCE_OPEN.match(raw)
        if om:
            if om.group("cls"):
                classes, ident, kv = [om.group("cls")], None, {}
            else:
                classes, ident, kv = parse_attrs(om.group("attrs"))
            if ident:
                kv.setdefault("id", ident)
            role = vocab.role_of(classes, f"{source}:{no}")
            blk = Block(tuple(classes), kv, [], "div", no, role)
            stack[-1].children.append(blk)
            stack.append(blk)
            continue
        stack[-1].children.append(line)
    if len(stack) > 1:
        raise EditionError(f"{source}:{stack[-1].lineno}: ':::' block is never closed")
    return _group_sections(root.children, vocab, source)


# --------------------------------------------------------------------------- render


def _blank(out: list) -> None:
    if out and out[-1] != "":
        out.append("")


def _id_attr(n: Block) -> str:
    return f' id="{escape(n.anchor)}"' if n.anchor else ""


def _render(nodes: list, actions: dict, fmt: str, notes: list) -> list:
    out: list = []
    for n in nodes:
        if isinstance(n, Line):
            out.append(n.text)
            continue
        action = actions.get(n.role, "include") if n.role else "include"
        if action == "exclude":
            continue
        children = n.children[1:] if n.kind == "section" else n.children
        title = n.title
        if action == "endnotes":
            k = len(notes) + 1
            t = title or "Details"
            notes.append((k, t, _render(children, actions, fmt, notes)))
            _blank(out)
            if fmt == "html":
                # The block's own anchor stays here, so a link to it still lands.
                mark = f"<span{_id_attr(n)}></span>" if n.anchor else ""
                out.append(
                    f"{mark}*[Note {k}](#note-{k}): {t}, at the end of the chapter.*"
                )
            else:
                out.append(f"*Note {k}: {t}, at the end of the chapter.*")
            out.append("")
            continue
        if action == "collapse" and fmt == "html":
            _blank(out)
            out += [
                f'<details class="{" ".join(n.classes)}" markdown="1">',
                f"<summary>{escape(title or 'Details')}</summary>",
                "",
            ]
            if n.anchor:
                # Inside the content, not on <details>: a browser opens a closed
                # <details> only when a link's target is within it.
                out += [f"<div{_id_attr(n)}></div>", ""]
            out += _render(children, actions, fmt, notes)
            _blank(out)
            out += ["</details>", ""]
            continue
        inner = _render(n.children, actions, fmt, notes)
        if n.kind == "section":
            out += inner
        elif fmt == "html":
            tag = "aside" if "margin" in n.classes else "div"
            _blank(out)
            out += [
                f'<{tag} class="{" ".join(n.classes)}"{_id_attr(n)} markdown="1">',
                "",
            ]
            if title:
                out += [f'<p class="block-title">{escape(title)}</p>', ""]
            out += inner
            _blank(out)
            out += [f"</{tag}>", ""]
        else:
            if title:
                _blank(out)
                out += [f"**{title}**", ""]
            out += inner
    return out


def _notes_section(notes: list, fmt: str) -> list:
    if not notes:
        return []
    out = ["", "## Notes {#notes}" if fmt == "html" else "## Notes", ""]
    for k, t, inner in notes:
        out += [f"### {k}. {t} {{#note-{k}}}" if fmt == "html" else f"### {k}. {t}", ""]
        out += inner
        _blank(out)
    return out


def render_blocks(nodes: list, actions: dict, *, fmt: str = "html") -> str:
    """Render parsed blocks to Markdown for an edition's ``actions``.

    ``fmt='html'`` writes Markdown meant for the HTML build (``<details>`` and wrapper
    divs with ``markdown="1"``); ``fmt='markdown'`` writes plain Markdown (no wrappers,
    collapse means inline).
    """
    if fmt not in FORMATS:
        raise EditionError(f"unknown format {fmt!r} (known: {FORMATS})")
    notes: list = []
    lines = _render(nodes, actions, fmt, notes)
    lines += _notes_section(notes, fmt)
    return "\n".join(lines).strip("\n") + "\n"


def select_edition(
    text: str,
    edition: str = "human",
    *,
    editions: EditionsSpec = None,
    fmt: str = "html",
    source: str = "<text>",
) -> str:
    """Return the Markdown of ``text`` as ``edition`` (an edition or a named output) sees it."""
    cfg = load_editions(editions)
    actions = resolve_actions(edition, cfg)
    return render_blocks(
        parse_blocks(text, editions=cfg, source=source), actions, fmt=fmt
    )
