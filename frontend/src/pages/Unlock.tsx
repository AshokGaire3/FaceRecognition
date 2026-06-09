import { useCallback, useEffect, useRef, useState } from "react";
import { captureFrame, postImage, randomSessionId } from "../api";
import { useWebcam, WebcamVideo } from "../hooks/useWebcam";

interface VerifyResult {
  access: string;
  user_id?: string;
  name?: string;
  role?: string;
  similarity?: number;
  confidence?: number;
  liveness_passed?: boolean;
  liveness_score?: number;
  liveness_hint?: string;
}

export default function Unlock() {
  const { videoRef, ready, error } = useWebcam();
  const sessionId = useRef(randomSessionId());
  const [livenessOk, setLivenessOk] = useState(false);
  const [result, setResult] = useState<VerifyResult | null>(null);
  const [hint, setHint] = useState("Blink once to verify liveness, then unlock");

  const resetLiveness = useCallback(async () => {
    const form = new FormData();
    form.append("session_id", sessionId.current);
    await fetch("/api/verify/reset-liveness", { method: "POST", body: form });
    sessionId.current = randomSessionId();
    setLivenessOk(false);
    setHint("Blink once to verify liveness, then unlock");
  }, []);

  useEffect(() => {
    if (!ready || !videoRef.current) return;
    let cancelled = false;

    const tick = async () => {
      if (cancelled || !videoRef.current) return;
      try {
        const blob = await captureFrame(videoRef.current);
        const res = await postImage("/verify/liveness", blob, { session_id: sessionId.current });
        const data = await res.json();
        if (!cancelled) {
          setLivenessOk(data.liveness_passed);
          if (!data.liveness_passed) {
            setHint("Please blink naturally…");
          } else {
            setHint("Liveness verified — tap Unlock");
          }
        }
      } catch {
        /* ignore frame errors */
      }
    };

    const id = setInterval(tick, 500);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [ready, videoRef]);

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
      await resetLiveness();
    }
  }

  return (
    <div className="card">
      <h1>Unlock</h1>
      <p>
        Phone-style face unlock with passive anti-spoof and blink liveness. Admin and user roles are
        returned on match.
      </p>

      <div className="video-wrap">
        <WebcamVideo videoRef={videoRef} />
      </div>
      {error && <div className="status err">{error}</div>}

      <div className={`status ${livenessOk ? "ok" : "info"}`}>{hint}</div>

      <button onClick={handleUnlock} disabled={!ready || !livenessOk}>
        Unlock
      </button>
      <button type="button" className="secondary" onClick={resetLiveness}>
        Reset liveness
      </button>

      {result && (
        <div className={`status ${result.access === "granted" ? "ok" : "err"}`}>
          {result.access === "granted" ? (
            <>
              Access granted — {result.name} ({result.role})
              {result.similarity != null && ` · similarity ${(result.similarity * 100).toFixed(1)}%`}
              {result.confidence != null && ` · confidence ${(result.confidence * 100).toFixed(0)}%`}
            </>
          ) : (
            <>
              Access denied
              {result.liveness_hint && ` — ${result.liveness_hint}`}
              {result.similarity != null && ` · best match ${(result.similarity * 100).toFixed(1)}%`}
              {result.liveness_score != null && ` · liveness ${result.liveness_score.toFixed(2)}`}
            </>
          )}
        </div>
      )}

      {result?.access === "granted" && result.role === "admin" && (
        <div className="status info" style={{ marginTop: "0.5rem" }}>
          Admin dashboard unlocked — full system access.
        </div>
      )}
      {result?.access === "granted" && result.role === "user" && (
        <div className="status info" style={{ marginTop: "0.5rem" }}>
          User mode — standard access only.
        </div>
      )}
    </div>
  );
}
