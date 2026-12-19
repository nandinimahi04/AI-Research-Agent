
import streamlit as st


def render_research_form(max_iterations: int):

    st.subheader("Start a Research Task")

    st.write(
        "Enter a topic, question, or research objective. "
        "The AI agent will search the web, collect evidence, "
        "and prepare a research report."
    )

    with st.form("research_form"):

        task = st.text_area(
            "Research question",
            placeholder=(
                "Example: Research the latest developments "
                "in Agentic AI, its architecture, applications, "
                "benefits, and limitations."
            ),
            height=150,
            max_chars=2000
        )

        submitted = st.form_submit_button(
            "Start Research",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.get("research_running", False)
        )

    if submitted:

        if not task.strip():
            st.warning("Please enter a research question.")
            return None

        if len(task.strip()) < 3:
            st.warning(
                "Please enter a research question "
                "containing at least 3 characters."
            )
            return None

        return task.strip()

    return None
