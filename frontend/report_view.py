import streamlit as st

def display_sources(sources):
    st.subheader("Sources")

    if not sources:
        st.info("No sources available.")
        return

    for index, source in enumerate(sources, start=1):
        title = source.get("title", f"Source {index}")
        url = source.get("url")
        score = source.get("quality_score")
        label = source.get("quality_label", "Not scored")

        with st.expander(f"{index}. {title}"):
            if url:
                st.markdown(f"[Open source]({url})")
            st.write(f"Quality: {label}")

            if score is not None:
                st.write(f"Quality score: {score}/100")
            st.write(source.get("content", ""))

def display_claims(claims):
    st.subheader("Claim Verification")

    if not claims:
        st.info("No verified claims available.")
        return

    for index, claim in enumerate(claims, start=1):
        with st.expander(f"Claim {index}: {claim.get('claim', '')}"):
            st.write(f"Status: {claim.get('status', 'Not verified')}")
            st.write(f"Confidence: {claim.get('confidence_label', 'Not calculated')}")
            st.write(claim.get("explanation", "No explanation available."))

def display_report(report):
    if not report:
        st.info("No research report available yet.")
        return
    st.subheader("Research Report")

    content = report.get("content", "")
    if content:
        st.markdown(content)

    display_claims(report.get("claims", []))
    display_sources(report.get("sources", []))
    bibliography = report.get("bibliography", [])

    if bibliography:
        st.subheader("Bibliography")

        for index, source in enumerate(bibliography, start=1):
            st.write(f"{index}. {source}")

    st.download_button(
        "Download Report",
        data=content,
        file_name="researchassistance_report.md",
        mime="text/markdown",
        disabled=not content)