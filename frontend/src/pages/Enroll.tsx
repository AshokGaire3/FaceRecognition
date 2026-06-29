import { FormEvent, useState } from "react";
import { captureFrame, postImages } from "../api";
import { FaceOverlay, useFaceCapture } from "../components/FaceCaptureView";

export default function Enroll() {
  const { videoRef, ready, error, preview } = useFaceCapture();
  const [name, setName] = useState("");
  const [role, setRole] = useState<"admin" | "user">("user");
  const [consent, setConsent] = useState(false);
  const [status, setStatus] = useState<{ type: "ok" | "err" | "info"; text: string } | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleEnroll(e: FormEvent) {
    e.preventDefault();
    if (!videoRef.current || !ready) return;
    setLoading(true);
    setStatus({ type: "info", text: "Capturing frames… look slightly left and right" });

    try {
      const frames: Blob[] = [];
      for (let i = 0; i < 5; i++) {
        await new Promise((r) => setTimeout(r, 400));
        frames.push(await captureFrame(videoRef.current));
      }

      const res = await postImages("/enroll", frames, { name, role });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Enrollment failed");

      setStatus({ type: "ok", text: data.message });
    } catch (err) {
      setStatus({ type: "err", text: err instanceof Error ? err.message : "Enrollment failed" });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card">
      <h1>Enroll Face</h1>
      <p>Register an admin or user by capturing facial features. Only a 512-d embedding is stored — no photo.</p>

      <div className="consent">
        <label>
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} /> I consent to
          storing a biometric face template locally on this device for unlock and mode detection.
        </label>
      </div>

      <form onSubmit={handleEnroll}>
        <label htmlFor="name">Name</label>
        <input id="name" value={name} onChange={(e) => setName(e.target.value)} required />

        <label htmlFor="role">Role</label>
        <select id="role" value={role} onChange={(e) => setRole(e.target.value as "admin" | "user")}>
          <option value="admin">Admin</option>
          <option value="user">User</option>
        </select>

        <FaceOverlay
          videoRef={videoRef}
          preview={preview}
          error={error}
          hint="Align your face — yellow dots show the geometry used for embedding"
        />

        <button type="submit" disabled={!consent || !ready || loading || !name.trim()}>
          {loading ? "Enrolling…" : "Enroll"}
        </button>
      </form>

      {status && <div className={`status ${status.type}`}>{status.text}</div>}
    </div>
  );
}
