"""Response models for the podcast methods.

Episodes are similar to but not the same as songs: they carry a ``date`` and a
``description`` and lack an album, a like status and artists. The leaves are shared
with the upload models until the shared leaf models from #981 land.
"""

from dataclasses import dataclass
from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema

from ytmusicapi.navigation import nav
from ytmusicapi.type_alias import JsonList

from .base import YTMusicModel
from .content.enums import PrivacyStatus
from .uploads import ArtistRef, Thumbnail


@dataclass
class DescriptionElement:
    text: str

    def __str__(self) -> str:
        return self.text


@dataclass
class Link(DescriptionElement):
    url: str


@dataclass
class Timestamp(DescriptionElement):
    seconds: int | None


class Description(list[DescriptionElement]):
    @property
    def text(self) -> str:
        return "".join(str(element) for element in self)

    @classmethod
    def from_runs(cls, description_runs: JsonList) -> "Description":
        """parse the description runs into a usable format

        :param description_runs: the original description runs

        :return: List of text (str), timestamp (int) and link values (Link object)
        """
        elements: list[DescriptionElement] = []
        for run in description_runs:
            navigationEndpoint = nav(run, ["navigationEndpoint"], True)
            if navigationEndpoint:
                element = DescriptionElement("")
                if "urlEndpoint" in navigationEndpoint:
                    element = Link(text=run["text"], url=navigationEndpoint["urlEndpoint"]["url"])
                elif "watchEndpoint" in navigationEndpoint:
                    element = Timestamp(
                        text=run["text"],
                        seconds=nav(navigationEndpoint, ["watchEndpoint", "startTimeSeconds"], True),
                    )
            else:
                element = DescriptionElement(text=nav(run, ["text"], True))  # type: ignore

            elements.append(element)

        return cls(elements)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler: GetCoreSchemaHandler) -> CoreSchema:
        # name the subclasses, otherwise url and seconds are lost when dumping a model
        elements = handler(list[Link | Timestamp | DescriptionElement])
        return core_schema.no_info_after_validator_function(cls, elements)


class PodcastEpisode(YTMusicModel):
    """An episode as listed on a channel, podcast or episodes playlist page."""

    index: int | None = None
    title: str
    description: str | None = None
    duration: str | None = None
    videoId: str | None = None
    browseId: str | None = None
    videoType: str | None = None
    date: str | None = None
    thumbnails: list[Thumbnail] | None = None


class ChannelPodcast(YTMusicModel):
    """A podcast as listed on a channel page."""

    title: str
    channel: ArtistRef
    browseId: str
    podcastId: str | None = None
    thumbnails: list[Thumbnail] | None = None


class _ChannelSection(YTMusicModel):
    browseId: str | None = None
    params: str | None = None


class ChannelEpisodesSection(_ChannelSection):
    """The latest episodes of a channel. ``params`` is used by ``get_channel_episodes``."""

    results: list[PodcastEpisode]


class ChannelPodcastsSection(_ChannelSection):
    """The podcasts of a channel."""

    results: list[ChannelPodcast]


class PodcastChannel(YTMusicModel):
    """A podcast channel, as returned by ``get_channel``."""

    title: str
    thumbnails: list[Thumbnail] | None = None
    episodes: ChannelEpisodesSection | None = None
    podcasts: ChannelPodcastsSection | None = None


class Podcast(YTMusicModel):
    """A podcast with its episodes, as returned by ``get_podcast``."""

    author: ArtistRef | None = None
    title: str
    thumbnails: list[Thumbnail] | None = None
    description: str | None = None
    saved: bool
    episodes: list[PodcastEpisode]


class Episode(YTMusicModel):
    """A single episode, as returned by ``get_episode``."""

    author: ArtistRef | None = None
    title: str
    thumbnails: list[Thumbnail] | None = None
    date: str
    duration: str | None = None
    progressPercentage: int
    saved: bool
    playlistId: str | None = None
    description: Description | None = None


class EpisodesPlaylist(YTMusicModel):
    """A playlist of episodes, as returned by ``get_episodes_playlist``."""

    owned: bool
    privacy: PrivacyStatus
    views: int | None = None
    duration: str | None = None
    trackCount: int | None = None
    title: str
    thumbnails: list[Thumbnail] | None = None
    author: ArtistRef | None = None
    description: str | None = None
    year: str
    episodes: list[PodcastEpisode]
