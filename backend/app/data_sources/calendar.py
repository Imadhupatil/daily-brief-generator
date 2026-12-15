import random

EVENT_TEMPLATES = [
    {
        "title": "Team standup",
        "type": "meeting",
        "with": "the team",
        "location": "a video call",
        "times": ["09:00", "09:30", "10:00"],
    },
    {
        "title": "1:1 with manager",
        "type": "meeting",
        "with": "your manager",
        "location": "a video call",
        "times": ["11:00", "14:00", "15:30"],
    },
    {
        "title": "Project review",
        "type": "meeting",
        "with": "the project team",
        "location": "the conference room",
        "times": ["10:30", "15:00"],
    },
    {"title": "Gym session", "type": "routine", "times": ["07:00", "18:00"]},
    {"title": "Dentist appointment", "type": "reminder", "times": ["13:00", "16:00"]},
    {"title": "Annual health check-up", "type": "reminder", "times": ["09:30", "11:30"]},
    {
        "title": "Anniversary coming up — remember to get a gift",
        "type": "reminder",
        "times": ["08:00"],
    },
    {
        "title": "Dinner with friends",
        "type": "personal",
        "with": "friends",
        "location": "a restaurant",
        "times": ["19:00", "20:00"],
    },
]


class MockCalendarSource:
    """Calendar events are never real or user-supplied (no OAuth
    integration, per the spec's non-goals) - this generates a plausible,
    randomized set per request, the same way weather/news fall back to
    mock data when no live source is available."""

    def fetch(self) -> dict:
        count = random.randint(1, 3)
        chosen = random.sample(EVENT_TEMPLATES, count)
        events = []
        for template in chosen:
            event = {
                "title": template["title"],
                "time": random.choice(template["times"]),
                "type": template["type"],
            }
            if "with" in template:
                event["with"] = template["with"]
            if "location" in template:
                event["location"] = template["location"]
            events.append(event)
        return {"events": events, "source": "mock"}
