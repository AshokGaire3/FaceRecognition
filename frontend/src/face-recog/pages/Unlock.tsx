import { useCallback, useEffect, useRef, useState } from "react";
import { API, captureFrame, postImage, randomSessionId } from "../../api";
import { FaceOverlay, useFaceCapture } from "../components/FaceCaptureView";
import { hashColor, initials } from "../../lib/avatar";

interface EnrolledPerson {
  id: string;
  name: string;
  role: string;
}

interface VerifyResult {
  access: string;
  name?: string;
  role?: string;
  similarity?: number;
  confidence?: number;
  liveness_hint?: string;
  liveness_score?: number;
}

export default function Unlock() {
  const [enrolled, setEnrolled] = useState<EnrolledPerson[]>([]);
  const { videoRef, bindVideo, ready, error, preview, retry } = useFaceCapture({
    previewIntervalMs: 800,
    identify: enrolled.length > 0,
  });
  const sessionId = useRef(randomSessionId());
  const [livenessOk, setLivenessOk] = useState(false);
  const [result, setResult] = useState<VerifyResult | null>(null);
  const [hint, setHint] = useState("Look at the camera");

  const liveMatch = preview?.match?.recognized ? preview.match : null;

  const loadEnrolled = useCallback(() => {
    fetch(`${API}/users`)
      .then((r) => r.json())
      .then((users: { id: string; name: string; role: string }[]) =>
        setEnrolled(users.map((u) => ({ id: u.id, name: u.name, role: u.role }))),
      )
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadEnrolled();
  }, [loadEnrolled, result]);

  useEffect(() => {
    if (result?.access === "granted") return;
    if (livenessOk && liveMatch?.name) {
      setHint(`Matched ${liveMatch.name} — tap Unlock`);
    } else if (liveMatch?.name) {
      setHint(`${liveMatch.name} recognized — blink to unlock`);
    } else if (livenessOk) {
      setHint("Blink OK — show an enrolled face");
    } else if (preview?.detected) {
      setHint("Face not in gallery — blink if you are enrolled");
    } else {
      setHint("Look at the camera and blink once");
    }
  }, [livenessOk, liveMatch, preview?.detected, result]);

  const resetLiveness = useCallback(async () => {
    const form = new FormData();
    form.append("session_id", sessionId.current);
    await fetch("/api/verify/reset-liveness", { method: "POST", body: form });
    sessionId.current = randomSessionId();
    setLivenessOk(false);
    setResult(null);
  }, []);

  useFaceLivenessPoll(videoRef, ready, sessionId, (passed) => {
    setLivenessOk(passed);
  });

  async function handleUnlock() {
    if (!videoRef.current) return;
    setResult(null);
    const blob = await captureFrame(videoRef.current);
    const res = await postImage("/verify", blob, {
      session_id: sessionId.current,
      require_liveness: "true",
    });
    const data = await res.json();
    setResult(data);
    if (data.access === "granted") {
      const form = new FormData();
      form.append("session_id", sessionId.current);
      await fetch("/api/verify/reset-liveness", { method: "POST", body: form });
      sessionId.current = randomSessionId();
      setLivenessOk(false);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <h1>Face unlock</h1>
        <p>Matches your live face against anyone saved on this device.</p>
      </header>

      {enrolled.length > 0 ? (
        <div className="recognizes-panel">
          <h2>Recognizes</h2>
          <ul className="recognizes-list">
            {enrolled.map((p) => (
              <li
                key={p.id}
                className={
                  liveMatch?.user_id === p.id || (result?.access === "granted" && result.name === p.name)
                    ? "matched"
                    : ""
                }
              >
                <span className="avatar" style={{ background: hashColor(p.name) }}>
                  {initials(p.name)}
                </span>
                <span className="recognizes-name-wrap">
                  <span className="recognizes-name">{p.name}</span>
                  <span className="recognizes-role">{p.role}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <div className="status info">No faces enrolled yet — add someone on the Enroll page first.</div>
      )}

      <div className="steps">
        <span className={`step ${liveMatch ? "done" : preview?.detected ? "active" : ""}`}>1 · Recognize</span>
        <span className={`step ${livenessOk ? "done" : liveMatch ? "active" : ""}`}>2 · Blink</span>
        <span className={`step ${livenessOk && liveMatch ? "active" : ""}`}>3 · Unlock</span>
      </div>

      <div className="card unlock-card">
        <FaceOverlay
          videoRef={videoRef}
          bindVideo={bindVideo}
          preview={preview}
          error={error}
          onRetryCamera={retry}
          showHint={false}
          compactLegend
        />

        {liveMatch && (
          <div className="live-match">
            Live match: <strong>{liveMatch.name}</strong> · {liveMatch.role}
            {liveMatch.similarity != null && ` (${(liveMatch.similarity * 100).toFixed(0)}%)`}
          </div>
        )}

        <div className={`liveness-bar ${livenessOk ? "ok" : liveMatch ? "match" : ""}`}>{hint}</div>

        <div className="actions">
          <button
            type="button"
            className="primary"
            onClick={handleUnlock}
            disabled={!ready || !livenessOk || enrolled.length === 0}
          >
            Unlock
          </button>
          <button type="button" className="secondary" onClick={resetLiveness}>
            Start over
          </button>
        </div>
      </div>

      {result && (
        <div className={`result-card ${result.access === "granted" ? "granted" : "denied"}`}>
          {result.access === "granted" ? (
            <>
              <p className="result-title">Welcome, {result.name}</p>
              <p className="result-meta">
                {result.role}
                {result.similarity != null && ` · ${(result.similarity * 100).toFixed(0)}% match`}
              </p>
            </>
          ) : (
            <>
              <p className="result-title">Not recognized</p>
              <p className="result-meta">
                {result.liveness_hint ?? "Face not in enrolled gallery"}
                {result.similarity != null && ` · closest ${(result.similarity * 100).toFixed(0)}%`}
              </p>
            </>
          )}
        </div>
      )}
    </div>
  );
}

function useFaceLivenessPoll(
  videoRef: React.RefObject<HTMLVideoElement | null>,
  ready: boolean,
  sessionId: React.RefObject<string>,
  onUpdate: (passed: boolean) => void,
) {
  const onLiveness = useRef(onUpdate);
  onLiveness.current = onUpdate;
  const inFlight = useRef(false);

  useEffect(() => {
    if (!ready || !videoRef.current) return;
    let cancelled = false;

    const tick = async () => {
      if (cancelled || !videoRef.current || inFlight.current) return;
      inFlight.current = true;
      try {
        const blob = await captureFrame(videoRef.current);
        const res = await postImage("/verify/liveness", blob, { session_id: sessionId.current });
        const data = await res.json();
        if (!cancelled) onLiveness.current(data.liveness_passed);
      } catch {
        /* ignore */
      } finally {
        inFlight.current = false;
      }
    };

    const id = setInterval(tick, 650);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [ready, videoRef, sessionId]);
}
