import threading
import urllib.parse
import uuid
from datetime import datetime, timezone
from typing import List, Optional
import requests
from .base import SearchProvider
from ..schemas import SearchResult


class WikipediaProvider(SearchProvider):
    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout
        self._local = threading.local()

    def _get_session(self) -> requests.Session:
        session = getattr(self._local, "session", None)
        if session is None:
            session = requests.Session()
            session.headers.update({
                "User-Agent": "DELPHI_Forecast_Engine/1.0 (https://github.com/delphi-project/delphi; admin@delphi.local)"
            })
            self._local.session = session
        return session

    def search(
        self,
        query: str,
        *,
        published_after: Optional[str] = None,
        published_before: Optional[str] = None,
        domain: Optional[str] = None,
        max_results: int = 5,
    ) -> List[SearchResult]:
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "utf8": "",
            "format": "json",
            "srlimit": max_results,
        }

        try:
            response = self._get_session().get(
                "https://en.wikipedia.org/w/api.php",
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            print(f"Wikipedia provider failed: {e}")
            return []

        results = []
        now_str = datetime.now(timezone.utc).isoformat()

        search_hits = data.get("query", {}).get("search", [])
        for idx, item in enumerate(search_hits):
            if idx >= max_results:
                break

            title = item.get("title", "")
            page_id = item.get("pageid", "")
            snippet = item.get("snippet", "").replace('<span class="searchmatch">', "").replace("</span>", "")
            timestamp = item.get("timestamp", "PUBLICATION_TIME_UNKNOWN")

            # Use canonical /wiki/<Title> URL so deduplication keeps distinct pages and avoids redirects
            if title:
                slug = urllib.parse.quote(title.replace(" ", "_"), safe="/():,-_")
                url = f"https://en.wikipedia.org/wiki/{slug}"
            else:
                url = f"https://en.wikipedia.org/?curid={page_id}"

            results.append(SearchResult(
                result_id=str(uuid.uuid4()),
                query=query,
                title=title,
                url=url,
                snippet=snippet,
                source_domain="wikipedia.org",
                source_name="Wikipedia",
                published_at=timestamp,
                retrieved_at=now_str,
                provider="wikipedia",
                rank=idx + 1,
                raw_metadata=item,
            ))

        return results
