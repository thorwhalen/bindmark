# SPDX-License-Identifier: MIT
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures" / "book"


@pytest.fixture
def book_dir():
    return FIXTURES


@pytest.fixture
def chapters_dir():
    return FIXTURES / "chapters"
