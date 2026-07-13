import { useEffect, useState } from "react";
import { captureFrame, postImage } from "../../api";
import { FaceOverlay, useFaceCapture } from "../../face-recog/components/FaceCaptureView";

interface StateResult {
  presence: string;
  emotion?: string;
  attention?: string;
  attention_score?: number;
  name?: string;
  role?: string;
  access?: string;
  similarity?: number;
}

export default function LiveMode() {
  const { videoRef, bindVideo, ready, error, preview, retry } = useFaceCapture({ previewIntervalMs: 900 });
  const [state, setState] = useState<StateResult | null>(null);
  const [running, setRunning] = useState(true);

  useEffect(() => {
    if (!ready || !running || !videoRef.current) return;
    let cancelled = false;

    const tick = async () => {
      if (cancelled || !videoRef.current) return;
      try {
        const blob = await captureFrame(videoRef.current);
        const res = await postImage("/emotion/analyze", blob, { identify: "true" });
        const data = await res.json();
        if (!cancelled) setState(data);
      } catch {
        /* ignore */
      }
    };

    const id = setInterval(tick, 1500);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [ready, running, videoRef]);

  const modeLabel =
    state?.attention === "distracted"
      ? "Simplified UI — distraction detected"
      : state?.attention === "away"
        ? "Away mode — look at the camera"
        : state?.emotion === "stressed"
          ? "Wellness hint — consider a short break"
          : "Standard mode";

  return (
    <div className="card">
      <h1>User Mode</h1>
      <p>Live emotion and attention detection combined with identity when enrolled.</p>

      <FaceOverlay videoRef={videoRef} bindVideo={bindVideo} preview={preview} error={error} onRetryCamera={retry} />

      <button type="button" className="secondary" onClick={() => setRunning((r) => !r)}>
        {running ? "Pause analysis" : "Resume analysis"}
      </button>

      {state && (
        <div className="grid-2" style={{ marginTop: "1rem" }}>
          <div className="status info">
            <strong>Presence:</strong> {state.presence}
            <br />
            <strong>Emotion:</strong> {state.emotion ?? "—"}
            <br />
            <strong>Attention:</strong> {state.attention ?? "—"}
            {state.attention_score != null && ` (${(state.attention_score * 100).toFixed(0)}%)`}
          </div>
          <div className={`status ${state.access === "granted" ? "ok" : state.presence === "absent" ? "info" : "err"}`}>
            <strong>Identity:</strong> {state.name ?? "Unknown"}
            <br />
            <strong>Role:</strong> {state.role ?? "—"}
            <br />
            <strong>Access:</strong> {state.access ?? "—"}
          </div>
        </div>
      )}

      {state?.presence === "present" && (
        <div className="status ok" style={{ marginTop: "0.75rem" }}>
          Active mode: {modeLabel}
        </div>
      )}
    </div>
  );
}
