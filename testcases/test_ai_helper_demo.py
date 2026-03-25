"""
AI Helper 使用示例

演示如何用 ai_helper 分析页面、生成 POM 骨架代码
新版本会从 DOM 提取完整属性，按优先级推荐多种选择器策略
"""

import allure
import pytest

from utils.ai_helper import (
    analyze_page,
    compare_snapshots,
    find_interactive_elements,
    generate_page_object,
    print_element_report,
)


@allure.epic("框架工具")
@allure.feature("AI 辅助工具")
class TestAIHelper:

    @allure.story("分析页面元素 — 多策略选择器")
    @pytest.mark.smoke
    def test_analyze_page_elements(self, page):
        """打开页面，提取所有可交互元素及其候选选择器"""
        page.goto("https://www.baidu.com")

        # 提取可交互元素（从 DOM 获取完整属性）
        elements = find_interactive_elements(page)
        assert len(elements) > 0, "页面应包含可交互元素"

        # 打印详细报告：展示每个元素的所有候选选择器和优先级
        print("\n===== 元素分析报告 =====")
        print_element_report(elements)

        # 验证选择器策略多样性
        strategies = {elem.selector_strategy for elem in elements}
        print(f"\n使用的选择器策略: {strategies}")

    @allure.story("生成 POM 骨架代码")
    def test_generate_page_object(self, page):
        """打开页面，自动生成 Page Object 骨架代码"""
        page.goto("https://www.baidu.com")

        code = generate_page_object(
            page=page,
            class_name="BaiduSearchPage",
            page_path="/",
        )

        print("\n===== 自动生成的 POM 代码 =====")
        print(code)

        assert "class BaiduSearchPage" in code
        assert "BasePage" in code

        # 生成到文件（取消注释即可使用）:
        # generate_page_object(page, "BaiduSearchPage", "/",
        #                      output_file="pages/baidu_search_page.py")

    @allure.story("检测页面变化")
    def test_detect_ui_changes(self, page):
        """对比操作前后的页面结构变化"""
        page.goto("https://www.baidu.com")

        before = analyze_page(page)

        page.fill("#kw", "Playwright")
        page.click("#su")
        page.wait_for_load_state("networkidle")

        after = analyze_page(page)

        diffs = compare_snapshots(before, after)
        print("\n===== UI 变化 =====")
        for diff in diffs:
            print(f"  {diff}")

        assert len(diffs) > 0, "搜索后页面结构应发生变化"

    @allure.story("对比选择器策略")
    def test_selector_strategy_comparison(self, page):
        """
        演示同一个元素的不同选择器策略

        实际开发建议:
        - 如果你的项目支持 data-testid → 优先使用，最稳定
        - 如果没有 data-testid → 用 #id 或 get_by_role
        - 表单元素 → 优先 get_by_label
        - 文案不稳定 → 避免 get_by_text
        """
        # 使用一段 HTML 来演示不同属性如何影响选择器选取
        page.set_content("""
        <html><body>
            <h1>选择器策略演示</h1>

            <!-- 最佳：有 data-testid -->
            <label for="user">用户名</label>
            <input id="user" name="username" type="text"
                   data-testid="login-username"
                   placeholder="请输入用户名">

            <!-- 次佳：有 id -->
            <label for="pwd">密码</label>
            <input id="pwd" name="password" type="password"
                   placeholder="请输入密码">

            <!-- 只有 placeholder -->
            <input type="email" placeholder="邮箱地址">

            <!-- 只有文本 -->
            <button>立即登录</button>

            <!-- 什么属性都没有 -->
            <button class="btn btn-secondary">取消</button>

            <!-- 有 aria-label -->
            <a href="/help" aria-label="帮助中心">?</a>
        </body></html>
        """)

        elements = find_interactive_elements(page)

        print("\n===== 选择器策略对比 =====")
        print_element_report(elements)

        # 验证：有 data-testid 的元素应该优先使用 data-testid
        username_elem = next((e for e in elements if e.data_testid == "login-username"), None)
        assert username_elem is not None, "应找到 data-testid=login-username 的元素"
        assert username_elem.selector_strategy == "data-testid", \
            f"有 data-testid 时应优先使用 data-testid，实际用了 {username_elem.selector_strategy}"

        # 验证：有 id 的元素应优先使用 id（当没有 data-testid 时）
        pwd_elem = next((e for e in elements if e.id == "pwd"), None)
        assert pwd_elem is not None
        assert pwd_elem.selector_strategy == "id", \
            f"有 id 时应优先使用 id，实际用了 {pwd_elem.selector_strategy}"
