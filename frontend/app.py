import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from config.settings import get_settings
from frontend.utils.api_client import APIClient, APIClientError
from frontend.components.sidebar import render_sidebar
from frontend.components.research_view import render_research_form
from frontend.components.source_view import render_sources


settings = get_settings()

st.set_page_config(
    page_title="AI Research Agent",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded"
)


def main():
    st.title("🔎 AI Research Agent")

    st.markdown(
        "### Research smarter. Discover evidence. Generate insights."
    )

    st.write(
        "An AI-powered research assistant that searches the web, "
        "extracts relevant information, and generates structured "
        "research reports with source references."
    )

    backend_url, max_iterations = render_sidebar()

    if not backend_url:
        st.error("Please provide a valid backend API URL.")
        return

    if (
        not settings.api_auth_token
        or not settings.api_auth_token.get_secret_value().strip()
    ):
        st.error(
            "API authentication is not configured. "
            "Set API_AUTH_TOKEN in your environment."
        )
        return

    api_client = APIClient(
        base_url=backend_url,
        timeout=settings.api_timeout,
        api_token=settings.api_auth_token.get_secret_value()
    )

    try:
        health = api_client.health_check()

        st.success(
            f"Backend connected: {health.get('application', 'API')} "
            f"({health.get('status', 'unknown')})"
        )

    except APIClientError as error:
        st.error(str(error))
        st.warning(
            "Start the FastAPI backend and verify its URL "
            "before submitting research."
        )
        return

    st.divider()

    if st.sidebar.button(
        "Clear Current Research",
        use_container_width=True
    ):
        st.session_state.pop("research_result", None)
        st.session_state.pop("research_task", None)
        st.rerun()

    task = render_research_form(max_iterations)

    if task and not st.session_state.get("research_running", False):
        st.session_state["research_running"] = True

        try:
            with st.spinner(
                "Researching your topic... This may take a few minutes."
            ):
                result = api_client.conduct_research(
                    task=task,
                    max_iterations=max_iterations
                )

                st.session_state["research_result"] = result
                st.session_state["research_task"] = task

            st.success("Research completed successfully!")

        except APIClientError as error:
            st.error(str(error))

        finally:
            st.session_state["research_running"] = False

    result = st.session_state.get("research_result")

    if result:
        st.divider()
        st.header("Research Results")

        st.caption(
            f"Research task: {result.get('task', '')}"
        )

        statistics = result.get("statistics", {})

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Searches", statistics.get("searches", 0))

        with col2:
            st.metric(
                "Extraction Attempts",
                statistics.get("extraction_attempts", 0)
            )

        with col3:
            st.metric(
                "Total Sources",
                statistics.get("total_sources", 0)
            )

        with col4:
            st.metric(
                "Successful Extractions",
                statistics.get("successful_extractions", 0)
            )

        st.divider()
        st.subheader("Final Research Report")

        report = result.get(
            "report",
            "No report was generated."
        )

        st.markdown(report)

        st.download_button(
            label="Download Research Report",
            data=report,
            file_name="research_report.md",
            mime="text/markdown",
            use_container_width=True
        )

        st.divider()
        render_sources(result.get("sources", []))


if __name__ == "__main__":
    main()