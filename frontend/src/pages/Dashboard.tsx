import { useCallback, useEffect, useRef, useState } from "react";
import { API } from "../api";

interface User {
  id: string;
  external_id?: string;
  name: string;
  role: string;
  template_count: number;
  created_at: string;
}

interface VizPoint {
  user_id: string;
  name: string;
  role: string;
  x: number;
  y: number;
}

export default function Dashboard() {
  const [users, setUsers] = useState<User[]>([]);
  const [points, setPoints] = useState<VizPoint[]>([]);
  const [threshold, setThreshold] = useState(0.4);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const load = useCallback(async () => {
    const [uRes, vRes] = await Promise.all([fetch(`${API}/users`), fetch(`${API}/users/embeddings/viz`)]);
    setUsers(await uRes.json());
    const viz = await vRes.json();
    setPoints(viz.points);
    setThreshold(viz.threshold);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || points.length === 0) return;
    const ctx = canvas.getContext("2d")!;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const xs = points.map((p) => p.x);
    const ys = points.map((p) => p.y);
    const pad = 40;
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);
    const rangeX = maxX - minX || 1;
    const rangeY = maxY - minY || 1;

    const toCanvas = (x: number, y: number) => ({
      cx: pad + ((x - minX) / rangeX) * (w - pad * 2),
      cy: pad + ((y - minY) / rangeY) * (h - pad * 2),
    });

    ctx.fillStyle = "#9aa0a6";
    ctx.font = "12px system-ui";
    ctx.fillText("PCA projection of 512-d face embeddings (closer = more similar)", pad, 20);

    points.forEach((p) => {
      const { cx, cy } = toCanvas(p.x, p.y);
      ctx.beginPath();
      ctx.arc(cx, cy, 10, 0, Math.PI * 2);
      ctx.fillStyle = p.role === "admin" ? "#fbbc04" : "#8ab4f8";
      ctx.fill();
      ctx.fillStyle = "#e8eaed";
      ctx.fillText(p.name, cx + 14, cy + 4);
    });
  }, [points]);

  async function removeUser(id: string) {
    await fetch(`${API}/users/${id}`, { method: "DELETE" });
    load();
  }

  return (
    <div className="card">
      <h1>Dashboard</h1>
      <p>Enrolled users and embedding space visualization. No raw photos are stored.</p>

      <h2>Enrolled users</h2>
      {users.length === 0 ? (
        <p>No users enrolled yet.</p>
      ) : (
        <ul className="user-list">
          {users.map((u) => (
            <li key={u.id}>
              <span>
                {u.name} <span className={`badge ${u.role}`}>{u.role}</span>
                {u.external_id && ` · ext:${u.external_id}`} · {u.template_count} template(s)
              </span>
              <button type="button" className="secondary" onClick={() => removeUser(u.id)}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}

      <h2 style={{ marginTop: "1.5rem" }}>Embedding visualization</h2>
      <canvas ref={canvasRef} className="viz-canvas" width={640} height={360} />
      <p style={{ fontSize: "0.85rem", color: "#9aa0a6" }}>
        Match threshold: {threshold} (cosine similarity). Tune via MATCH_THRESHOLD in backend .env.
      </p>
    </div>
  );
}
