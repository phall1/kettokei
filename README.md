# kettokei

A code counter in the spirit of [tokei](https://github.com/XAMPPRocky/tokei), written entirely in [Blood](https://blood-lang.org). It tells you how much of a tree is code, comments, docs, and blanks, and it does not pretend generated files are something you wrote.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/phall1/kettokei/v0.1.0/install.sh | sh
```

The script downloads the latest release, checks `SHA256SUMS.txt`, and installs to `~/.local/bin`. Set `KETTOKEI_PREFIX` to install somewhere else.

Update later with the same command, or:

```sh
kettokei update          # download, verify, replace this binary
kettokei update --check  # report only
```

v0.1 ships a Linux x86-64 binary. Other platforms get a clear error instead of a wrong file. Build from source anywhere Blood runs:

```sh
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/HEAD/tools/install/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
blood build -o kettokei
```

## Use

```sh
kettokei                  # the current directory
kettokei src tests
kettokei --files --top 10
kettokei --json
kettokei --type Rust,Blood
kettokei -l               # languages
```

Inside a git repository, `.gitignore` is respected (the same require-git rule as ripgrep). `.kettokeignore` and `.tokeignore` add extra globs. Hidden files stay hidden unless you pass `-H`.

Docs (`///`, `//!`, and docstrings) are their own column, so a comment total is not a pile of API docs. `--compat` counts docstrings as code, the way tokei does. Generated files (a `@generated` / "do not edit" marker, or a minified line) are still counted, and called out, unless you pass `--no-generated`.

## Why it is better

Measured on this machine, median of three warm runs, kettokei 0.1 versus tokei 12.1.2:

| Tree | kettokei | tokei |
|---|---:|---:|
| `/usr/include` (5,486 files, 87 MB) | 0.36 s | 0.42 s |
| `/usr/src` (15,317 files) | 0.75 s | 0.88 s |
| binary size | 1.5 MB | 6.0 MB |
| languages | 341, including Blood | 226 listed by `tokei -l` |

C headers agree with tokei to a fraction of a percent on code. JSON agrees exactly. Python agrees within a line, and the remaining difference is a docstring or comment the two scanners classify differently. `--compat` is there when you want tokei's docstring rule.

Things tokei does not show, that you can measure here: bytes, doc lines, code density, elapsed time, worker count, and generated code called out instead of mixed into the total. JSON, CSV, and Markdown are always built in. The install verifies a checksum. `kettokei update` does too.

The part you cannot put in a table: the default sort is by code, because that is why you ran it. The table is quiet. A generated file is labeled as generated. A binary is skipped, not guessed. The help says what the flags do in sentences.

## Output

```
Language  Files  Lines   Code  Comments  Docs  Blanks    Bytes     %
Blood        11  4,984  4,797         2    10     175  218,386    96
JSON          1  2,124  2,124         0     0       0   58,103   100
Total        12  7,108  6,921         2    10     175  276,489    97
```

`--brief` is one line. `--json`, `--csv`, and `--md` are for everything else.

## Language data

Comment and string rules in `langs.blood` are derived from tokei's `languages.json` (MIT OR Apache-2.0) plus Blood, Mojo, Move, Sway, Cadence, Noir, Grain, and Carbon where the extension was free. Regenerate with `python3 tools/gen_langs.py`. The counter itself is Blood.

## License

MIT. See `LICENSE`.
