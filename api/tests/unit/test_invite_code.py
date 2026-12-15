import re

import pytest

from app.trips.service import generate_invite_code

pytestmark = pytest.mark.u


def test_invite_code_is_10_url_safe_characters() -> None:
    codes = {generate_invite_code() for _ in range(200)}
    assert len(codes) == 200
    for code in codes:
        assert re.fullmatch(r"[A-Za-z0-9_-]{10}", code)
