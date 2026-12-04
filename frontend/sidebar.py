
import streamlit as st
from datetime import datetime

from storage.conversation_manager import (
    create_conversation,
    get_user_conversations,
    rename_conversation,
    delete_conversation
)


RESEARCH_SESSION_KEYS = [
    "research_thread_id",
    "research_result",
    "research_plan",
    "research_pending",
    "research_report"
]


def clear_research_state():
    for key in RESEARCH_SESSION_KEYS:
        st.session_state.pop(key, None)


def get_display_title(conversation):
    title = conversation.get("title", "").strip()

    if title and title.lower() != "new chat":
        return title

    created_at = conversation.get("created_at", "")

    try:
        timestamp = datetime.fromisoformat(created_at)
        return f"Untitled chat · {timestamp.strftime('%b %d, %I:%M %p')}"
    except (ValueError, TypeError):
        return "Untitled chat"


def render_sidebar(user_id):
    conversations = get_user_conversations(user_id)

    active_id = st.session_state.get(
        "active_conversation_id"
    )

    with st.sidebar:
        st.divider()

        st.subheader("Chat History")

        if st.button(
            "＋ New Chat",
            key="create_new_chat",
            use_container_width=True,
            type="primary"
        ):
            conversation = create_conversation(user_id)

            st.session_state["active_conversation_id"] = (
                conversation["conversation_id"]
            )

            clear_research_state()
            st.rerun()

        st.divider()

        if not conversations:
            st.caption("Your conversations will appear here.")

        for conversation in conversations:
            conversation_id = conversation["conversation_id"]
            is_active = conversation_id == active_id

            title = get_display_title(conversation)

            button_label = (
                f"●  {title}"
                if is_active
                else title
            )

            if st.button(
                button_label,
                key=f"select_{conversation_id}",
                use_container_width=True,
                type="secondary"
            ):
                st.session_state["active_conversation_id"] = (
                    conversation_id
                )

                clear_research_state()
                st.rerun()

            with st.expander(
                "Manage chat",
                expanded=False
            ):
                with st.form(
                    f"rename_form_{conversation_id}"
                ):
                    new_title = st.text_input(
                        "Chat name",
                        value=conversation["title"],
                        key=f"title_{conversation_id}"
                    )

                    rename_submitted = st.form_submit_button(
                        "Save name",
                        use_container_width=True
                    )

                if rename_submitted:
                    try:
                        renamed = rename_conversation(
                            conversation_id,
                            user_id,
                            new_title
                        )

                        if renamed:
                            st.success("Chat renamed successfully.")
                            st.rerun()
                        else:
                            st.error("Unable to rename this chat.")

                    except ValueError as error:
                        st.error(str(error))

                if st.button(
                    "Delete chat",
                    key=f"delete_{conversation_id}",
                    use_container_width=True
                ):
                    deleted = delete_conversation(
                        conversation_id,
                        user_id
                    )

                    if deleted:
                        if conversation_id == active_id:
                            st.session_state.pop(
                                "active_conversation_id",
                                None
                            )

                            clear_research_state()

                        st.rerun()
                    else:
                        st.error("Unable to delete this chat.")

        if not conversations:
            conversation = create_conversation(user_id)

            st.session_state["active_conversation_id"] = (
                conversation["conversation_id"]
            )

            st.rerun()

        active_conversation = next(
            (
                item for item in conversations
                if item["conversation_id"] == active_id
            ),
            None
        )

        if active_conversation is None:
            active_conversation = conversations[0]

            st.session_state["active_conversation_id"] = (
                active_conversation["conversation_id"]
            )

    return active_conversation
