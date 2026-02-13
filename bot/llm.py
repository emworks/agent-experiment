from openai import AsyncOpenAI

from bot.config import OPENAI_API_KEY, OPENAI_MODEL

_client = AsyncOpenAI(api_key=OPENAI_API_KEY)


async def chat(system_prompt: str, messages: list[dict]) -> str:
    response = await _client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "system", "content": system_prompt}] + messages,
        temperature=0.7,
        max_tokens=1024,
    )
    return response.choices[0].message.content or ""
