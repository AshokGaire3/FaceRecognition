# Face Recognition

Embeddable face auth feature: enroll users, verify with anti-spoof + blink liveness, optional emotion/attention mode.

Designed to plug into a larger app as a **standalone service**, **mounted FastAPI routes**, or **direct Python import**. See [INTEGRATION.md](INTEGRATION.md).

## Run

**Backend** (Python 3.11):

```bash
cd backend
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Frontend** (demo UI):

```bash
cd frontend && npm install && npm run dev
```

Open http://localhost:5173 — API docs at http://127.0.0.1:8000/docs

## Quick integration

```python
# HTTP client
from sdk.face_auth_client import FaceAuthClient
client = FaceAuthClient("http://127.0.0.1:8000")
client.enroll("Jane", "user", ["f1.jpg"], external_id="your-user-id")

# Or import service in your FastAPI app
from app.services import face_auth
result = face_auth.verify(db, image_bytes, expected_external_id="your-user-id")
```

Client libraries: `sdk/face_auth_client.py`, `sdk/faceAuth.ts`

## Demo UI flows

1. **Enroll** — name, role, 5 frames
2. **Unlock** — blink, then verify
3. **User Mode** — emotion/attention (UX only, not access control)
4. **Dashboard** — manage users, PCA plot

## Config

`backend/.env` (all optional):

```env
MATCH_THRESHOLD=0.40
MODEL_NAME=buffalo_l
API_PREFIX=                  # e.g. /face when embedded
ENABLE_STATE_ROUTES=true
ENABLE_ADMIN_ROUTES=true
```

## API

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/enroll` | Register user (`external_id` optional) |
| POST | `/verify` | Unlock (`expected_external_id` for 1:1 login) |
| POST | `/verify/liveness` | Blink tracking |
| GET | `/users/by-external/{id}` | Lookup by your app's user id |
| GET | `/health` | Status |

Full list and integration patterns: [INTEGRATION.md](INTEGRATION.md)
