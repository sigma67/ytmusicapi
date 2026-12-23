import pytest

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


def _suggestion(renderer: str, text: str, **extra: dict) -> dict:
    return {
        renderer: {
            "suggestion": {"runs": [{"text": text}]},
            "navigationEndpoint": {"searchEndpoint": {"query": text}},
            **extra,
        }
    }


SUGGESTIONS = [
    _suggestion(
        "historySuggestionRenderer",
        "faded",
        serviceEndpoint={"feedbackEndpoint": {"feedbackToken": "token"}},
    ),
    _suggestion("searchSuggestionRenderer", "faded remix"),
]
SEARCH_RESULT = {"musicResponsiveListItemRenderer": _flex_result()}


class TestParseSearchSuggestions:
    @pytest.mark.parametrize(
        "contents",
        [
            [
                {"searchSuggestionsSectionRenderer": {"contents": SUGGESTIONS}},
                {"searchSuggestionsSectionRenderer": {"contents": [SEARCH_RESULT]}},
            ],
            [
                {
                    "sectionListRenderer": {
                        "contents": [{"musicShelfRenderer": {"contents": [*SUGGESTIONS, SEARCH_RESULT]}}]
                    }
                }
            ],
        ],
        ids=["suggestions_section", "music_shelf"],
    )
    def test_layouts(self, contents):
        response = {"contents": contents}
        assert parse_search_suggestions(response, detailed_runs=False) == ["faded", "faded remix"]
        detailed = parse_search_suggestions(response, detailed_runs=True)
        assert [item["fromHistory"] for item in detailed] == [True, False]
        assert [item["feedbackToken"] for item in detailed] == ["token", None]

    @pytest.mark.parametrize(
        "response",
        [{}, {"contents": []}, {"contents": [{"searchSuggestionsSectionRenderer": {"contents": []}}]}],
    )
    def test_no_suggestions(self, response):
        assert parse_search_suggestions(response, detailed_runs=True) == []
