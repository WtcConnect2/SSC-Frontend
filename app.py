import streamlit as st
import requests
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
API_URL = os.getenv("API_URL", "http://localhost:8000")

# Page configuration
st.set_page_config(
    page_title="Teacher AI",
    page_icon=None,
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Claude.ai-inspired minimalist CSS
st.markdown("""
<style>
    /* Font Import - Inter for that clean look */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Hide Streamlit Branding */
    #MainMenu, footer, header {visibility: hidden;}
    
    /* Global Background */
    .stApp {
        background-color: #ffffff;
    }

    /* Chat Container Width - Claude uses a centered, readable column */
    .block-container {
        max-width: 800px !important;
        padding-top: 2rem !important;
        padding-bottom: 4rem !important;
    }

    /* Message Styling */
    .stChatMessage {
        background-color: transparent !important;
        border: none !important;
    }

    /* User Message Bubble - Beige/Warmer Tone */
    div[data-testid="stChatMessageContent"] {
        background-color: transparent !important;
        border: 1px solid transparent;
        box-shadow: none !important;
    }

    /* Avatar Styling - Minimalist circles */
    .stChatMessage .stAvatar {
        background-color: #da7756 !important;  /* User Accent */
        color: white !important;
    }
    
    /* Specific overrides for Assistant Avatar */
    div[data-testid="stChatMessage"]:nth-child(even) .stAvatar {
         background-color: #7c3aed !important; /* AI Accent */
    }

    /* Input Field - Clean & Minimal */
    .stChatInputContainer {
        padding-bottom: 1rem;
    }
    
    .stChatInputContainer textarea {
        background-color: #f7f7f8; /* Light gray background */
        border: 1px solid #e5e5e5;
        border-radius: 8px;
        color: #333;
    }
    
    .stChatInputContainer textarea:focus {
        border-color: #d1d5db;
        box-shadow: none;
    }

    /* Welcome Header */
    .welcome-header {
        font-family: 'Inter', serif;
        font-weight: 500;
        font-size: 2rem;
        color: #1a1a1a;
        text-align: center;
        margin-top: 4rem;
        margin-bottom: 0.5rem;
    }

    .welcome-sub {
        font-size: 1rem;
        color: #6b7280;
        text-align: center;
        margin-bottom: 3rem;
    }

    /* Buttons */
    .stButton > button {
        background-color: #f3f4f6;
        color: #1f2937;
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 500;
        width: 100%;
    }
    
    .stButton > button:hover {
        background-color: #e5e7eb;
        border-color: #d1d5db;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #fcfcfc;
        border-right: 1px solid #f0f0f0;
    }
</style>
""", unsafe_allow_html=True)


def call_api(endpoint: str, method: str = "GET", data: dict = None):
    """Make API call to backend"""
    try:
        url = f"{API_URL}{endpoint}"
        if method == "GET":
            response = requests.get(url, timeout=30)
        else:
            response = requests.post(url, json=data, timeout=60)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def stream_api(endpoint: str, data: dict):
    """Stream response from API"""
    try:
        url = f"{API_URL}{endpoint}"
        with requests.post(url, json=data, stream=True, timeout=120) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        content = line[6:]
                        if content == '[DONE]':
                            break
                        try:
                            import json
                            chunk = json.loads(content)
                            yield chunk.get('content', '')
                        except:
                            pass
    except Exception as e:
        yield f"Error: {str(e)}"


# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []


def main():
    # Sidebar - Minimal settings, no emojis
    with st.sidebar:
        st.markdown("### Settings")
        if st.button("New Chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
        
        st.markdown("---")
        st.markdown("**System Status**")
        
        health = call_api("/health")
        if "error" in health:
            st.markdown("Offline", help="Cannot connect to backend")
        else:
            vectors = health.get("collection_info", {}).get("vectors_count", 0)
            st.markdown("Online")
            st.caption(f"{vectors:,} documents indexed")

    # Welcome Screen
    if not st.session_state.messages:
        st.markdown('<div class="welcome-header">Teacher AI</div>', unsafe_allow_html=True)
        st.markdown('<div class="welcome-sub">Ask anything about your SSC curriculum.</div>', unsafe_allow_html=True)
        
        # Suggested prompts
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Explain Newton's laws", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "Explain Newton's laws"})
                st.rerun()
        with col2:
            if st.button("Pythagoras theorem", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "What is Pythagoras theorem?"})
                st.rerun()

    # Chat History
    for message in st.session_state.messages:
        role = message["role"]
        # Use simple avatars or none for a text-first feel
        with st.chat_message(role):
            st.markdown(message["content"])

    # Input
    if prompt := st.chat_input("Message Teacher AI..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            chat_container = st.empty()
            full_response = ""
            
            # Prepare context
            chat_history = [
                {"role": m["role"], "content": m["content"]}
                for m in st.session_state.messages[:-1]
            ]

            # Stream response
            try:
                for chunk in stream_api("/chat/stream", {
                    "question": prompt,
                    "chat_history": chat_history
                }):
                    full_response += chunk
                    chat_container.markdown(full_response + "▌")
                
                chat_container.markdown(full_response)
                st.session_state.messages.append({"role": "assistant", "content": full_response})
                
            except Exception as e:
                error_msg = "Sorry, I encountered an issue connecting to the server."
                chat_container.markdown(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

if __name__ == "__main__":
    main()
