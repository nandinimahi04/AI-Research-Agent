
from agent.llm import get_llm_response


def main():

    prompt = """
    Explain the difference between an AI chatbot and an AI agent.

    Give:
    1. Three differences.
    2. One practical example of an AI agent.
    """

    system_prompt = """
    You are an AI engineering tutor.
    Explain technical concepts clearly.
    Use structured and concise responses.
    """

    try:

        response = get_llm_response(
            prompt=prompt,
            system_prompt=system_prompt
        )

        print("\n===== AI RESPONSE =====\n")
        print(response)

    except Exception as error:
        print(f"LLM Error: {error}")


if __name__ == "__main__":
    main()
