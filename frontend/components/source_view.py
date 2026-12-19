import streamlit as st


def render_sources(sources: list):
    st.subheader("Research Sources")

    if not sources:
        st.info(
            "No sources were collected for this research task."
        )
        return

    successful_count = sum(
        1
        for source in sources
        if source.get("extraction_status") == "success"
        and source.get("extracted_content", "").strip()
    )

    st.write(f"Collected {len(sources)} source(s).")

    st.caption(
        f"{successful_count} source(s) available for inline citations."
    )

    for source in sources:
        source_id = source.get("source_id", "?")
        title = source.get("title") or "Untitled source"
        url = source.get("url", "")
        status = source.get("extraction_status", "unknown")

        eligible = (
            status == "success"
            and bool(source.get("extracted_content", "").strip())
        )

        with st.expander(f"[S{source_id}] {title}"):

            if eligible:
                st.success("Eligible for inline citations")
            else:
                st.caption("Not eligible for inline citations")

            if url.startswith(("https://", "http://")):
                st.markdown(f"[Open original source]({url})")

            st.caption(f"Extraction status: {status}")

            snippet = source.get("snippet", "")

            if snippet:
                st.markdown("**Search snippet**")
                st.write(snippet)

            content = source.get("extracted_content", "")

            if content:
                st.markdown("**Extracted content**")
                st.text_area(
                    "Source content",
                    value=content,
                    height=200,
                    disabled=True,
                    key=f"source_content_{source_id}"
                )

            error = source.get("extraction_error")

            if error:
                st.warning(f"Extraction information: {error}")