# Face Recognition — Dev Guide

Phone-style face unlock: enrolled users get access via webcam. Emotion/attention is a separate UX layer.

## Stack

| Layer | Tech |
|-------|------|
| Backend | Python 3.11, FastAPI, InsightFace (ArcFace), SQLite |
| Frontend | React, Vite, browser webcam |
| Identity | 512-d L2-normalized embeddings, cosine similarity |
| Liveness | MiniFASNet anti-spoof + EAR blink |
| State | DeepFace emotion + landmark attention proxy |

## Rules

1. **Embeddings only** — store `float32[512]` in `FaceTemplate.embedding`, never raw photos
2. **Fail closed** — no face, failed liveness, or no match → deny
3. **Minimal diffs** — extend `pipeline/`, `routes/`, `storage/`; don't add parallel systems
4. **Emotion is UX** — access uses identity + liveness only

## Key modules

```
backend/app/
  services/face_auth.py     Core logic — import for non-HTTP integration
  factory.py                create_face_app() / register_face_routes()
  pipeline/                 detector, antispoof, liveness, matcher
  storage/repository.py     Gallery, enroll, verify_refine, external_id
  routes/                   Thin HTTP wrappers over face_auth service
sdk/                        Python + TypeScript HTTP clients
```

Integrators link host users via `external_id`. Use `expected_external_id` on verify for 1:1 login.

**Verify flow:** detect → anti-spoof → blink → match → optional `verify_refine` template (similarity ≥ 0.55, max 3/user)

**Matching:** `dot(a, b)` on normalized vectors; threshold default `0.40`

## When editing

- Reuse `extract_largest_face()` and `get_embedding()` for new face pipelines
- Log security to `VerifyLog`, state to `StateLog`
- Require consent before new biometric collection
- Don't use emotion for access control
- Don't add JWT/OAuth/cloud vector DB unless asked
- Don't use dlib/face_recognition — InsightFace ArcFace is the standard here

## Limitations

- 2D webcam only
- Threshold needs per-deployment tuning (`scripts/tune_threshold.py`)
- DeepFace adds cold-start latency on first emotion call

