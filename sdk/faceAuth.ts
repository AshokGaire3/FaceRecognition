/**
 * Drop-in client for the face auth API. Copy into any React/TS host app.
 */

export type FaceRole = "admin" | "user";

export interface VerifyResult {
  access: "granted" | "denied";
  user_id?: string;
  external_id?: string;
  name?: string;
  role?: FaceRole;
  similarity?: number;
  confidence?: number;
  liveness_passed?: boolean;
  liveness_score?: number;
  liveness_hint?: string;
}

export interface EnrollResult {
  user_id: string;
  external_id?: string;
  name: string;
  role: FaceRole;
  template_id: string;
  embedding_dim: number;
  message: string;
}

export class FaceAuthClient {
  constructor(
    private baseUrl: string,
    private prefix = "",
  ) {}

  private url(path: string): string {
    return `${this.baseUrl.replace(/\/$/, "")}${this.prefix}${path}`;
  }

  sessionId(): string {
    return crypto.randomUUID();
  }

  async captureFrame(video: HTMLVideoElement): Promise<Blob> {
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d")!;
    ctx.drawImage(video, 0, 0);
    return new Promise((resolve, reject) => {
      canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("capture failed"))), "image/jpeg", 0.92);
    });
  }

  private async postImage(path: string, blob: Blob, fields: Record<string, string> = {}): Promise<Response> {
    const form = new FormData();
    form.append("image", blob, "frame.jpg");
    for (const [k, v] of Object.entries(fields)) form.append(k, v);
    return fetch(this.url(path), { method: "POST", body: form });
  }

  async checkLiveness(blob: Blob, sessionId: string) {
    const res = await this.postImage("/verify/liveness", blob, { session_id: sessionId });
    return res.json();
  }

  async verify(
    blob: Blob,
    opts: {
      sessionId: string;
      requireLiveness?: boolean;
      expectedExternalId?: string;
      expectedUserId?: string;
    },
  ): Promise<VerifyResult> {
    const fields: Record<string, string> = {
      session_id: opts.sessionId,
      require_liveness: String(opts.requireLiveness ?? true),
    };
    if (opts.expectedExternalId) fields.expected_external_id = opts.expectedExternalId;
    if (opts.expectedUserId) fields.expected_user_id = opts.expectedUserId;
    const res = await this.postImage("/verify", blob, fields);
    return res.json();
  }

  async enroll(
    blobs: Blob[],
    opts: { name: string; role: FaceRole; externalId?: string },
  ): Promise<EnrollResult> {
    const form = new FormData();
    blobs.forEach((b, i) => form.append("images", b, `frame-${i}.jpg`));
    form.append("name", opts.name);
    form.append("role", opts.role);
    if (opts.externalId) form.append("external_id", opts.externalId);
    const res = await fetch(this.url("/enroll"), { method: "POST", body: form });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Enrollment failed");
    }
    return res.json();
  }
}
