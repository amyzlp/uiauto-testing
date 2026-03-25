"""网络拦截 page.route() 使用示例

演示 6 个典型场景，每个用例都是独立的、可直接运行的完整示例。
"""
import allure
import pytest
from playwright.sync_api import Page, expect

from utils.route_mock import RouteMock


@allure.epic("框架能力演示")
@allure.feature("网络拦截 page.route()")
class TestRouteMock:
    """page.route() 网络拦截示例"""

    # ============================================================ #
    #  场景 1：Mock 接口返回假数据（最常用）
    # ============================================================ #

    @allure.story("Mock JSON 接口")
    @allure.title("Mock 用户列表接口，页面展示 Mock 数据")
    def test_mock_json_response(self, page: Page):
        """
        典型场景：后端接口还没开发好，前端先用 Mock 数据跑测试。
        """
        mock = RouteMock(page)

        # 拦截 /api/users 接口，返回我们自定义的假数据
        mock.mock_json("**/api/users", {
            "users": [
                {"id": 1, "name": "张三", "role": "admin"},
                {"id": 2, "name": "李四", "role": "user"},
            ],
            "total": 2,
        })

        # 打开页面 —— 页面会请求 /api/users，但会被拦截，拿到假数据
        page.goto("https://example.com/user-list")

        # 验证页面是否正确渲染了 Mock 数据
        # （这里仅演示流程，实际选择器需按真实页面调整）
        page.wait_for_timeout(1000)
        mock.clear()

    # ============================================================ #
    #  场景 2：模拟接口报错
    # ============================================================ #

    @allure.story("Mock 接口错误")
    @allure.title("模拟 500 错误，验证前端错误处理")
    def test_mock_server_error(self, page: Page):
        """
        典型场景：验证当后端返回 500 时，前端是否正确展示错误提示。
        """
        mock = RouteMock(page)

        # 模拟登录接口返回 500
        mock.mock_error("**/api/login", status=500, message="Internal Server Error")

        page.goto("https://example.com/login")
        # 填写表单并提交后，应触发 /api/login，被拦截为 500
        # page.fill("#username", "admin")
        # page.fill("#password", "123456")
        # page.click("#login-button")
        # expect(page.locator(".error-toast")).to_contain_text("服务异常")

        page.wait_for_timeout(1000)
        mock.clear()

    # ============================================================ #
    #  场景 3：不用 RouteMock 类，直接使用原生 page.route()
    # ============================================================ #

    @allure.story("原生 page.route()")
    @allure.title("直接使用 page.route() 拦截请求")
    def test_raw_page_route(self, page: Page):
        """
        最原始的写法，适合一次性的简单场景。
        """
        # ① 用 lambda 一行搞定
        page.route("**/api/config", lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body='{"theme": "dark", "lang": "zh-CN"}',
        ))

        # ② 用函数处理更复杂的逻辑
        def handle_search(route):
            """根据请求参数返回不同结果"""
            url = route.request.url
            if "keyword=empty" in url:
                route.fulfill(status=200, content_type="application/json",
                              body='{"results": [], "total": 0}')
            else:
                route.fulfill(status=200, content_type="application/json",
                              body='{"results": [{"title": "搜索结果1"}], "total": 1}')

        page.route("**/api/search*", handle_search)

        page.goto("https://example.com")
        page.wait_for_timeout(1000)

        # 清理拦截
        page.unroute("**/api/config")
        page.unroute("**/api/search*")

    # ============================================================ #
    #  场景 4：屏蔽图片/广告/第三方脚本（加速测试）
    # ============================================================ #

    @allure.story("屏蔽资源加载")
    @allure.title("屏蔽图片和第三方脚本以加速测试")
    def test_block_resources(self, page: Page):
        """
        典型场景：测试不关心图片渲染，屏蔽后页面加载更快。
        """
        mock = RouteMock(page)

        # 屏蔽所有图片
        mock.block_images()

        # 屏蔽第三方统计脚本
        mock.block("**/*google-analytics*/**")
        mock.block("**/*baidu**/hm.js*")

        page.goto("https://example.com")
        page.wait_for_timeout(1000)
        mock.clear()

    # ============================================================ #
    #  场景 5：修改请求头（注入 Token）
    # ============================================================ #

    @allure.story("修改请求头")
    @allure.title("给所有 API 请求自动注入 Authorization Header")
    def test_inject_auth_header(self, page: Page):
        """
        典型场景：跳过登录流程，直接注入 Token 测试已登录状态。
        """
        mock = RouteMock(page)

        # 所有 /api/ 开头的请求都自动带上 Token
        mock.modify_request_headers("**/api/**", {
            "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.mock-token",
        })

        page.goto("https://example.com/dashboard")
        page.wait_for_timeout(1000)
        mock.clear()

    # ============================================================ #
    #  场景 6：模拟慢接口（测试 Loading 状态）
    # ============================================================ #

    @allure.story("模拟慢接口")
    @allure.title("延迟接口响应，验证 Loading 动画是否展示")
    def test_slow_api(self, page: Page):
        """
        典型场景：接口很快时 Loading 一闪而过看不到，
        人为延迟后可以验证 Loading 组件是否正确显示。
        """
        mock = RouteMock(page)

        # 让 /api/dashboard 接口延迟 3 秒返回
        mock.mock_delay("**/api/dashboard", delay_ms=3000)

        page.goto("https://example.com/dashboard")

        # 在接口返回前，应该能看到 Loading 动画
        # expect(page.locator(".loading-spinner")).to_be_visible()

        # 等接口返回后，Loading 应消失
        # expect(page.locator(".loading-spinner")).to_be_hidden(timeout=5000)

        page.wait_for_timeout(1000)
        mock.clear()


@allure.epic("框架能力演示")
@allure.feature("网络拦截 page.route()")
class TestRouteMockWithFixture:
    """演示在 Fixture 中使用 Mock（推荐做法）"""

    @pytest.fixture
    def mock(self, page: Page):
        """每个用例自动创建 RouteMock，用例结束自动清理"""
        m = RouteMock(page)
        yield m
        m.clear()

    @pytest.fixture
    def mocked_user_list_page(self, page: Page, mock: RouteMock):
        """封装好的页面 Fixture：Mock 数据 + 打开页面 一步到位"""
        mock.mock_json("**/api/users", {
            "users": [
                {"id": 1, "name": "测试用户A", "role": "admin"},
                {"id": 2, "name": "测试用户B", "role": "editor"},
                {"id": 3, "name": "测试用户C", "role": "viewer"},
            ],
            "total": 3,
        })
        page.goto("https://example.com/user-list")
        return page

    @allure.story("Fixture 中使用 Mock")
    @allure.title("通过 Fixture 预设 Mock，用例只关注验证逻辑")
    def test_user_list_with_fixture(self, mocked_user_list_page: Page):
        """
        推荐做法：把 Mock 设置放在 Fixture 里，用例代码更干净。
        多个用例共用同一组 Mock 数据时特别好用。
        """
        page = mocked_user_list_page
        # expect(page.locator("table tbody tr")).to_have_count(3)
        page.wait_for_timeout(1000)
