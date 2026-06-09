"""Minimal Python client for the face auth HTTP API."""

from __future__ import annotations

import uuid
from pathlib import Path

import httpx


class FaceAuthClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8000", prefix: str = "") -> None:
        self.base_url = base_url.rstrip("/")
        self.prefix = prefix.rstrip("/")

    def _url(self, path: str) -> str:
        return f"{self.base_url}{self.prefix}{path}"

    def enroll(
        self,
        name: str,
        role: str,
        image_paths: list[str | Path],
        *,
        external_id: str | None = None,
    ) -> dict:
        files = [("images", (Path(p).name, Path(p).read_bytes(), "image/jpeg")) for p in image_paths]
        data = {"name": name, "role": role}
        if external_id:
            data["external_id"] = external_id
        with httpx.Client() as client:
            res = client.post(self._url("/enroll"), data=data, files=files, timeout=60)
            res.raise_for_status()
            return res.json()

    def verify(
        self,
        image_path: str | Path,
        *,
        session_id: str | None = None,
        require_liveness: bool = True,
        expected_external_id: str | None = None,
        expected_user_id: str | None = None,
    ) -> dict:
        data = {
            "session_id": session_id or str(uuid.uuid4()),
            "require_liveness": str(require_liveness).lower(),
        }
        if expected_external_id:
            data["expected_external_id"] = expected_external_id
        if expected_user_id:
            data["expected_user_id"] = expected_user_id
        with httpx.Client() as client:
            res = client.post(
                self._url("/verify"),
                data=data,
                files={"image": (Path(image_path).name, Path(image_path).read_bytes(), "image/jpeg")},
                timeout=60,
            )
            res.raise_for_status()
            return res.json()

    def health(self) -> dict:
        with httpx.Client() as client:
            res = client.get(self._url("/health"), timeout=10)
            res.raise_for_status()
            return res.json()
