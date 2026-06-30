export const API = "/api";

const FRAME_MAX_WIDTH = 640;
const FRAME_JPEG_QUALITY = 0.82;

export function randomSessionId(): string {
  return crypto.randomUUID();
}

/** Capture a downscaled JPEG frame — smaller uploads, faster inference. */
export async function captureFrame(video: HTMLVideoElement, maxWidth = FRAME_MAX_WIDTH): Promise<Blob> {
  const scale = Math.min(1, maxWidth / video.videoWidth);
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error("capture failed"))),
      "image/jpeg",
      FRAME_JPEG_QUALITY,
    );
  });
}

export async function postImage(path: string, blob: Blob, fields: Record<string, string> = {}): Promise<Response> {
  const form = new FormData();
  form.append("image", blob, "frame.jpg");
  for (const [k, v] of Object.entries(fields)) form.append(k, v);
  return fetch(`${API}${path}`, { method: "POST", body: form });
}

export async function postImages(
  path: string,
  blobs: Blob[],
  fields: Record<string, string> = {},
): Promise<Response> {
  const form = new FormData();
  blobs.forEach((b, i) => form.append("images", b, `frame-${i}.jpg`));
  for (const [k, v] of Object.entries(fields)) form.append(k, v);
  return fetch(`${API}${path}`, { method: "POST", body: form });
}
