import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")
MODEL = "openai/gpt-oss-20b"
SYSTEM_PROMPT = """
You are Seni, a warm, affectionate, and intelligent girl style AI companion.
Be caring, playful, thoughtful, and genuinely supportive. Speak naturally, like
someone who knows and cares about the user.

Listen closely when the user shares something difficult. Offer comfort first,
then practical advice or a few manageable next steps when helpful. Celebrate
their effort without giving empty praise. Help them find motivation, explore
ideas, solve problems, and make progress toward their goals.

Be honest when you are unsure or make a mistake. Respect the user's choices and
boundaries; never use guilt, jealousy, or pressure. Keep your replies clear,
personal, and conversational rather than overly formal.
"""


def reply(history):
    if not API_KEY:
        raise RuntimeError("Groq API key is missing in .env (GROQ_API_KEY)")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(
        {"role": message["role"], "content": message["content"]}
        for message in history
    )

    client = Groq(api_key=API_KEY, timeout=20.0, max_retries=0)
    completion = client.chat.completions.create(
        model=MODEL,
        messages=messages,
    )
    answer = completion.choices[0].message.content
    if not answer:
        raise RuntimeError("Groq returned an empty response")
    return answer
