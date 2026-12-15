from app.prompts.safety import SAFETY_INSTRUCTIONS

COMPOSE_PROMPT = SAFETY_INSTRUCTIONS + """
Write a ~220-word daily brief in a {tone} tone, as flowing prose (never a list or
headings). Do not mention the word "priority" or explain your ranking process -
just write the brief itself. Follow this structure, in this order:

1. Greeting: open with {greeting}, addressed to {user_name} if a name is given.
   Right after the greeting, state today's date and time: {date}, {time}.
2. Weather: summarize today's weather from the data below.
3. Early routine: if today's calendar (below) includes a routine/personal item
   that would typically happen early (e.g. a gym session), mention it briefly
   here, right after the weather.
4. News: weave in the day's most relevant news for the user's interests, using
   the ranked items below to decide what's most worth leading with.
5. Close with the rest of today's calendar, as the final, most prominent part
   of the brief: for each meeting, name its time and, if known, who it's with
   and where (e.g. "a 2pm 1:1 with your manager over video call"); for a
   personal reminder or task (a dentist visit, a health check-up, an upcoming
   anniversary - don't forget to get a gift, etc.), mention it plainly as
   something to keep in mind today. Do not repeat the early-routine item
   from step 3 here.

Ranked items (use only to decide which news to lead with in step 4):
{ranking}

Today's weather:
{weather}

Today's calendar events (use these, not the ranked summary, for every
meeting/reminder detail in steps 3 and 5):
{calendar_events}
"""
