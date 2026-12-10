import os
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from utils import run_agent_sync, sanitize_error_message, validate_http_url


def get_secret(key_name: str, default: str = "") -> str:
    """Retrieve a secret safely from st.secrets or environment variables."""
    try:
        if key_name in st.secrets:
            value = st.secrets[key_name]
            if value is not None:
                return str(value).strip()
    except (StreamlitSecretNotFoundError, FileNotFoundError, KeyError):
        pass
    except Exception:
        pass
    return os.environ.get(key_name, default).strip()


def extract_message_text(msg: object) -> str:
    """Extract displayable text from a LangChain/LangGraph message object."""
    content = getattr(msg, "content", msg)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str) and item.strip():
                parts.append(item.strip())
            elif isinstance(item, dict) and item.get("type") == "text":
                text = str(item.get("text", "")).strip()
                if text:
                    parts.append(text)
        return "\n".join(parts).strip()
    return str(content).strip() if content is not None else ""


st.set_page_config(page_title="MCP POC", page_icon="🤖", layout="wide")

st.title("Model Context Protocol(MCP) - Learning Path Generator")

# Initialize session state for progress
st.session_state.setdefault("current_step", "")
st.session_state.setdefault("progress", 0.0)
st.session_state.setdefault("last_section", "")
st.session_state.setdefault("is_generating", False)

# Sidebar for API and URL configuration
st.sidebar.header("Configuration")

# API Key input
google_api_key = st.sidebar.text_input(
    "Google API Key",
    type="password",
    value=get_secret("GOOGLE_API_KEY"),
    key="google_api_key_input",
)

# Pipedream URLs
st.sidebar.subheader("Pipedream URLs")
youtube_pipedream_url = st.sidebar.text_input(
    "YouTube URL (Required)",
    type="password",
    placeholder="Enter your Pipedream YouTube URL",
    value=get_secret("YOUTUBE_PIPEDREAM_URL"),
    key="youtube_url_input",
)

# Secondary tool selection (optional)
default_drive_secret = get_secret("DRIVE_PIPEDREAM_URL")
default_notion_secret = get_secret("NOTION_PIPEDREAM_URL")
secondary_options = ["Drive", "Notion", "None"]
default_secondary_index = 1 if (default_notion_secret and not default_drive_secret) else 0

secondary_tool = st.sidebar.radio(
    "Select Secondary Tool (Optional):",
    secondary_options,
    index=default_secondary_index,
    key="secondary_tool_radio",
)

# Secondary tool URL input
if secondary_tool == "Drive":
    drive_pipedream_url = st.sidebar.text_input(
        "Drive URL (Optional)",
        type="password",
        placeholder="Enter your Pipedream Drive URL (optional)",
        value=default_drive_secret,
        key="drive_url_input",
    )
    notion_pipedream_url = None
elif secondary_tool == "Notion":
    notion_pipedream_url = st.sidebar.text_input(
        "Notion URL (Optional)",
        type="password",
        placeholder="Enter your Pipedream Notion URL (optional)",
        value=default_notion_secret,
        key="notion_url_input",
    )
    drive_pipedream_url = None
else:
    drive_pipedream_url = None
    notion_pipedream_url = None

if not (drive_pipedream_url or notion_pipedream_url):
    st.sidebar.caption(
        "Google Drive and Notion are optional. Without one configured, the app runs with YouTube only."
    )

# Configuration status messages on startup (no network calls made)
if not google_api_key.strip():
    st.warning(
        "Google API Key is not configured. Enter your Google API key in the sidebar "
        "(or configure `GOOGLE_API_KEY` in Streamlit secrets / environment variables).",
        icon=":material/key:",
    )

if not youtube_pipedream_url.strip():
    st.info(
        "YouTube MCP integration is not configured. Enter your Pipedream YouTube URL in the sidebar "
        "(or configure `YOUTUBE_PIPEDREAM_URL`) when ready. No external connection is attempted until you generate a learning path.",
        icon=":material/info:",
    )

# Quick guide before goal input
st.info("""
**Quick Guide:**
1. Enter your Google API key and YouTube URL (required)
2. Optionally select and configure a secondary tool (Drive or Notion)
3. Enter a clear learning goal, for example:
    - "I want to learn python basics in 3 days"
    - "I want to learn data science basics in 10 days"
""")

# Main content area
st.header("Enter Your Goal")
user_goal = st.text_input(
    "Enter your learning goal:",
    key="user_goal_input",
    help="Describe what you want to learn, and we'll generate a structured path using YouTube content and your selected tool.",
)

# Progress area
progress_container = st.container()
progress_bar = st.empty()


def update_progress(message: str) -> None:
    """Update progress in the Streamlit UI."""
    st.session_state.current_step = message

    # Determine section and update progress
    if "Setting up agent with tools" in message:
        section = "Setup"
        st.session_state.progress = 0.1
    elif "Added Google Drive integration" in message or "Added Notion integration" in message:
        section = "Integration"
        st.session_state.progress = 0.2
    elif "Initializing MCP client" in message:
        section = "Setup"
        st.session_state.progress = 0.25
    elif "Getting available tools" in message:
        section = "Integration"
        st.session_state.progress = 0.35
    elif "Creating AI agent" in message:
        section = "Setup"
        st.session_state.progress = 0.45
    elif "Setup complete" in message:
        section = "Setup"
        st.session_state.progress = 0.5
    elif "Generating your learning path" in message:
        section = "Generation"
        st.session_state.progress = 0.7
    elif "Learning path generation complete" in message:
        section = "Complete"
        st.session_state.progress = 1.0
        st.session_state.is_generating = False
    else:
        section = st.session_state.last_section or "Progress"

    prev_section = st.session_state.last_section
    st.session_state.last_section = section

    # Show progress bar
    progress_bar.progress(min(max(float(st.session_state.progress), 0.0), 1.0))

    # Update progress container with current status
    with progress_container:
        if section != prev_section and section != "Complete":
            st.write(f"**{section}**")

        if message == "Learning path generation complete!":
            st.success("All steps completed! 🎉")
        elif message.startswith("Warning:"):
            st.warning(message)
        else:
            prefix = "✓" if st.session_state.progress >= 0.5 else "→"
            st.write(f"{prefix} {message}")


# Generate Learning Path button
if st.button(
    "Generate Learning Path",
    type="primary",
    key="generate_btn",
    disabled=st.session_state.is_generating,
):
    cleaned_api_key = google_api_key.strip()
    cleaned_youtube_url = youtube_pipedream_url.strip()
    cleaned_drive_url = drive_pipedream_url.strip() if drive_pipedream_url else None
    cleaned_notion_url = notion_pipedream_url.strip() if notion_pipedream_url else None
    cleaned_goal = user_goal.strip()

    validation_error: str | None = None
    if not cleaned_api_key:
        validation_error = "Please enter your Google API key in the sidebar."
    elif not cleaned_youtube_url:
        validation_error = "YouTube integration is not configured. Please enter your Pipedream YouTube URL in the sidebar."
    else:
        try:
            validate_http_url(cleaned_youtube_url, "YouTube URL")
            if cleaned_drive_url:
                validate_http_url(cleaned_drive_url, "Drive URL")
            if cleaned_notion_url:
                validate_http_url(cleaned_notion_url, "Notion URL")
        except ValueError as val_err:
            validation_error = str(val_err)

    if validation_error:
        st.error(validation_error)
    elif not cleaned_goal:
        st.warning("Please enter your learning goal.")
    else:
        try:
            st.session_state.is_generating = True
            st.session_state.current_step = ""
            st.session_state.progress = 0.0
            st.session_state.last_section = ""

            result = run_agent_sync(
                google_api_key=cleaned_api_key,
                youtube_pipedream_url=cleaned_youtube_url,
                drive_pipedream_url=cleaned_drive_url,
                notion_pipedream_url=cleaned_notion_url,
                user_goal=cleaned_goal,
                progress_callback=update_progress,
            )

            st.header("Your Learning Path")
            if result and "messages" in result and result["messages"]:
                ai_texts = [
                    extract_message_text(msg)
                    for msg in result["messages"]
                    if getattr(msg, "type", "ai") == "ai"
                ]
                ai_texts = [text for text in ai_texts if text]
                if ai_texts:
                    st.markdown(f"📚 {ai_texts[-1]}")
                else:
                    fallback_texts = [
                        extract_message_text(msg)
                        for msg in result["messages"]
                        if getattr(msg, "type", None) != "human"
                    ]
                    fallback_texts = [text for text in fallback_texts if text]
                    if fallback_texts:
                        st.markdown(f"📚 {fallback_texts[-1]}")
                    else:
                        st.error("No results were generated. Please try again.")
            else:
                st.error("No results were generated. Please try again.")
        except Exception as exc:
            safe_error = sanitize_error_message(
                exc,
                secrets=(
                    cleaned_api_key,
                    cleaned_youtube_url,
                    cleaned_drive_url,
                    cleaned_notion_url,
                ),
            )
            st.error(f"An error occurred: {safe_error}")
            st.error("Please check your API keys and integration URLs, and try again.")
        finally:
            st.session_state.is_generating = False
