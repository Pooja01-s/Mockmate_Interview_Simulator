"""
voice_input.py
A Streamlit component that uses the browser's Web Speech API
for voice-to-text input. No extra libraries required.

Usage:
    from components.voice_input import voice_input_widget

    text = voice_input_widget(key="q1", placeholder="Click mic and speak...")
    # text contains the transcribed string (or "" if nothing spoken yet)
"""

import streamlit as st
import streamlit.components.v1 as components


def voice_input_widget(
    key: str,
    label: str = "Your Answer",
    placeholder: str = "Click the 🎤 button and speak your answer…",
    height: int = 180,
    language: str = "en-US",
    existing_text: str = "",
) -> str:
    """
    Renders a textarea with a microphone button.
    Returns the current text (typed or transcribed).
    Uses st.session_state to persist across reruns.

    Parameters
    ----------
    key          : unique key per question
    label        : label shown above the textarea
    placeholder  : placeholder text
    height       : textarea height in px
    language     : BCP-47 language tag (e.g. "en-US", "hi-IN", "en-IN")
    existing_text: pre-fill the box with this text
    """

    state_key = f"voice_text_{key}"
    if state_key not in st.session_state:
        st.session_state[state_key] = existing_text

    # ── HTML + JS component ────────────────────────────────────────────────────
    html_code = f"""
    <div style="font-family:sans-serif; margin-bottom:4px;">
        <label style="font-weight:600; font-size:0.95rem; color:#1e293b;">{label}</label>
    </div>
    <div style="display:flex; gap:8px; align-items:flex-start;">
        <textarea
            id="ta_{key}"
            rows="6"
            placeholder="{placeholder}"
            style="flex:1; padding:10px 14px; font-size:0.95rem;
                   border:1px solid #cbd5e1; border-radius:8px;
                   resize:vertical; min-height:{height}px;
                   font-family:sans-serif; color:#1e293b;
                   background:#f8fafc; outline:none;"
        >{st.session_state[state_key]}</textarea>

        <div style="display:flex; flex-direction:column; gap:6px;">
            <!-- Mic button -->
            <button id="mic_{key}"
                onclick="toggleRecording_{key}()"
                title="Click to start/stop voice input"
                style="width:44px; height:44px; border-radius:50%;
                       border:2px solid #6366f1; background:#fff;
                       font-size:1.2rem; cursor:pointer;
                       transition:all 0.2s; display:flex;
                       align-items:center; justify-content:center;">
                🎤
            </button>
            <!-- Clear button -->
            <button onclick="clearText_{key}()"
                title="Clear text"
                style="width:44px; height:44px; border-radius:50%;
                       border:2px solid #e2e8f0; background:#fff;
                       font-size:1rem; cursor:pointer;">
                🗑️
            </button>
            <!-- Copy to Streamlit button -->
            <button onclick="sendToStreamlit_{key}()"
                title="Save answer"
                style="width:44px; height:44px; border-radius:50%;
                       border:2px solid #16a34a; background:#fff;
                       font-size:1rem; cursor:pointer;">
                ✅
            </button>
        </div>
    </div>

    <div id="status_{key}"
         style="font-size:0.78rem; margin-top:4px; color:#6366f1; min-height:18px;">
    </div>

    <script>
    (function() {{
        const LANG = "{language}";
        const KEY  = "{key}";

        const ta     = document.getElementById("ta_"     + KEY);
        const micBtn = document.getElementById("mic_"    + KEY);
        const status = document.getElementById("status_" + KEY);

        let recognition = null;
        let isRecording = false;
        let finalTranscript = ta.value;

        // ── Check browser support ──────────────────────────────────────────
        const SpeechRecognition =
            window.SpeechRecognition || window.webkitSpeechRecognition;

        if (!SpeechRecognition) {{
            status.textContent = "⚠️ Voice input not supported in this browser. Use Chrome or Edge.";
            micBtn.disabled = true;
            micBtn.style.opacity = "0.4";
        }} else {{
            recognition = new SpeechRecognition();
            recognition.continuous      = true;
            recognition.interimResults  = true;
            recognition.lang            = LANG;
            recognition.maxAlternatives = 1;

            recognition.onstart = function() {{
                isRecording = true;
                micBtn.style.background   = "#fef2f2";
                micBtn.style.borderColor  = "#dc2626";
                micBtn.textContent        = "⏹️";
                status.textContent        = "🔴 Listening… speak now";
                status.style.color        = "#dc2626";
            }};

            recognition.onresult = function(event) {{
                let interim = "";
                for (let i = event.resultIndex; i < event.results.length; i++) {{
                    if (event.results[i].isFinal) {{
                        finalTranscript += event.results[i][0].transcript + " ";
                    }} else {{
                        interim += event.results[i][0].transcript;
                    }}
                }}
                ta.value = finalTranscript + interim;
            }};

            recognition.onerror = function(event) {{
                status.textContent = "⚠️ Error: " + event.error +
                    (event.error === "not-allowed"
                        ? " — please allow microphone access in your browser."
                        : ". Try again.");
                status.style.color = "#dc2626";
                resetMic();
            }};

            recognition.onend = function() {{
                if (isRecording) {{
                    // Auto-restart if user didn't manually stop (handles 60s timeout)
                    try {{ recognition.start(); }} catch(e) {{ resetMic(); }}
                }} else {{
                    resetMic();
                }}
            }};
        }}

        function resetMic() {{
            isRecording = false;
            micBtn.style.background  = "#fff";
            micBtn.style.borderColor = "#6366f1";
            micBtn.textContent       = "🎤";
            status.style.color       = "#6366f1";
            status.textContent       = "✔️ Recording stopped. Click ✅ to save.";
        }}

        window["toggleRecording_" + KEY] = function() {{
            if (!recognition) return;
            if (isRecording) {{
                isRecording = false;
                recognition.stop();
            }} else {{
                finalTranscript = ta.value;   // keep any typed text
                try {{ recognition.start(); }}
                catch(e) {{ status.textContent = "Could not start: " + e.message; }}
            }}
        }};

        window["clearText_" + KEY] = function() {{
            finalTranscript = "";
            ta.value = "";
            status.textContent = "Cleared.";
        }};

        // ── Send text back to Streamlit via URL hash trick ─────────────────
        window["sendToStreamlit_" + KEY] = function() {{
            const text = ta.value.trim();
            // Encode and push to parent via postMessage
            window.parent.postMessage({{
                type: "streamlit:setComponentValue",
                value: text
            }}, "*");
            status.textContent = "✅ Answer saved!";
            status.style.color = "#16a34a";
        }};

    }})();
    </script>
    """

    # Render the HTML component; it returns a value when ✅ is clicked
    result = components.html(html_code, height=height + 120, scrolling=False)

    # If the component returned a new value, update session state
    if result is not None and isinstance(result, str) and result.strip():
        st.session_state[state_key] = result

    return st.session_state[state_key]


def voice_text_area(
    label: str,
    key: str,
    placeholder: str = "Speak or type your answer…",
    height: int = 180,
    language: str = "en-IN",
) -> str:
    """
    Simplified wrapper: renders voice textarea + a plain st.text_area fallback.
    Returns the combined/latest text.
    """
    state_key = f"voice_text_{key}"

    st.markdown(f"**{label}**")

    col_voice, col_help = st.columns([4, 1])
    with col_help:
        lang = st.selectbox(
            "Language",
            options=["en-IN", "en-US", "en-GB", "hi-IN"],
            key=f"lang_{key}",
            label_visibility="collapsed",
        )

    # Voice component
    result = voice_input_widget(
        key=key,
        label="",
        placeholder=placeholder,
        height=height,
        language=lang,
        existing_text=st.session_state.get(state_key, ""),
    )

    return result or st.session_state.get(state_key, "")
