import { useEffect, useRef, useState } from "react";

interface WebcamProps {
  active?: boolean;
}

export function useWebcam({ active = true }: WebcamProps = {}) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!active) return;
    let stream: MediaStream | null = null;

    (async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" }, audio: false });
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
          setReady(true);
        }
      } catch {
        setError("Camera access denied or unavailable");
      }
    })();

    return () => {
      stream?.getTracks().forEach((t) => t.stop());
      setReady(false);
    };
  }, [active]);

  return { videoRef, ready, error };
}

export function WebcamVideo({
  videoRef,
  mirrored = true,
  className,
}: {
  videoRef: React.RefObject<HTMLVideoElement | null>;
  mirrored?: boolean;
  className?: string;
}) {
  return (
    <video
      ref={videoRef}
      className={className}
      style={{ transform: mirrored ? "scaleX(-1)" : undefined }}
      playsInline
      muted
    />
  );
}
