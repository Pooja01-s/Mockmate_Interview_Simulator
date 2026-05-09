"""
utils/voice_input.py
--------------------
Real-time speech-to-text widgets for Technical and HR rounds.
FIXED: mic goes back to Start Mic immediately on Stop click.
       HR stop button works correctly. Transcript visible. Answers saved.
"""

import streamlit as st
import streamlit.components.v1 as components


def _recorder_html(wk: str, accent: str, bg: str, border: str,
                   height_ta: int, language: str, pre_fill: str) -> str:
    safe_pre = pre_fill.replace("\\", "\\\\").replace("`", "\\`").replace('"', '&quot;')
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }}
html, body {{ height: 100%; background: transparent; }}
.card {{ display: flex; flex-direction: column; height: 100%;
  border: 1.5px solid {border}; border-radius: 12px;
  overflow: hidden; background: #fff; box-shadow: 0 2px 10px rgba(0,0,0,.07); }}
.sbar {{ display: flex; align-items: center; gap: 8px;
  padding: 9px 14px; background: {bg};
  border-bottom: 1px solid {border}; flex-shrink: 0; }}
.dot {{ width: 10px; height: 10px; border-radius: 50%;
  background: #cbd5e1; flex-shrink: 0; transition: background .3s; }}
.dot.on {{ background: #ef4444; animation: pulse .65s ease-in-out infinite; }}
@keyframes pulse {{ 0%,100% {{ opacity:1; transform:scale(1); }}
  50% {{ opacity:.35; transform:scale(1.6); }} }}
.stext {{ font-size: 12.5px; color: #64748b; flex: 1;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-style: italic; }}
.stext.on {{ color: #1e293b; font-style: normal; font-weight: 600; }}
.badge {{ font-size: 11px; font-weight: 700; color: #16a34a;
  background: #dcfce7; border-radius: 20px; padding: 2px 9px; display: none; flex-shrink: 0; }}
.badge.vis {{ display: inline; }}
#ta {{ flex: 1; width: 100%; border: none; outline: none;
  padding: 11px 15px; font-size: 14px; color: #1e293b;
  line-height: 1.75; resize: none; background: #fff;
  font-family: inherit; border-bottom: 1px solid {border}; }}
#ta::placeholder {{ color: #94a3b8; font-style: italic; }}
.bbar {{ display: flex; align-items: center; gap: 8px;
  padding: 8px 14px; flex-shrink: 0; background: #fafafa; }}
.btn {{ display: inline-flex; align-items: center; gap: 5px;
  padding: 7px 18px; border-radius: 8px; border: none;
  font-size: 13px; font-weight: 700; cursor: pointer; white-space: nowrap;
  transition: filter .15s, transform .1s; }}
.btn:active {{ transform: scale(.96); }}
.btn:disabled {{ opacity: .35; cursor: not-allowed; }}
#bs {{ background: {accent}; color: #fff; }}
#bs:hover:not(:disabled) {{ filter: brightness(1.09); }}
#bx {{ background: #dc2626; color: #fff; display: none; }}
#bx:hover {{ filter: brightness(1.09); }}
#bc {{ background: #f1f5f9; color: #64748b; border: 1px solid #e2e8f0; }}
#bc:hover:not(:disabled) {{ background: #e2e8f0; }}
.spacer {{ flex: 1; }}
.wc {{ font-size: 11.5px; color: #94a3b8; }}
</style>
</head>
<body>
<div class="card">
  <div class="sbar">
    <span class="dot" id="dot"></span>
    <span class="stext" id="st2">Click <b>Start Mic</b> and speak — answer saves automatically</span>
    <span class="badge" id="badge">✅ Saved</span>
  </div>
  <textarea id="ta" placeholder="Your answer appears here as you speak…">{safe_pre}</textarea>
  <div class="bbar">
    <button class="btn" id="bs" onclick="startMic()">🎙 Start Mic</button>
    <button class="btn" id="bx" onclick="stopMic()">⏹ Stop</button>
    <button class="btn" id="bc" onclick="clearTA()">🗑 Clear</button>
    <span class="spacer"></span>
    <span class="wc" id="wc"></span>
  </div>
</div>

<script>
(function() {{
  const LANG = "{language}";
  const KEY  = "{wk}";
  const SR   = window.SpeechRecognition || window.webkitSpeechRecognition;
  const dot   = document.getElementById("dot");
  const st2   = document.getElementById("st2");
  const ta    = document.getElementById("ta");
  const bs    = document.getElementById("bs");
  const bx    = document.getElementById("bx");
  const bc    = document.getElementById("bc");
  const badge = document.getElementById("badge");
  const wc    = document.getElementById("wc");

  function updateWC() {{
    const n = ta.value.trim().split(/\s+/).filter(Boolean).length;
    wc.textContent = n ? (n + " word" + (n !== 1 ? "s" : "")) : "";
  }}
  updateWC();
  bc.disabled = !ta.value.trim();

  if (!SR) {{
    st2.textContent = "⚠ Speech not supported — use Chrome or Edge";
    bs.disabled = true;
  }}

  let rec = null;
  let userStopped = false;
  let finalBuf = "";
  let recording = false;

  // Check mic permission on load and show status
  if (SR && navigator.permissions) {{
    navigator.permissions.query({{name:'microphone'}}).then(p => {{
      if (p.state === 'denied') {{
        st2.textContent = "🚫 Mic blocked — allow microphone in browser settings";
        bs.disabled = true;
      }}
    }}).catch(()=>{{}});
  }}

  // Push answer to Streamlit parent via DOM injection
  function pushToParent(val) {{
    try {{
      const allInputs = window.parent.document.querySelectorAll('input[type="text"]');
      for (const inp of allInputs) {{
        const lbl = inp.closest('[data-testid="stTextInput"]') &&
                    inp.closest('[data-testid="stTextInput"]').querySelector('label');
        if (lbl && lbl.textContent.trim() === KEY) {{
          const setter = Object.getOwnPropertyDescriptor(
            window.parent.HTMLInputElement.prototype, "value").set;
          setter.call(inp, val);
          inp.dispatchEvent(new window.parent.Event("input",  {{ bubbles: true }}));
          inp.dispatchEvent(new window.parent.Event("change", {{ bubbles: true }}));
          return true;
        }}
      }}
    }} catch(e) {{}}
    return false;
  }}

  function showSaved() {{
    badge.classList.add("vis");
    setTimeout(() => badge.classList.remove("vis"), 5000);
  }}

  // Switch UI to "stopped" state immediately (before recognition fully ends)
  function setStoppedUI(val) {{
    recording = false;
    dot.classList.remove("on"); st2.classList.remove("on");
    bs.style.display = "inline-flex";
    bx.style.display = "none";
    bc.disabled = !val;
    ta.value = val || finalBuf.trim();
    updateWC();
    if (val || finalBuf.trim()) {{
      pushToParent(val || finalBuf.trim());
      st2.textContent = "✅ Answer saved — mic stopped";
      showSaved();
    }} else {{
      st2.textContent = "No speech detected — try again";
    }}
  }}

  function buildRec() {{
    const r = new SR();
    r.continuous = true; r.interimResults = true; r.lang = LANG;
    r.onstart = () => {{
      recording = true;
      dot.classList.add("on"); st2.classList.add("on");
      st2.textContent = "🔴 Listening… speak your answer";
      bs.style.display = "none"; bx.style.display = "inline-flex";
      bc.disabled = true; badge.classList.remove("vis");
    }};
    r.onresult = (e) => {{
      let interim = "", nf = finalBuf;
      for (let i = e.resultIndex; i < e.results.length; i++) {{
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) nf += t + " ";
        else interim = t;
      }}
      finalBuf = nf;
      // Update textarea value directly (no events) — avoids triggering a
      // Streamlit rerun while the mic is still active. pushToParent is only
      // called once when the user explicitly stops.
      ta.value = nf + interim;
      updateWC();
      const words = (nf + interim).trim().split(" ").slice(-5).join(" ");
      if (recording) st2.textContent = "🔴 …" + words;
    }};
    r.onerror = (e) => {{
      if (e.error === "no-speech" || e.error === "aborted") return;
      if (!userStopped && recording) setTimeout(() => {{
        if (!userStopped && recording) silentRestart();
      }}, 400);
    }};
    r.onend = () => {{
      // Only auto-restart if user hasn't clicked stop AND we're still supposed to be recording
      if (!userStopped && recording) {{
        silentRestart();
      }}
      // If userStopped=true, setStoppedUI was already called synchronously in stopMic()
      // so we don't call it again here
    }};
    return r;
  }}

  function silentRestart() {{
    try {{ rec = buildRec(); rec.start(); }}
    catch (_) {{ setTimeout(() => {{
      try {{ rec = buildRec(); rec.start(); }} catch (__) {{
        // Give up - finalize
        setStoppedUI(finalBuf.trim());
      }}
    }}, 350); }}
  }}

  window.startMic = () => {{
    if (!SR) return;
    // Abort any lingering instance before starting fresh
    if (rec) {{ try {{ rec.abort(); }} catch(_) {{}} rec = null; }}
    recording = false;
    userStopped = false;
    finalBuf = ta.value.trimEnd();
    if (finalBuf) finalBuf += " ";
    rec = buildRec();
    try {{ rec.start(); }}
    catch (err) {{
      st2.textContent = "Mic error: " + err.message + " — retrying…";
      rec = null;
      setTimeout(window.startMic, 700);
    }}
  }};

  window.stopMic = () => {{
    if (!recording) return;
    userStopped = true;
    recording = false;
    // Switch UI back IMMEDIATELY — don't wait for recognition to stop
    setStoppedUI(finalBuf.trim());
    // Then actually stop the recognizer
    if (rec) {{ try {{ rec.stop(); }} catch (_) {{}} rec = null; }}
  }};

  window.clearTA = () => {{
    userStopped = true;
    recording = false;
    if (rec) {{ try {{ rec.stop(); }} catch (_) {{}} rec = null; }}
    finalBuf = ""; ta.value = "";
    updateWC();
    dot.classList.remove("on"); st2.classList.remove("on");
    st2.textContent = "Cleared — click Start Mic to record again";
    bs.style.display = "inline-flex"; bx.style.display = "none";
    bc.disabled = true; badge.classList.remove("vis");
    pushToParent("");
  }};

  ta.addEventListener("input", () => {{
    finalBuf = ta.value;
    bc.disabled = !ta.value.trim();
    updateWC();
    // Only push to Streamlit when the user is manually typing (not while mic is recording)
    // Pushing during recording triggers a rerun that destroys the mic iframe.
    if (!recording) {{
      pushToParent(ta.value.trim());
    }}
  }});
}})();
</script>
</body>
</html>"""


# ── Technical round ────────────────────────────────────────────────────────────

def mic_only_technical(session_key: str, accent: str = "#6366f1",
                       height: int = 280, language: str = "en-US") -> None:
    wk = f"_mict_{session_key}"
    current = st.session_state.get(wk, "")
    html = _recorder_html(wk=wk, accent=accent, bg="#f0f4ff", border="#c7d2fe",
                          height_ta=height - 90, language=language, pre_fill=current)
    components.html(html, height=height, scrolling=False)
    # Do NOT pass value= — it resets the widget on every rerun, which triggers
    # another rerun, which resets the mic back to "Start Mic" immediately.
    # Instead, initialise the key once only, then let Streamlit own the state.
    if wk not in st.session_state:
        st.session_state[wk] = ""
    st.text_input(label=wk, key=wk, label_visibility="collapsed")


def get_mic_technical(session_key: str) -> str:
    return st.session_state.get(f"_mict_{session_key}", "")


# ── HR round ──────────────────────────────────────────────────────────────────

def mic_only_area(session_key: str, accent: str = "#a855f7",
                  height: int = 260, language: str = "en-US") -> None:
    wk = f"_mic_{session_key}"
    current = st.session_state.get(wk, "")
    html = _recorder_html(wk=wk, accent=accent, bg="#fdf4ff", border="#e9d5ff",
                          height_ta=height - 90, language=language, pre_fill=current)
    components.html(html, height=height, scrolling=False)
    if wk not in st.session_state:
        st.session_state[wk] = ""
    st.text_input(label=wk, key=wk, label_visibility="collapsed")


def get_mic_answer(session_key: str) -> str:
    return st.session_state.get(f"_mic_{session_key}", "")
