from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from prompt import user_goal_prompt
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import Optional, Any, Callable, Sequence
from urllib.parse import urlparse
import asyncio
import concurrent.futures
import logging
import re

logger = logging.getLogger(__name__)

cfg = RunnableConfig(recursion_limit=100)


def validate_http_url(url: str, label: str = "URL") -> str:
    """Validate that a configured endpoint URL is a well-formed HTTP(S) URL."""
    cleaned = (url or "").strip()
    if not cleaned:
        raise ValueError(f"{label} is required.")
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"{label} must be a valid http:// or https:// URL.")
    return cleaned


def _collect_exception_messages(exc: BaseException) -> list[str]:
    """Flatten nested ExceptionGroup / BaseExceptionGroup messages."""
    if isinstance(exc, BaseExceptionGroup):
        messages: list[str] = []
        for sub in exc.exceptions:
            messages.extend(_collect_exception_messages(sub))
        return messages or [str(exc)]
    return [f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__]


def sanitize_error_message(
    error: BaseException | str,
    secrets: Sequence[Optional[str]] = (),
) -> str:
    """Remove secret values, URLs, and auth tokens from error messages before logging or display."""
    if isinstance(error, BaseException):
        raw_message = "; ".join(_collect_exception_messages(error))
    else:
        raw_message = str(error)

    sanitized = raw_message
    for secret in secrets:
        if secret and secret.strip():
            sanitized = sanitized.replace(secret.strip(), "[REDACTED]")

    # Redact any embedded endpoint URLs or bearer/API credentials
    sanitized = re.sub(r"https?://[^\s'\",)>]+", "[REDACTED_URL]", sanitized)
    sanitized = re.sub(r"AIza[0-9A-Za-z_-]+", "[REDACTED_KEY]", sanitized)
    sanitized = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+", r"\1[REDACTED]", sanitized)
    return sanitized


def initialize_model(google_api_key: str) -> ChatGoogleGenerativeAI:
    """Initialize the Gemini chat model with the provided API key."""
    cleaned_key = (google_api_key or "").strip()
    if not cleaned_key:
        raise ValueError("Google API Key is required.")
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=cleaned_key,
    )


async def _load_server_tools(mcp_client: MultiServerMCPClient, server_name: str) -> list[Any]:
    """Load tools for a specific configured MCP server."""
    try:
        return await mcp_client.get_tools(server_name=server_name)
    except TypeError:
        # Compatibility fallback for simplified mocks that do not accept server_name
        return await mcp_client.get_tools()


async def setup_agent_with_tools(
    google_api_key: str,
    youtube_pipedream_url: str,
    drive_pipedream_url: Optional[str] = None,
    notion_pipedream_url: Optional[str] = None,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Any:
    """Set up the agent with YouTube (mandatory) and optional Drive or Notion tools."""
    secrets = (
        google_api_key,
        youtube_pipedream_url,
        drive_pipedream_url,
        notion_pipedream_url,
    )
    try:
        cleaned_key = (google_api_key or "").strip()
        if not cleaned_key:
            raise ValueError("Google API Key is required.")

        youtube_url = validate_http_url(youtube_pipedream_url, "YouTube URL")
        drive_url = (
            validate_http_url(drive_pipedream_url, "Drive URL")
            if drive_pipedream_url and drive_pipedream_url.strip()
            else None
        )
        notion_url = (
            validate_http_url(notion_pipedream_url, "Notion URL")
            if notion_pipedream_url and notion_pipedream_url.strip()
            else None
        )

        if progress_callback:
            progress_callback("Setting up agent with tools... ✅")

        # Initialize tools configuration with mandatory YouTube
        tools_config: dict[str, dict[str, Any]] = {
            "youtube": {
                "url": youtube_url,
                "transport": "streamable_http",
            }
        }

        if drive_url:
            tools_config["drive"] = {
                "url": drive_url,
                "transport": "streamable_http",
            }
            if progress_callback:
                progress_callback("Added Google Drive integration... ✅")

        if notion_url:
            tools_config["notion"] = {
                "url": notion_url,
                "transport": "streamable_http",
            }
            if progress_callback:
                progress_callback("Added Notion integration... ✅")

        if progress_callback:
            progress_callback("Initializing MCP client... ✅")
        mcp_client = MultiServerMCPClient(tools_config)

        if progress_callback:
            progress_callback("Getting available tools... ✅")

        # Load required YouTube tools first; optional integrations degrade gracefully
        try:
            tools = list(await _load_server_tools(mcp_client, "youtube"))
        except Exception as exc:
            safe_msg = sanitize_error_message(exc, secrets)
            raise RuntimeError(
                f"Unable to connect to the required YouTube MCP integration ({safe_msg})."
            ) from exc

        optional_servers = [("drive", "Google Drive"), ("notion", "Notion")]
        for server_key, label in optional_servers:
            if server_key not in tools_config:
                continue
            try:
                optional_tools = await _load_server_tools(mcp_client, server_key)
                tools.extend(optional_tools)
            except Exception as exc:
                safe_msg = sanitize_error_message(exc, secrets)
                logger.warning("Optional %s integration unavailable: %s", label, safe_msg)
                if progress_callback:
                    progress_callback(
                        f"Warning: {label} integration could not be reached and was skipped ({safe_msg})."
                    )

        if progress_callback:
            progress_callback("Creating AI agent... ✅")
        mcp_orch_model = initialize_model(cleaned_key)
        agent = create_react_agent(mcp_orch_model, tools)

        if progress_callback:
            progress_callback("Setup complete! Starting to generate learning path... ✅")

        return agent
    except Exception as exc:
        safe_msg = sanitize_error_message(exc, secrets)
        logger.error("Error in setup_agent_with_tools: %s", safe_msg)
        if isinstance(exc, (ValueError, RuntimeError)):
            raise
        raise RuntimeError(safe_msg) from exc


def _run_coroutine_sync(coro: Any) -> Any:
    """Execute an async coroutine safely whether or not an event loop is already running."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coro).result()


def run_agent_sync(
    google_api_key: str,
    youtube_pipedream_url: str,
    drive_pipedream_url: Optional[str] = None,
    notion_pipedream_url: Optional[str] = None,
    user_goal: str = "",
    progress_callback: Optional[Callable[[str], None]] = None,
) -> dict:
    """Synchronous wrapper for running the agent."""
    secrets = (
        google_api_key,
        youtube_pipedream_url,
        drive_pipedream_url,
        notion_pipedream_url,
    )
    cleaned_goal = (user_goal or "").strip()
    if not cleaned_goal:
        raise ValueError("Learning goal is required.")

    has_secondary_tool = bool(
        (drive_pipedream_url and drive_pipedream_url.strip())
        or (notion_pipedream_url and notion_pipedream_url.strip())
    )

    async def _run() -> dict:
        try:
            agent = await setup_agent_with_tools(
                google_api_key=google_api_key,
                youtube_pipedream_url=youtube_pipedream_url,
                drive_pipedream_url=drive_pipedream_url,
                notion_pipedream_url=notion_pipedream_url,
                progress_callback=progress_callback,
            )

            learning_path_prompt = f"User Goal: {cleaned_goal}\n{user_goal_prompt}"
            if not has_secondary_tool:
                learning_path_prompt += (
                    "\nNote: Neither Google Drive nor Notion is configured. "
                    "Skip creating a Drive document or Notion page and include the full "
                    "formatted day-wise learning path directly in your final response."
                )

            if progress_callback:
                progress_callback("Generating your learning path...")

            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=learning_path_prompt)]},
                config=cfg,
            )

            if progress_callback:
                progress_callback("Learning path generation complete!")

            return result
        except Exception as exc:
            safe_msg = sanitize_error_message(exc, secrets)
            logger.error("Error in _run: %s", safe_msg)
            raise RuntimeError(safe_msg) from exc

    return _run_coroutine_sync(_run())
