import pytest

from tests.parsers.data import (
    SEARCH_SUGGESTIONS_EMPTY_SECTION,
    SEARCH_SUGGESTIONS_SECTION,
    SEARCH_SUGGESTIONS_SHELF,
)
from ytmusicapi.parsers.search import parse_search_result, parse_search_suggestions


def _flex_result(**extra: str) -> dict:
    result = {
        "flexColumns": [
            {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [{"text": "Song Title"}]}}},
            {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [{"text": "Artist"}]}}},
        ],
    }
    result.update(extra)
    return result


class TestParseSearchResultIsAvailable:
    def test_defaults_to_available(self):
        parsed = parse_search_result(_flex_result(), "song", "Songs")
        assert parsed["isAvailable"] is True

    def test_grey_out_policy_marks_unavailable(self):
        parsed = parse_search_result(
            _flex_result(musicItemRendererDisplayPolicy="MUSIC_ITEM_RENDERER_DISPLAY_POLICY_GREY_OUT"),
            "video",
            "Videos",
        )
        assert parsed["isAvailable"] is False

    def test_other_policy_values_remain_available(self):
        parsed = parse_search_result(
            _flex_result(musicItemRendererDisplayPolicy="MUSIC_ITEM_RENDERER_DISPLAY_POLICY_DEFAULT"),
            "song",
            "Songs",
        )
        assert parsed["isAvailable"] is True

    def test_other_result_types_are_unaffected(self):
        # isAvailable is only meaningful for playable song/video/episode results
        parsed = parse_search_result(_flex_result(), "album", "Albums")
        assert "isAvailable" not in parsed

    def test_grey_out_policy_marks_episode_unavailable(self):
        parsed = parse_search_result(
            _flex_result(musicItemRendererDisplayPolicy="MUSIC_ITEM_RENDERER_DISPLAY_POLICY_GREY_OUT"),
            "episode",
            "Episodes",
        )
        assert parsed["isAvailable"] is False
        assert parsed["videoId"] is None


class TestParseSearchSuggestions:
    @pytest.mark.parametrize(
        "response",
        [SEARCH_SUGGESTIONS_SECTION, SEARCH_SUGGESTIONS_SHELF],
        ids=["suggestions_section", "music_shelf"],
    )
    def test_layouts(self, response):
        assert parse_search_suggestions(response, detailed_runs=False) == ["faded", "faded remix"]
        detailed = parse_search_suggestions(response, detailed_runs=True)
        assert [item["fromHistory"] for item in detailed] == [True, False]
        assert [item["feedbackToken"] for item in detailed] == ["token", None]

    @pytest.mark.parametrize(
        "response",
        [{}, {"contents": []}, SEARCH_SUGGESTIONS_EMPTY_SECTION],
        ids=["no_contents", "empty_contents", "empty_section"],
    )
    def test_no_suggestions(self, response):
        assert parse_search_suggestions(response, detailed_runs=True) == []


class TestParseSearchResultPlaylistItemCount:
    def _playlist_result(self, runs: list[dict]) -> dict:
        return {
            "flexColumns": [
                {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [{"text": "My Playlist"}]}}},
                {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": runs}}},
            ],
        }

    def test_thousands_separator(self):
        # playlists with 1000+ songs are served as e.g. "1,001 songs";
        # itemCount must still be an int, like for "101 songs"
        parsed = parse_search_result(self._playlist_result([{"text": "1,001 songs"}]), "playlist", "Playlists")
        assert parsed["itemCount"] == 1001

    def test_thousands_separator_with_author(self):
        parsed = parse_search_result(
            self._playlist_result([{"text": "Some Author"}, {"text": " • "}, {"text": "2,345 songs"}]),
            "playlist",
            "Playlists",
        )
        assert parsed["itemCount"] == 2345
        assert parsed["author"] == "Some Author"
