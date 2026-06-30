import { useCallback, useEffect, useRef, useState } from "react";

interface WebcamProps {
  active?: boolean;
}

function cameraErrorMessage(err: unknown): string {
  if (err instanceof DOMException) {
    switch (err.name) {
      case "NotAllowedError":
      case "PermissionDeniedError":
        return "Camera blocked — allow access in browser settings, then reload";
      case "NotFoundError":
      case "DevicesNotFoundError":
        return "No camera found on this device";
      case "NotReadableError":
      case "TrackStartError":
        return "Camera is in use by another app — close it and try again";
      case "OverconstrainedError":
        return "Camera constraints not supported — trying again…";
      case "SecurityError":
        return "Camera requires a secure page — open http://localhost:5173";
      default:
        break;
    }
  }
  return "Camera unavailable — check permissions and reload";
}

async function openCamera(): Promise<MediaStream> {
  const base = { audio: false as const };
  try {
    return await navigator.mediaDevices.getUserMedia({
      ...base,
      video: { facingMode: { ideal: "user" }, width: { ideal: 1280 }, height: { ideal: 720 } },
    });
  } catch {
    return await navigator.mediaDevices.getUserMedia({ ...base, video: true });
  }
}

export function useWebcam({ active = true }: WebcamProps = {}) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryToken, setRetryToken] = useState(0);

  const attachStream = useCallback(async (video: HTMLVideoElement, stream: MediaStream) => {
    video.srcObject = stream;
    await video.play();
    setReady(true);
    setError(null);
  }, []);

  const bindVideo = useCallback(
    (node: HTMLVideoElement | null) => {
      videoRef.current = node;
      if (node && streamRef.current) {
        attachStream(node, streamRef.current).catch(() => {
          setError("Could not start video playback");
          setReady(false);
        });
      }
    },
    [attachStream],
  );

  const retry = useCallback(() => {
    setError(null);
    setReady(false);
    setRetryToken((t) => t + 1);
  }, []);

  useEffect(() => {
    if (!active) {
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
      if (videoRef.current) videoRef.current.srcObject = null;
      setReady(false);
      return;
    }

    if (!window.isSecureContext) {
      setError("Camera needs HTTPS or localhost — use http://localhost:5173");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Camera API not supported in this browser");
      return;
    }

    let cancelled = false;

    (async () => {
      setError(null);
      setReady(false);

      try {
        const stream = await openCamera();
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }

        streamRef.current = stream;
        const video = videoRef.current;
        if (video) {
          await attachStream(video, stream);
        }
      } catch (err) {
        if (!cancelled) setError(cameraErrorMessage(err));
      }
    })();

    return () => {
      cancelled = true;
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
      if (videoRef.current) videoRef.current.srcObject = null;
      setReady(false);
    };
  }, [active, retryToken, attachStream]);

  return { videoRef, bindVideo, ready, error, retry };
}

export function WebcamVideo({
  videoRef,
  bindVideo,
  mirrored = true,
  className,
}: {
  videoRef?: React.RefObject<HTMLVideoElement | null>;
  bindVideo?: (node: HTMLVideoElement | null) => void;
  mirrored?: boolean;
  className?: string;
}) {
  const setRef = useCallback(
    (node: HTMLVideoElement | null) => {
      bindVideo?.(node);
      if (videoRef) videoRef.current = node;
    },
    [bindVideo, videoRef],
  );

  return (
    <video
      ref={setRef}
      className={className}
      style={{ transform: mirrored ? "scaleX(-1)" : undefined }}
      playsInline
      muted
      autoPlay
    />
  );
}
