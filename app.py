"""
Plivo IVR System - InspireWorks Demo
Multi-level IVR with OTP authentication using Plivo Voice API
"""

import os
import plivo
from flask import Flask, request, Response, render_template, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────
AUTH_ID       = os.getenv("PLIVO_AUTH_ID")
AUTH_TOKEN    = os.getenv("PLIVO_AUTH_TOKEN")
PLIVO_NUMBER  = os.getenv("PLIVO_NUMBER")
ASSOCIATE_NUM = os.getenv("ASSOCIATE_NUMBER", "02264236412")
BASE_URL      = os.getenv("BASE_URL",         "https://b8c1bb947168d5.lhr.life")   # Override with ngrok URL

# Hardcoded OTP: birthdate in DDMM format (09 December → 0912)
OTP = "0912"

# Publicly accessible MP3 for audio playback demo
AUDIO_URL = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-17.mp3"

client = plivo.RestClient(AUTH_ID, AUTH_TOKEN)


# ── Helper ─────────────────────────────────────────────────────────────────────
def xml_response(xml_str: str) -> Response:
    return Response(xml_str.strip(), mimetype="application/xml")


# ══════════════════════════════════════════════════════════════════════════════
# FRONTEND
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return render_template("index.html", base_url=BASE_URL)


@app.route("/make_call", methods=["POST"])
def make_call():
    """Initiate an outbound call via Plivo REST API."""
    data = request.get_json(silent=True) or request.form
    to_number = data.get("to_number", "").strip()

    if not to_number:
        return jsonify({"success": False, "error": "to_number is required"}), 400

    try:
        resp = client.calls.create(
            from_=PLIVO_NUMBER,
            to_=to_number,
            answer_url=f"{BASE_URL}/answer",
            answer_method="POST",
        )
        return jsonify({
            "success": True,
            "message": f"Call initiated to {to_number}",
            "request_uuid": getattr(resp, "request_uuid", str(resp)),
        })
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — OTP AUTHENTICATION
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/answer", methods=["GET", "POST"])
def answer():
    """
    Entry point when the call is answered.
    Prompt caller to enter their 4-digit OTP.
    """
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <GetDigits action="{BASE_URL}/verify_otp" method="POST"
               numDigits="4" timeout="10" retries="1">
        <Speak voice="MAN" language="en-US">
            Welcome to InspireWorks. To authenticate, please enter your
            4-digit O T P using your keypad.
        </Speak>
    </GetDigits>
    <Speak>We did not receive any input. Goodbye.</Speak>
</Response>"""
    return xml_response(xml)


@app.route("/verify_otp", methods=["GET", "POST"])
def verify_otp():
    """
    Validate the entered OTP.
    - Correct  → authentication success, redirect to IVR menu.
    - Incorrect → re-prompt immediately (loops until correct).
    """
    digits = request.form.get("Digits", "")

    if digits == OTP:
        # ✅ Authentication successful
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Speak voice="MAN" language="en-US">
        Authentication successful. Welcome to InspireWorks!
    </Speak>
    <Redirect method="POST">{BASE_URL}/ivr_menu</Redirect>
</Response>"""
    else:
        # ❌ Wrong OTP — loop back with inline GetDigits
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <GetDigits action="{BASE_URL}/verify_otp" method="POST"
               numDigits="4" timeout="10" retries="1">
        <Speak voice="MAN" language="en-US">
            Incorrect O T P. Please try again. Enter your 4-digit O T P.
        </Speak>
    </GetDigits>
    <Redirect method="POST">{BASE_URL}/answer</Redirect>
</Response>"""

    return xml_response(xml)


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — LEVEL 1 IVR: Language Selection
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/ivr_menu", methods=["GET", "POST"])
def ivr_menu():
    """
    Level 1 IVR — language selection.
    Press 1 → English
    Press 2 → Spanish
    """
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <GetDigits action="{BASE_URL}/ivr_level2" method="POST"
               numDigits="1" timeout="10" retries="1">
        <Speak voice="MAN" language="en-US">
            Please select your preferred language.
            Press 1 for English.
            Press 2 for Spanish.
        </Speak>
    </GetDigits>
    <Speak>No input received. Please try again.</Speak>
    <Redirect method="POST">{BASE_URL}/ivr_menu</Redirect>
</Response>"""
    return xml_response(xml)


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — LEVEL 2 IVR: Action Menu
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/ivr_level2", methods=["GET", "POST"])
def ivr_level2():
    """
    Level 2 IVR — action menu (language-aware).
    Press 1 → Play audio message
    Press 2 → Connect to live associate
    """
    digits = request.form.get("Digits", "")

    if digits == "1":
        lang = "en"
        greeting    = "You selected English."
        opt1        = "Press 1 to play an audio message."
        opt2        = "Press 2 to connect to a live associate."
        invalid_msg = "Invalid selection. Please try again."
    elif digits == "2":
        lang = "es"
        greeting    = "Ha seleccionado Español."
        opt1        = "Presione 1 para escuchar un mensaje de audio."
        opt2        = "Presione 2 para conectarse con un agente en vivo."
        invalid_msg = "Selección inválida. Por favor intente de nuevo."
    else:
        # Invalid language choice → loop back to language menu
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Speak voice="MAN" language="en-US">Invalid selection.</Speak>
    <Redirect method="POST">{BASE_URL}/ivr_menu</Redirect>
</Response>"""
        return xml_response(xml)

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Speak voice="MAN" language="en-US">{greeting}</Speak>
    <GetDigits action="{BASE_URL}/ivr_action?lang={lang}" method="POST"
               numDigits="1" timeout="10" retries="1">
        <Speak voice="MAN" language="en-US">
            {opt1}
            {opt2}
        </Speak>
    </GetDigits>
    <Speak voice="MAN" language="en-US">{invalid_msg}</Speak>
    <Redirect method="POST">{BASE_URL}/ivr_level2_retry?lang={lang}</Redirect>
</Response>"""
    return xml_response(xml)


@app.route("/ivr_level2_retry", methods=["GET", "POST"])
def ivr_level2_retry():
    """Re-present the Level 2 action menu (used after invalid input or timeout)."""
    lang = request.args.get("lang", "en")

    if lang == "es":
        opt1        = "Presione 1 para escuchar un mensaje de audio."
        opt2        = "Presione 2 para conectarse con un agente en vivo."
        invalid_msg = "Selección inválida. Por favor intente de nuevo."
    else:
        opt1        = "Press 1 to play an audio message."
        opt2        = "Press 2 to connect to a live associate."
        invalid_msg = "Invalid selection. Please try again."

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <GetDigits action="{BASE_URL}/ivr_action?lang={lang}" method="POST"
               numDigits="1" timeout="10" retries="1">
        <Speak voice="MAN" language="en-US">
            {opt1}
            {opt2}
        </Speak>
    </GetDigits>
    <Speak voice="MAN" language="en-US">{invalid_msg}</Speak>
    <Redirect method="POST">{BASE_URL}/ivr_level2_retry?lang={lang}</Redirect>
</Response>"""
    return xml_response(xml)


# ══════════════════════════════════════════════════════════════════════════════
# STEP 4 — Execute Selected Action
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/ivr_action", methods=["GET", "POST"])
def ivr_action():
    """
    Execute the chosen action:
    1 → Play MP3 audio file
    2 → Forward call to live associate
    """
    digits = request.form.get("Digits", "")
    lang   = request.args.get("lang", "en")

    if digits == "1":
        # ── Play audio message ────────────────────────────────────────────────
        if lang == "es":
            before = "Reproduciendo su mensaje de audio ahora. Por favor espere."
            after  = "Gracias por escuchar. ¡Hasta luego!"
        else:
            before = "Playing your audio message now. Please listen."
            after  = "Thank you for listening. Goodbye!"

        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Speak voice="MAN" language="en-US">{before}</Speak>
    <Play>{AUDIO_URL}</Play>
    <Speak voice="MAN" language="en-US">{after}</Speak>
</Response>"""

    elif digits == "2":
        # ── Connect to live associate ─────────────────────────────────────────
        if lang == "es":
            hold_msg = "Por favor espere mientras le conectamos con un agente en vivo."
        else:
            hold_msg = "Please hold while we connect you to a live associate."

        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Speak voice="MAN" language="en-US">{hold_msg}</Speak>
    <Dial callerId="{PLIVO_NUMBER}" timeout="30">
        <Number>{ASSOCIATE_NUM}</Number>
    </Dial>
    <Speak voice="MAN" language="en-US">
        We were unable to connect you. Goodbye.
    </Speak>
</Response>"""

    else:
        # ── Invalid input → retry Level 2 ────────────────────────────────────
        if lang == "es":
            msg = "Selección inválida. Por favor intente de nuevo."
        else:
            msg = "Invalid selection. Please try again."

        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Speak voice="MAN" language="en-US">{msg}</Speak>
    <Redirect method="POST">{BASE_URL}/ivr_level2_retry?lang={lang}</Redirect>
</Response>"""

    return xml_response(xml)


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)
