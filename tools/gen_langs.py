#!/usr/bin/env python3
"""Regenerate langs.blood from data/languages.json.

The shipped counter is Blood. This script only refreshes the language table.
Language rules are derived from tokei's languages.json (MIT OR Apache-2.0).
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "languages.json"
OUT = ROOT / "langs.blood"

EXTRAS = [
    {
        "key": "Blood",
        "name": "Blood",
        "line_comment": ["//"],
        "quotes": [["\"", "\""]],
        "extensions": ["blood"],
        "raw_hash": True,
    },
    {
        "key": "Mojo",
        "name": "Mojo",
        "line_comment": ["#"],
        "quotes": [["\"", "\""], ["'", "'"]],
        "doc_quotes": [["\"\"\"", "\"\"\""], ["'''", "'''"]],
        "extensions": ["mojo"],
    },
    {
        "key": "Move",
        "name": "Move",
        "line_comment": ["//"],
        "multi_line_comments": [["/*", "*/"]],
        "quotes": [["\"", "\""]],
        "extensions": ["move"],
    },
    {
        "key": "Sway",
        "name": "Sway",
        "line_comment": ["//"],
        "multi_line_comments": [["/*", "*/"]],
        "quotes": [["\"", "\""]],
        "extensions": ["sw"],
    },
    {
        "key": "Cadence",
        "name": "Cadence",
        "line_comment": ["//"],
        "multi_line_comments": [["/*", "*/"]],
        "quotes": [["\"", "\""]],
        "extensions": ["cdc"],
    },
    {
        "key": "Noir",
        "name": "Noir",
        "line_comment": ["//"],
        "multi_line_comments": [["/*", "*/"]],
        "nested": True,
        "quotes": [["\"", "\""]],
        "extensions": ["nr"],
    },
    {
        "key": "Grain",
        "name": "Grain",
        "line_comment": ["//"],
        "multi_line_comments": [["/*", "*/"]],
        "quotes": [["\"", "\""]],
        "extensions": ["gr"],
    },
    {
        "key": "MoonBit",
        "name": "MoonBit",
        "line_comment": ["//"],
        "multi_line_comments": [["/*", "*/"]],
        "quotes": [["\"", "\""]],
        "extensions": ["mbt"],
    },
    {
        "key": "Carbon",
        "name": "Carbon",
        "line_comment": ["//"],
        "multi_line_comments": [["/*", "*/"]],
        "quotes": [["\"", "\""]],
        "extensions": ["carbon"],
    },
]


def bstr(s: str) -> str:
    out = ['"']
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "$":
            out.append("$$")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 32:
            raise SystemExit(f"control character in delimiter {s!r}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def pairs(spec, key):
    raw = spec.get(key) or []
    out = []
    for item in raw:
        if isinstance(item, list) and len(item) == 2 and item[0] and item[1]:
            out.append((item[0], item[1]))
    return out


def strings(spec, key):
    return [s for s in (spec.get(key) or []) if isinstance(s, str) and s]


class Pool:
    def __init__(self):
        self.items = []
        self.index = {}

    def add(self, s: str) -> int:
        i = len(self.items)
        self.items.append(s)
        return i

    def add_strs(self, xs):
        lo = len(self.items)
        for s in xs:
            self.add(s)
        return lo, len(self.items)

    def add_pairs(self, xs):
        lo = len(self.items)
        for a, b in xs:
            self.add(a)
            self.add(b)
        return lo, len(self.items)


def family_of(name, spec, flags_hint):
    if name in ("Markdown", "UnrealDeveloperMarkdown", "Mdx"):
        return "Literate"
    if name in ("Text", "ReStructuredText", "Org"):
        return "Literate"
    important = spec.get("important_syntax") or []
    if name in ("Html", "Vue", "Svelte", "Astro", "RubyHtml") or any(
        x in important for x in ("<script", "<style")
    ):
        return "Markup"
    lines = strings(spec, "line_comment")
    blocks = pairs(spec, "multi_line_comments") + pairs(spec, "nested_comments")
    if not lines and not blocks:
        return "Data"
    if lines == ["//"] and all(a == "/*" and b == "*/" for a, b in blocks):
        return "CLike"
    if lines == ["#"] and not blocks:
        return "Hash"
    return "Generic"


def flags_of(name, spec, family):
    f = []
    blocks = pairs(spec, "multi_line_comments")
    nested_blocks = pairs(spec, "nested_comments")
    if spec.get("nested") or nested_blocks:
        f.append("F_NEST")
    if spec.get("raw_hash") or name in ("Rust", "Blood"):
        f.append("F_RAW_HASH")
    if name in ("C++", "C++ Header", "C++ Module", "CUDA", "Cuda"):
        f.append("F_CPP_RAW")
    quotes = pairs(spec, "quotes") + pairs(spec, "verbatim_quotes") + pairs(spec, "doc_quotes")
    if any(a == "`" or b == "`" for a, b in quotes):
        f.append("F_BT")
    if name in ("JavaScript", "TypeScript", "JSX", "TSX"):
        f.append("F_JS_REGEX")
    docs = pairs(spec, "doc_quotes")
    if any(a in ('"""', "'''") for a, _ in docs):
        f.append("F_DOC_TRIPLE")
    if any(a in ('"""', "'''") for a, _ in quotes):
        f.append("F_TRIPLE")
    if family == "Literate" and name in ("Markdown", "Mdx", "UnrealDeveloperMarkdown"):
        f.append("F_FENCE")
    return f


def pack_ext(ext: str) -> int:
    key = 0
    for ch in ext.lower().encode():
        key = (key << 8) | ch
    return key


def main():
    data = json.loads(SRC.read_text())
    langs_in = data["languages"]
    ordered = list(EXTRAS)
    for key, spec in langs_in.items():
        spec = dict(spec)
        spec["key"] = key
        if "name" not in spec:
            spec["name"] = key
        ordered.append(spec)

    used_ext = set()
    used_suffix = set()
    pool = Pool()
    rows = []
    skipped = []
    for spec in ordered:
        name = spec["name"]
        exts = [e.lower() for e in strings(spec, "extensions")]
        suffixes = [s.lower() for s in strings(spec, "path_suffixes")]
        # claim only free extensions; drop the language if every ext is taken and it has no filename/shebang
        free_exts = []
        for e in exts:
            if e in used_ext:
                skipped.append((name, e))
                continue
            free_exts.append(e)
        free_suf = []
        for s in suffixes:
            if s in used_suffix:
                continue
            free_suf.append(s)
        filenames = [s.lower() for s in strings(spec, "filenames")]
        shebangs = strings(spec, "shebangs")
        envs = [s.lower() for s in strings(spec, "env")]
        if not free_exts and not free_suf and not filenames and not shebangs and not envs:
            continue
        for e in free_exts:
            used_ext.add(e)
        for s in free_suf:
            used_suffix.add(s)
        family = family_of(name, spec, None)
        flags = flags_of(name, spec, family)
        line_lo, line_hi = pool.add_strs(strings(spec, "line_comment"))
        block_lo, block_hi = pool.add_pairs(pairs(spec, "multi_line_comments") + pairs(spec, "nested_comments"))
        quote_lo, quote_hi = pool.add_pairs(pairs(spec, "quotes"))
        verb_lo, verb_hi = pool.add_pairs(pairs(spec, "verbatim_quotes"))
        doc_lo, doc_hi = pool.add_pairs(pairs(spec, "doc_quotes"))
        rows.append(
            {
                "name": name,
                "family": family,
                "flags": flags,
                "lines": (line_lo, line_hi),
                "blocks": (block_lo, block_hi),
                "quotes": (quote_lo, quote_hi),
                "verbatim": (verb_lo, verb_hi),
                "docs": (doc_lo, doc_hi),
                "exts": free_exts,
                "suffixes": free_suf,
                "filenames": filenames,
                "shebangs": shebangs,
                "envs": envs,
                "alias": "",
            }
        )

    ext_rows = []
    long_rows = []
    name_rows = []
    suf_rows = []
    she_rows = []
    env_rows = []
    for i, row in enumerate(rows):
        for ext in row["exts"]:
            if len(ext.encode()) <= 8 and "\x00" not in ext:
                ext_rows.append((pack_ext(ext), i, ext))
            else:
                long_rows.append((ext, i))
        for fn in row["filenames"]:
            name_rows.append((fn, i))
        for suf in row["suffixes"]:
            suf_rows.append((suf if suf.startswith(".") else "." + suf, i))
        for sh in row["shebangs"]:
            she_rows.append((sh, i))
        for env in row["envs"]:
            env_rows.append((env, i))
    ext_rows.sort(key=lambda r: (r[0], r[1]))
    # unique keys, first id wins
    uniq = []
    seen = set()
    for key, i, ext in ext_rows:
        if key in seen:
            continue
        seen.add(key)
        uniq.append((key, i))
    ext_rows = uniq
    suf_rows.sort(key=lambda r: (-len(r[0]), r[0]))

    lines = []
    w = lines.append
    w("// Generated by tools/gen_langs.py. Do not edit by hand.")
    w("// Language rules derived from tokei languages.json (MIT OR Apache-2.0), plus Blood and languages tokei does not count.")
    w("namespace kettokei")
    w("")
    w("pub const F_NEST: u32 = 1u32")
    w("pub const F_RAW_HASH: u32 = 2u32")
    w("pub const F_CPP_RAW: u32 = 4u32")
    w("pub const F_BT: u32 = 8u32")
    w("pub const F_JS_REGEX: u32 = 16u32")
    w("pub const F_DOC_TRIPLE: u32 = 32u32")
    w("pub const F_FENCE: u32 = 64u32")
    w("pub const F_TRIPLE: u32 = 128u32")
    w("")
    w("@derive(Copy, std.Eq)")
    w("pub enum Family { CLike, Hash, Data, Markup, Literate, Generic }")
    w("")
    w("@derive(Copy)")
    w("pub struct Span { pub lo: u16, pub hi: u16 }")
    w("")
    w("pub struct Lang {")
    w("    pub name: str,")
    w("    pub family: Family,")
    w("    pub flags: u32,")
    w("    pub lines: Span,")
    w("    pub blocks: Span,")
    w("    pub quotes: Span,")
    w("    pub verbatim: Span,")
    w("    pub docs: Span,")
    w("    pub exts: str,")
    w("}")
    w("")
    w(f"pub const LANG_COUNT: u64 = {len(rows)}u64")
    w("")
    w(f"pub const DELIM: [str; {len(pool.items)}] = [")
    for s in pool.items:
        w(f"    {bstr(s)},")
    w("]")
    w("")
    w(f"pub const LANGS: [Lang; {len(rows)}] = [")
    for row in rows:
        flags = " | ".join(row["flags"]) if row["flags"] else "0u32"
        exts = ",".join(row["exts"])
        ll, lh = row["lines"]
        bl, bh = row["blocks"]
        ql, qh = row["quotes"]
        vl, vh = row["verbatim"]
        dl, dh = row["docs"]
        w(
            "    Lang { name: %s, family: Family.%s, flags: %s, lines: Span { lo: %su16, hi: %su16 }, blocks: Span { lo: %su16, hi: %su16 }, quotes: Span { lo: %su16, hi: %su16 }, verbatim: Span { lo: %su16, hi: %su16 }, docs: Span { lo: %su16, hi: %su16 }, exts: %s },"
            % (bstr(row["name"]), row["family"], flags, ll, lh, bl, bh, ql, qh, vl, vh, dl, dh, bstr(exts))
        )
    w("]")
    w("")
    w("@derive(Copy)")
    w("pub struct ExtEnt { pub key: u64, pub id: u16 }")
    w(f"pub const EXTS: [ExtEnt; {len(ext_rows)}] = [")
    for key, i in ext_rows:
        w(f"    ExtEnt {{ key: {key}u64, id: {i}u16 }},")
    w("]")
    w("")
    w("pub struct LongExt { pub ext: str, pub id: u16 }")
    w(f"pub const LONG_EXTS: [LongExt; {len(long_rows)}] = [")
    for ext, i in long_rows:
        w(f"    LongExt {{ ext: {bstr(ext)}, id: {i}u16 }},")
    w("]")
    w("")
    w("pub struct NameEnt { pub name: str, pub id: u16 }")
    w(f"pub const NAMES: [NameEnt; {len(name_rows)}] = [")
    for name, i in name_rows:
        w(f"    NameEnt {{ name: {bstr(name)}, id: {i}u16 }},")
    w("]")
    w("")
    w("pub struct SuffixEnt { pub suffix: str, pub id: u16 }")
    w(f"pub const SUFFIXES: [SuffixEnt; {len(suf_rows)}] = [")
    for suf, i in suf_rows:
        w(f"    SuffixEnt {{ suffix: {bstr(suf)}, id: {i}u16 }},")
    w("]")
    w("")
    w("pub struct ShebangEnt { pub prefix: str, pub id: u16 }")
    w(f"pub const SHEBANGS: [ShebangEnt; {len(she_rows)}] = [")
    for prefix, i in she_rows:
        w(f"    ShebangEnt {{ prefix: {bstr(prefix)}, id: {i}u16 }},")
    w("]")
    w("")
    w("pub struct EnvEnt { pub name: str, pub id: u16 }")
    w(f"pub const ENVS: [EnvEnt; {len(env_rows)}] = [")
    for env, i in env_rows:
        w(f"    EnvEnt {{ name: {bstr(env)}, id: {i}u16 }},")
    w("]")
    w("")
    OUT.write_text("\n".join(lines) + "\n")
    families = {}
    for row in rows:
        families[row["family"]] = families.get(row["family"], 0) + 1
    print(f"languages {len(rows)} delims {len(pool.items)} exts {len(ext_rows)} long {len(long_rows)}")
    print("families", families)
    print("skipped ext collisions", len(skipped))
    print("sample collisions", skipped[:12])


if __name__ == "__main__":
    main()
