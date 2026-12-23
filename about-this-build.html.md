# About this build

This documentation was built on **2026-12-23 03:22 UTC** from commit b5e67d4 on branch main, for **bindmark 0.0.12** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.12) is behind the latest release on PyPI (0.0.13): `pip install bindmark` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | b5e67d4be54ab5f4c657baa02a4825ee0617e16b |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/bindmark   |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/bindmark                                                           |
| Run          | 51236730499                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | b5e67d4be54ab5f4c657baa02a4825ee0617e16b (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #005a9c                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

Latest release: 0.0.13, newer than the documented version (0.0.12).

## Reproduce

```bash
git clone https://github.com/thorwhalen/bindmark && cd bindmark
git checkout b5e67d4be54ab5f4c657baa02a4825ee0617e16b
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
