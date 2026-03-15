"""
Patch app.js with the optimized voice engine.
Run: python patch_voice.py
"""
import pathlib, textwrap

APP_JS = pathlib.Path("static/js/app.js")
content = APP_JS.read_text(encoding="utf-8")

# ── Find the section to replace ────────────────────────────────────────
SECTION_START = "// \u2500\u2500 Voice Setup \u2500"
SECTION_END   = "\n\n// \u2500\u2500 Events"

s_pos = content.find(SECTION_START)
e_pos = content.find(SECTION_END)

if s_pos == -1 or e_pos == -1:
    print("ERROR: Could not locate voice section.")
    print("Start found:", s_pos, "End found:", e_pos)
    exit(1)

print(f"Replacing voice section: chars {s_pos}\u2013{e_pos}")

NEW_VOICE = """\
// \u2550\u2550 VOICE ENGINE v3 \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550
//  \u2022 Live interim transcript previewed in textbox while speaking
//  \u2022 Visual status badge: Listening | \u2705 Captured | \ud83d\udd04 Retrying | \u26a0 Error
//  \u2022 en-IN locale for better Indian-accent recognition (not en-US)
//  \u2022 maxAlternatives=3 + picks highest-confidence result
//  \u2022 Auto-retry once on no-speech (very common on first tap)
//  \u2022 300ms debounce so user can READ transcript before submit
//  \u2022 Re-creates SpeechRecognition each tap (Chrome abort bug fix)
//  \u2022 Double-tap mic to stop immediately
// \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\n\
const LANG_MAP = { en: 'en-IN', hi: 'hi-IN', te: 'te-IN', kn: 'kn-IN' };

// Voice status configurations
const VOICE_STATES = {
  idle:         { icon: '\ud83c\udf99\ufe0f', label: 'Tap to speak',              cls: ''          },
  listening:    { icon: '\ud83d\udd34',       label: 'Listening\u2026 speak now',    cls: 'listening'  },
  captured:     { icon: '\u2705',             label: 'Got it! Sending\u2026',         cls: 'captured'   },
  retrying:     { icon: '\ud83d\udd04',       label: 'Trying again\u2026',            cls: 'listening'  },
  noSpeech:     { icon: '\ud83d\ude36',       label: 'Nothing heard \u2014 try again', cls: ''          },
  denied:       { icon: '\ud83d\udea7',       label: 'Mic access denied',        cls: 'error'     },
  error:        { icon: '\u26a0\ufe0f',       label: 'Voice error',              cls: 'error'     },
  notSupported: { icon: '\ud83d\udea7',       label: 'Use Chrome or Edge',       cls: 'error'     },
};

// Update the mic button + status label
function setVoiceStatus(state, transcript) {
  const cfg = VOICE_STATES[state] || VOICE_STATES.idle;
  if (voiceIcon)   voiceIcon.textContent   = cfg.icon;
  if (voiceStatus) voiceStatus.textContent = transcript
    ? `\u2705 "${transcript.slice(0,45)}${transcript.length > 45 ? '\u2026' : ''}"` : cfg.label;
  if (voiceBtn) voiceBtn.className = 'voice-btn' + (cfg.cls ? ' ' + cfg.cls : '');
  STATE.isListening = (state === 'listening' || state === 'retrying');
}

function stopListening() {
  setVoiceStatus('idle');
  if (cmdInput) {
    cmdInput.placeholder = 'Type your order or tap mic to speak\u2026';
    cmdInput.classList.remove('voice-active', 'voice-pulse');
  }
}

function setupVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    setVoiceStatus('notSupported');
    if (voiceBtn) { voiceBtn.disabled = true; voiceBtn.title = 'Use Chrome or Edge for voice'; }
    return;
  }

  let _retries = 0, _submitTimer = null;

  function makeRec() {
    const rec = new SR();
    rec.continuous      = false;  // one-shot = faster startup, less battery
    rec.interimResults  = true;   // live preview while speaking
    rec.maxAlternatives = 3;      // pick best-confidence result
    STATE.recognition   = rec;

    // \u2500\u2500 Mic opened \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    rec.onstart = () => {
      STATE.isListening = true;
      setVoiceStatus('listening');
      if (cmdInput) {
        cmdInput.value       = '';
        cmdInput.placeholder = '\ud83d\udce2 Listening\u2026 speak in Hindi, Telugu, or English';
        cmdInput.classList.add('voice-active');
      }
    };

    // \u2500\u2500 Live result \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    rec.onresult = e => {
      let interim = '', finalStr = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        // Pick the highest-confidence alternative (not always index 0)
        const alts = Array.from({ length: e.results[i].length }, (_, j) => e.results[i][j]);
        const best = alts.reduce((a, b) => b.confidence > a.confidence ? b : a);
        if (e.results[i].isFinal) finalStr += best.transcript;
        else                       interim  += best.transcript;
      }
      // Preview transcript in textbox (user sees it before submit)
      const preview = finalStr || interim;
      if (cmdInput) {
        cmdInput.value = preview;
        // Animate input border to signal voice activity
        cmdInput.classList.remove('voice-pulse');
        void cmdInput.offsetWidth;  // force reflow so animation restarts
        cmdInput.classList.add('voice-pulse');
      }
      // Update badge once we have a final result
      if (finalStr) setVoiceStatus('captured', finalStr);
    };

    // \u2500\u2500 Recognition ended (after silence) \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    rec.onend = () => {
      const captured = (cmdInput ? cmdInput.value : '').trim();
      stopListening();
      if (captured) {
        // 300ms debounce: user can see transcript before it auto-submits
        clearTimeout(_submitTimer);
        _submitTimer = setTimeout(() => submitCommand(captured), 300);
      }
    };

    // \u2500\u2500 Errors \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    rec.onerror = e => {
      stopListening();
      switch (e.error) {
        case 'no-speech':
          if (_retries < 1) {
            _retries++;
            setVoiceStatus('retrying');
            setTimeout(startListening, 400);  // auto-retry once
          } else {
            _retries = 0;
            setVoiceStatus('noSpeech');
            addBotMsg('\ud83c\udf99\ufe0f I didn\'t catch anything. Please speak again or type below.');
          }
          break;
        case 'not-allowed':
          setVoiceStatus('denied');
          addBotMsg('\u26a0\ufe0f Microphone access denied. Please allow mic in your browser settings, then refresh.');
          break;
        case 'network':
          setVoiceStatus('error');
          showToast('Voice: network error. Check your connection.');
          break;
        default:
          setVoiceStatus('error');
          showToast('Voice error: ' + e.error);
      }
    };
  }

  // Start a fresh recognition session
  function startListening() {
    makeRec();
    // Set language BEFORE start()
    STATE.recognition.lang = LANG_MAP[STATE.language] || 'en-IN';
    _retries = 0;
    try {
      STATE.recognition.start();
    } catch (err) {
      console.warn('[Voice] Start error:', err);
      setTimeout(startListening, 500);  // retry after 500ms on abort
    }
  }

  STATE._startListening = startListening;
  makeRec(); // Build first instance immediately
}"""

new_content = content[:s_pos] + NEW_VOICE + content[e_pos:]
APP_JS.write_text(new_content, encoding="utf-8")
print(f"Patched! New size: {len(new_content)} chars ({APP_JS .stat().st_size} bytes)")
