"""Response models for the browsing methods."""

from pydantic import Field

from .base import YTMusicModel


class CreditSection(YTMusicModel):
    """One section of a song's credits, such as "Written by"."""

    localized_title: str
    data: list[str]


class SongCredits(YTMusicModel):
    """Credits of a song, as returned by ``get_song_credits``."""

    performed_by: CreditSection | None = None
    written_by: CreditSection | None = None
    produced_by: CreditSection | None = None
    music_metadata_provided_by: CreditSection | None = None
    other_sections: list[CreditSection] = Field(default_factory=list)


class TasteProfileArtist(YTMusicModel):
    """Form values of one artist suggested by ``get_tasteprofile``."""

    selectionValue: str
    impressionValue: str
