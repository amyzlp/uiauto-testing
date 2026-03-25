from api.base_api import BaseAPI
from utils.logger import log


class UserAPI(BaseAPI):
    """用户相关 API，用于测试前置数据准备"""

    def create_user(self, username: str, password: str, **kwargs) -> dict:
        """创建测试用户"""
        payload = {"username": username, "password": password, **kwargs}
        resp = self.post("/api/users", json=payload)
        resp.raise_for_status()
        log.info(f"创建用户成功: {username}")
        return resp.json()

    def delete_user(self, user_id: str):
        """删除测试用户"""
        resp = self.delete(f"/api/users/{user_id}")
        resp.raise_for_status()
        log.info(f"删除用户成功: {user_id}")

    def get_token(self, username: str, password: str) -> str:
        """获取用户 token"""
        resp = self.post("/api/auth/login", json={"username": username, "password": password})
        resp.raise_for_status()
        token = resp.json().get("token", "")
        log.info(f"获取 token 成功: {username}")
        return token
