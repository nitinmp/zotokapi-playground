"""HTTP client for the Zotok Integrations API."""

from __future__ import annotations

import json
from dataclasses import dataclass

import requests

BASE_URL = "https://api.zotok.ai/hub/integrations/v1"


@dataclass
class ZotokClient:
    client_id: str
    client_secret: str
    base_url: str = BASE_URL
    verbose: bool = True

    def get_access_token(self) -> str:
        """Exchange client credentials for a bearer token."""
        url = f"{self.base_url}/auth/access_token"
        payload = {"clientId": self.client_id, "clientSecret": self.client_secret}

        if self.verbose:
            print(f"POST {url}")

        resp = requests.post(url, json=payload, timeout=15)

        if self.verbose:
            print(f"  status: {resp.status_code}")
            if not resp.ok:
                print(f"  body: {resp.text}")

        resp.raise_for_status()
        data = resp.json()

        if self.verbose:
            print(f"  token obtained (expiresAt: {data.get('expiresAt', 'unknown')})")

        return data["token"]

    def send_template_message(
        self,
        token: str,
        payload: dict,
        *,
        pdf_bytes: bytes | None = None,
        pdf_filename: str | None = None,
    ) -> requests.Response:
        """POST /v1/message with optional PDF attachment."""
        url = f"{self.base_url}/message"
        headers = {"Authorization": f"Bearer {token}"}
        data = {"data": json.dumps(payload)}

        files = None
        if pdf_bytes is not None:
            if not pdf_filename:
                raise ValueError("pdf_filename is required when pdf_bytes is provided")
            files = {"files": (pdf_filename, pdf_bytes, "application/pdf")}

        if self.verbose:
            print(f"POST {url}")
            print(f"  payload: {json.dumps(payload, indent=2)}")
            if pdf_bytes is not None:
                print(f"  attachment: {pdf_filename} ({len(pdf_bytes)} bytes)")

        resp = requests.post(
            url,
            headers=headers,
            data=data,
            files=files,
            timeout=30,
        )

        if self.verbose:
            print(f"  status: {resp.status_code}")
            if resp.text:
                print(f"  body: {resp.text}")

        return resp
