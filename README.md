# Face Recognition

Webcam face unlock (enroll + verify, with anti-spoof and blink liveness) plus an
optional live emotion/attention mode. One backend, one frontend — organized
internally into two feature modules so each capability stays easy to reason
about on its own:

- **`backend/app/face_recog/`** — identity: enroll, verify, liveness, anti-spoof
- **`backend/app/emotion_recog/`** — emotion + attention (UX only, never used for access)

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the two modules relate,
and [INTEGRATION.md](INTEGRATION.md) for embedding this in a larger app.

## Run

**Backend** (Python 3.11):

```bash
cd backend
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Frontend**:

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

# Or import the service directly in your own FastAPI app
from app.face_recog.services import face_auth
result = face_auth.verify(db, image_bytes, expected_external_id="your-user-id")
```

Client libraries: `sdk/face_auth_client.py`, `sdk/faceAuth.ts`

## App pages

1. **Enroll** — name, role, 3 frames
2. **Unlock** — blink, then verify
3. **Live mode** — emotion/attention (UX only, not access control), identity when enrolled
4. **Dashboard** — manage users, PCA plot of embeddings

## Config

`backend/.env` (all optional):

```env
MATCH_THRESHOLD=0.40
MODEL_NAME=buffalo_l
API_PREFIX=                    # e.g. /face when embedded
ENABLE_EMOTION_ROUTES=true
ENABLE_ADMIN_ROUTES=true
```

## API

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/enroll` | Register user (`external_id` optional) |
| POST | `/verify` | Unlock (`expected_external_id` for 1:1 login) |
| POST | `/verify/liveness` | Blink tracking |
| POST | `/emotion/analyze` | Presence + emotion + attention (+ identity when enrolled) |
| GET | `/users/by-external/{id}` | Lookup by your app's user id |
| GET | `/health` | Status |

Full list and integration patterns: [INTEGRATION.md](INTEGRATION.md)
