from agents import main_agent
from swarm import Swarm
from openai import OpenAI
import streamlit as st

if __name__ == "__main__":
    api_key = st.secrets["OPENAI_API_KEY"]
    
    swarm_client = Swarm(OpenAI(api_key=api_key))
    agent = main_agent

    st.title("Google Calendar AI Agent")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Enter your prompt here"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🧑‍💻"):
            st.markdown(prompt)

        with st.chat_message("ai", avatar="🤖"):
        # Chỉ lấy 6 tin nhắn gần nhất để tiết kiệm token
            recent_messages = st.session_state.messages[-6:] 
        
            response = swarm_client.run(
            agent=agent,
            debug=True,
            messages=recent_messages # Gửi bản rút gọn thay vì gửi hết
        )
            st.markdown(response.messages[-1]["content"])
        st.session_state.messages.append({"role": "assistant", "content": response.messages[-1]["content"]})