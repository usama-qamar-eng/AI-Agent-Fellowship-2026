"""AI Workspace — Unified Interface for AI Models (OpenRouter Edition). Visibility Bots AI Internship 2026 | Author: Usama"""
import os
import time
from datetime import datetime
from typing import Literal, Optional

import openai  # used only for its exception classes (AuthenticationError, etc.)
import requests
import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

load_dotenv()

st.set_page_config(page_title="AI Workspace", page_icon="🤖", layout="wide")

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
AVAILABLE_MODELS = {
    "Nemotron 3 Ultra": "nvidia/nemotron-3-ultra-550b-a55b:free",
    "GPT-OSS 20B": "openai/gpt-oss-20b:free",
    "Gemma 4 31B": "google/gemma-4-31b-it:free",
    "Laguna M.1": "poolside/laguna-m.1:free",
}
PROMPT_TEMPLATES = {
    "📝 Summarize Text": "Summarize the following text, highlighting key points:\n\n{text}",
    "💻 Explain Code": "Explain this code step by step, as if teaching a beginner:\n\n```\n{code}\n```",
    "💡 Generate Ideas": "Generate 5 creative, practical ideas for: {topic}",
    "✏️ Rewrite Content": "Rewrite this to be clearer and more professional:\n\n{content}",
    "🌐 Translate": "Translate the following text to {language}:\n\n{text}",
    "📧 Create Email": "Write a professional email for: {purpose}",
    "🧠 Brainstorm": "Brainstorm at least 7 diverse ideas/angles on: {topic}",
}
DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful, professional AI assistant. Provide clear, accurate, "
    "well-structured responses using markdown where it improves clarity."
)

# ── Pydantic data models — validate everything crossing a boundary ──────────
class AppSettings(BaseModel):
    openrouter_api_key: str = Field(default_factory=lambda: os.getenv("OPENROUTER_API_KEY", ""))
    base_url: str = OPENROUTER_BASE_URL
    http_referer: str = "https://github.com/your-username/AI-Agent-Fellowship-2026"
    app_title: str = "AI Workspace - Fellowship Project"

    @field_validator("openrouter_api_key")
    @classmethod
    def strip_key(cls, v: str) -> str:
        return v.strip()

class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    meta: Optional[dict] = None

class ChatSession(BaseModel):
    messages: list[ChatMessage] = Field(default_factory=list)
    total_tokens: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M"))

class OpenRouterRequest(BaseModel):
    model: str
    messages: list[dict]
    temperature: float = 0.7

class OpenRouterUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

class OpenRouterResponse(BaseModel):
    content: str
    usage: OpenRouterUsage
    elapsed: float

# ── Session-state bootstrap ──────────────────────────────────────────────────
def _new_session_dict() -> dict:
    return ChatSession().model_dump()

def initialize_session_state() -> None:
    st.session_state.setdefault("chat_sessions", {"General": _new_session_dict()})
    st.session_state.setdefault("active_session_name", "General")
    st.session_state.setdefault("pending_template_text", "")
    st.session_state.setdefault("flash_message", None)  # survives st.rerun()
    st.session_state.setdefault("system_prompt_value", DEFAULT_SYSTEM_PROMPT)

def get_active_session() -> dict:
    return st.session_state.chat_sessions[st.session_state.active_session_name]

def set_flash(level: str, text: str) -> None:
    """Store a message so it survives the st.rerun() that follows this call."""
    st.session_state.flash_message = (level, text)

def render_flash_message() -> None:
    if st.session_state.flash_message:
        level, text = st.session_state.flash_message
        getattr(st, level)(text)
        st.session_state.flash_message = None

# ── API layer: plain `requests`, validated with pydantic ────────────────────
def call_openrouter(
    settings: AppSettings, model_id: str, system_prompt: str,
    history: list[dict], temperature: float,
) -> tuple[str, int, float]:
    """POST to OpenRouter's chat completions endpoint and validate the response."""
    messages = [{"role": "system", "content": system_prompt}]
    messages += [{"role": m["role"], "content": m["content"]} for m in history]
    payload = OpenRouterRequest(model=model_id, messages=messages, temperature=temperature)

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": settings.http_referer,
        "X-Title": settings.app_title,
    }

    t_start = time.time()
    response = requests.post(
        f"{settings.base_url}/chat/completions", headers=headers,
        json=payload.model_dump(), timeout=120,
    )
    elapsed = round(time.time() - t_start, 2)

    # Map HTTP status codes onto the same openai.* exceptions used everywhere else
    if response.status_code == 401:
        raise openai.AuthenticationError("Invalid OpenRouter API key", response=response, body=response.text)
    if response.status_code == 429:
        raise openai.RateLimitError("Rate limit exceeded", response=response, body=response.text)
    if response.status_code >= 400:
        raise openai.APIStatusError(f"OpenRouter error {response.status_code}", response=response, body=response.text)

    data = response.json()
    content = data["choices"][0]["message"]["content"] or ""
    usage = OpenRouterUsage(**(data.get("usage") or {}))
    parsed = OpenRouterResponse(content=content, usage=usage, elapsed=elapsed)
    tokens = parsed.usage.total_tokens or max(1, len(parsed.content) // 4)
    return parsed.content, tokens, parsed.elapsed

def validate_openrouter_key(api_key: str) -> tuple[bool, str]:
    """Quick standalone key check — used by the sidebar's 'Test API Key' button."""
    if not api_key:
        return False, "No key provided"
    try:
        r = requests.get(f"{OPENROUTER_BASE_URL}/models",
                          headers={"Authorization": f"Bearer {api_key}"}, timeout=10)
        if r.status_code == 401:
            return False, "Invalid or expired key"
        if r.status_code == 200:
            return True, "✅ Key is valid"
        return False, f"Unexpected status: {r.status_code}"
    except requests.RequestException as exc:
        return False, f"Connection error: {exc}"

# ── Message processing (validation → API call → error handling) ─────────────
def _process_user_message(
    user_message: str, settings: AppSettings, model_id: str,
    system_prompt: str, temperature: float, session: dict,
) -> bool:
    user_message = user_message.strip()

    if not user_message:
        set_flash("warning", "⚠️ Message is empty. Please type something.")
        return False
    if not settings.openrouter_api_key:
        set_flash("error", "❌ No OpenRouter key. Get one free at https://openrouter.ai/keys")
        return False
    if not settings.openrouter_api_key.startswith("sk-or-"):
        set_flash("error", "❌ OpenRouter keys must start with `sk-or-`.")
        return False

    session["messages"].append(ChatMessage(role="user", content=user_message).model_dump())

    try:
        text, tokens, elapsed = call_openrouter(settings, model_id, system_prompt, session["messages"], temperature)
        session["messages"].append(
            ChatMessage(role="assistant", content=text,
                        meta={"elapsed": elapsed, "tokens": tokens, "model": model_id}).model_dump()
        )
        session["total_tokens"] += tokens
        return True
    except openai.AuthenticationError:
        set_flash("error", "❌ Invalid key. Check https://openrouter.ai/keys")
    except openai.RateLimitError:
        set_flash("error", "⚠️ Rate limit hit on free tier. Wait a moment and retry.")
    except openai.APIConnectionError:
        set_flash("error", "🔌 Connection error. Check your internet.")
    except openai.APIStatusError as exc:
        set_flash("error", f"❌ API Error: {exc.message}")
    except requests.Timeout:
        set_flash("error", "⏱ Request timed out.")
    except Exception as exc:
        set_flash("error", f"❌ Unexpected error: {exc}")
    session["messages"].pop()  # keep history clean on any failure
    return False

# ── Sidebar: all user configuration lives here ───────────────────────────────
def render_sidebar() -> tuple[AppSettings, str, str, float]:
    with st.sidebar:
        st.markdown("## 🤖 AI Workspace")
        st.caption("Models: Nemotron 3 Ultra, GPT-OSS 20B, Gemma 4 31B & Laguna M.1")
        st.divider()

        st.markdown("### 🔑 OpenRouter API Key")
        key_input = st.text_input("OpenRouter API Key", value=os.getenv("OPENROUTER_API_KEY", ""),
                                   type="password", placeholder="sk-or-v1-...")
        settings = AppSettings(openrouter_api_key=key_input)
        if st.button("🔍 Test API Key", use_container_width=True):
            ok, msg = validate_openrouter_key(settings.openrouter_api_key)
            (st.success if ok else st.error)(msg)
        st.divider()

        st.markdown("### 🧠 Model")
        model_label = st.selectbox("Choose a model", list(AVAILABLE_MODELS.keys()))
        model_id = AVAILABLE_MODELS[model_label]
        temperature = st.slider("Temperature", 0.0, 1.0, 0.7, 0.05,
                                 help="0 = precise/deterministic. 1 = creative/diverse.")
        st.divider()

        st.markdown("### 🎯 System Prompt")
        system_prompt = st.text_area("Define the AI's role", value=st.session_state.system_prompt_value, height=120)
        st.session_state.system_prompt_value = system_prompt
        if st.button("🔄 Reset to default", use_container_width=True):
            st.session_state.system_prompt_value = DEFAULT_SYSTEM_PROMPT
            st.rerun()
        st.divider()

        st.markdown("### 📋 Prompt Templates")
        choice = st.selectbox("Select a template", ["— select —"] + list(PROMPT_TEMPLATES.keys()))
        if choice != "— select —":
            st.code(PROMPT_TEMPLATES[choice], language=None)
            if st.button("📋 Load into chat", use_container_width=True):
                st.session_state.pending_template_text = PROMPT_TEMPLATES[choice]
                st.rerun()
        st.divider()

        st.markdown("### 💬 Chat Sessions")
        names = list(st.session_state.chat_sessions.keys())
        picked = st.selectbox("Active session", names, index=names.index(st.session_state.active_session_name))
        if picked != st.session_state.active_session_name:
            st.session_state.active_session_name = picked
            st.rerun()
        new_name = st.text_input("New session name", placeholder="e.g. Code Review")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("➕ Create", use_container_width=True) and new_name.strip():
                st.session_state.chat_sessions.setdefault(new_name, _new_session_dict())
                st.session_state.active_session_name = new_name
                st.rerun()
        with c2:
            if st.button("🗑️ Clear", use_container_width=True):
                s = get_active_session()
                s["messages"], s["total_tokens"] = [], 0
                st.rerun()

    return settings, model_id, system_prompt, temperature

# ── Main chat interface ───────────────────────────────────────────────────────
def render_chat_interface(settings: AppSettings, model_id: str, system_prompt: str, temperature: float) -> None:
    session = get_active_session()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Session", st.session_state.active_session_name)
    c2.metric("Messages", len(session["messages"]))
    c3.metric("Tokens used", f"{session['total_tokens']:,}")
    c4.metric("Model", model_id.split("/")[-1].replace(":free", ""))
    st.divider()
    render_flash_message()

    if st.session_state.pending_template_text:
        st.info("📋 Template loaded. Edit it, then click Send.")
        edited = st.text_area("Edit before sending", value=st.session_state.pending_template_text, height=140)
        s1, s2 = st.columns([1, 4])
        if s1.button("Send ➤", type="primary", use_container_width=True):
            st.session_state.pending_template_text = ""
            _process_user_message(edited, settings, model_id, system_prompt, temperature, session)
            st.rerun()
        if s2.button("✕ Cancel", use_container_width=True):
            st.session_state.pending_template_text = ""
            st.rerun()
        st.divider()

    for msg in session["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta"):
                m = msg["meta"]
                st.caption(f"⏱ {m.get('elapsed','?')}s • 🪙 {m.get('tokens','?')} tokens • 🤖 {m.get('model', model_id)}")

    if user_message := st.chat_input("Type your message here…"):
        _process_user_message(user_message, settings, model_id, system_prompt, temperature, session)
        st.rerun()

def main() -> None:
    initialize_session_state()
    settings, model_id, system_prompt, temperature = render_sidebar()
    st.title("🤖 AI Workspace")
    st.markdown("A unified interface for interacting with AI models.")
    render_chat_interface(settings, model_id, system_prompt, temperature)

if __name__ == "__main__":
    main()