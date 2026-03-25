"""网络拦截工具 — 基于 page.route() 封装常用 Mock 场景"""
import json
from typing import Any

import allure
from playwright.sync_api import Page, Route

from utils.logger import log


class RouteMock:
    """管理单个页面的网络拦截规则

    用法:
        mock = RouteMock(page)
        mock.mock_json("/api/users", {"users": []})   # Mock 接口
        mock.block_images()                            # 屏蔽图片
        # ... 执行测试 ...
        mock.clear()                                   # 清除所有拦截
    """

    def __init__(self, page: Page):
        self.page = page
        self._routes: list[str] = []

    # ------------------------------------------------------------------ #
    #  核心方法：Mock JSON 接口
    # ------------------------------------------------------------------ #

    @allure.step("Mock 接口: {url_pattern} → status={status}")
    def mock_json(
        self,
        url_pattern: str,
        body: dict | list | str,
        status: int = 200,
        headers: dict[str, str] | None = None,
    ):
        """拦截匹配的请求，返回自定义 JSON 响应

        Args:
            url_pattern: URL 匹配模式，支持 glob（**/api/users）和正则
            body: 返回的 JSON 数据（dict/list 会自动序列化）
            status: HTTP 状态码
            headers: 额外的响应头
        """
        response_body = json.dumps(body, ensure_ascii=False) if not isinstance(body, str) else body
        resp_headers = {"Content-Type": "application/json; charset=utf-8"}
        if headers:
            resp_headers.update(headers)

        def handler(route: Route):
            log.info(f"[Mock] {route.request.method} {route.request.url} → {status}")
            route.fulfill(status=status, headers=resp_headers, body=response_body)

        self.page.route(url_pattern, handler)
        self._routes.append(url_pattern)
        log.info(f"已注册 Mock: {url_pattern}")

    # ------------------------------------------------------------------ #
    #  Mock 接口错误
    # ------------------------------------------------------------------ #

    @allure.step("Mock 接口错误: {url_pattern} → {status}")
    def mock_error(self, url_pattern: str, status: int = 500, message: str = "Server Error"):
        """模拟接口返回错误"""
        self.mock_json(url_pattern, {"error": message}, status=status)

    # ------------------------------------------------------------------ #
    #  拦截并修改请求
    # ------------------------------------------------------------------ #

    @allure.step("修改请求头: {url_pattern}")
    def modify_request_headers(self, url_pattern: str, extra_headers: dict[str, str]):
        """给匹配的请求追加自定义 Header（如 Token）"""

        def handler(route: Route):
            merged = {**route.request.headers, **extra_headers}
            log.info(f"[Modify] {route.request.url} 追加 headers: {list(extra_headers.keys())}")
            route.continue_(headers=merged)

        self.page.route(url_pattern, handler)
        self._routes.append(url_pattern)

    # ------------------------------------------------------------------ #
    #  拦截并修改响应
    # ------------------------------------------------------------------ #

    @allure.step("修改响应: {url_pattern}")
    def modify_response(self, url_pattern: str, patch: dict[str, Any]):
        """让请求正常发出，但修改响应体中的部分字段

        Args:
            url_pattern: URL 匹配模式
            patch: 要覆盖/新增的字段，会合并到原始 JSON 响应中
        """

        def handler(route: Route):
            response = route.fetch()
            try:
                original = response.json()
            except Exception:
                route.fulfill(response=response)
                return
            original.update(patch)
            log.info(f"[Patch] {route.request.url} 已修改字段: {list(patch.keys())}")
            route.fulfill(
                response=response,
                body=json.dumps(original, ensure_ascii=False),
                headers={**response.headers, "Content-Type": "application/json; charset=utf-8"},
            )

        self.page.route(url_pattern, handler)
        self._routes.append(url_pattern)

    # ------------------------------------------------------------------ #
    #  阻止资源加载
    # ------------------------------------------------------------------ #

    @allure.step("屏蔽图片加载")
    def block_images(self):
        """阻止所有图片请求，加速测试"""
        pattern = "**/*.{png,jpg,jpeg,gif,svg,webp,ico}"

        def handler(route: Route):
            log.debug(f"[Block] 图片已屏蔽: {route.request.url[:80]}")
            route.abort()

        self.page.route(pattern, handler)
        self._routes.append(pattern)

    @allure.step("屏蔽资源: {url_pattern}")
    def block(self, url_pattern: str):
        """阻止匹配的请求"""

        def handler(route: Route):
            log.debug(f"[Block] 已屏蔽: {route.request.url[:80]}")
            route.abort()

        self.page.route(url_pattern, handler)
        self._routes.append(url_pattern)

    # ------------------------------------------------------------------ #
    #  模拟延迟
    # ------------------------------------------------------------------ #

    @allure.step("模拟慢接口: {url_pattern} 延迟 {delay_ms}ms")
    def mock_delay(self, url_pattern: str, delay_ms: int):
        """让请求正常发出，但延迟返回响应"""

        def handler(route: Route):
            log.info(f"[Delay] {route.request.url} 延迟 {delay_ms}ms")
            self.page.wait_for_timeout(delay_ms)
            route.continue_()

        self.page.route(url_pattern, handler)
        self._routes.append(url_pattern)

    # ------------------------------------------------------------------ #
    #  清理
    # ------------------------------------------------------------------ #

    def clear(self):
        """取消所有已注册的路由拦截"""
        for pattern in self._routes:
            self.page.unroute(pattern)
        log.info(f"已清除 {len(self._routes)} 条路由拦截")
        self._routes.clear()
