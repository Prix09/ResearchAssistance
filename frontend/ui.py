
import json

import streamlit as st
from langgraph.types import Command

from config import GROQ_API_KEY, TAVILY_API_KEY

from frontend.input_handler import prepare_research_input
from graph.workflow import build_workflow
from monitoring.langsmith_tracing import get_trace_config
from generation.export import export_pdf

from storage.history_manager import (
    save_message,
    get_conversation_messages,
    save_research
)

from storage.conversation_manager import rename_conversation


@st.cache_resource
def get_workflow():
    return build_workflow()


def get_graph_config(thread_id):
    config = get_trace_config()

    config["configurable"] = {
        "thread_id": thread_id
    }

    return config


def display_confidence(confidence):
    if not isinstance(confidence, dict) or not confidence:
        return

    score = confidence.get(
        "overall_score",
        confidence.get("confidence_score")
    )

    label = confidence.get(
        "overall_label",
        confidence.get("confidence_label", "Not available")
    )

    st.subheader("Overall Research Confidence")

    if score is not None:
        st.metric(
            "Heuristic confidence score",
            f"{float(score):.1f}/100",
            label
        )

    factors = confidence.get("factors", {})

    if factors:
        rows = [
            {
                "Factor": name.replace("_", " ").title(),
                "Score": value
            }
            for name, value in factors.items()
        ]

        st.dataframe(
            rows,
            hide_index=True,
            use_container_width=True
        )

    st.caption(
        "Confidence values are heuristic scores based on evidence "
        "verification and source-quality signals. They are not "
        "statistically calibrated probabilities."
    )


def display_report(report):
    st.subheader("Final Research Report")

    st.title(
        report.get("title", "Research Report")
    )

    st.markdown("### Executive Summary")

    st.write(
        report.get(
            "executive_summary",
            "No executive summary available."
        )
    )

    sections = [
        ("Research Findings", "findings"),
        ("Different Perspectives", "perspectives"),
        ("Limitations", "limitations")
    ]

    for heading, key in sections:
        st.markdown(f"### {heading}")

        values = report.get(key, [])

        if values:
            for value in values:
                st.markdown(f"- {value}")
        else:
            st.info(f"No {heading.lower()} available.")


def display_fallback_notice(report):
    st.warning(
        "The LLM report-generation step did not produce a complete "
        "structured report. A fallback report was created using "
        "the verified claims."
    )

    failure_reason = report.get("_generation_message")

    if not failure_reason:
        limitations = report.get("limitations", [])

        if isinstance(limitations, str):
            limitations = [limitations]

        for item in limitations:
            if not isinstance(item, str):
                continue

            marker = "Report-generation issue:"

            if marker in item:
                failure_reason = item.split(marker, 1)[1].strip()
                break

    with st.expander("Why was the fallback report generated?"):
        if failure_reason:
            st.write(failure_reason)
        else:
            st.write(
                "The report generator did not return a complete "
                "structured response. The exact error was not "
                "included in the saved report."
            )


def display_research_result(result, download_key="current"):
    st.subheader("Research Results")

    if result.get("status") == "failed":
        st.error("Research could not be completed.")

        for error in result.get("errors", []):
            st.write(error)

        return

    if result.get("status") == "rejected":
        st.warning("The research plan was rejected.")
        return

    report = result.get("report")
    bibliography = result.get("bibliography", [])
    verified_claims = result.get("verified_claims", [])
    contradictions = result.get("contradictions", {})
    sources = result.get("ranked_sources", [])
    confidence = result.get("confidence", {})

    if not report:
        st.warning("No final report is available.")
        return

    if not isinstance(report, dict):
        st.error("The report is not in the expected format.")
        st.write(report)
        return

    if report.get("_generation_status") == "fallback":
        display_fallback_notice(report)

    elif report.get("_generation_status") == "llm":
        st.success(
            "The report was generated and validated by the LLM."
        )

    display_report(report)
    display_confidence(confidence)

    st.markdown("### Verified Claims")

    if verified_claims:
        for index, item in enumerate(verified_claims, start=1):
            with st.expander(
                f"Claim {index}: {item.get('status', 'Not available')}"
            ):
                st.write(
                    f"**Claim:** {item.get('claim', '')}"
                )

                st.write(
                    f"**Confidence:** "
                    f"{item.get('confidence_score', 'N/A')} "
                    f"({item.get('confidence_label', 'N/A')})"
                )

                st.write(
                    f"**Supporting sources:** "
                    f"{', '.join(item.get('supporting_sources', [])) or 'None'}"
                )

                st.write(
                    f"**Contradicting sources:** "
                    f"{', '.join(item.get('contradicting_sources', [])) or 'None'}"
                )

                st.write(
                    f"**Explanation:** {item.get('explanation', '')}"
                )

    else:
        st.info("No verified claims are available.")

    if contradictions:
        with st.expander("View Contradiction Analysis"):
            st.write(
                contradictions.get(
                    "summary",
                    "No contradiction summary available."
                )
            )

            items = contradictions.get("contradictions", [])

            if items:
                for item in items:
                    st.write(
                        f"**Claim 1:** {item.get('claim_1', '')}"
                    )

                    st.write(
                        f"**Claim 2:** {item.get('claim_2', '')}"
                    )

                    st.write(
                        f"**Explanation:** {item.get('explanation', '')}"
                    )

                    st.write(
                        f"**Severity:** {item.get('severity', 'Not available')}"
                    )

                    st.divider()

            else:
                st.write("No contradictions were identified.")

    if bibliography:
        with st.expander("View Bibliography"):
            for item in bibliography:
                title = item.get("title", "Untitled Source")
                url = item.get("url", "")
                source_id = item.get("source_id", "")

                if url:
                    st.markdown(
                        f"{item.get('number', '')}. "
                        f"[{title}]({url}) `{source_id}`"
                    )
                else:
                    st.write(
                        f"{item.get('number', '')}. "
                        f"{title} ({source_id})"
                    )

    if sources:
        with st.expander("View Research Sources"):
            for source in sources:
                st.write(
                    f"**{source.get('source_id', '')} — "
                    f"{source.get('title', '')}**"
                )

                if source.get("url"):
                    st.markdown(
                        f"[Open source]({source['url']})"
                    )

                if source.get("pages"):
                    st.caption(
                        "Relevant pages: "
                        + ", ".join(
                            str(page)
                            for page in source["pages"]
                        )
                    )

                st.write(
                    source.get("content", "")
                )

                st.divider()

    try:
        pdf_path = export_pdf(
            report=report,
            bibliography=bibliography,
            verified_claims=verified_claims,
            contradictions=contradictions,
            sources=sources,
            confidence=confidence
        )

        pdf_bytes = pdf_path.read_bytes()

        st.download_button(
            label="Download Research Report (PDF)",
            data=pdf_bytes,
            file_name="research_report.pdf",
            mime="application/pdf",
            type="primary",
            key=f"download_research_report_pdf_{download_key}"
        )

        st.caption(
            "The PDF contains the report, verified claims, "
            "contradiction analysis, bibliography and confidence information."
        )

    except Exception as error:
        st.error(f"PDF generation failed: {error}")


def _serialize_message(message_type, **payload):
    return json.dumps(
        {
            "message_type": message_type,
            **payload
        },
        ensure_ascii=False,
        default=str
    )


def _render_plan(plan):
    if not plan:
        st.info("No research plan is available.")
        return

    if isinstance(plan, str):
        plan = [plan]

    for index, item in enumerate(plan, start=1):
        if isinstance(item, dict):
            item = item.get(
                "description",
                item.get("question", str(item))
            )

        st.markdown(f"**{index}.** {item}")


def _render_saved_messages(conversation_id, user_id):
    messages = get_conversation_messages(
        conversation_id,
        user_id
    )

    for message in messages:
        role = message["role"]

        if role not in ("user", "assistant"):
            continue

        with st.chat_message(role):
            content = message["content"]

            try:
                payload = json.loads(content)
            except (json.JSONDecodeError, TypeError):
                payload = None

            if isinstance(payload, dict):
                message_type = payload.get("message_type")

                if message_type == "research_question":
                    st.markdown(payload.get("query", ""))

                    uploaded_files = payload.get(
                        "uploaded_files",
                        []
                    )

                    if uploaded_files:
                        st.caption(
                            "📎 Uploaded documents: "
                            + " · ".join(uploaded_files)
                        )

                elif message_type == "research_plan":
                    st.markdown("**Research Plan**")
                    _render_plan(payload.get("plan", []))

                elif message_type == "research_result":
                    result = payload.get("result", {})

                    if isinstance(result, dict):
                        display_research_result(
                            result,
                            download_key=message["message_id"]
                        )
                    else:
                        st.write(result)

                else:
                    st.markdown(content)

            else:
                st.markdown(content)


def _save_completed_research(
    result,
    conversation,
    user_id,
    query,
    research_mode,
    research_id
):
    serialized_result = json.dumps(
        result,
        ensure_ascii=False,
        default=str
    )

    safe_result = json.loads(serialized_result)

    save_message(
        conversation["conversation_id"],
        user_id,
        "assistant",
        _serialize_message(
            "research_result",
            result=safe_result
        )
    )

    save_research(
        research_id=research_id,
        user_id=user_id,
        query=query,
        research_mode=research_mode,
        report=safe_result,
        conversation_id=conversation["conversation_id"]
    )


def _clear_research_state():
    keys = (
        "research_thread_id",
        "research_result",
        "research_plan",
        "research_pending",
        "research_report",
        "research_query",
        "research_mode",
        "research_id"
    )

    for key in keys:
        st.session_state.pop(key, None)


def _handle_research_error(error, action):
    error_text = str(error)

    if "429" in error_text or "rate_limit_exceeded" in error_text:
        st.warning(
            "The research could not continue because the Groq API "
            "rate or token limit has been reached. Your research plan "
            "is still saved. Wait for the quota to reset, then try "
            "Approve and Continue again."
        )
    else:
        st.error(
            f"Unable to {action}: {error_text}"
        )


def render_ui(conversation):
    user_id = st.session_state["user"]["user_id"]
    conversation_id = conversation["conversation_id"]
    thread_id = conversation["thread_id"]

    if (
        st.session_state.get("research_thread_id")
        and st.session_state["research_thread_id"] != thread_id
    ):
        _clear_research_state()

    st.title("ResearchAssistance")

    st.caption(
        "Intelligent Multi-Source Research Assistant"
    )

    st.subheader("Research Workspace")

    _render_saved_messages(
        conversation_id,
        user_id
    )

    input_version_key = (
        f"research_input_version_{conversation_id}"
    )

    if input_version_key not in st.session_state:
        st.session_state[input_version_key] = 0

    input_version = st.session_state[input_version_key]

    query_input_key = (
        f"research_query_input_{conversation_id}_{input_version}"
    )

    research_mode = st.selectbox(
        "Select research mode",
        ["Web", "Documents", "Hybrid"],
        key=f"research_mode_input_{conversation_id}"
    )

    keywords = st.text_input(
        "Optional research keywords",
        placeholder="Enter keywords separated by commas",
        key=f"research_keywords_input_{conversation_id}"
    )

    query = st.text_area(
        "Enter your research question",
        placeholder="What would you like to research?",
        key=query_input_key
    )

    uploaded_files = []

    if research_mode in ["Documents", "Hybrid"]:
        uploaded_files = st.file_uploader(
            "Upload PDF or DOCX documents",
            type=["pdf", "docx"],
            accept_multiple_files=True,
            key=f"research_files_{conversation_id}"
        )

    if st.button(
        "Start Research",
        type="primary",
        key=f"start_research_{conversation_id}"
    ):
        try:
            if not query.strip():
                raise ValueError(
                    "Please enter a research question."
                )

            if not GROQ_API_KEY:
                raise ValueError(
                    "Please configure GROQ_API_KEY in your .env file."
                )

            if (
                research_mode in ["Web", "Hybrid"]
                and not TAVILY_API_KEY
            ):
                raise ValueError(
                    "Please configure TAVILY_API_KEY in your .env file."
                )

            if (
                research_mode in ["Documents", "Hybrid"]
                and not uploaded_files
            ):
                raise ValueError(
                    "Please upload at least one document."
                )

            research_input = prepare_research_input(
                query,
                research_mode,
                keywords,
                uploaded_files
            )

            research_id = research_input["research_id"]

            uploaded_file_names = [
                getattr(file, "name", "Uploaded document")
                for file in (uploaded_files or [])
            ]

            save_message(
                conversation_id,
                user_id,
                "user",
                _serialize_message(
                    "research_question",
                    query=query.strip(),
                    uploaded_files=uploaded_file_names,
                    research_mode=research_mode
                )
            )

            if conversation.get("title", "").strip().lower() == "new chat":
                title = query.strip().replace("\n", " ")[:55]

                if len(query.strip()) > 55:
                    title += "..."

                rename_conversation(
                    conversation_id,
                    user_id,
                    title
                )

            graph_input = {
                "user_id": user_id,
                "research_id": research_id,
                "thread_id": thread_id,
                "query": research_input["query"],
                "research_mode": research_input["research_mode"],
                "keywords": research_input["keywords"],
                "document_ids": research_input["document_ids"],
                "plan_approved": False
            }

            workflow = get_workflow()
            config = get_graph_config(thread_id)

            with st.spinner("Generating your research plan..."):
                result = workflow.invoke(
                    graph_input,
                    config=config
                )

            st.session_state["research_thread_id"] = thread_id
            st.session_state["research_result"] = result
            st.session_state["research_query"] = query.strip()
            st.session_state["research_mode"] = research_mode
            st.session_state["research_id"] = research_id

            if result.get("__interrupt__"):
                interrupt_data = result["__interrupt__"][0].value

                plan = interrupt_data.get(
                    "plan",
                    result.get("research_plan", [])
                )

                st.session_state["research_plan"] = plan
                st.session_state["research_pending"] = True

                st.session_state.pop(
                    "research_report",
                    None
                )

                save_message(
                    conversation_id,
                    user_id,
                    "assistant",
                    _serialize_message(
                        "research_plan",
                        plan=plan
                    )
                )

            else:
                st.session_state["research_pending"] = False
                st.session_state["research_report"] = result

                _save_completed_research(
                    result,
                    conversation,
                    user_id,
                    query.strip(),
                    research_mode,
                    research_id
                )

            st.session_state[input_version_key] += 1

            st.rerun()

        except ValueError as error:
            st.error(str(error))

        except Exception as error:
            _handle_research_error(
                error,
                "start research"
            )

    if (
        st.session_state.get("research_pending")
        and st.session_state.get("research_thread_id") == thread_id
    ):
        st.divider()

        st.info(
            "Your research plan is displayed above. "
            "Approve it to begin evidence collection."
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "Approve and Continue",
                type="primary",
                key=f"approve_research_{conversation_id}"
            ):
                try:
                    workflow = get_workflow()
                    config = get_graph_config(thread_id)

                    with st.spinner("Research is in progress..."):
                        result = workflow.invoke(
                            Command(resume=True),
                            config=config
                        )

                    st.session_state["research_pending"] = False
                    st.session_state["research_report"] = result
                    st.session_state["research_result"] = result

                    _save_completed_research(
                        result,
                        conversation,
                        user_id,
                        st.session_state.get("research_query", ""),
                        st.session_state.get("research_mode", research_mode),
                        st.session_state.get("research_id", "")
                    )

                    st.rerun()

                except Exception as error:
                    _handle_research_error(
                        error,
                        "continue research"
                    )

        with col2:
            if st.button(
                "Reject Plan",
                key=f"reject_research_{conversation_id}"
            ):
                try:
                    workflow = get_workflow()
                    config = get_graph_config(thread_id)

                    result = workflow.invoke(
                        Command(resume=False),
                        config=config
                    )

                    st.session_state["research_pending"] = False
                    st.session_state["research_report"] = result
                    st.session_state["research_result"] = result

                    _save_completed_research(
                        result,
                        conversation,
                        user_id,
                        st.session_state.get("research_query", ""),
                        st.session_state.get("research_mode", research_mode),
                        st.session_state.get("research_id", "")
                    )

                    st.rerun()

                except Exception as error:
                    _handle_research_error(
                        error,
                        "reject research plan"
                    )
