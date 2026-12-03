import hashlib
import threading
from typing import Any, Dict, Optional
import requests


class HttpClient:
    def __init__(self, timeout: int = 5, max_size_bytes: int = 5 * 1024 * 1024):
        self.timeout = timeout
        self.max_size_bytes = max_size_bytes
        self._local = threading.local()

    def _get_session(self) -> requests.Session:
        session = getattr(self._local, "session", None)
        if session is None:
            session = requests.Session()
            session.headers.update({
                "User-Agent": "DELPHI-Research-Bot/1.0",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            })
            self._local.session = session
        return session

    def fetch(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Fetch URL respecting timeouts and size limits.
        Returns dict with text, status, etc., or None on failure.
        """
        if not url or not url.startswith(("http://", "https://")):
            return None
        try:
            connect_timeout = min(3.0, float(self.timeout))
            response = self._get_session().get(
                url,
                timeout=(connect_timeout, float(self.timeout)),
                stream=True,
            )
            response.raise_for_status()

            content_type = response.headers.get("Content-Type", "")
            if "text/html" not in content_type and "text/plain" not in content_type:
                return None

            content = b""
            for chunk in response.iter_content(chunk_size=8192):
                content += chunk
                if len(content) > self.max_size_bytes:
                    break

            text_content = content.decode("utf-8", errors="ignore")
            checksum = hashlib.sha256(content).hexdigest()

            return {
                "url": url,
                "canonical_url": response.url,
                "text": text_content,
                "content_type": content_type,
                "checksum": checksum,
                "status_code": response.status_code,
            }
        except Exception as e:
            print(f"Fetch failed for {url}: {e}")
            return None
