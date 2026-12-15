from app.prompts.safety import SAFETY_INSTRUCTIONS

COMPOSE_PROMPT = SAFETY_INSTRUCTIONS + """
Write a ~200-word daily brief in a {tone} tone, blending the ranked items below into
coherent prose (not a list). Lead with the highest-priority items. Do not mention
the word "priority" or explain your ranking process — just write the brief itself.

Open the brief with this greeting, addressed to {user_name} if a name is given: {greeting}

Ranked items:
{ranking}
"""
