"""
utils/face_interview.py
-----------------------
Full virtual face-to-face interview — looks like a real video call.

Features:
  - Photorealistic CSS/SVG interviewer avatar with animated lip-sync,
    blinking eyes, breathing, head micro-movements
  - Professional video-call chrome: name badge, connection bar, camera icon, mute, etc.
  - Office background behind the interviewer (CSS-drawn bookshelves, window)
  - Candidate webcam tile (bottom-right corner, mirrored)
  - Text-to-Speech: interviewer speaks every question aloud
  - Speech-to-Text: candidate's answer transcribed live
  - Per-question 2-min timer, progress dots, STAR reminder
  - Smooth question transitions with "thinking" animation
  - No external libraries — pure HTML/CSS/JS + Web Speech APIs
"""

import json
import streamlit.components.v1 as components


def face_interview_component(
    questions: list[dict],
    candidate_name: str,
    height: int = 720,
) -> None:

    questions_json = json.dumps([
        {
            "id":       i,
            "question": q["question"],
            "category": q.get("category", "Behavioural"),
            "tips":     q.get("tips", ""),
        }
        for i, q in enumerate(questions)
    ])
    n = len(questions)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
/* ── Reset & base ─────────────────────────────────────────────────────────── */
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0;}}
body{{
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  background:#111827;color:#f1f5f9;
  height:100vh;overflow:hidden;
  display:flex;flex-direction:column;
}}

/* ── Top bar (meeting chrome) ─────────────────────────────────────────────── */
.topbar{{
  display:flex;align-items:center;justify-content:space-between;
  padding:8px 20px;background:#1f2937;
  border-bottom:1px solid #374151;flex-shrink:0;height:44px;
}}
.topbar-left{{display:flex;align-items:center;gap:12px;}}
.topbar-logo{{
  width:28px;height:28px;border-radius:6px;
  background:linear-gradient(135deg,#7c3aed,#4f46e5);
  display:flex;align-items:center;justify-content:center;
  font-size:14px;font-weight:800;color:#fff;letter-spacing:-1px;
}}
.topbar-title{{font-size:13px;font-weight:600;color:#e5e7eb;}}
.topbar-sub{{font-size:11px;color:#6b7280;}}
.topbar-right{{display:flex;align-items:center;gap:16px;}}
.meeting-time{{font-size:13px;font-weight:600;color:#a855f7;font-variant-numeric:tabular-nums;}}
.rec-badge{{
  display:flex;align-items:center;gap:5px;
  background:#7f1d1d33;border:1px solid #dc2626;
  border-radius:5px;padding:2px 8px;font-size:11px;font-weight:600;color:#ef4444;
}}
.rec-dot{{width:7px;height:7px;border-radius:50%;background:#ef4444;animation:blink 1.2s infinite;}}
@keyframes blink{{0%,100%{{opacity:1}}50%{{opacity:.25}}}}
.conn-bars{{display:flex;align-items:flex-end;gap:2px;height:16px;}}
.conn-bar{{width:4px;border-radius:2px;background:#374151;}}
.conn-bar:nth-child(1){{height:5px;background:#22c55e;}}
.conn-bar:nth-child(2){{height:9px;background:#22c55e;}}
.conn-bar:nth-child(3){{height:13px;background:#22c55e;}}
.conn-bar:nth-child(4){{height:16px;background:#22c55e;}}

/* ── Main video area ──────────────────────────────────────────────────────── */
.video-area{{
  flex:1;display:flex;gap:0;position:relative;overflow:hidden;
}}

/* ── Interviewer main tile ────────────────────────────────────────────────── */
.interviewer-tile{{
  flex:1;position:relative;overflow:hidden;
  background:#1a1a2e;
}}

/* Office background */
.office-bg{{
  position:absolute;inset:0;
  background:linear-gradient(180deg,#dbeafe 0%,#eff6ff 60%,#f0fdf4 100%);
  overflow:hidden;
}}
/* Window */
.office-window{{
  position:absolute;top:8%;left:5%;width:28%;height:50%;
  background:linear-gradient(135deg,#bfdbfe 0%,#dbeafe 40%,#e0f2fe 100%);
  border:6px solid #92400e;border-radius:4px;box-shadow:inset 0 0 20px #93c5fd55;
}}
.office-window::before{{
  content:'';position:absolute;inset:0;
  background:repeating-linear-gradient(90deg,transparent,transparent 48%,#92400e33 48%,#92400e33 52%),
             repeating-linear-gradient(0deg,transparent,transparent 48%,#92400e33 48%,#92400e33 52%);
}}
/* Curtains */
.curtain-l,.curtain-r{{
  position:absolute;top:6%;width:5%;height:54%;
  background:linear-gradient(90deg,#dc2626,#b91c1c);
  border-radius:0 0 40% 40%;
}}
.curtain-l{{left:3.5%;}}
.curtain-r{{left:34%;}}
/* Bookshelf */
.bookshelf{{
  position:absolute;right:4%;top:10%;width:18%;height:72%;
  background:#92400e;border-radius:4px 4px 0 0;
  display:flex;flex-direction:column;gap:4px;padding:6px 4px;
}}
.book{{
  flex:1;border-radius:2px;min-height:8px;
}}
/* Desk */
.office-desk{{
  position:absolute;bottom:0;left:0;right:0;height:30%;
  background:linear-gradient(180deg,#92400e,#78350f);
  border-top:4px solid #a16207;
}}
/* Plant */
.plant-pot{{
  position:absolute;bottom:28%;right:22%;
  width:40px;
}}

/* Avatar container — sits ON the desk, lower 2/3 of frame */
.avatar-container{{
  position:absolute;
  bottom:0;left:50%;transform:translateX(-50%);
  width:68%;
  display:flex;flex-direction:column;align-items:center;
}}

/* The actual SVG avatar */
.avatar-wrap{{
  width:100%;max-width:360px;
  filter:drop-shadow(0 8px 24px rgba(0,0,0,.45));
  position:relative;
  animation:breathe 4s ease-in-out infinite;
}}
@keyframes breathe{{
  0%,100%{{transform:translateY(0);}}
  50%{{transform:translateY(-3px);}}
}}

/* Name badge overlay */
.name-badge{{
  position:absolute;bottom:12px;left:16px;
  background:rgba(0,0,0,.72);backdrop-filter:blur(8px);
  border:1px solid rgba(255,255,255,.15);border-radius:8px;
  padding:6px 14px;
}}
.badge-name{{font-size:13px;font-weight:700;color:#f1f5f9;}}
.badge-role{{font-size:10px;color:#a3e635;margin-top:1px;}}

/* Status chip */
.status-chip{{
  position:absolute;top:14px;left:50%;transform:translateX(-50%);
  padding:4px 14px;border-radius:9999px;font-size:11px;font-weight:700;
  letter-spacing:.04em;transition:all .4s;white-space:nowrap;
}}
.chip-thinking{{background:#1e3a5f;color:#60a5fa;border:1px solid #1d4ed8;}}
.chip-speaking{{background:#4c1d95;color:#c4b5fd;border:1px solid #7c3aed;animation:chip-pulse 1s infinite alternate;}}
.chip-listening{{background:#14532d;color:#86efac;border:1px solid #15803d;}}
.chip-idle{{background:#1f2937;color:#6b7280;border:1px solid #374151;}}
@keyframes chip-pulse{{from{{box-shadow:0 0 0 0 #7c3aed44;}}to{{box-shadow:0 0 0 6px transparent;}}}}

/* ── Candidate PiP tile ───────────────────────────────────────────────────── */
.candidate-pip{{
  position:absolute;bottom:16px;right:16px;
  width:200px;height:150px;
  border-radius:12px;overflow:hidden;
  border:2px solid rgba(255,255,255,.2);
  box-shadow:0 8px 32px rgba(0,0,0,.6);
  background:#000;
}}
.candidate-pip video{{
  width:100%;height:100%;object-fit:cover;transform:scaleX(-1);
}}
.pip-label{{
  position:absolute;bottom:6px;left:8px;
  font-size:10px;font-weight:600;color:#fff;
  background:rgba(0,0,0,.55);padding:2px 8px;border-radius:5px;
}}
.pip-cam-off{{
  position:absolute;inset:0;display:flex;flex-direction:column;
  align-items:center;justify-content:center;gap:4px;
  background:#111;color:#4b5563;font-size:11px;
}}
.pip-cam-off-icon{{font-size:28px;}}

/* ── Bottom panel ─────────────────────────────────────────────────────────── */
.bottom-panel{{
  display:flex;flex-direction:column;gap:0;
  background:#1f2937;border-top:1px solid #374151;
  flex-shrink:0;
}}

/* Question + transcript strip */
.info-strip{{
  display:flex;gap:0;min-height:90px;max-height:130px;
  border-bottom:1px solid #374151;
}}
.question-strip{{
  flex:1;padding:10px 16px;border-right:1px solid #374151;
  overflow-y:auto;
}}
.q-meta{{font-size:10px;font-weight:700;color:#a855f7;text-transform:uppercase;letter-spacing:.06em;margin-bottom:5px;}}
.q-text-panel{{font-size:13px;font-weight:500;color:#e5e7eb;line-height:1.55;}}
.q-tip-panel{{font-size:10.5px;color:#fbbf24;margin-top:5px;}}
.transcript-strip{{
  width:38%;padding:10px 14px;overflow-y:auto;
  display:flex;flex-direction:column;gap:4px;
}}
.t-meta{{font-size:10px;font-weight:700;color:#22c55e;text-transform:uppercase;letter-spacing:.06em;margin-bottom:3px;display:flex;align-items:center;gap:6px;}}
.t-live-dot{{width:7px;height:7px;border-radius:50%;background:#22c55e;flex-shrink:0;}}
.t-live-dot.on{{animation:blink .6s infinite;}}

/* Controls bar */
.controls-bar{{
  display:flex;align-items:center;gap:10px;
  padding:10px 16px;flex-wrap:wrap;
}}
.ctrl-btn{{
  display:inline-flex;align-items:center;gap:6px;
  padding:7px 16px;border-radius:9px;border:none;
  font-size:12.5px;font-weight:600;cursor:pointer;
  transition:all .18s;white-space:nowrap;
}}
.ctrl-btn:disabled{{opacity:.35;cursor:not-allowed;}}
.btn-start{{background:#7c3aed;color:#fff;}}
.btn-start:hover:not(:disabled){{background:#6d28d9;}}
.btn-stop{{background:#dc2626;color:#fff;}}
.btn-stop:hover:not(:disabled){{background:#b91c1c;}}
.btn-next{{background:#4f46e5;color:#fff;margin-left:auto;}}
.btn-next:hover:not(:disabled){{background:#4338ca;}}
.btn-submit{{background:#16a34a;color:#fff;margin-left:auto;}}
.btn-submit:hover:not(:disabled){{background:#15803d;}}
.btn-skip{{background:#374151;color:#9ca3af;}}
.btn-skip:hover:not(:disabled){{background:#4b5563;color:#f1f5f9;}}

/* Mic indicator */
.mic-ind{{display:flex;align-items:center;gap:6px;font-size:11.5px;color:#6b7280;}}
.mic-ring{{
  width:32px;height:32px;border-radius:50%;
  display:flex;align-items:center;justify-content:center;
  background:#374151;font-size:14px;transition:all .3s;
}}
.mic-ring.on{{background:#dc262633;border:2px solid #dc2626;animation:mic-pulse 1s infinite;}}
@keyframes mic-pulse{{0%,100%{{box-shadow:0 0 0 0 #dc262655;}}50%{{box-shadow:0 0 0 6px transparent;}}}}

/* Timer */
.timer-pill{{
  padding:4px 12px;border-radius:8px;font-size:13px;font-weight:700;
  border:1px solid #374151;background:#111827;color:#a855f7;
  font-variant-numeric:tabular-nums;
}}
.timer-pill.warn{{color:#f59e0b;border-color:#78350f;}}
.timer-pill.danger{{color:#ef4444;border-color:#7f1d1d;animation:blink .7s infinite;}}

/* Progress dots */
.prog-dots{{display:flex;gap:5px;align-items:center;}}
.prog-dot{{
  width:10px;height:10px;border-radius:50%;
  background:#374151;transition:all .3s;
}}
.prog-dot.done{{background:#22c55e;}}
.prog-dot.active{{background:#a855f7;transform:scale(1.35);box-shadow:0 0 0 3px #7c3aed33;}}

/* ── Thinking animation (3 bouncing dots) ─────────────────────────────────── */
.thinking-dots{{display:none;gap:5px;align-items:center;justify-content:center;padding:8px 0;}}
.thinking-dots.show{{display:flex;}}
.td{{width:8px;height:8px;border-radius:50%;background:#6d28d9;}}
.td:nth-child(1){{animation:td-bounce .9s .0s infinite;}}
.td:nth-child(2){{animation:td-bounce .9s .15s infinite;}}
.td:nth-child(3){{animation:td-bounce .9s .30s infinite;}}
@keyframes td-bounce{{0%,80%,100%{{transform:translateY(0);opacity:.6;}}40%{{transform:translateY(-8px);opacity:1;}}}}

/* ── Completion overlay ────────────────────────────────────────────────────── */
#done-overlay{{
  display:none;position:fixed;inset:0;z-index:999;
  background:rgba(0,0,0,.85);backdrop-filter:blur(6px);
  align-items:center;justify-content:center;
}}
#done-overlay.show{{display:flex;}}
.done-card{{
  background:#1f2937;border:1px solid #4c1d95;
  border-radius:20px;padding:36px 44px;text-align:center;max-width:440px;
}}
.done-icon{{font-size:52px;margin-bottom:12px;}}
.done-title{{font-size:1.4rem;font-weight:800;color:#f1f5f9;margin-bottom:8px;}}
.done-sub{{font-size:13px;color:#9ca3af;margin-bottom:22px;line-height:1.6;}}
.done-btn{{
  background:#7c3aed;color:#fff;border:none;border-radius:10px;
  padding:12px 36px;font-size:14px;font-weight:700;cursor:pointer;
}}
.done-btn:hover{{background:#6d28d9;}}
</style>
</head>
<body>

<!-- ── Top bar ─────────────────────────────────────────────────────────────── -->
<div class="topbar">
  <div class="topbar-left">
    <div class="topbar-logo">IS</div>
    <div>
      <div class="topbar-title">Interview Simulator · HR Round</div>
      <div class="topbar-sub">Virtual Interview Session</div>
    </div>
  </div>
  <div class="topbar-right">
    <div class="rec-badge"><span class="rec-dot"></span>REC</div>
    <div class="meeting-time" id="meeting-clock">00:00</div>
    <div class="conn-bars">
      <div class="conn-bar"></div><div class="conn-bar"></div>
      <div class="conn-bar"></div><div class="conn-bar"></div>
    </div>
  </div>
</div>

<!-- ── Main video area ──────────────────────────────────────────────────────── -->
<div class="video-area">

  <!-- Interviewer full tile -->
  <div class="interviewer-tile">

    <!-- Office background -->
    <div class="office-bg">
      <!-- Window with cross frame -->
      <div class="office-window"></div>
      <!-- Curtains -->
      <div class="curtain-l"></div>
      <div class="curtain-r"></div>
      <!-- Bookshelf -->
      <div class="bookshelf">
        <div class="book" style="background:#dc2626;"></div>
        <div class="book" style="background:#2563eb;"></div>
        <div class="book" style="background:#16a34a;"></div>
        <div class="book" style="background:#d97706;"></div>
        <div class="book" style="background:#7c3aed;"></div>
        <div class="book" style="background:#0891b2;"></div>
        <div class="book" style="background:#be185d;"></div>
        <div class="book" style="background:#ea580c;"></div>
        <div class="book" style="background:#4d7c0f;"></div>
        <div class="book" style="background:#1d4ed8;"></div>
      </div>
      <!-- Desk -->
      <div class="office-desk"></div>
    </div>

    <!-- Status chip -->
    <div class="status-chip chip-idle" id="status-chip">⏳ Waiting to start</div>

    <!-- Thinking dots (shown during TTS) -->
    <div class="thinking-dots" id="thinking-dots" style="position:absolute;top:44%;left:50%;transform:translate(-50%,-50%);z-index:5;">
      <div class="td"></div><div class="td"></div><div class="td"></div>
    </div>

    <!-- Avatar -->
    <div class="avatar-container" id="avatar-container">
      <div class="avatar-wrap" id="avatar-wrap">
        <svg id="interviewer-svg" viewBox="0 0 320 420" xmlns="http://www.w3.org/2000/svg">

          <!-- ── Body / suit ───────────────────────────────────────────────── -->
          <!-- Shoulders / jacket -->
          <ellipse cx="160" cy="390" rx="130" ry="60" fill="#1e3a8a"/>
          <ellipse cx="160" cy="370" rx="110" ry="55" fill="#1e40af"/>
          <!-- Jacket lapels -->
          <polygon points="145,290 120,380 155,320" fill="#1e3a8a"/>
          <polygon points="175,290 200,380 165,320" fill="#1e3a8a"/>
          <!-- Shirt collar / tie -->
          <rect x="148" y="285" width="24" height="70" rx="4" fill="#f8fafc"/>
          <!-- Tie -->
          <polygon points="157,295 163,295 167,370 160,380 153,370" fill="#7c3aed"/>
          <polygon points="157,295 163,295 161,305 159,305" fill="#6d28d9"/>

          <!-- ── Neck ──────────────────────────────────────────────────────── -->
          <rect x="145" y="255" width="30" height="40" rx="10" fill="#fde68a"/>

          <!-- ── Head base ─────────────────────────────────────────────────── -->
          <ellipse cx="160" cy="195" rx="75" ry="88" fill="#fde68a"/>

          <!-- ── Hair ─────────────────────────────────────────────────────── -->
          <!-- Back hair mass -->
          <ellipse cx="160" cy="125" rx="78" ry="50" fill="#1a0a00"/>
          <!-- Side hair left -->
          <ellipse cx="92"  cy="190" rx="22" ry="55" fill="#1a0a00"/>
          <!-- Side hair right -->
          <ellipse cx="228" cy="190" rx="22" ry="55" fill="#1a0a00"/>
          <!-- Top hair / parting -->
          <ellipse cx="160" cy="130" rx="74" ry="45" fill="#2d1200"/>
          <!-- Hair highlight -->
          <ellipse cx="148" cy="118" rx="30" ry="14" fill="#3d1a00" opacity=".6"/>

          <!-- ── Ears ──────────────────────────────────────────────────────── -->
          <ellipse cx="88"  cy="200" rx="13" ry="17" fill="#f6d860"/>
          <ellipse cx="232" cy="200" rx="13" ry="17" fill="#f6d860"/>
          <!-- Inner ear -->
          <ellipse cx="88"  cy="200" rx="7"  ry="10" fill="#f0c040" opacity=".7"/>
          <ellipse cx="232" cy="200" rx="7"  ry="10" fill="#f0c040" opacity=".7"/>
          <!-- Earrings (small gold studs) -->
          <circle cx="87"  cy="207" r="4" fill="#fbbf24"/>
          <circle cx="233" cy="207" r="4" fill="#fbbf24"/>

          <!-- ── Eyebrows ───────────────────────────────────────────────────── -->
          <path d="M 115 158 Q 130 152 148 158" stroke="#2d1200" stroke-width="3.5"
                fill="none" stroke-linecap="round" id="brow-l"/>
          <path d="M 172 158 Q 190 152 205 158" stroke="#2d1200" stroke-width="3.5"
                fill="none" stroke-linecap="round" id="brow-r"/>

          <!-- ── Eyes ─────────────────────────────────────────────────────── -->
          <!-- Eye whites -->
          <ellipse cx="132" cy="182" rx="20" ry="16" fill="white"/>
          <ellipse cx="188" cy="182" rx="20" ry="16" fill="white"/>
          <!-- Irises -->
          <circle cx="132" cy="184" r="11" fill="#1a0a00"/>
          <circle cx="188" cy="184" r="11" fill="#1a0a00"/>
          <!-- Pupils -->
          <circle cx="133" cy="185" r="7"  fill="#111"/>
          <circle cx="189" cy="185" r="7"  fill="#111"/>
          <!-- Eye shine -->
          <circle cx="128" cy="179" r="3.5" fill="white"/>
          <circle cx="184" cy="179" r="3.5" fill="white"/>
          <!-- Upper eyelids (blink) -->
          <ellipse cx="132" cy="174" rx="20" ry="16" fill="#fde68a" id="lid-l"/>
          <ellipse cx="188" cy="174" rx="20" ry="16" fill="#fde68a" id="lid-r"/>
          <!-- Eyelashes upper -->
          <path d="M112 176 Q120 168 132 170 Q144 168 152 176"
                fill="#1a0a00" id="lash-l"/>
          <path d="M168 176 Q176 168 188 170 Q200 168 208 176"
                fill="#1a0a00" id="lash-r"/>

          <!-- ── Nose ──────────────────────────────────────────────────────── -->
          <path d="M 155 195 Q 150 218 143 225 Q 152 232 160 230 Q 168 232 177 225 Q 170 218 165 195"
                fill="#f0c040" stroke="#d4a017" stroke-width="1" opacity=".8"/>
          <!-- Nostrils -->
          <ellipse cx="148" cy="226" rx="7" ry="4" fill="#c8860a" opacity=".5"/>
          <ellipse cx="172" cy="226" rx="7" ry="4" fill="#c8860a" opacity=".5"/>

          <!-- ── Lips / mouth ─────────────────────────────────────────────── -->
          <!-- Upper lip -->
          <path id="upper-lip"
                d="M 128 248 Q 140 242 160 244 Q 180 242 192 248 Q 180 252 160 251 Q 140 252 128 248 Z"
                fill="#c0392b"/>
          <!-- Lower lip -->
          <path id="lower-lip"
                d="M 128 248 Q 140 268 160 270 Q 180 268 192 248 Q 180 252 160 251 Q 140 252 128 248 Z"
                fill="#e74c3c"/>
          <!-- Mouth interior (shows when open) -->
          <ellipse cx="160" cy="255" rx="26" ry="8" fill="#1a0505" id="mouth-interior" opacity="0"/>
          <!-- Teeth -->
          <rect x="136" y="249" width="48" height="10" rx="4" fill="#f8f8f8" id="teeth" opacity="0"/>
          <!-- Lip shine -->
          <ellipse cx="152" cy="244" rx="8" ry="3" fill="white" opacity=".25"/>

          <!-- ── Glasses ───────────────────────────────────────────────────── -->
          <!-- Frame left -->
          <rect x="108" y="169" width="48" height="28" rx="10"
                fill="none" stroke="#1e293b" stroke-width="3"/>
          <!-- Frame right -->
          <rect x="164" y="169" width="48" height="28" rx="10"
                fill="none" stroke="#1e293b" stroke-width="3"/>
          <!-- Bridge -->
          <path d="M156 182 Q160 178 164 182" stroke="#1e293b" stroke-width="2.5" fill="none"/>
          <!-- Temple left -->
          <line x1="108" y1="180" x2="88" y2="188" stroke="#1e293b" stroke-width="3"
                stroke-linecap="round"/>
          <!-- Temple right -->
          <line x1="212" y1="180" x2="232" y2="188" stroke="#1e293b" stroke-width="3"
                stroke-linecap="round"/>
          <!-- Lens tint -->
          <rect x="108" y="169" width="48" height="28" rx="10" fill="#dbeafe" opacity=".18"/>
          <rect x="164" y="169" width="48" height="28" rx="10" fill="#dbeafe" opacity=".18"/>

          <!-- ── Cheeks (blush) ────────────────────────────────────────────── -->
          <ellipse cx="108" cy="215" rx="18" ry="10" fill="#fca5a5" opacity=".3"/>
          <ellipse cx="212" cy="215" rx="18" ry="10" fill="#fca5a5" opacity=".3"/>

          <!-- ── Laptop hint at bottom ────────────────────────────────────── -->
          <rect x="60" y="390" width="200" height="12" rx="4" fill="#334155"/>
          <rect x="65" y="382" width="190" height="12" rx="3" fill="#1e293b"/>

        </svg>
      </div><!-- /avatar-wrap -->
    </div><!-- /avatar-container -->

    <!-- Name badge -->
    <div class="name-badge">
      <div class="badge-name">Dr. Priya Sharma</div>
      <div class="badge-role">● Senior HR Manager — Live</div>
    </div>

    <!-- Candidate PiP -->
    <div class="candidate-pip">
      <video id="webcam" autoplay playsinline muted></video>
      <div class="pip-cam-off" id="pip-cam-off">
        <div class="pip-cam-off-icon">📷</div>
        <div>No camera</div>
      </div>
      <div class="pip-label">{candidate_name}</div>
    </div>

  </div><!-- /interviewer-tile -->
</div><!-- /video-area -->

<!-- ── Bottom panel ─────────────────────────────────────────────────────────── -->
<div class="bottom-panel">

  <!-- Question + transcript strip -->
  <div class="info-strip">
    <div class="question-strip">
      <div class="q-meta" id="q-meta">Waiting to start…</div>
      <div class="q-text-panel" id="q-text-panel">
        Click <strong>Start Interview</strong> to begin your session with Dr. Priya Sharma.
      </div>
      <div class="q-tip-panel" id="q-tip-panel"></div>
    </div>
    <div class="transcript-strip">
      <div class="t-meta">
        <span class="t-live-dot" id="live-dot"></span>
        Live Transcript &nbsp;<span style="font-weight:400;color:#6b7280;font-size:9px">· Speak or type · <strong style="color:#a3e635">Enter</strong> to save</span>
      </div>
      <textarea id="answer-ta"
        placeholder="Your answer appears here as you speak. You can also edit or type here. Press Enter to save your answer."
        style="width:100%;flex:1;background:#0d1117;color:#e5e7eb;
               border:2px solid #374151;border-radius:8px;padding:8px 11px;
               font-size:12.5px;line-height:1.65;resize:none;
               outline:none;font-family:inherit;
               min-height:64px;max-height:96px;box-sizing:border-box;
               transition:border-color .2s,box-shadow .2s;cursor:text;"
        onfocus="this.style.borderColor='#22c55e';this.style.boxShadow='0 0 0 3px rgba(34,197,94,.18)';"
        onblur="this.style.borderColor='#374151';this.style.boxShadow='none';"
      ></textarea>
      <div id="save-hint" style="font-size:10.5px;color:#22c55e;margin-top:3px;display:none;font-weight:600;">
        ✅ Answer saved for this question!
      </div>
      <div id="save-err" style="font-size:10px;color:#f59e0b;margin-top:2px;display:none;">
        ⚠ Could not sync to parent frame — answer is stored locally and will be submitted.
      </div>
    </div>
  </div>

  <!-- Controls bar -->
  <div class="controls-bar">
    <button class="ctrl-btn btn-start" id="btn-start" onclick="startInterview()">▶ Start Interview</button>
    <button class="ctrl-btn btn-stop"  id="btn-stop"  onclick="stopAnswer()"     disabled>⏹ Stop Answer</button>
    <button class="ctrl-btn btn-skip"  id="btn-skip"  onclick="skipQuestion()"   disabled>⏭ Skip</button>

    <div class="mic-ind">
      <div class="mic-ring" id="mic-ring">🎙️</div>
      <span id="mic-label">Mic off</span>
    </div>

    <div class="prog-dots" id="prog-dots"></div>
    <div class="timer-pill" id="timer-pill">02:00</div>

    <button class="ctrl-btn btn-next"   id="btn-next"   onclick="nextQuestion()" style="display:none" disabled>Next Question →</button>
    <button class="ctrl-btn btn-submit" id="btn-submit"  onclick="showDone()"    style="display:none" disabled>✅ Submit Interview</button>
  </div>
</div>

<!-- ── Done overlay ──────────────────────────────────────────────────────────── -->
<div id="done-overlay">
  <div class="done-card">
    <div class="done-icon">🎉</div>
    <div class="done-title">Interview Complete!</div>
    <div class="done-sub">
      All <strong>{n}</strong> answers have been recorded.<br>
      Click below to submit for AI evaluation (sentiment · STAR · keywords).
    </div>
    <button class="done-btn" onclick="finalSubmit()">Submit for Evaluation →</button>
  </div>
</div>

<!-- ── Meeting clock ─────────────────────────────────────────────────────────── -->
<script>
(function(){{
  /* ── State ─────────────────────────────────────────────────────────────── */
  const QUESTIONS    = {questions_json};
  const N            = QUESTIONS.length;
  const Q_TIME       = 120; // seconds per question
  let   curIdx       = 0;
  let   transcripts  = new Array(N).fill('');
  let   finalText    = '';
  let   interimText  = '';
  let   isListening  = false;
  let   recognition  = null;
  let   qTimer       = null;
  let   timeLeft     = Q_TIME;
  let   meetSecs     = 0;
  let   blinkTimer   = null;
  let   retryCount   = 0;

  /* ── Elements ──────────────────────────────────────────────────────────── */
  const statusChip   = document.getElementById('status-chip');
  const thinkDots    = document.getElementById('thinking-dots');
  const qMeta        = document.getElementById('q-meta');
  const qTextPanel   = document.getElementById('q-text-panel');
  const qTipPanel    = document.getElementById('q-tip-panel');
  const answerTA     = document.getElementById('answer-ta');
  const saveHint     = document.getElementById('save-hint');
  const saveErr      = document.getElementById('save-err');
  const liveDot      = document.getElementById('live-dot');
  const micRing      = document.getElementById('mic-ring');
  const micLabel     = document.getElementById('mic-label');
  const timerPill    = document.getElementById('timer-pill');
  const progDots     = document.getElementById('prog-dots');
  const meetClock    = document.getElementById('meeting-clock');
  const webcamEl     = document.getElementById('webcam');
  const pipCamOff    = document.getElementById('pip-cam-off');

  const btnStart  = document.getElementById('btn-start');
  const btnStop   = document.getElementById('btn-stop');
  const btnSkip   = document.getElementById('btn-skip');
  const btnNext   = document.getElementById('btn-next');
  const btnSubmit = document.getElementById('btn-submit');

  /* SVG face parts */
  const lidL     = document.getElementById('lid-l');
  const lidR     = document.getElementById('lid-r');
  const lashL    = document.getElementById('lash-l');
  const lashR    = document.getElementById('lash-r');
  const upperLip = document.getElementById('upper-lip');
  const lowerLip = document.getElementById('lower-lip');
  const interior = document.getElementById('mouth-interior');
  const teeth    = document.getElementById('teeth');

  /* ── Meeting clock ─────────────────────────────────────────────────────── */
  setInterval(()=>{{
    meetSecs++;
    const m=String(Math.floor(meetSecs/60)).padStart(2,'0');
    const s=String(meetSecs%60).padStart(2,'0');
    meetClock.textContent=`${{m}}:${{s}}`;
  }},1000);

  /* ── Progress dots ─────────────────────────────────────────────────────── */
  function renderDots(){{
    progDots.innerHTML='';
    QUESTIONS.forEach((_,i)=>{{
      const d=document.createElement('span');
      d.className='prog-dot '+(i<curIdx?'done':i===curIdx?'active':'');
      progDots.appendChild(d);
    }});
  }}
  renderDots();

  /* ── Blink animation ───────────────────────────────────────────────────── */
  function scheduleBlink(){{
    const delay=(Math.random()*4000)+2000;
    blinkTimer=setTimeout(()=>{{
      doBlink();
      scheduleBlink();
    }},delay);
  }}
  function doBlink(){{
    // Bring lids down (cover eyes)
    lidL.setAttribute('cy','184'); lidR.setAttribute('cy','184');
    lidL.setAttribute('ry','20');  lidR.setAttribute('ry','20');
    lashL.style.display='none';   lashR.style.display='none';
    setTimeout(()=>{{
      lidL.setAttribute('cy','174'); lidR.setAttribute('cy','174');
      lidL.setAttribute('ry','16');  lidR.setAttribute('ry','16');
      lashL.style.display='';       lashR.style.display='';
    }},120);
  }}
  scheduleBlink();

  /* ── Mouth / lip-sync ──────────────────────────────────────────────────── */
  let mouthOpen=false;
  let mouthAnim=null;
  function startMouth(){{
    mouthAnim=setInterval(()=>{{
      const o=Math.random()>.4;
      setMouthOpen(o);
    }},130);
  }}
  function stopMouth(){{
    clearInterval(mouthAnim);
    setMouthOpen(false);
  }}
  function setMouthOpen(open){{
    if(open===mouthOpen) return;
    mouthOpen=open;
    if(open){{
      upperLip.setAttribute('d','M 124 244 Q 140 236 160 238 Q 180 236 196 244 Q 180 248 160 247 Q 140 248 124 244 Z');
      lowerLip.setAttribute('d','M 124 244 Q 140 274 160 278 Q 180 274 196 244 Q 180 248 160 247 Q 140 248 124 244 Z');
      interior.setAttribute('opacity','1');
      teeth.setAttribute('opacity','1');
    }} else {{
      upperLip.setAttribute('d','M 128 248 Q 140 242 160 244 Q 180 242 192 248 Q 180 252 160 251 Q 140 252 128 248 Z');
      lowerLip.setAttribute('d','M 128 248 Q 140 268 160 270 Q 180 268 192 248 Q 180 252 160 251 Q 140 252 128 248 Z');
      interior.setAttribute('opacity','0');
      teeth.setAttribute('opacity','0');
    }}
  }}

  /* ── Status helpers ────────────────────────────────────────────────────── */
  function setStatus(state){{
    statusChip.className='status-chip';
    thinkDots.classList.remove('show');
    switch(state){{
      case 'thinking':
        statusChip.classList.add('chip-thinking');
        statusChip.textContent='💭 Thinking…';
        thinkDots.classList.add('show');
        break;
      case 'speaking':
        statusChip.classList.add('chip-speaking');
        statusChip.textContent='🗣️ Speaking';
        break;
      case 'listening':
        statusChip.classList.add('chip-listening');
        statusChip.textContent='👂 Listening to you';
        break;
      case 'idle':
        statusChip.classList.add('chip-idle');
        statusChip.textContent='⏳ Waiting';
        break;
    }}
  }}

  /* ── TTS ───────────────────────────────────────────────────────────────── */
  function speak(text, onDone){{
    if(!window.speechSynthesis){{ onDone&&onDone(); return; }}
    window.speechSynthesis.cancel();
    const u=new SpeechSynthesisUtterance(text);
    u.rate=0.90; u.pitch=1.08; u.volume=1;
    // prefer female voice
    const vv=window.speechSynthesis.getVoices();
    const fv=vv.find(v=>/samantha|karen|victoria|zira|hazel|google uk english female|female/i.test(v.name));
    if(fv) u.voice=fv;
    u.onstart =()=>{{ setStatus('speaking'); startMouth(); }};
    u.onend   =()=>{{ stopMouth(); onDone&&onDone(); }};
    u.onerror =()=>{{ stopMouth(); onDone&&onDone(); }};
    window.speechSynthesis.speak(u);
  }}

  /* ── STT ───────────────────────────────────────────────────────────────── */
  function initSR(){{
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SR) return null;
    const r=new SR();
    r.continuous=true; r.interimResults=true; r.lang='en-US';
    r.onresult=(e)=>{{
      interimText='';
      for(let i=e.resultIndex;i<e.results.length;i++){{
        const t=e.results[i][0].transcript;
        if(e.results[i].isFinal){{finalText+=t+' ';}}else{{interimText=t;}}
      }}
      // Show spoken text in the editable textarea (user can also edit it)
      answerTA.value = finalText + interimText;
      answerTA.scrollTop = answerTA.scrollHeight;
      // Auto-save to transcripts array as user speaks
      transcripts[curIdx] = (finalText + interimText).trim();
    }};
    r.onerror=(e)=>{{
      if(e.error==='no-speech') return;   // silence is fine, keep going
      if(e.error==='aborted') return;     // we aborted it ourselves
      if(e.error==='not-allowed'){{
        isListening=false;
        setMic(false);
        micLabel.textContent='Mic blocked';
        answerTA.placeholder='🚫 Mic blocked — allow microphone in browser settings, then refresh. You can still type your answer here.';
        return;
      }}
      if(e.error==='network'){{
        // Network error — Chrome STT needs internet. Show message, will auto-retry via onend.
        micLabel.textContent='Retrying…';
        answerTA.placeholder='⚠ Network issue with voice. Retrying… or just type your answer here and press Enter.';
        return;  // onend will restart
      }}
      // Other errors — log and let onend restart
      micLabel.textContent='Mic: '+e.error;
    }};
    r.onend=()=>{{
      if(isListening){{
        // Restart with delay to handle network errors (exponential backoff)
        retryCount = (retryCount||0) + 1;
        const delay = Math.min(300 * retryCount, 3000);
        setTimeout(()=>{{
          if(!isListening) return;
          recognition=initSR();
          try{{recognition.start(); micLabel.textContent='Listening…';}}
          catch(e){{}}
        }}, delay);
      }}
    }};
    return r;
  }}
  function startListening(){{
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    retryCount=0;
    // Clear textarea for new question
    answerTA.value='';
    answerTA.placeholder='Speak your answer — it will appear here. Or type and press Enter to save.';
    saveHint.style.display='none';

    if(!SR){{
      answerTA.placeholder='Voice not supported — type your answer here and press Enter to save.';
      setMic(false);
      return;
    }}
    // Always create a fresh instance — reusing a stopped instance silently fails in Chrome
    if(recognition){{ try{{recognition.abort();}}catch(e){{}} recognition=null; }}
    finalText=''; interimText='';
    recognition=initSR();
    isListening=true;
    try{{
      recognition.start();
      setMic(true);
    }}catch(err){{
      isListening=false;
      recognition=null;
      answerTA.placeholder='Mic error: '+err.message+'. Type your answer and press Enter.';
      setTimeout(startListening, 800);
    }}
  }}

  // ── Answer bridge: encode all answers as base64-JSON in the parent URL ──────
  // Python reads window.location query param ?hr_answers=<payload> on reload.
  function syncToStreamlit(idx, val) {{
    // Per-answer save: keep transcripts array up to date (used by finalSubmit)
    transcripts[idx] = val;
  }}

  // Wire answerTA: Enter key saves answer, typing updates transcripts array
  answerTA.addEventListener('input', ()=>{{
    transcripts[curIdx] = answerTA.value.trim();
    // sync back to speech buffers too so stopAnswer captures typed text
    finalText = answerTA.value;
    interimText = '';
  }});
  answerTA.addEventListener('keydown', (e)=>{{
    if(e.key==='Enter' && !e.shiftKey){{
      e.preventDefault();
      const savedVal = answerTA.value.trim();
      transcripts[curIdx] = savedVal;
      finalText = answerTA.value;
      interimText = '';
      // Push to Streamlit hidden input immediately so it's captured on final submit
      const ok = syncToStreamlit(curIdx, savedVal);
      saveHint.style.display='block';
      if(saveErr) saveErr.style.display = 'none';
      setTimeout(()=>saveHint.style.display='none', 3000);
    }}
  }});
  function stopListening(){{
    if(!isListening) return;  // Already stopped - prevent double-call issues
    isListening=false;
    if(recognition) {{ try{{recognition.stop();}}catch(e){{}} }}
    setMic(false);
    // Save whatever is in the textarea (captures both spoken AND typed text)
    const taVal = answerTA ? answerTA.value.trim() : '';
    const spokenVal = (finalText+interimText).trim();
    transcripts[curIdx] = taVal || spokenVal;
  }}
  function setMic(on){{
    isListening=on;
    micRing.className='mic-ring'+(on?' on':'');
    micLabel.textContent=on?'Listening…':'Mic off';
    liveDot.className='t-live-dot'+(on?' on':'');
    btnStop.disabled=!on;
  }}

  /* ── Timer ─────────────────────────────────────────────────────────────── */
  function startTimer(){{
    clearInterval(qTimer);
    timeLeft=Q_TIME;
    updateTimer();
    qTimer=setInterval(()=>{{
      timeLeft--;
      updateTimer();
      if(timeLeft<=0){{ clearInterval(qTimer); autoAdvance(); }}
    }},1000);
  }}
  function updateTimer(){{
    const m=String(Math.floor(timeLeft/60)).padStart(2,'0');
    const s=String(timeLeft%60).padStart(2,'0');
    timerPill.textContent=`${{m}}:${{s}}`;
    timerPill.className='timer-pill'+(timeLeft<=30?' danger':timeLeft<=60?' warn':'');
  }}

  /* ── Camera ────────────────────────────────────────────────────────────── */
  let camStream = null;
  async function startCam(){{
    try{{
      camStream=await navigator.mediaDevices.getUserMedia({{video:true,audio:false}});
      webcamEl.srcObject=camStream;
      pipCamOff.style.display='none';
    }}catch(e){{
      pipCamOff.innerHTML='<div class="pip-cam-off-icon">📷</div><div style="font-size:9px;color:#6b7280">No camera</div>';
    }}
  }}
  function stopCam(){{
    try{{
      if(camStream){{ camStream.getTracks().forEach(t=>t.stop()); camStream=null; }}
      if(webcamEl){{ webcamEl.srcObject=null; }}
      pipCamOff.style.display='flex';
    }}catch(e){{}}
  }}

  /* ── Flow ──────────────────────────────────────────────────────────────── */
  async function startInterview(){{
    btnStart.disabled=true;
    btnStart.textContent='Connecting…';
    await startCam();
    btnStart.style.display='none';
    btnSkip.disabled=false;
    renderDots();
    setStatus('thinking');
    const greeting=`Hello {candidate_name}, welcome to your virtual HR interview. I am Doctor Priya Sharma, Senior HR Manager. We have ${{N}} questions today. Please take your time, structure your answers using the STAR method, and speak clearly. Let us begin.`;
    setTimeout(()=>speak(greeting,()=>setTimeout(()=>askQuestion(0),500)),600);
  }}

  function askQuestion(idx){{
    curIdx=idx;
    renderDots();
    const q=QUESTIONS[idx];
    qMeta.textContent=`Question ${{idx+1}} of ${{N}} · ${{q.category}}`;
    qTextPanel.textContent=q.question;
    qTipPanel.textContent=q.tips?'💡 '+q.tips:'';
    if(answerTA){{ answerTA.value=''; answerTA.placeholder='Speak your answer — it will appear here. Or type and press Enter to save.'; }}
    if(saveHint) saveHint.style.display='none';
    finalText=''; interimText='';

    btnNext.style.display='none';   btnNext.disabled=true;
    btnSubmit.style.display='none'; btnSubmit.disabled=true;
    btnStop.disabled=true;
    btnSkip.disabled=false;

    setStatus('thinking');
    setTimeout(()=>{{
      speak(q.question,()=>{{
        setStatus('listening');
        startListening();
        startTimer();
        btnStop.disabled=false;
      }});
    }},300);
  }}

  function stopAnswer(){{
    clearInterval(qTimer);
    // Save current transcript before stopping
    transcripts[curIdx]=(finalText+interimText).trim();
    // Stop recognition first, then advance
    if(recognition&&isListening){{
      isListening=false;
      try{{recognition.stop();}}catch(e){{}}
    }}
    setMic(false);
    autoAdvance();
  }}
  function skipQuestion(){{
    clearInterval(qTimer);
    transcripts[curIdx]=(finalText+interimText).trim();
    if(recognition&&isListening){{
      isListening=false;
      try{{recognition.stop();}}catch(e){{}}
    }}
    setMic(false);
    autoAdvance();
  }}
  function autoAdvance(){{
    // Safe to call stopListening here - it's idempotent (checks isListening first)
    stopListening();
    setStatus('idle');
    btnStop.disabled=true;
    btnSkip.disabled=true;
    if(curIdx<N-1){{
      btnNext.style.display='inline-flex'; btnNext.disabled=false;
    }}else{{
      btnSubmit.style.display='inline-flex'; btnSubmit.disabled=false;
    }}
  }}
  function nextQuestion(){{
    btnNext.style.display='none';
    clearInterval(qTimer);
    askQuestion(curIdx+1);
  }}
  function showDone(){{
    clearInterval(qTimer);
    stopListening();
    window.speechSynthesis&&window.speechSynthesis.cancel();
    stopCam();  // turn camera off immediately when interview ends
    // closing remark from interviewer
    speak("Thank you for your time {candidate_name}. That concludes our interview. We will be in touch shortly. All the best!",()=>{{
      document.getElementById('done-overlay').classList.add('show');
    }});
  }}
  function finalSubmit(){{
    // 1. Stop mic immediately
    try{{ if(recognition){{ recognition.abort(); }} }}catch(e){{}}
    // 2. Stop camera immediately
    stopCam();

    document.getElementById('done-overlay').innerHTML=`
      <div class="done-card">
        <div class="done-icon">⏳</div>
        <div class="done-title">Saving answers…</div>
        <div class="done-sub">Submitting your answers for AI evaluation. Please wait…</div>
      </div>`;

    // Capture latest textarea value for current question
    if (answerTA) {{
      const taVal = answerTA.value.trim();
      if (taVal) transcripts[curIdx] = taVal;
    }}

    const payload = btoa(unescape(encodeURIComponent(JSON.stringify(transcripts))));

    // ── Primary: inject directly into the hidden Streamlit textarea in parent DOM ──
    // This is the most reliable path — no localStorage, no bridge iframe needed.
    function injectToStreamlit(p) {{
      try {{
        var pdoc = window.parent.document;
        var textareas = pdoc.querySelectorAll('textarea');
        for (var i = 0; i < textareas.length; i++) {{
          var el = textareas[i];
          var container = el.closest('[data-testid="stTextArea"]');
          if (container) {{
            var label = container.querySelector('label');
            if (label && label.textContent.includes('hr_answer_bridge')) {{
              var nativeSetter = Object.getOwnPropertyDescriptor(
                window.HTMLTextAreaElement.prototype, 'value'
              ).set;
              nativeSetter.call(el, p);
              el.dispatchEvent(new Event('input', {{ bubbles: true }}));
              el.dispatchEvent(new Event('change', {{ bubbles: true }}));
              return true;
            }}
          }}
        }}
      }} catch(e) {{}}
      return false;
    }}

    // ── Secondary: localStorage + postMessage (kept as fallback) ──
    try {{
      localStorage.setItem('mockmate_hr_answers', payload);
      localStorage.setItem('mockmate_hr_ready', Date.now().toString());
    }} catch(le) {{}}

    try {{
      window.parent.postMessage({{ type: 'mockmate_hr_submit', payload: payload }}, '*');
    }} catch(e) {{}}

    // ── Retry loop: attempt direct DOM injection up to 20 times (10 seconds) ──
    // Streamlit may still be rendering on first attempt; retrying ensures delivery.
    var attempts = 0;
    var maxAttempts = 20;
    function tryInject() {{
      attempts++;
      var ok = injectToStreamlit(payload);
      if (ok) {{
        // Success — clear localStorage flags so bridge doesn't double-fire
        try {{
          localStorage.removeItem('mockmate_hr_answers');
          localStorage.removeItem('mockmate_hr_ready');
        }} catch(e) {{}}
        return;
      }}
      if (attempts < maxAttempts) {{
        setTimeout(tryInject, 500);
      }} else {{
        // Final fallback: reload page with answers in query param
        try {{
          var url = window.parent.location.href.split('?')[0];
          window.parent.location.href = url + '?hr_answers=' + encodeURIComponent(payload);
        }} catch(e) {{}}
      }}
    }}
    tryInject();
  }}

  // Expose for buttons
  window.startInterview=startInterview;
  window.stopAnswer=stopAnswer;
  window.skipQuestion=skipQuestion;
  window.nextQuestion=nextQuestion;
  window.showDone=showDone;
  window.finalSubmit=finalSubmit;

  // Preload voices
  window.speechSynthesis&&window.speechSynthesis.getVoices();
  window.speechSynthesis&&window.speechSynthesis.addEventListener('voiceschanged',()=>{{}});

}})();
</script>
</body>
</html>"""

    components.html(html, height=height, scrolling=False)
