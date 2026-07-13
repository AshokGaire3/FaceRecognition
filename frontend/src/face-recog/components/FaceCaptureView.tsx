import { useEffect, useRef, useState } from "react";
import { captureFrame, postImage } from "../../api";
import { drawFaceOverlay, type FacePreview } from "../lib/faceOverlay";
import { useWebcam, WebcamVideo } from "../../hooks/useWebcam";

interface FaceCaptureOptions {
  active?: boolean;
  preview?: boolean;
  previewIntervalMs?: number;
  /** Match live face against enrolled gallery */
  identify?: boolean;
}

export function useFacePreview(
  videoRef: React.RefObject<HTMLVideoElement | null>,
  ready: boolean,
  active = true,
  intervalMs = 700,
  identify = false,
) {
  const [preview, setPreview] = useState<FacePreview | null>(null);
  const inFlight = useRef(false);

  useEffect(() => {
    if (!ready || !active || !videoRef.current) return;
    let cancelled = false;

    const tick = async () => {
      if (cancelled || !videoRef.current || inFlight.current) return;
      inFlight.current = true;
      try {
        const blob = await captureFrame(videoRef.current);
        const res = await postImage("/detect/preview", blob, { identify: identify ? "true" : "false" });
        if (!cancelled && res.ok) setPreview(await res.json());
      } catch {
        /* ignore frame errors */
      } finally {
        inFlight.current = false;
      }
    };

    tick();
    const id = setInterval(tick, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [ready, active, intervalMs, videoRef, identify]);

  return preview;
}

/** Webcam + optional live face mesh preview. */
export function useFaceCapture(opts: boolean | FaceCaptureOptions = true) {
  const options: FaceCaptureOptions = typeof opts === "boolean" ? { active: opts, preview: opts } : opts;
  const active = options.active ?? true;
  const previewActive = options.preview ?? active;
  const previewIntervalMs = options.previewIntervalMs ?? 700;
  const identify = options.identify ?? false;

  const webcam = useWebcam({ active });
  const preview = useFacePreview(webcam.videoRef, webcam.ready, previewActive, previewIntervalMs, identify);
  return { ...webcam, preview };
}

interface FaceOverlayProps {
  videoRef: React.RefObject<HTMLVideoElement | null>;
  bindVideo?: (node: HTMLVideoElement | null) => void;
  preview: FacePreview | null;
  error?: string | null;
  onRetryCamera?: () => void;
  hint?: string;
  showHint?: boolean;
  compactLegend?: boolean;
}

export function FaceOverlay({
  videoRef,
  bindVideo,
  preview,
  error,
  onRetryCamera,
  hint,
  showHint = true,
  compactLegend = false,
}: FaceOverlayProps) {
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
        <WebcamVideo videoRef={videoRef} bindVideo={bindVideo} />
        <canvas ref={canvasRef} className="face-overlay-canvas" />
        <div className={`scan-frame ${preview?.detected ? "detected" : ""}`} aria-hidden="true">
          <span className="corner tl" />
          <span className="corner tr" />
          <span className="corner bl" />
          <span className="corner br" />
        </div>
      </div>
      {error && (
        <div className="status err">
          {error}
          {onRetryCamera && (
            <button type="button" className="secondary retry-camera" onClick={onRetryCamera}>
              Retry camera
            </button>
          )}
        </div>
      )}
      {showHint && (hint ?? preview?.hint) && (
        <div className="status info face-hint">{hint ?? preview?.hint}</div>
      )}
      {preview?.detected && !compactLegend && (
        <p className="face-legend">
          Recognition uses <strong>106 facial landmarks</strong> warped via <strong>5 alignment points</strong> into a
          512-dimensional embedding — not a stored photo.
        </p>
      )}
      {preview?.detected && compactLegend && (
        <p className="face-legend compact">Landmark mesh → 512-d embedding (no photo stored)</p>
      )}
    </>
  );
}

export { useWebcam };
