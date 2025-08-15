import streamlit as st
import f1_chat_assistant
import show_news

st.set_page_config(page_title="My Multi-page App", layout="wide")

# Initialize session state for navigation
if "page" not in st.session_state:
    st.session_state.page = "Home"

st.sidebar.title("Navigation")

# Sidebar buttons
if st.sidebar.button("🏠 Home"):
    st.session_state.page = "Home"
if st.sidebar.button("💬 Chat Assistant"):
    st.session_state.page = "Chat Assistant"
if st.sidebar.button("📰 News"):
    st.session_state.page = "News"

# Page rendering
if st.session_state.page == "Home":
    st.title("🏠 Welcome to Home Page")
    st.write("Click a button in the sidebar to go to another page.")
elif st.session_state.page == "Chat Assistant":
    f1_chat_assistant.show_page()
elif st.session_state.page == "News":
    show_news.show_page()