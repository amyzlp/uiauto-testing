import pytest
import allure
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page

from config.config import settings, REPORTS_DIR
from utils.logger import log
from utils.screenshot import take_screenshot

# Trace 文件输出目录
TRACES_DIR = REPORTS_DIR / "traces"
TRACES_DIR.mkdir(exist_ok=True)


@pytest.fixture(scope="session")
def browser():
    """Session 级别：整个测试会话共享一个浏览器实例"""
    log.info("启动浏览器")
    pw = sync_playwright().start()

    browser_type = settings.get("browser", "chromium")
    launch_options = {
        "headless": settings.get("headless", False),
        "slow_mo": settings.get("slow_mo", 0),
    }

    browser_instance: Browser = getattr(pw, browser_type).launch(**launch_options)
    yield browser_instance

    log.info("关闭浏览器")
    browser_instance.close()
    pw.stop()


@pytest.fixture(scope="function")
def context(browser: Browser):
    """Function 级别：每个测试用例使用独立的浏览器上下文"""
    viewport = settings.get("viewport", {"width": 1920, "height": 1080})
    ctx: BrowserContext = browser.new_context(
        viewport=viewport,
        locale=settings.get("locale", "zh-CN"),
        base_url=settings.get("base_url", ""),
    )
    yield ctx
    ctx.close()


@pytest.fixture(scope="function")
def page(context: BrowserContext, request):
    """Function 级别：每个测试用例使用独立的页面，支持 Trace 录制"""
    trace_mode = settings.get("trace", "off")

    # 如果开启了 trace，在用例开始前启动录制
    if trace_mode != "off":
        context.tracing.start(screenshots=True, snapshots=True, sources=True)

    pg: Page = context.new_page()
    yield pg
    pg.close()

    # 用例结束后处理 trace
    if trace_mode != "off":
        # retain-on-failure 模式：仅在失败时保留 trace 文件
        # on 模式：始终保留
        should_save = (trace_mode == "on") or (
            trace_mode == "retain-on-failure" and request.node.rep_call.failed
        )
        if should_save:
            test_name = request.node.name
            # 文件名中的特殊字符替换为下划线
            safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in test_name)
            trace_path = TRACES_DIR / f"{safe_name}.zip"
            context.tracing.stop(path=str(trace_path))
            log.info(f"Trace 已保存: {trace_path}")

            # 同时附加到 Allure 报告
            allure.attach.file(
                str(trace_path),
                name=f"trace_{safe_name}",
                attachment_type=allure.attachment_type.ZIP,
            )
        else:
            context.tracing.stop()


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """失败自动截图 hook + 记录测试结果供 trace fixture 使用"""
    outcome = yield
    report = outcome.get_result()

    # 将结果保存到 item.node 上，供 page fixture 读取
    setattr(item, f"rep_{report.when}", report)

    if report.when == "call" and report.failed:
        page: Page | None = item.funcargs.get("page")
        if page and not page.is_closed():
            log.warning(f"用例失败，自动截图: {item.name}")
            take_screenshot(page, name=f"FAIL_{item.name}")
