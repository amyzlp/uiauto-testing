import requests

from config.config import settings
from utils.logger import log


class BaseAPI:
    """API 基类，用于造数据或前置条件"""

    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or settings.get("base_url", "")
        self.session = requests.Session()

    def get(self, path: str, **kwargs) -> requests.Response:
        url = f"{self.base_url}{path}"
        log.info(f"GET {url}")
        resp = self.session.get(url, **kwargs)
        log.info(f"响应 [{resp.status_code}]: {resp.text[:200]}")
        return resp

    def post(self, path: str, **kwargs) -> requests.Response:
        url = f"{self.base_url}{path}"
        log.info(f"POST {url}")
        resp = self.session.post(url, **kwargs)
        log.info(f"响应 [{resp.status_code}]: {resp.text[:200]}")
        return resp

    def put(self, path: str, **kwargs) -> requests.Response:
        url = f"{self.base_url}{path}"
        log.info(f"PUT {url}")
        resp = self.session.put(url, **kwargs)
        log.info(f"响应 [{resp.status_code}]: {resp.text[:200]}")
        return resp

    def delete(self, path: str, **kwargs) -> requests.Response:
        url = f"{self.base_url}{path}"
        log.info(f"DELETE {url}")
        resp = self.session.delete(url, **kwargs)
        log.info(f"响应 [{resp.status_code}]: {resp.text[:200]}")
        return resp
