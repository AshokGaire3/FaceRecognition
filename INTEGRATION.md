# Integration Guide

Use this project as a **face auth feature** inside a larger app — via HTTP, Python import, or route mounting.
This covers the `face_recog` (identity) module; `emotion_recog` follows the same patterns via
`register_emotion_routes()` if you also want emotion/attention.

## Three integration modes

### 1. HTTP microservice (simplest)

Run the backend standalone. Your app calls REST endpoints.

```bash
cd backend && uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use the clients in `sdk/`:

- **Python:** `sdk/face_auth_client.py`
- **TypeScript:** `sdk/faceAuth.ts` (copy into your frontend)

```python
from sdk.face_auth_client import FaceAuthClient

client = FaceAuthClient("http://127.0.0.1:8000")
client.enroll("Jane", "user", ["f1.jpg", "f2.jpg"], external_id="user-42")
client.verify("selfie.jpg", expected_external_id="user-42")
```

### 2. Mount routes in your FastAPI app

```python
from fastapi import FastAPI
from app.factory import register_face_routes, register_emotion_routes

app = FastAPI()
register_face_routes(app, prefix="/face", enable_admin=False)
register_emotion_routes(app, prefix="/face")  # optional — skip if you don't need emotion/attention

# Your routes: /api/orders, /api/profile, etc.
# Face routes:  /face/enroll, /face/verify, ...
# Emotion route: /face/emotion/analyze
```

Or mount a full sub-app:

```python
from app.factory import create_app

host = FastAPI()
host.mount("/face", create_app(enable_emotion=False))
```

Set `API_PREFIX=/face` in `.env` when running standalone with a path prefix.

### 3. Import the service directly (no HTTP)

Best when face auth lives in the same Python process as your main backend.

```python
from app.models.db import SessionLocal
from app.face_recog.services import face_auth

db = SessionLocal()
result = face_auth.verify(
    db,
    image_bytes,
    expected_external_id="user-42",  # 1:1 login
    require_liveness=True,
)
if result.access == "granted":
    # issue session token for result.external_id
    ...
```

## Link to your user system

Pass your app's user ID as `external_id` on enroll. Look it up on verify.

| Action | Field | Example |
|--------|-------|---------|
| Enroll | `external_id` | Your DB user id `"usr_abc123"` |
| 1:1 login | `expected_external_id` | Verify face matches that user only |
| Lookup | `GET /users/by-external/{id}` | Check if face template exists |

Re-enrolling with the same `external_id` updates name/role and adds a new template.

## Typical flows

**Sign-up with face:**
1. Create user in your DB → get `user_id`
2. `POST /enroll` with `external_id=user_id` + webcam frames

**Login with face:**
1. User enters email → you know `user_id`
2. Blink liveness via `POST /verify/liveness` (poll every 500ms)
3. `POST /verify` with `expected_external_id=user_id`
4. On `access: granted` → create your app session/JWT

**Kiosk / 1:N unlock:**
1. `POST /verify` without `expected_external_id` — matches any enrolled user

## Config for embedding

```env
API_PREFIX=/face
ENABLE_EMOTION_ROUTES=false
ENABLE_ADMIN_ROUTES=false
CORS_ORIGINS=["https://yourapp.com"]
```

Disable emotion/admin routes in production if you only need enroll + verify.

## What you own vs what this provides

| Your app | This feature |
|----------|--------------|
| User accounts, JWT, sessions | Face templates (embeddings only) |
| Business logic, UI shell | Detect, anti-spoof, blink, match |
| `external_id` mapping | `user_id` + similarity score |

## File map for integrators

```
backend/app/face_recog/services/face_auth.py   ← core identity logic (import this)
backend/app/emotion_recog/services/state.py    ← core emotion/attention logic
backend/app/factory.py                          ← mount routes or create app
sdk/face_auth_client.py                         ← Python HTTP client
sdk/faceAuth.ts                                 ← TypeScript HTTP client
```
