import streamlit as st
import base64
import uuid
import requests
import pickle
from langchain_core.messages import HumanMessage, AIMessage
from config.streamlit_app_config import f1_2025_schedule
from config.streamlit_app_config import f1_drivers_2025

def show_page():


    @st.dialog("Instructions")
    def pop_up_window():
        st.write(f"You can use the select boxes to analyse data or put a query in the text box, if using the text box \
                 make sure to mention the race, driver name or number, year and session otherwise you won't get proper \
                 results. Thank You!!")


    API_URL = "http://localhost:8000/chat"  # Update with your FastAPI URL

    # def get_base64_of_image(image_path):
    #     with open(image_path, "rb") as img_file:
    #         return base64.b64encode(img_file.read()).decode()

    # img_base64 = get_base64_of_image("f1_background.jpg")

    st.set_page_config(
        page_title="✈️ Your Personal F1 Assistant", 
        page_icon=":car:", 
        layout="wide"
    )


    st.title("🏎️ Your Personal F1 Assistant")
    st.markdown("Everything you need to know about Formula 1, all in one place!")

    if 'row_idx' not in st.session_state:
        st.session_state.row_idx = 1

    if 'thread_id' not in st.session_state:
        st.session_state.thread_id = str(uuid.uuid4())

    if 'ui_messages' not in st.session_state:
        st.session_state.ui_messages = []

    if 'current_idx' not in st.session_state:
        st.session_state.current_idx = 0


    with st.container():
        col1, col2 = st.columns([8, 1])  # right column smaller
        with col2:
            if st.button("Add data point"):
                st.session_state.row_idx += 1

    
    for i in range(st.session_state.row_idx):
        col1, col2, col3, col4 = st.columns([1,1,1,1])
        with col1:
            st.selectbox("Season", [i for i in range(2000,2025)], key = f"season_{i}")

        with col2:
            st.selectbox("Race", [country for country in list(f1_2025_schedule.keys())],key = f"race_{i}")

        with col3:
            if st.session_state[f"race_{i}"]:
                st.selectbox("Session", f1_2025_schedule[st.session_state[f"race_{i}"]]['sessions'], key =f"session_{i}")

        with col4:
            st.multiselect("Drivers", f1_drivers_2025, key = f"drivers_{i}")


    def stream_graph(payload):
        response = requests.post(API_URL, json=payload, stream=True)
        buffer = b""
        for chunk in response.iter_content(chunk_size=None):
            buffer += chunk
            try:
                step = pickle.loads(buffer)
                buffer = b""
                yield step
            except (pickle.UnpicklingError, EOFError):
                continue


    for message in st.session_state.ui_messages:
        if message['role'] == 'user':
            st.chat_message("user").write(message['content'])
        else:
            st.chat_message("assistant").write(message['content'])


    user_input = st.chat_input("Type your message...")
    if user_input:
        st.chat_message("user").write(user_input)
        st.session_state.current_idx += 1
        st.session_state.ui_messages.append({"role": "user", "content": user_input})
        payload = {
            "thread_id": st.session_state.thread_id,
            "user_input": user_input
        }

        with st.spinner("Processing..."):
            for step in stream_graph(payload):
                key = list(step.keys())[0]
                messages = step[key].get("messages", [])
                messages = messages[st.session_state.current_idx:] if st.session_state.current_idx < len(messages) else messages
                for msg in messages:
                    if msg.type == "ai":
                        if msg.content and msg.content.strip()!="":
                            st.chat_message("assistant").markdown(msg.content)
                            st.session_state.ui_messages.append({"role": "assistant", "content": msg.content})
                            st.session_state.current_idx += 1


    # pop_up_window()