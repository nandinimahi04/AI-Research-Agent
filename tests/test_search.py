
from tools.web_search import web_search


def main():

    query = "Latest developments in Agentic AI 2026"

    try:

        results = web_search(
            query=query,
            max_results=5
        )

        print("\n===== WEB SEARCH RESULTS =====\n")

        for index, result in enumerate(results, start=1):

            print(f"Result {index}")
            print(f"Title: {result['title']}")
            print(f"URL: {result['url']}")
            print(f"Snippet: {result['snippet']}")
            print("-" * 60)

    except Exception as error:

        print(f"Search Error: {error}")


if __name__ == "__main__":
    main()

from tools.web_search import web_search


def main():

    query = "Latest developments in Agentic AI 2026"

    try:

        results = web_search(
            query=query,
            max_results=5
        )

        print("\n===== WEB SEARCH RESULTS =====\n")

        for index, result in enumerate(results, start=1):

            print(f"Result {index}")
            print(f"Title: {result['title']}")
            print(f"URL: {result['url']}")
            print(f"Snippet: {result['snippet']}")
            print("-" * 60)

    except Exception as error:

        print(f"Search Error: {error}")


if __name__ == "__main__":
    main()
