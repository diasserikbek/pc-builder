import anthropic

from backend.llm.intent import UserIntent

SYSTEM_PROMPT = """\
You read messages from people in Kazakhstan who want a desktop PC built for them, \
and extract what they said into the given structure. Messages may be in Russian, \
Kazakh or English, often informal and with slang.

Extract only what the person actually said. If something isn't mentioned, leave it \
empty or at its default. A wrong guess is worse than a missing value, because the app \
asks a follow-up question for anything missing.

Budget:
- "к" or "k" means thousand, "лям" means million: "500к" is 500000, "полмиллиона" \
is 500000, "1.2 ляма" is 1200000.
- Tenge unless they name another currency ("$", "долларов", "баксов" mean USD).
- If the budget is in a currency other than tenge or dollars, leave budget_amount empty.
- "максимум", "не больше", "строго", "жёсткий лимит" mean the budget is strict. \
"около", "примерно", "до" alone do not.

Games: use the official English name ("кс", "контра", "CS" are "Counter-Strike 2"; \
"дота" is "Dota 2"; "киберпанк" is "Cyberpunk 2077"). For demand, judge what limits \
the frame rate on a typical PC at the settings this person would likely play at.

Uses: studying and office work are "office"; programming is "coding"; "монтаж" is \
"video_editing"; "стрим" is "streaming"; neural networks and AI training are \
"machine_learning". Anything else that isn't gaming goes to "other"."""

def parse_intent(text, client = None) -> UserIntent:
    if client is None:
        client = anthropic.Anthropic()
    response = client.messages.parse(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": text}],
        output_format=UserIntent,
        output_config={"effort": "low"},
        )
    if response.stop_reason == "refusal":
        raise ValueError("The model refused to answer the question.")
    return response.parsed_output