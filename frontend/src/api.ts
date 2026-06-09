export const API = "/api";

export function randomSessionId(): string {
  return crypto.randomUUID();
}

export async function captureFrame(video: HTMLVideoElement): Promise<Blob> {
  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(video, 0, 0);
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("capture failed"))), "image/jpeg", 0.92);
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
