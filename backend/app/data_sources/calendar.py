import random

EVENT_TEMPLATES = [
    {"title": "Team standup", "times": ["09:00", "09:30", "10:00"]},
    {"title": "1:1 with manager", "times": ["11:00", "14:00", "15:30"]},
    {"title": "Doctor appointment", "times": ["13:00", "16:00"]},
    {"title": "Project review", "times": ["10:30", "15:00"]},
    {"title": "Gym session", "times": ["07:00", "18:00"]},
    {"title": "Dinner with friends", "times": ["19:00", "20:00"]},
]


class MockCalendarSource:
    """Calendar events are never real or user-supplied (no OAuth
    integration, per the spec's non-goals) - this generates a plausible,
    randomized set per request, the same way weather/news fall back to
    mock data when no live source is available."""

    def fetch(self) -> dict:
        count = random.randint(1, 3)
        chosen = random.sample(EVENT_TEMPLATES, count)
        events = [
            {"title": template["title"], "time": random.choice(template["times"])}
            for template in chosen
        ]
        return {"events": events, "source": "mock"}
