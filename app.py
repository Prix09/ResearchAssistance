import streamlit as st
from storage.database import initialize_database
from frontend.authentication import (render_authentication, render_account_controls)
from frontend.sidebar import render_sidebar
from frontend.ui import render_ui

st.set_page_config(
    page_title="ResearchAssistance",
    page_icon="🔎",
    layout="wide")
initialize_database()

if render_authentication():
    render_account_controls()
    user_id = st.session_state["user"]["user_id"]
    conversation = render_sidebar(user_id)
    render_ui(conversation)