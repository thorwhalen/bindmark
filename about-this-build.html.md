# About this build

This documentation was built on **2026-12-22 04:49 UTC** from commit bcfacbf on branch main, for **bindmark 0.0.11** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.11) is behind the latest release on PyPI (0.0.12): `pip install bindmark` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | bcfacbf35c735f60fd70b9b2598877fe2f82ec29 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/bindmark   |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/bindmark                                                           |
| Run          | 50975161594                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | bcfacbf35c735f60fd70b9b2598877fe2f82ec29 (in the history of the built commit) |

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

Latest release: 0.0.12, newer than the documented version (0.0.11).

## Reproduce

```bash
git clone https://github.com/thorwhalen/bindmark && cd bindmark
git checkout bcfacbf35c735f60fd70b9b2598877fe2f82ec29
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
