
from openai import OpenAI

from config.settings import get_settings


def get_llm_client():
    settings = get_settings()

    if settings.llm_provider == "groq":
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is not configured.")

        api_key = settings.groq_api_key.get_secret_value()

        client = OpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
            timeout=settings.llm_timeout,
            max_retries=2
        )

        model = settings.groq_model

    elif settings.llm_provider == "ollama":
        client = OpenAI(
            api_key="ollama",
            base_url=settings.ollama_base_url,
            timeout=settings.llm_timeout,
            max_retries=1
        )

        model = settings.ollama_model

    else:
        raise ValueError("Unsupported LLM provider.")

    if not model:
        raise ValueError("LLM model is not configured.")

    return client, model


def get_llm_response(
    prompt: str,
    system_prompt: str = "You are a helpful AI assistant."
) -> str:

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    settings = get_settings()
    client, model = get_llm_client()

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        temperature=settings.temperature,
        max_tokens=settings.max_output_tokens
    )

    return response.choices[0].message.content or ""
