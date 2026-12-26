import json
from pathlib import Path
from unittest import mock

import pytest

from ytmusicapi import YTMusic
from ytmusicapi.models import Episode, EpisodesPlaylist, Podcast, PodcastChannel, PodcastEpisode
from ytmusicapi.models.podcasts import Description, DescriptionElement, Link, Timestamp

CHANNEL_ID = "UCGwuxdEeCf0TIA2RbPOj-8g"
PODCAST_ID = "MPSPPLxq_lXOUlvQDUNyoBYLkN8aVt5yAwEtG9"
THUMBNAILS = [{"url": "https://i.ytimg.com/vi/xAEGaW2my7E/hq720.jpg", "width": 1280, "height": 720}]


def _run(text: str, browse_id: str | None = None) -> dict:
    run: dict = {"text": text}
    if browse_id:
        run["navigationEndpoint"] = {"browseEndpoint": {"browseId": browse_id}}
    return run


def _runs(*runs: dict) -> dict:
    return {"runs": list(runs)}


def _description_shelf(*runs: dict) -> dict:
    return {"musicDescriptionShelfRenderer": {"description": _runs(*runs)}}


def _header(**overrides: dict) -> dict:
    thumbnails = {"musicThumbnailRenderer": {"thumbnail": {"thumbnails": THUMBNAILS}}}
    return {"thumbnail": thumbnails, **overrides}


def _two_columns(header: dict, *secondary: dict) -> dict:
    primary = {"sectionListRenderer": {"contents": [{"musicResponsiveHeaderRenderer": header}]}}
    return {
        "contents": {
            "twoColumnBrowseResultsRenderer": {
                "tabs": [{"tabRenderer": {"content": primary}}],
                "secondaryContents": {"sectionListRenderer": {"contents": list(secondary)}},
            }
        }
    }


def _single_column(*sections: dict) -> dict:
    content = {"sectionListRenderer": {"contents": list(sections)}}
    return {
        "contents": {"singleColumnBrowseResultsRenderer": {"tabs": [{"tabRenderer": {"content": content}}]}}
    }


def _saved_button(saved: bool) -> dict:
    return {"toggleButtonRenderer": {"isToggled": saved}}


def _carousel(title: str, *contents: dict, params: str | None = None) -> dict:
    title_run = _run(title)
    if params:
        title_run = _run(title, CHANNEL_ID)
        title_run["navigationEndpoint"]["browseEndpoint"]["params"] = params
    header = {"musicCarouselShelfBasicHeaderRenderer": {"title": _runs(title_run)}}
    return {"musicCarouselShelfRenderer": {"header": header, "contents": list(contents)}}


@pytest.fixture(name="episode_item")
def fixture_episode_item(data_path: Path) -> dict:
    """a recorded podcast episode row"""
    with open(data_path / "2025_11_get_explore.json", encoding="utf8") as f:
        sections = json.load(f)["contents"]["singleColumnBrowseResultsRenderer"]["tabs"][0]["tabRenderer"][
            "content"
        ]["sectionListRenderer"]["contents"]
    return next(
        item
        for section in sections
        for item in section.get("musicCarouselShelfRenderer", {}).get("contents", [])
        if "musicMultiRowListItemRenderer" in item
    )


def _assert_recorded_episode(episode: PodcastEpisode) -> None:
    assert isinstance(episode, PodcastEpisode)
    assert episode.title == "Tom Swarbrick Starts to Doubt That Diversity Is Our Strength"
    assert episode.videoId == "C1HSXeW-8MU"
    assert episode.browseId == "MPEDC1HSXeW-8MU"
    assert episode.videoType == "MUSIC_VIDEO_TYPE_PODCAST_EPISODE"
    assert episode.date == "2d ago"
    assert episode.thumbnails[0].width == 480


def test_get_channel(yt: YTMusic, episode_item: dict):
    podcast = {
        "musicTwoRowItemRenderer": {
            "title": _runs(_run("Stanford GSB Podcasts", PODCAST_ID)),
            "subtitle": _runs(_run("Stanford Graduate School of Business", CHANNEL_ID)),
        }
    }
    response = _single_column(
        _carousel("Latest episodes", episode_item, params="6gPiAUdxWUJXcFlCQ3BN"),
        _carousel("Podcasts", podcast),
    )
    response["header"] = {
        "musicVisualHeaderRenderer": _header(title=_runs(_run("Stanford Graduate School of Business")))
    }
    with mock.patch.object(yt, "_send_request", return_value=response):
        channel = yt.get_channel(CHANNEL_ID)

    assert isinstance(channel, PodcastChannel)
    assert channel.title == "Stanford Graduate School of Business"
    assert channel["thumbnails"] == THUMBNAILS
    assert channel.episodes.browseId == CHANNEL_ID
    assert channel["episodes"]["params"] == "6gPiAUdxWUJXcFlCQ3BN"
    _assert_recorded_episode(channel.episodes.results[0])
    # the podcasts shelf has no link to a page of its own
    assert channel.podcasts == {
        "browseId": None,
        "results": [
            {
                "title": "Stanford GSB Podcasts",
                "channel": {"name": "Stanford Graduate School of Business", "id": CHANNEL_ID},
                "browseId": PODCAST_ID,
                "podcastId": None,
                "thumbnails": None,
            }
        ],
        "params": None,
    }


def test_get_channel_episodes(yt: YTMusic, episode_item: dict):
    response = _single_column({"gridRenderer": {"items": [episode_item]}})
    with mock.patch.object(yt, "_send_request", return_value=response):
        episodes = yt.get_channel_episodes(CHANNEL_ID, "6gPiAUdxWUJXcFlCQ3BN")

    assert len(episodes) == 1
    _assert_recorded_episode(episodes[0])


def test_get_podcast(yt: YTMusic, episode_item: dict):
    # title is the only field an episode always has
    bare_episode = {"musicMultiRowListItemRenderer": {"title": _runs(_run("132. Lean Into Failure"))}}
    header = _header(
        straplineTextOne=_runs(_run("Stanford Graduate School of Business", CHANNEL_ID)),
        title=_runs(_run("Think Fast, Talk Smart: The Podcast")),
        description=_description_shelf(_run("Join Matt Abrahams, a lecturer of...")),
        buttons=[{}, _saved_button(False)],
    )
    shelf = {
        "contents": [episode_item],
        "continuations": [{"nextContinuationData": {"continuation": "ctoken1"}}],
    }
    continuation = {"continuationContents": {"musicShelfContinuation": {"contents": [bare_episode]}}}
    responses = [_two_columns(header, {"musicShelfRenderer": shelf}), continuation]
    with mock.patch.object(yt, "_send_request", side_effect=responses):
        podcast = yt.get_podcast(PODCAST_ID)

    assert isinstance(podcast, Podcast)
    assert podcast.author == {"name": "Stanford Graduate School of Business", "id": CHANNEL_ID}
    assert podcast["title"] == "Think Fast, Talk Smart: The Podcast"
    assert podcast.description == "Join Matt Abrahams, a lecturer of..."
    assert podcast.saved is False
    assert len(podcast.episodes) == 2
    _assert_recorded_episode(podcast.episodes[0])
    assert podcast.episodes[1] == {
        "index": None,
        "title": "132. Lean Into Failure",
        "description": None,
        "duration": None,
        "videoId": None,
        "browseId": None,
        "videoType": None,
        "date": None,
        "thumbnails": None,
    }


def _episode_header(**overrides: dict) -> dict:
    podcast_button = {
        "menuNavigationItemRenderer": {
            "icon": {"iconType": "BROADCAST"},
            "navigationEndpoint": {"browseEndpoint": {"browseId": PODCAST_ID}},
        }
    }
    progress = {
        "playbackProgressPercentage": 0,
        "durationText": _runs(_run(" • "), _run("25 min")),
    }
    return _header(
        straplineTextOne=_runs(_run("Stanford GSB Podcasts", PODCAST_ID)),
        title=_runs(_run("124. Making Meetings Me...")),
        subtitle=_runs(_run("Jan 16, 2024")),
        progress={"musicPlaybackProgressRenderer": progress},
        buttons=[_saved_button(True), {"menuRenderer": {"items": [podcast_button]}}],
        **overrides,
    )


def test_get_episode(yt: YTMusic):
    url = "https://speakerdynamics.com/team/"
    description = _description_shelf(
        _run("Delve into why people hate meetings, ... Karin Reed ("),
        {"text": url, "navigationEndpoint": {"urlEndpoint": {"url": url}}},
        _run(")Chapters:("),
        {"text": "00:00", "navigationEndpoint": {"watchEndpoint": {"startTimeSeconds": 0}}},
    )
    with mock.patch.object(yt, "_send_request", return_value=_two_columns(_episode_header(), description)):
        episode = yt.get_episode("KNkyqJzl87g")

    assert isinstance(episode, Episode)
    assert episode.author == {"name": "Stanford GSB Podcasts", "id": PODCAST_ID}
    assert episode["date"] == "Jan 16, 2024"
    assert episode.duration == "25 min"
    assert episode.progressPercentage == 0
    assert episode.saved is True
    assert episode.playlistId == PODCAST_ID

    assert isinstance(episode.description, Description)
    assert episode.description == [
        DescriptionElement("Delve into why people hate meetings, ... Karin Reed ("),
        Link(url, url=url),
        DescriptionElement(")Chapters:("),
        Timestamp("00:00", seconds=0),
    ]
    assert episode["description"].text.endswith(f"Karin Reed ({url})Chapters:(00:00")
    # links and timestamps survive a dump
    assert episode.model_dump()["description"][1] == {"text": url, "url": url}
    assert Episode.model_validate_json(episode.model_dump_json()) == episode


def test_get_episode_without_description(yt: YTMusic):
    with mock.patch.object(yt, "_send_request", return_value=_two_columns(_episode_header(), {})):
        episode = yt.get_episode("KNkyqJzl87g")

    assert "description" in episode
    assert episode.description is None


def test_get_episodes_playlist(yt: YTMusic, episode_item: dict):
    header = _header(
        title=_runs(_run("New Episodes")),
        subtitle=_runs(_run("Auto playlist"), _run(" • "), _run("2024")),
        secondSubtitle=_runs(_run("1 episode")),
    )
    shelf = {"musicShelfRenderer": {"contents": [episode_item]}}
    with mock.patch.object(yt, "_send_request", return_value=_two_columns(header, shelf)):
        playlist = yt.get_episodes_playlist()

    assert isinstance(playlist, EpisodesPlaylist)
    assert playlist.title == "New Episodes"
    assert playlist.privacy == "PUBLIC"
    assert playlist.year == "2024"
    assert playlist["trackCount"] == 1
    # an auto-generated playlist without an author still has the key
    assert "author" in playlist
    assert playlist.author is None
    _assert_recorded_episode(playlist.episodes[0])
