# InspireWorks IVR Demo — Plivo Voice API
# Plivo Credentials have been removed
A multi-level IVR system built with **Python + Flask + Plivo API**, featuring:

- Outbound call initiation via Plivo REST API
- OTP authentication via DTMF input (loops until correct)
- Level 1 IVR: Language selection (English / Spanish)
- Level 2 IVR: Play audio message **or** connect to a live associate
- Simple web UI to trigger calls

---

## Call Flow

```
Outbound Call Initiated
        │
        ▼
┌─────────────────────┐
│  OTP Authentication │  ◄─── loops on wrong OTP
│  Enter 4-digit OTP  │
└────────┬────────────┘
         │ correct OTP
         ▼
┌─────────────────────┐
│  Level 1 — Language │
│  1: English         │
│  2: Spanish         │
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  Level 2 — Action   │
│  1: Play audio      │
│  2: Live associate  │
└─────────────────────┘
```

---

## Prerequisites

- Python 3.9+
- A Plivo account (credentials provided below)
- [ngrok](https://ngrok.com/) (free) — exposes your local server to the internet so Plivo can reach your webhooks

---

## Setup Instructions

### 1. Clone / unzip the project

```bash
cd plivo_ivr
```

### 2. Create a virtual environment & install dependencies

```bash
python -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` — the credentials are pre-filled. You only **need** to update `BASE_URL` after starting ngrok (see Step 5).

```
PLIVO_NUMBER      = +912264232030
ASSOCIATE_NUMBER  = 02264236412
BASE_URL          = https://<your-ngrok-subdomain>.ngrok-free.app
```

### 4. Start the Flask server

```bash
python app.py
```

The server will run on `http://localhost:5000`.

### 5. Expose your server with ngrok

In a **separate terminal**:

```bash
ngrok http 5000
```

Copy the `https://` forwarding URL (e.g. `https://abc123.ngrok-free.app`) and update `BASE_URL` in your `.env` file, then **restart** `app.py`.

---

## Running & Testing

### Option A — Web UI

1. Open `http://localhost:5000` in your browser.
2. Enter your phone number (with country code, e.g. `+919876543210`).
3. Click **Initiate Call**.
4. Answer the call on your phone and follow the IVR prompts.

### Option B — CLI / curl

```bash
curl -X POST http://localhost:5000/make_call \
     -H "Content-Type: application/json" \
     -d '{"to_number": "+919876543210"}'
```

---

## IVR Interaction Guide

| Step | Prompt | Input |
|------|--------|-------|
| OTP  | "Enter your 4-digit OTP" | `0912` (correct) or any wrong value to test retry |
| Level 1 | "Press 1 for English, Press 2 for Spanish" | `1` or `2` |
| Level 2 | "Press 1 to play audio, Press 2 for associate" | `1` or `2` |

> **OTP** = `0912` (birthdate 09 December in DDMM format, hardcoded in `app.py`)

---

## Webhook Endpoints

| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Web UI |
| `/make_call` | POST | Initiate outbound call |
| `/answer` | POST | Call answered → prompt OTP |
| `/verify_otp` | POST | Validate OTP input |
| `/ivr_menu` | POST | Level 1 — language selection |
| `/ivr_level2` | POST | Level 2 — action menu |
| `/ivr_level2_retry` | POST | Retry Level 2 on invalid input |
| `/ivr_action` | POST | Execute: play audio or transfer call |

---

## Project Structure

```
plivo_ivr/
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .env                    # Your local config (git-ignored)
├── templates/
│   └── index.html          # Web UI
└── README.md
```

---



---

## Troubleshooting

**Plivo can't reach my webhooks**
→ Make sure ngrok is running and `BASE_URL` in `.env` matches the ngrok URL exactly (no trailing slash). Restart `app.py` after any `.env` change.

**"Authentication error" from Plivo**
→ Double-check `PLIVO_AUTH_ID` and `PLIVO_AUTH_TOKEN` in `.env`.

**Call connects but IVR doesn't respond**
→ Check the Flask console for errors. Ensure ngrok tunnel is active.

**Audio doesn't play**
→ The default audio URL points to a publicly hosted MP3. Swap `AUDIO_URL` in `app.py` for any other public MP3 link if needed.

**if call is not received even after clicking call**
→ that means the pipeline is broken, how to fix?
→ run : py -3.11 -m pip install -r requirements.txt  (and)  py -3.11 app.py in one git bash terminal
→ run : ssh -R 80:localhost:5000 nokey@localhost.run  in another git bash terminal
→ note the url created above the big QR code (like : https://b8c1bb947168d5.lhr.life)
→ update this url in app.py at BASE_URL declaration