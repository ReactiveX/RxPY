"""Run the Python code blocks in ``docs/agents.rst``.

The guide tells readers, and coding agents, that every code block on the page runs
as written. This test holds it to that.
"""

import re
from pathlib import Path
from typing import Any

import pytest

GUIDE = Path(__file__).parent.parent / "docs" / "agents.rst"

_BLOCK = re.compile(r"^\.\. code:: python\n\n((?:(?:    .*)?\n)+)", re.MULTILINE)


def _blocks() -> list[str]:
    source = GUIDE.read_text()
    blocks: list[str] = []
    for match in _BLOCK.finditer(source):
        lines = [line[4:] for line in match.group(1).splitlines()]
        blocks.append("\n".join(lines).strip() + "\n")
    return blocks


BLOCKS = _blocks()


def test_guide_has_code_blocks() -> None:
    assert len(BLOCKS) >= 8


@pytest.mark.parametrize("block", BLOCKS, ids=[f"block{i}" for i in range(len(BLOCKS))])
def test_guide_code_block_runs(block: str) -> None:
    namespace: dict[str, Any] = {"__name__": "__guide__"}
    exec(compile(block, "<docs/agents.rst>", "exec"), namespace)
