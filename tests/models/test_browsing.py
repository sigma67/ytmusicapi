from unittest import mock

from ytmusicapi import YTMusic
from ytmusicapi.models import SongCredits, TasteProfileArtist


def _section(title: str, *names: str) -> dict:
    runs: list[dict] = []
    for name in names:
        runs += [{"text": name}, {"text": "\n"}]
    return {
        "dismissableDialogContentSectionRenderer": {
            "title": {"runs": [{"text": title}]},
            "subtitle": {"runs": runs[:-1]},
        }
    }


def test_get_song_credits_model():
    yt = YTMusic()
    sections = [_section("Written by", "A", "B"), _section("Piano", "C")]
    response = {
        "onResponseReceivedActions": [
            {"openPopupAction": {"popup": {"dismissableDialogRenderer": {"sections": sections}}}}
        ]
    }
    with mock.patch.object(yt, "_send_request", return_value=response):
        credits = yt.get_song_credits("MPTCxyz")

    assert isinstance(credits, SongCredits)
    assert credits.written_by is not None
    assert credits["written_by"]["data"] == ["A", "B"]
    assert credits.other_sections[0].localized_title == "Piano"
    # sections the song lacks are still keys
    assert "performed_by" in credits
    assert credits.performed_by is None


def test_taste_profile_artist_dict_access():
    artist = TasteProfileArtist(selectionValue="s", impressionValue="i")
    assert artist["selectionValue"] == "s"
    assert artist == {"selectionValue": "s", "impressionValue": "i"}


def test_get_and_set_tasteprofile():
    yt = YTMusic()
    item = {
        "tastebuilderItemRenderer": {
            "title": {"runs": [{"text": "Drake"}]},
            "selectionFormValue": "selection",
            "impressionFormValue": "impression",
        }
    }
    response = {
        "contents": {
            "tastebuilderRenderer": {"contents": [{"tastebuilderItemListRenderer": {"contents": [item]}}]}
        }
    }
    with (
        mock.patch.object(yt, "_check_auth"),
        mock.patch.object(yt, "_send_request", return_value=response) as send_request,
    ):
        profile = yt.get_tasteprofile()
        yt.set_tasteprofile(["Drake"], profile)

    assert isinstance(profile["Drake"], TasteProfileArtist)
    assert profile == {"Drake": {"selectionValue": "selection", "impressionValue": "impression"}}
    send_request.assert_called_with(
        "browse",
        {
            "browseId": "FEmusic_home",
            "formData": {"impressionValues": ["impression"], "selectedValues": ["selection"]},
        },
    )
