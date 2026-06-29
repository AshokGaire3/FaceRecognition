import { useEffect, useRef, useState } from "react";
import { captureFrame, postImage } from "../api";
import { drawFaceOverlay, type FacePreview } from "../lib/faceOverlay";
import { useWebcam, WebcamVideo } from "../hooks/useWebcam";

export function useFacePreview(
  videoRef: React.RefObject<HTMLVideoElement | null>,
  ready: boolean,
  active = true,
  intervalMs = 400,
) {
  const [preview, setPreview] = useState<FacePreview | null>(null);

  useEffect(() => {
    if (!ready || !active || !videoRef.current) return;
    let cancelled = false;

    const tick = async () => {
      if (cancelled || !videoRef.current) return;
      try {
        const blob = await captureFrame(videoRef.current);
        const res = await postImage("/detect/preview", blob);
        if (!cancelled && res.ok) setPreview(await res.json());
      } catch {
        /* ignore frame errors */
      }
    };

    tick();
    const id = setInterval(tick, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [ready, active, intervalMs, videoRef]);

  return preview;
}

/** Webcam + live face mesh preview — single video source for capture and overlay. */
export function useFaceCapture(active = true) {
  const webcam = useWebcam();
  const preview = useFacePreview(webcam.videoRef, webcam.ready, active);
  return { ...webcam, preview };
}

interface FaceOverlayProps {
  videoRef: React.RefObject<HTMLVideoElement | null>;
  preview: FacePreview | null;
  error?: string | null;
  hint?: string;
  showHint?: boolean;
}

export function FaceOverlay({ videoRef, preview, error, hint, showHint = true }: FaceOverlayProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!preview) return;

    const draw = () => {
      const canvas = canvasRef.current;
      const wrap = wrapRef.current;
      if (!canvas || !wrap) return;

      const w = wrap.clientWidth;
      const h = wrap.clientHeight;
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }

      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      ctx.clearRect(0, 0, w, h);
      drawFaceOverlay(ctx, preview, w, h, true);
    };

    draw();
    const ro = new ResizeObserver(draw);
    if (wrapRef.current) ro.observe(wrapRef.current);
    return () => ro.disconnect();
  }, [preview]);

  return (
    <>
      <div className="video-wrap" ref={wrapRef}>
        <WebcamVideo videoRef={videoRef} />
        <canvas ref={canvasRef} className="face-overlay-canvas" />
      </div>
      {error && <div className="status err">{error}</div>}
      {showHint && (hint ?? preview?.hint) && (
        <div className="status info face-hint">{hint ?? preview?.hint}</div>
      )}
      {preview?.detected && (
        <p className="face-legend">
          Recognition uses <strong>106 facial landmarks</strong> warped via <strong>5 alignment points</strong> into a
          512-dimensional embedding — not a stored photo.
        </p>
      )}
    </>
  );
}

export { useWebcam };
