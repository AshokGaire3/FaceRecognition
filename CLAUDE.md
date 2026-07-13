# Face Recognition — Dev Guide

Phone-style face unlock: enrolled users get access via webcam. One backend, one
frontend, two feature modules inside: **face_recog** (identity) and
**emotion_recog** (emotion/attention — a separate UX layer, never access control).

## Stack

| Layer | Tech |
|-------|------|
| Backend | Python 3.11, FastAPI, InsightFace (ArcFace), SQLite |
| Frontend | React, Vite, browser webcam |
| Identity | 512-d L2-normalized embeddings, cosine similarity |
| Liveness | MiniFASNet anti-spoof + EAR blink |
| Emotion/attention | DeepFace emotion + landmark attention proxy, reuses face_recog's detector |

## Rules

1. **Embeddings only** — store `float32[512]` in `FaceTemplate.embedding`, never raw photos
2. **Fail closed** — no face, failed liveness, or no match → deny
3. **Keep the module boundary** — identity code lives in `app/face_recog/`,
   emotion/attention in `app/emotion_recog/`. `emotion_recog` may import from
   `face_recog` (detector, matcher, gallery); `face_recog` must never import
   from `emotion_recog`.
4. **Minimal diffs** — extend the relevant module's `pipeline/`, `routes/`,
   `services/`; don't add parallel systems
5. **Emotion is UX** — access uses identity + liveness only, never emotion/attention

## Key modules

```
backend/app/
  face_recog/
    services/face_auth.py     Core identity logic — import for non-HTTP integration
    pipeline/                 detector, antispoof, liveness, matcher, mesh, preview, sessions
    routes/                   Thin HTTP wrappers over face_auth service (enroll/verify/detect/users)
  emotion_recog/
    services/state.py         analyze_state() — reuses face_recog's detector + gallery
    pipeline/                 emotion.py (DeepFace), attention.py (landmark head-pose proxy)
    routes/analyze.py         POST /emotion/analyze
  models/                     Shared SQLAlchemy tables (User, FaceTemplate, VerifyLog, StateLog) + schemas
  storage/repository.py       Shared data access — gallery, enroll, verify_refine, external_id, state log
  factory.py                  create_app() / register_face_routes() / register_emotion_routes()
sdk/                          Python + TypeScript HTTP clients (identity API)

frontend/src/
  face-recog/
    pages/                    Enroll, Unlock, Dashboard
    components/               ConsentGate, FaceCaptureView (shared webcam + live preview overlay)
    lib/faceOverlay.ts        Canvas drawing for bbox/landmarks/alignment on the preview
  emotion-recog/
    pages/LiveMode.tsx        Reuses face-recog's FaceCaptureView; hits POST /emotion/analyze
  hooks/useWebcam.tsx         Camera stream lifecycle (permissions, retry, <video> binding)
  lib/avatar.ts               initials()/hashColor() for avatar chips
  api.ts                      API base + frame capture/upload helpers
  index.css                   Design tokens (:root) + all component styles — no CSS-in-JS
```

**Frontend conventions:**
- Monochrome only — grayscale tokens in `index.css` `:root` (`--bg`/`--surface`/`--text`/`--border`…), no hue
  accents (no blue/green/red). Distinguish states via inversion (white-filled = granted/matched), icon glyphs
  (✓ / ✕ / !), or border style — not color.
- Reuse `useFaceCapture` + `FaceOverlay` from `face-recog/components/FaceCaptureView.tsx` for any new
  camera-driven view, same as `emotion-recog`'s `LiveMode` does
- Style through semantic classes already in `index.css` (`.card`, `.status`, `.badge`, `.avatar`…); avoid inline
  `style=` for anything reusable

Integrators link host users via `external_id`. Use `expected_external_id` on verify for 1:1 login.

**Verify flow:** detect → anti-spoof → blink → match → optional `verify_refine` template (similarity ≥ 0.55, max 3/user)

**Matching:** `dot(a, b)` on normalized vectors; threshold default `0.40`

**Emotion/attention flow:** detect (via face_recog's detector) → DeepFace emotion → landmark-based attention → optional identity match against the same gallery

## When editing

- Reuse `extract_largest_face()` and `get_embedding()` (`app/face_recog/pipeline/detector.py`) for any new pipeline that needs a face
- Log security events to `VerifyLog`, emotion/attention to `StateLog`
- Require consent before new biometric collection
- Don't use emotion for access control
- Don't add JWT/OAuth/cloud vector DB unless asked
- Don't use dlib/face_recognition — InsightFace ArcFace is the standard here

## Limitations

- 2D webcam only
- Threshold needs per-deployment tuning (`scripts/tune_threshold.py`)
- DeepFace adds cold-start latency on first emotion call
