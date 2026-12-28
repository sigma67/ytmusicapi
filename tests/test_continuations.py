from ytmusicapi.continuations import get_continuation_token, get_continuations_2025


def test_empty_results_have_no_continuation_token():
    assert get_continuation_token([]) is None


def test_empty_playlist_contents_need_no_continuation_request():
    def request_func(body):
        raise AssertionError("no continuation request expected for empty contents")

    assert get_continuations_2025({"contents": []}, 100, request_func, lambda items: items) == []
