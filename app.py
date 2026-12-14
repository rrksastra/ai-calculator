
import asyncio
import os
import shutil
import streamlit as st

from dotenv import load_dotenv
from google import genai
from google.genai import types

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# =====================================================
# 1. CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="SRC AI | Smart Calculator",
    page_icon="🧮",
    layout="wide",
    initial_sidebar_state="expanded"
)

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    try:
        API_KEY = st.secrets["GEMINI_API_KEY"]
    except Exception:
        API_KEY = None

if not API_KEY:
    st.error("Gemini API key is missing. Configure Streamlit Secrets.")
    st.stop()

    
MODEL_NAME = "gemini-3.5-flash-lite"

# =====================================================
# 2. PROFESSIONAL CSS
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #f4f7fb;
}

[data-testid="stSidebar"] {
    background: #10243b;
}

[data-testid="stSidebar"] * {
    color: white !important;
}

.main-title {
    font-size: 34px;
    font-weight: 800;
    color: #10243b;
    margin-bottom: 2px;
}

.subtitle {
    color: #64748b;
    font-size: 15px;
    margin-bottom: 25px;
}

.hero {
    background: linear-gradient(120deg, #10243b, #24527a);
    padding: 30px;
    border-radius: 18px;
    color: white;
    margin-bottom: 25px;
}

.hero h2 {
    color: white;
    margin: 0;
    font-size: 27px;
}

.hero p {
    color: #dbeafe;
    margin-bottom: 0;
}

.tool-card {
    background: white;
    padding: 18px;
    border-radius: 13px;
    border: 1px solid #e2e8f0;
    text-align: center;
    min-height: 95px;
}

.tool-card h4 {
    color: #10243b;
    margin: 5px 0;
}

.tool-card p {
    color: #64748b;
    font-size: 13px;
    margin: 0;
}

div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
}

.stChatMessage {
    border-radius: 14px;
}

.footer {
    text-align: center;
    color: #94a3b8;
    font-size: 12px;
    padding: 25px 0;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. MCP + GEMINI FUNCTION
# =====================================================

async def ask_src_ai(question, conversation_context=""):

    uv_path = shutil.which("uv")

    if not uv_path:
        raise RuntimeError(
            "UV not found. Run: python -m pip install uv"
        )

    server_params = StdioServerParameters(
        command=uv_path,
        args=[
            "run",
            "--with",
            "mcp==2.3.0",
            "mcp",
            "run",
            "server.py"
        ],
        env=os.environ.copy()
    )

    gemini = genai.Client(api_key=API_KEY)

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            result = await session.list_tools()

            tool_names = [
                tool.name for tool in result.tools
            ]

            if not tool_names:
                raise RuntimeError("No MCP tools found.")

            chat = gemini.aio.chats.create(
                model=MODEL_NAME,
                config=types.GenerateContentConfig(
                    temperature=0,
                    tools=[session],
                    system_instruction=(
                        "You are SRC AI, a mathematical assistant. "
                        "Use the available MCP calculator tools for "
                        "arithmetic calculations. Never invent a "
                        "calculation result. Explain the answer clearly."
                    )
                )
            )

            prompt = question

            if conversation_context:
                prompt = (
                    "Previous conversation for context:\n"
                    + conversation_context
                    + "\n\nCurrent question: "
                    + question
                )

            response = await chat.send_message(prompt)

            return (
                response.text or "No text response received.",
                tool_names
            )


# =====================================================
# 4. VOICE TRANSCRIPTION
# =====================================================

def transcribe_audio(audio_file):

    gemini = genai.Client(api_key=API_KEY)

    audio_part = types.Part.from_bytes(
        data=audio_file.getvalue(),
        mime_type=audio_file.type or "audio/wav"
    )

    response = gemini.models.generate_content(
        model=MODEL_NAME,
        contents=[
            "Transcribe the spoken words accurately. "
            "Return only the transcribed text.",
            audio_part
        ]
    )

    return (response.text or "").strip()


# =====================================================
# 5. SESSION STATE
# =====================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_question" not in st.session_state:
    st.session_state.pending_question = ""


# =====================================================
# 6. SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown("# 🎓 SRC AI")
    st.markdown("### Smart Calculator Assistant")

    st.divider()

    st.markdown("### 🧠 AI TECHNOLOGY")

    st.markdown("""
    - Google Gemini
    - Model Context Protocol
    - Python
    - Streamlit
    """)

    st.divider()

    st.markdown("### 🛠️ AVAILABLE MCP TOOLS")

    st.markdown("""
    - ➕ Addition
    - ➖ Subtraction
    - ✖️ Multiplication
    - ➗ Division
    """)

    st.divider()

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_question = ""
        st.rerun()

    st.caption("SRC AI | FDP Demonstration")


# =====================================================
# 7. MAIN HEADER
# =====================================================

st.markdown(
    '<div class="main-title">SRC AI Calculator</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Intelligent mathematical assistant powered by Gemini + MCP'
    '</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="hero">
    <h2>👋 Hello! How can I help you?</h2>
    <p>Ask mathematical questions naturally using text or voice.
    SRC AI will use MCP tools to perform calculations.</p>
</div>
""", unsafe_allow_html=True)


# =====================================================
# 8. MCP TOOL CARDS
# =====================================================

cols = st.columns(4)

tool_data = [
    ("➕", "Addition", "Add two numbers"),
    ("➖", "Subtraction", "Subtract numbers"),
    ("✖️", "Multiplication", "Multiply numbers"),
    ("➗", "Division", "Divide numbers")
]

for col, item in zip(cols, tool_data):

    with col:
        st.markdown(f"""
        <div class="tool-card">
            <div style="font-size:28px">{item[0]}</div>
            <h4>{item[1]}</h4>
            <p>{item[2]}</p>
        </div>
        """, unsafe_allow_html=True)


st.write("")


# =====================================================
# 9. CHAT HISTORY
# =====================================================

st.markdown("### 💬 Conversation")

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message.get("tools"):
            st.caption(
                "MCP tools available: "
                + ", ".join(message["tools"])
            )


# =====================================================
# 10. PROCESS QUESTION
# =====================================================

def process_question(question):

    question = question.strip()

    if not question:
        return

    # Show user question
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    # Keep previous conversation as context
    previous = st.session_state.messages[:-1]

    context = "\n".join(
        f'{m["role"]}: {m["content"]}'
        for m in previous[-10:]
    )

    with st.chat_message("assistant"):

        with st.spinner(
            "SRC AI is connecting to Gemini and MCP..."
        ):

            try:

                answer, tools = asyncio.run(
                    ask_src_ai(question, context)
                )

                st.markdown(answer)

                st.caption(
                    "MCP tools available: " + ", ".join(tools)
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "tools": tools
                })

            except Exception as error:

                error_message = str(error)

                st.error(
                    "Unable to process your question."
                )

                st.warning(error_message)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": "Error: " + error_message
                })


# =====================================================
# 11. TEXT INPUT
# =====================================================

question = st.chat_input(
    "Ask SRC AI... e.g. Add 125 and 375"
)

if question:
    process_question(question)


# =====================================================
# 12. VOICE INPUT
# =====================================================

st.divider()

st.markdown("### 🎤 Voice Assistant")

st.write("Record your mathematical question below.")

audio_file = st.audio_input(
    "Record your question"
)

if audio_file:

    if st.button("🚀 Process Voice Question"):

        with st.spinner("Converting speech to text..."):

            try:

                spoken_question = transcribe_audio(audio_file)

                if spoken_question:

                    st.success(
                        "Recognized: " + spoken_question
                    )

                    process_question(spoken_question)

                else:
                    st.warning("No speech detected.")

            except Exception as error:

                st.error(
                    "Voice processing failed: " + str(error)
                )


# =====================================================
# 13. FOOTER
# =====================================================

st.markdown("""
<div class="footer">
    SRC AI | Powered by Google Gemini + Model Context Protocol
    <br>
    Smart Learning • Intelligent Computing • Innovation
</div>
""", unsafe_allow_html=True)
