OWNED_PLAYLIST = {
    "thumbnailRenderer": {"musicThumbnailRenderer": {"thumbnail": {"thumbnails": []}}},
    "title": {
        "runs": [
            {
                "text": "Family playlist",
                "navigationEndpoint": {"browseEndpoint": {"browseId": "VLPL_family"}},
            }
        ]
    },
    "subtitle": {
        "runs": [
            {
                "text": "Owner",
                "navigationEndpoint": {"browseEndpoint": {"browseId": "UC_owner"}},
            },
            {"text": " • "},
            {"text": "1 track"},
        ]
    },
    "menu": {
        "menuRenderer": {
            "items": [
                {
                    "menuNavigationItemRenderer": {
                        "text": {"runs": [{"text": "Edit playlist"}]},
                        "navigationEndpoint": {"playlistEditorEndpoint": {"playlistId": "PL_family"}},
                    }
                }
            ]
        }
    },
}

SEARCH_SUGGESTIONS = [
    {
        "historySuggestionRenderer": {
            "suggestion": {"runs": [{"text": "faded"}]},
            "navigationEndpoint": {"searchEndpoint": {"query": "faded"}},
            "serviceEndpoint": {"feedbackEndpoint": {"feedbackToken": "token"}},
        }
    },
    {
        "searchSuggestionRenderer": {
            "suggestion": {"runs": [{"text": "faded remix"}]},
            "navigationEndpoint": {"searchEndpoint": {"query": "faded remix"}},
        }
    },
]

SEARCH_SUGGESTIONS_RESULT = {
    "musicResponsiveListItemRenderer": {
        "flexColumns": [
            {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [{"text": "Song Title"}]}}},
            {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [{"text": "Artist"}]}}},
        ]
    }
}

SEARCH_SUGGESTIONS_SECTION = {
    "contents": [
        {"searchSuggestionsSectionRenderer": {"contents": SEARCH_SUGGESTIONS}},
        {"searchSuggestionsSectionRenderer": {"contents": [SEARCH_SUGGESTIONS_RESULT]}},
    ]
}

SEARCH_SUGGESTIONS_SHELF = {
    "contents": [
        {
            "sectionListRenderer": {
                "contents": [
                    {"musicShelfRenderer": {"contents": [*SEARCH_SUGGESTIONS, SEARCH_SUGGESTIONS_RESULT]}}
                ]
            }
        }
    ]
}

SEARCH_SUGGESTIONS_EMPTY_SECTION = {"contents": [{"searchSuggestionsSectionRenderer": {"contents": []}}]}
