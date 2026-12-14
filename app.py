
import asyncio
import os
import shutil
import traceback
import streamlit as st

from dotenv import load_dotenv
from google import genai
from google.genai import types

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# =====================================================
# 1. PAGE CONFIGURATION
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
    API_KEY = st.secrets.get("GEMINI_API_KEY", "")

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
}

.subtitle {
    color: #64748b;
    font-size: 15px;
    margin-bottom: 25px;
}

.hero {
    background: linear-gradient(120deg,#10243b,#24527a);
    padding: 30px;
    border-radius: 18px;
    color: white;
    margin-bottom: 25px;
}

.hero h2 {
    color: white;
}

.hero p {
    color: #dbeafe;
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
}

.tool-card p {
    color: #64748b;
    font-size: 13px;
}

.footer {
    text-align: center;
    color: #94a3b8;
    font-size: 12px;
    padding: 25px;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. ERROR DETAILS
# =====================================================

def format_exception(error, level=0):

    lines = [
        f"{type(error).__name__}: {error}"
    ]

    if isinstance(error, BaseExceptionGroup):
        for index, sub_error in enumerate(error.exceptions, 1):
            lines.append(
                f"\nSub-error {index}:\n"
                + format_exception(sub_error, level + 1)
            )

    return "\n".join(lines)


# =====================================================
# 4. MCP + GEMINI
# =====================================================

async def ask_src_ai(question, conversation_context=""):

    uv_path = shutil.which("uv")

    if not uv_path:
        raise RuntimeError(
            "UV executable not found. Check requirements.txt."
        )

    server_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "server.py"
    )

    if not os.path.exists(server_path):
        raise FileNotFoundError(
            f"MCP server file not found: {server_path}"
        )

    server_params = StdioServerParameters(
        command=uv_path,
        args=[
            "run",
            "--with",
            "mcp==2.3.0",
            "mcp",
            "run",
            server_path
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
                raise RuntimeError(
                    "MCP server connected but no tools were found."
                )

            chat = gemini.aio.chats.create(
                model=MODEL_NAME,
                config=types.GenerateContentConfig(
                    temperature=0,
                    tools=[session],
                    system_instruction=(
                        "You are SRC AI, a mathematical assistant. "
                        "Use the available MCP tools for calculations. "
                        "Do not invent calculation results. "
                        "Explain the answer clearly."
                    )
                )
            )

            prompt = question

            if conversation_context:
                prompt = (
                    "Previous conversation:\n"
                    + conversation_context
                    + "\nCurrent question:\n"
                    + question
                )

            response = await chat.send_message(prompt)

            return (
                response.text or "No response received from Gemini.",
                tool_names
            )


# =====================================================
# 5. VOICE TRANSCRIPTION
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
            "Transcribe the spoken mathematical question. "
            "Return only the recognized words.",
            audio_part
        ]
    )

    return (response.text or "").strip()


# =====================================================
# 6. SESSION STATE
# =====================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "voice_question" not in st.session_state:
    st.session_state.voice_question = ""


# =====================================================
# 7. SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown("# 🎓 SRC AI")
    st.markdown("### Smart Calculator")

    st.divider()

    st.markdown("### 🧠 AI TECHNOLOGY")

    st.markdown("""
    - Google Gemini
    - Model Context Protocol
    - Python
    - Streamlit
    """)

    st.divider()

    st.markdown("### 🛠️ MCP TOOLS")

    st.markdown("""
    - ➕ Addition
    - ➖ Subtraction
    - ✖️ Multiplication
    - ➗ Division
    """)

    st.divider()

    if st.button("🗑️ Clear Conversation"):
        st.session_state.messages = []
        st.session_state.voice_question = ""
        st.rerun()

    st.caption("SRC AI | FDP Demonstration")


# =====================================================
# 8. HEADER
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
    <p>Ask mathematical questions using text or voice.
    SRC AI uses MCP tools to perform calculations.</p>
</div>
""", unsafe_allow_html=True)


# =====================================================
# 9. TOOL CARDS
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


# =====================================================
# 10. CHAT HISTORY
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
# 11. PROCESS QUESTION
# =====================================================

def process_question(question):

    question = question.strip()

    if not question:
        return

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    previous = st.session_state.messages[:-1]

    context = "\n".join(
        f'{m["role"]}: {m["content"]}'
        for m in previous[-10:]
    )

    with st.chat_message("assistant"):

        try:

            with st.spinner(
                "SRC AI is connecting to Gemini and MCP..."
            ):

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

            details = format_exception(error)

            st.error("Unable to process your question.")

            st.markdown("**Detailed error information:**")

            st.code(details, language="text")

            st.session_state.messages.append({
                "role": "assistant",
                "content": "Error: " + details
            })


# =====================================================
# 12. TEXT INPUT
# =====================================================

question = st.chat_input(
    "Ask SRC AI... e.g. Add 125 and 375"
)

if question:
    process_question(question)


# =====================================================
# 13. VOICE INPUT
# =====================================================

st.divider()

st.markdown("### 🎤 Voice Assistant")

st.write("Record your mathematical question below.")

audio_file = st.audio_input(
    "Record your question"
)

if audio_file:

    if st.button("🚀 Process Voice Question"):

        try:

            with st.spinner("Converting speech to text..."):

                spoken_question = transcribe_audio(audio_file)

            if spoken_question:

                st.success(
                    "Recognized: " + spoken_question
                )

                process_question(spoken_question)

            else:

                st.warning("No speech detected.")

        except Exception as error:

            st.error("Voice transcription failed.")

            st.code(
                format_exception(error),
                language="text"
            )


# =====================================================
# 14. FOOTER
# =====================================================

st.markdown("""
<div class="footer">
    SRC AI | Powered by Google Gemini + Model Context Protocol
    <br>
    Smart Learning • Intelligent Computing • Innovation
</div>
""", unsafe_allow_html=True)
