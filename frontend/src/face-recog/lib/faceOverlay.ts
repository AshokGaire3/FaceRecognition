/** Map image pixel coords to canvas display coords (object-fit: cover + optional mirror). */

export interface Point {
  x: number;
  y: number;
}

export interface FacePreview {
  detected: boolean;
  image_width: number;
  image_height: number;
  bbox?: number[];
  det_score?: number;
  keypoints?: { x: number; y: number; label?: string }[];
  landmarks?: Point[];
  mesh_chains?: number[][];
  align_edges?: number[][];
  match?: {
    recognized: boolean;
    user_id: string | null;
    name: string | null;
    role: string | null;
    similarity: number | null;
  } | null;
  hint?: string;
}

export function mapImageToDisplay(
  x: number,
  y: number,
  imageW: number,
  imageH: number,
  displayW: number,
  displayH: number,
  mirrored: boolean,
): Point {
  const imageAspect = imageW / imageH;
  const displayAspect = displayW / displayH;
  let scale: number;
  let offsetX: number;
  let offsetY: number;

  if (imageAspect > displayAspect) {
    scale = displayH / imageH;
    offsetX = (displayW - imageW * scale) / 2;
    offsetY = 0;
  } else {
    scale = displayW / imageW;
    offsetX = 0;
    offsetY = (displayH - imageH * scale) / 2;
  }

  let mx = x * scale + offsetX;
  const my = y * scale + offsetY;
  if (mirrored) mx = displayW - mx;
  return { x: mx, y: my };
}

export function drawFaceOverlay(
  ctx: CanvasRenderingContext2D,
  preview: FacePreview,
  displayW: number,
  displayH: number,
  mirrored = true,
) {
  const { image_width: iw, image_height: ih } = preview;
  const map = (x: number, y: number) => mapImageToDisplay(x, y, iw, ih, displayW, displayH, mirrored);

  if (!preview.detected || !preview.bbox) {
    ctx.strokeStyle = "rgba(242, 139, 130, 0.6)";
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 6]);
    ctx.strokeRect(displayW * 0.2, displayH * 0.15, displayW * 0.6, displayH * 0.7);
    ctx.setLineDash([]);
    ctx.fillStyle = "rgba(242, 139, 130, 0.85)";
    ctx.font = "13px system-ui";
    ctx.fillText("Position face in frame", displayW * 0.2, displayH * 0.13);
    return;
  }

  const [x1, y1, x2, y2] = preview.bbox;
  const tl = map(x1, y1);
  const br = map(x2, y2);
  const bw = br.x - tl.x;
  const bh = br.y - tl.y;

  // Embedding extraction region (aligned face crop used by ArcFace)
  ctx.strokeStyle = "rgba(138, 180, 248, 0.35)";
  ctx.lineWidth = 1;
  ctx.setLineDash([4, 4]);
  const pad = Math.min(bw, bh) * 0.08;
  ctx.strokeRect(tl.x + pad, tl.y + pad, bw - pad * 2, bh - pad * 2);
  ctx.setLineDash([]);

  // Detection bounding box
  ctx.strokeStyle = "rgba(129, 201, 149, 0.9)";
  ctx.lineWidth = 2;
  ctx.strokeRect(tl.x, tl.y, bw, bh);

  // 106-point landmark mesh
  const landmarks = preview.landmarks ?? [];
  if (landmarks.length > 0 && preview.mesh_chains) {
    ctx.strokeStyle = "rgba(138, 180, 248, 0.55)";
    ctx.lineWidth = 1;
    for (const chain of preview.mesh_chains) {
      ctx.beginPath();
      chain.forEach((idx, i) => {
        const pt = landmarks[idx];
        if (!pt) return;
        const p = map(pt.x, pt.y);
        if (i === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      });
      ctx.stroke();
    }

    ctx.fillStyle = "rgba(138, 180, 248, 0.7)";
    for (const pt of landmarks) {
      const p = map(pt.x, pt.y);
      ctx.beginPath();
      ctx.arc(p.x, p.y, 1.2, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // 5-point alignment (basis for ArcFace warp)
  const keypoints = preview.keypoints ?? [];
  if (keypoints.length > 0 && preview.align_edges) {
    ctx.strokeStyle = "rgba(251, 188, 4, 0.95)";
    ctx.lineWidth = 2;
    for (const [a, b] of preview.align_edges) {
      const pa = keypoints[a];
      const pb = keypoints[b];
      if (!pa || !pb) continue;
      const p1 = map(pa.x, pa.y);
      const p2 = map(pb.x, pb.y);
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);
      ctx.stroke();
    }

    ctx.fillStyle = "rgba(251, 188, 4, 1)";
    for (const kp of keypoints) {
      const p = map(kp.x, kp.y);
      ctx.beginPath();
      ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Score label
  if (preview.det_score != null) {
    ctx.fillStyle = "rgba(129, 201, 149, 0.95)";
    ctx.font = "12px system-ui";
    ctx.fillText(`det ${(preview.det_score * 100).toFixed(0)}%`, tl.x, tl.y - 6);
  }

  ctx.fillStyle = "rgba(232, 234, 237, 0.9)";
  ctx.font = "11px system-ui";
  ctx.fillText("yellow = alignment · blue = landmark mesh · dashed = embedding crop", 8, displayH - 8);
}
