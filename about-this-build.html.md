# About this build

This documentation was built on **2026-12-20 22:29 UTC** from commit 84ef07f on branch main, for **bindmark 0.0.9** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 84ef07fc8358e47a99723246b07bd3e2cb22960f |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/bindmark   |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/bindmark                                                           |
| Run          | 50688608910                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 84ef07fc8358e47a99723246b07bd3e2cb22960f (in the history of the built commit) |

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

Latest release: 0.0.9, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/bindmark && cd bindmark
git checkout 84ef07fc8358e47a99723246b07bd3e2cb22960f
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
