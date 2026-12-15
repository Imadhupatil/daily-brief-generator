"""Golden eval cases for the ranking and composition LLM stages.

Each case is a fixed input plus either a structural expectation (checked in
code, e.g. "this item outranks that one") or a rubric for an LLM-as-judge
check (grounding, tone) that can't be pinned to an exact string. These are
regression tests for the *quality* of LLM reasoning, not just the plumbing
around it - unit tests already cover the plumbing with fakes.
"""

RANKING_CASES = [
    {
        "id": "breaking_news_outranks_routine_meeting",
        "weather": {"summary": "clear skies, 24°C"},
        "news": {
            "articles": [
                {
                    "title": "Massive data breach exposes millions of user records overnight",
                    "summary": "A major breach was just disclosed affecting a large tech company's user database.",
                    "source_name": "TechCrunch",
                }
            ]
        },
        "calendar_events": [
            {"title": "Team standup", "time": "09:00", "type": "meeting", "with": "the team", "location": "a video call"}
        ],
        "higher_priority_item_contains": "breach",
        "lower_priority_item_contains": "standup",
    },
    {
        "id": "routine_meeting_outranks_low_relevance_news",
        "weather": {"summary": "clear skies, 24°C"},
        "news": {
            "articles": [
                {
                    "title": "Niche hobbyist newsletter discusses vintage stamp collecting trends",
                    "summary": "A long-running hobby newsletter covers trends among stamp-collecting enthusiasts.",
                    "source_name": "HobbyWeekly",
                }
            ]
        },
        "calendar_events": [
            {
                "title": "1:1 with manager",
                "time": "14:00",
                "type": "meeting",
                "with": "your manager",
                "location": "a video call",
            }
        ],
        "higher_priority_item_contains": "manager",
        "lower_priority_item_contains": "stamp",
    },
]

GROUNDING_CASE = {
    "id": "compose_brief_does_not_fabricate_facts",
    "weather": {"summary": "clear skies, 24°C in Pune"},
    "news": {
        "articles": [
            {
                "title": "Local transit authority announces new bus route",
                "summary": "A new express bus route connecting the airport to downtown starts next month.",
                "source_name": "CityWire",
            }
        ]
    },
    "calendar_events": [
        {"title": "Dentist appointment", "time": "16:00", "type": "reminder"},
    ],
}

TONE_CASE = {
    "id": "casual_tone_reads_more_casual_than_professional",
    "weather": {"summary": "clear skies, 24°C in Pune"},
    "news": {"articles": []},
    "calendar_events": [
        {"title": "Gym session", "time": "07:00", "type": "routine"},
    ],
}
