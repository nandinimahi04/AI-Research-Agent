import streamlit as st

from config.settings import get_settings


def render_sidebar():

    settings = get_settings()

    st.sidebar.title("Research Settings")

    st.sidebar.caption(
        "Configure your AI research session."
    )

    # Backend URL is controlled through environment configuration.
    backend_url = settings.backend_url.strip().rstrip("/")

    st.sidebar.text_input(
        "Backend API URL",
        value=backend_url,
        disabled=True,
        help="Configured by the application environment."
    )

    max_iterations = st.sidebar.slider(
        "Maximum agent iterations",
        min_value=1,
        max_value=settings.max_iterations,
        value=settings.max_iterations,
        help="Controls how many times the agent can request tools."
    )

    st.sidebar.divider()

    st.sidebar.markdown("**AI Configuration**")

    st.sidebar.write(
        f"Provider: `{settings.llm_provider}`"
    )

    model = (
        settings.groq_model
        if settings.llm_provider == "groq"
        else settings.ollama_model
    )

    st.sidebar.write(f"Model: `{model}`")

    st.sidebar.write(
        f"Temperature: `{settings.temperature}`"
    )

    st.sidebar.divider()

    st.sidebar.caption(
        f"AI Research Agent · Version {settings.app_version}"
    )

    return backend_url, max_iterations