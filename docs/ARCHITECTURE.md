# Architecture

One backend process, one frontend app, two feature modules. The split exists so
identity code and emotion/attention code can be read, tested, and extended
independently — without running two separate servers or duplicating the face
detector.

## Why one app, two modules (not two apps)

Emotion/attention analysis needs a detected face (bounding box + landmarks)
before it can do anything. Rather than standing up a second face detector
(different model, different weights, extra cold-start latency) just to keep
the two capabilities in separate deployables, `emotion_recog` reuses
`face_recog`'s already-loaded InsightFace detector and, when identify=true,
its user gallery — in-process, as a plain Python import. This keeps the app
simple to run (one `uvicorn`, one `npm run dev`) while still keeping the two
concerns in clearly separate folders.

## Module boundary

```
backend/app/
  face_recog/       identity — enroll, verify, liveness, anti-spoof
  emotion_recog/     emotion + attention — depends on face_recog, never the reverse
  models/, storage/  shared SQLAlchemy tables + repository (both modules read/write here)
  factory.py          wires both modules' routers onto one FastAPI app

frontend/src/
  face-recog/         Enroll, Unlock, Dashboard pages + shared capture components
  emotion-recog/       Live mode page — reuses face-recog's FaceCaptureView/useWebcam
```

**Rule:** `face_recog` must never import from `emotion_recog`. `emotion_recog` may
import from `face_recog` (detector, matcher, gallery lookups). This keeps identity
— the security-relevant path — free of any dependency on the UX-only emotion layer.

## Request flow — emotion/attention with identity

```
LiveMode.tsx --POST /emotion/analyze--> emotion_recog/routes/analyze.py
                                            |
                                            v
                                  emotion_recog/services/state.py
                                    |                    |
                          face_recog/pipeline/    emotion_recog/pipeline/
                          detector.py, matcher.py  emotion.py, attention.py
                                    |
                                    v
                          storage/repository.py (shared gallery + StateLog)
```

Emotion/attention is never used to grant or deny access — `face_recog/services/face_auth.py`
(the `verify()` path) has no dependency on anything in `emotion_recog`.

## Extending this

- New identity capability (e.g. a new matching strategy) → add to `face_recog/pipeline/`
  or `face_recog/services/`, expose via `face_recog/routes/` if it needs an HTTP surface.
- New emotion/attention signal → add to `emotion_recog/pipeline/`, wire into
  `emotion_recog/services/state.py`.
- A third capability (e.g. age estimation) → same pattern: its own
  `app/<feature>_recog/{pipeline,routes,services}` folder, importing from
  `face_recog` if it needs a detected face, never the other way around.
