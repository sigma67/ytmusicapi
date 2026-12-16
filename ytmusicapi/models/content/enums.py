from enum import Enum
from typing import Any

from ytmusicapi.type_alias import JsonDict


class PrivacyStatus(str, Enum):
    PUBLIC = "PUBLIC"
    PRIVATE = "PRIVATE"
    UNLISTED = "UNLISTED"


class LikeStatus(str, Enum):
    LIKE = "LIKE"
    DISLIKE = "DISLIKE"
    INDIFFERENT = "INDIFFERENT"

    @classmethod
    def _missing_(cls, value: Any) -> "LikeStatus":
        return cls.INDIFFERENT


class VideoType(str, Enum):
    OMV = "MUSIC_VIDEO_TYPE_OMV"
    UGC = "MUSIC_VIDEO_TYPE_UGC"
    ATV = "MUSIC_VIDEO_TYPE_ATV"
    OFFICIAL_SOURCE_MUSIC = "MUSIC_VIDEO_TYPE_OFFICIAL_SOURCE_MUSIC"


class PlaylistSortOrder(str, Enum):
    MANUAL = "MANUAL"
    NEWEST_FIRST = "NEWEST_FIRST"
    NEWEST_LAST = "NEWEST_LAST"
    TOP_VOTED = "TOP_VOTED"

    TITLE = "TITLE"
    ARTIST = "ARTIST"
    ALBUM = "ALBUM"

    @staticmethod
    def _video_order_action(value: int) -> JsonDict:
        return {
            "action": "ACTION_SET_PLAYLIST_VIDEO_ORDER",
            "playlistVideoOrder": value,
        }

    @staticmethod
    def _dynamic_sort_action(value: int) -> JsonDict:
        return {
            "action": "ACTION_SET_PLAYLIST_DYNAMIC_SORT_PREFERENCE",
            "playlistDynamicSortPreference": value,
        }

    def get_action_for_request(self) -> JsonDict:
        match self:
            case PlaylistSortOrder.MANUAL:
                return self._video_order_action(0)
            case PlaylistSortOrder.NEWEST_FIRST:
                return self._video_order_action(1)
            case PlaylistSortOrder.NEWEST_LAST:
                return self._video_order_action(2)
            case PlaylistSortOrder.TOP_VOTED:
                return self._video_order_action(6)

            case PlaylistSortOrder.TITLE:
                return self._dynamic_sort_action(1)
            case PlaylistSortOrder.ARTIST:
                return self._dynamic_sort_action(2)
            case PlaylistSortOrder.ALBUM:
                return self._dynamic_sort_action(3)


class VoteStatus(str, Enum):
    UPVOTED = "VOTE_STATUS_UPVOTED"
    DOWNVOTED = "VOTE_STATUS_DOWNVOTED"
    UNSPECIFIED = "VOTE_STATUS_UNSPECIFIED"


class PlaylistVoteEditOptions(str, Enum):
    EVERYONE_CAN_VOTE = "EVERYONE_CAN_VOTE"
    # only available for playlists where collaborate is on.
    COLLABORATORS_ONLY = "COLLABORATORS_ONLY"
    OFF = "OFF"

    def get_argument_for_request(self) -> int:
        match self:
            case PlaylistVoteEditOptions.EVERYONE_CAN_VOTE:
                return 1
            case PlaylistVoteEditOptions.COLLABORATORS_ONLY:
                return 2
            case PlaylistVoteEditOptions.OFF:
                return 3
