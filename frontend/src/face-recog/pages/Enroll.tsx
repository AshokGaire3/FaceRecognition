import { FormEvent, useEffect, useState } from "react";
import { API, captureFrame, postImages } from "../../api";
import ConsentGate, { hasStoredConsent } from "../components/ConsentGate";
import { FaceOverlay, useFaceCapture } from "../components/FaceCaptureView";

const ROLE_SUGGESTIONS = ["Owner", "Spouse", "Partner", "Child", "Parent", "Sibling", "Friend", "Guest", "Colleague"];

const ENROLL_FRAMES = 3;
const ENROLL_FRAME_GAP_MS = 120;

export default function Enroll() {
  const [consented, setConsented] = useState(hasStoredConsent);
  const [loading, setLoading] = useState(false);
  const { videoRef, bindVideo, ready, error, preview, retry } = useFaceCapture({
    active: consented,
    preview: consented && !loading,
  });
  const [name, setName] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState<{ type: "ok" | "err" | "info"; text: string } | null>(null);

  useEffect(() => {
    if (!consented) return;
    fetch(`${API}/users`)
      .then((r) => r.json())
      .then((users: unknown[]) => {
        if (users.length === 0) setRole("Owner");
      })
      .catch(() => {});
  }, [consented]);

  async function handleEnroll(e: FormEvent) {
    e.preventDefault();
    if (!videoRef.current || !ready || !name.trim() || !role.trim()) return;
    setLoading(true);
    setStatus({ type: "info", text: "Capturing… hold still" });

    try {
      const frames: Blob[] = [];
      for (let i = 0; i < ENROLL_FRAMES; i++) {
        if (i > 0) await new Promise((r) => setTimeout(r, ENROLL_FRAME_GAP_MS));
        setStatus({ type: "info", text: `Capturing frame ${i + 1} of ${ENROLL_FRAMES}…` });
        frames.push(await captureFrame(videoRef.current));
      }

      setStatus({ type: "info", text: "Processing face…" });
      const res = await postImages("/enroll", frames, { name: name.trim(), role: role.trim() });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Enrollment failed");

      setStatus({
        type: "ok",
        text: `${data.name} enrolled as ${data.role}. Saved locally — view or export from People.`,
      });
      setName("");
      setRole("");
    } catch (err) {
      setStatus({ type: "err", text: err instanceof Error ? err.message : "Enrollment failed" });
    } finally {
      setLoading(false);
    }
  }

  const canSubmit = consented && ready && name.trim() && role.trim() && !loading;

  return (
    <div className="page">
      <header className="page-header">
        <h1>Add a face</h1>
        <p>Enroll yourself or someone on this device — partner, family, a friend. Only a face embedding is saved.</p>
      </header>

      {!consented ? (
        <ConsentGate onAccepted={() => setConsented(true)} />
      ) : (
        <form className="enroll-form card" onSubmit={handleEnroll}>
          <div className="form-row">
            <div className="field">
              <label htmlFor="name">Name</label>
              <input
                id="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Shiv"
                autoComplete="name"
                required
              />
            </div>
            <div className="field">
              <label htmlFor="role">Relationship / label</label>
              <input
                id="role"
                list="role-suggestions"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                placeholder="e.g. Owner, Spouse, Child"
                required
              />
              <datalist id="role-suggestions">
                {ROLE_SUGGESTIONS.map((r) => (
                  <option key={r} value={r} />
                ))}
              </datalist>
            </div>
          </div>

          <FaceOverlay
            videoRef={videoRef}
            bindVideo={bindVideo}
            preview={preview}
            error={error}
            onRetryCamera={retry}
            hint="Center the face — mesh shows what gets embedded"
            compactLegend
          />

          <div className="actions">
            <button type="submit" className="primary" disabled={!canSubmit}>
              {loading ? "Saving…" : "Save face"}
            </button>
          </div>
        </form>
      )}

      {status && <div className={`status ${status.type}`}>{status.text}</div>}
    </div>
  );
}
