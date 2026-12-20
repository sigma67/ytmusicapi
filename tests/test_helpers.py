import os

import pytest

from ytmusicapi.helpers import sapisid_from_cookie


def is_ci() -> bool:
    return "GITHUB_ACTIONS" in os.environ


@pytest.mark.parametrize(
    ("raw_cookie", "expected"),
    [
        ("SID=fake-sid; __Secure-3PAPISID=fake-sapisid", "fake-sapisid"),
        ("SID=fake-sid; [object Object]=dummy; __Secure-3PAPISID=fake-sapisid", "fake-sapisid"),
        ("SID=fake-sid; bad/name=dummy; __Secure-3PAPISID=fake-sapisid", "fake-sapisid"),
        ('[object Object]=dummy; __Secure-3PAPISID="fake=value=="; SID=fake-sid', "fake=value=="),
        ('SID=fake-sid; __Secure-3PAPISID="fake;secure"', "fake;secure"),
        ('[object Object]=dummy; __Secure-3PAPISID="fake;value"', "fake;value"),
        ('"SID=fake-sid; __Secure-3PAPISID=fake-sapisid"', "fake-sapisid"),
    ],
)
def test_sapisid_from_cookie(raw_cookie: str, expected: str) -> None:
    assert sapisid_from_cookie(raw_cookie) == expected


@pytest.mark.parametrize(
    "raw_cookie",
    [
        "SID=fake-sid; __Secure-3PAPISID-other=dummy",
        "SID=fake-sid; bad/name=dummy",
        '[object Object]=dummy; SID="fake-sid; __Secure-3PAPISID=decoy; still-sid"',
    ],
)
def test_sapisid_from_cookie_missing(raw_cookie: str) -> None:
    with pytest.raises(KeyError) as exc:
        sapisid_from_cookie(raw_cookie)
    assert exc.value.args == ("__Secure-3PAPISID",)
