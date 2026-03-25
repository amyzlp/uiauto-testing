"""
AI 辅助工具 — 利用 Playwright 的可访问性树 + DOM 分析辅助生成 Page Object

选择器优先级策略（从最稳定到最不稳定）:
  1. data-testid          → 专为测试设计，最稳定
  2. #id                  → 唯一标识，稳定
  3. get_by_role + name   → 语义化定位，Playwright 推荐
  4. get_by_label         → 表单元素通过 label 定位
  5. get_by_placeholder   → 输入框通过 placeholder 定位
  6. get_by_text          → 通过可见文本定位
  7. CSS selector         → 兜底方案

注意: Playwright Agents (Planner/Generator/Healer) 目前仅支持 JS/TS
      这里提供的是纯 Python 的辅助工具
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from textwrap import dedent

from playwright.sync_api import Page

from utils.logger import log


# ─── 选择器策略 ───


# 从 DOM 中批量提取元素属性的 JS 脚本
_JS_EXTRACT_ELEMENTS = """
() => {
    const INTERACTIVE_SELECTORS = [
        'input:not([type="hidden"])',
        'button',
        'a[href]',
        'select',
        'textarea',
        '[role="button"]',
        '[role="link"]',
        '[role="checkbox"]',
        '[role="radio"]',
        '[role="combobox"]',
        '[role="searchbox"]',
        '[role="switch"]',
        '[role="tab"]',
        '[role="menuitem"]',
        '[role="slider"]',
        '[contenteditable="true"]',
    ].join(', ');

    return Array.from(document.querySelectorAll(INTERACTIVE_SELECTORS)).map(el => {
        const rect = el.getBoundingClientRect();
        return {
            tag: el.tagName.toLowerCase(),
            type: el.getAttribute('type') || '',
            id: el.id || '',
            name_attr: el.getAttribute('name') || '',
            class_list: Array.from(el.classList),
            text: (el.textContent || '').trim().substring(0, 100),
            placeholder: el.getAttribute('placeholder') || '',
            aria_label: el.getAttribute('aria-label') || '',
            aria_role: el.getAttribute('role') || '',
            data_testid: el.getAttribute('data-testid')
                      || el.getAttribute('data-test-id')
                      || el.getAttribute('data-cy')
                      || el.getAttribute('data-test')
                      || '',
            label_text: (() => {
                // 通过 for 属性关联的 label
                if (el.id) {
                    const label = document.querySelector(`label[for="${el.id}"]`);
                    if (label) return label.textContent.trim();
                }
                // 包裹在 label 内的元素
                const parentLabel = el.closest('label');
                if (parentLabel) return parentLabel.textContent.trim().substring(0, 100);
                return '';
            })(),
            href: el.getAttribute('href') || '',
            is_visible: rect.width > 0 && rect.height > 0,
            rect: { x: rect.x, y: rect.y, w: rect.width, h: rect.height },
        };
    }).filter(el => el.is_visible);
}
"""


@dataclass
class ElementInfo:
    """从 DOM 提取的完整元素信息"""
    tag: str
    type: str = ""
    id: str = ""
    name_attr: str = ""
    class_list: list[str] = field(default_factory=list)
    text: str = ""
    placeholder: str = ""
    aria_label: str = ""
    aria_role: str = ""
    data_testid: str = ""
    label_text: str = ""
    href: str = ""
    # 推荐的选择器（按优先级排序）
    selectors: list[dict] = field(default_factory=list)
    # 最终推荐的选择器
    best_selector: str = ""
    # 选择器类型说明
    selector_strategy: str = ""


# ─── 选择器优先级决策 ───


def _build_selectors(el: dict) -> list[dict]:
    """
    根据元素属性生成多种候选选择器，按稳定性排序

    优先级原则:
      - 越不容易因 UI 改版而变化的选择器越优先
      - 语义化 > 结构化 > 样式化
    """
    candidates = []

    # P1: data-testid（专为测试设计，最稳定）
    if el.get("data_testid"):
        candidates.append({
            "selector": f"[data-testid=\"{el['data_testid']}\"]",
            "strategy": "data-testid",
            "stability": "★★★★★",
            "reason": "专为测试设计的属性，UI 改版不影响",
        })

    # P2: #id（唯一标识）
    if el.get("id"):
        candidates.append({
            "selector": f"#{el['id']}",
            "strategy": "id",
            "stability": "★★★★☆",
            "reason": "ID 通常唯一且稳定，但可能是动态生成的",
        })

    # P3: get_by_role（Playwright 推荐的语义化定位）
    role = _infer_role(el)
    name = el.get("aria_label") or el.get("text") or el.get("placeholder") or ""
    if role and name:
        candidates.append({
            "selector": f'page.get_by_role("{role}", name="{_escape(name)}")',
            "strategy": "role+name",
            "stability": "★★★★☆",
            "reason": "语义化定位，Playwright 官方推荐",
        })
    elif role:
        candidates.append({
            "selector": f'page.get_by_role("{role}")',
            "strategy": "role",
            "stability": "★★★☆☆",
            "reason": "仅靠 role，页面上同类元素多时可能不唯一",
        })

    # P4: get_by_label（表单元素通过关联的 label 文本定位）
    if el.get("label_text"):
        candidates.append({
            "selector": f'page.get_by_label("{_escape(el["label_text"])}")',
            "strategy": "label",
            "stability": "★★★★☆",
            "reason": "通过 label 文本定位，语义清晰",
        })

    # P5: get_by_placeholder（输入框通过 placeholder 定位）
    if el.get("placeholder"):
        candidates.append({
            "selector": f'page.get_by_placeholder("{_escape(el["placeholder"])}")',
            "strategy": "placeholder",
            "stability": "★★★☆☆",
            "reason": "placeholder 可能随国际化/需求变化",
        })

    # P6: get_by_text（通过可见文本定位，适合按钮和链接）
    if el.get("text") and el["tag"] in ("button", "a") and len(el["text"]) < 30:
        candidates.append({
            "selector": f'page.get_by_text("{_escape(el["text"])}")',
            "strategy": "text",
            "stability": "★★★☆☆",
            "reason": "文案可能随产品迭代变化",
        })

    # P7: name 属性（表单元素常用）
    if el.get("name_attr"):
        candidates.append({
            "selector": f'{el["tag"]}[name="{el["name_attr"]}"]',
            "strategy": "name-attr",
            "stability": "★★★☆☆",
            "reason": "表单 name 属性，通常与后端字段对应",
        })

    # P8: CSS class 组合（兜底方案）
    if el.get("class_list"):
        # 取前 2 个有意义的 class（过滤掉工具类）
        meaningful = [c for c in el["class_list"]
                      if not c.startswith(("css-", "sc-", "emotion-", "MuiInput"))][:2]
        if meaningful:
            css = el["tag"] + "".join(f".{c}" for c in meaningful)
            candidates.append({
                "selector": css,
                "strategy": "css-class",
                "stability": "★★☆☆☆",
                "reason": "class 名可能随构建工具变化，最不稳定",
            })

    # 兜底：tag + type
    if not candidates:
        sel = el["tag"]
        if el.get("type"):
            sel += f'[type="{el["type"]}"]'
        candidates.append({
            "selector": sel,
            "strategy": "tag+type",
            "stability": "★☆☆☆☆",
            "reason": "兜底方案，极易匹配多个元素",
        })

    return candidates


def _infer_role(el: dict) -> str:
    """从元素属性推断 ARIA role"""
    # 优先使用显式 role
    if el.get("aria_role"):
        return el["aria_role"]

    tag = el.get("tag", "")
    input_type = el.get("type", "")

    role_map = {
        "button": "button",
        "a": "link",
        "select": "combobox",
        "textarea": "textbox",
    }
    if tag in role_map:
        return role_map[tag]

    if tag == "input":
        input_role_map = {
            "text": "textbox",
            "email": "textbox",
            "password": "textbox",
            "search": "searchbox",
            "tel": "textbox",
            "url": "textbox",
            "number": "spinbutton",
            "checkbox": "checkbox",
            "radio": "radio",
            "submit": "button",
            "reset": "button",
            "range": "slider",
        }
        return input_role_map.get(input_type, "textbox")

    return ""


def _escape(text: str) -> str:
    """转义字符串中的引号"""
    return text.replace('"', '\\"').replace("\n", " ").strip()


# ─── 页面分析 ───


def analyze_page(page: Page) -> dict:
    """
    获取页面的可访问性树（Accessibility Tree）

    Returns:
        页面可访问性树的字典表示
    """
    log.info("正在分析页面可访问性树...")
    snapshot = page.accessibility.snapshot()
    if snapshot:
        log.info(f"页面标题: {snapshot.get('name', 'N/A')}")
        log.info(f"顶层子元素数: {len(snapshot.get('children', []))}")
    return snapshot or {}


def find_interactive_elements(page: Page) -> list[ElementInfo]:
    """
    从页面 DOM 中提取所有可交互元素及其多种候选选择器

    与纯可访问性树不同，这里通过 JS 直接读取 DOM 属性，
    能拿到 id / class / placeholder / data-testid / label 等完整信息，
    从而生成更准确的选择器。

    Returns:
        可交互元素列表，每个元素包含按优先级排序的候选选择器
    """
    log.info("正在从 DOM 提取可交互元素...")
    raw_elements: list[dict] = page.evaluate(_JS_EXTRACT_ELEMENTS)
    log.info(f"DOM 中找到 {len(raw_elements)} 个可见交互元素")

    elements: list[ElementInfo] = []
    for raw in raw_elements:
        selectors = _build_selectors(raw)
        best = selectors[0] if selectors else {"selector": raw["tag"], "strategy": "tag"}

        elem = ElementInfo(
            tag=raw.get("tag", ""),
            type=raw.get("type", ""),
            id=raw.get("id", ""),
            name_attr=raw.get("name_attr", ""),
            class_list=raw.get("class_list", []),
            text=raw.get("text", ""),
            placeholder=raw.get("placeholder", ""),
            aria_label=raw.get("aria_label", ""),
            aria_role=raw.get("aria_role", ""),
            data_testid=raw.get("data_testid", ""),
            label_text=raw.get("label_text", ""),
            href=raw.get("href", ""),
            selectors=selectors,
            best_selector=best["selector"],
            selector_strategy=best["strategy"],
        )
        elements.append(elem)

    return elements


def print_element_report(elements: list[ElementInfo]):
    """
    打印元素分析报告，展示每个元素的所有候选选择器

    输出示例:
        ┌─ <input#username> type=text
        │  ★★★★★ [data-testid]  → [data-testid="username-input"]
        │  ★★★★☆ [id]          → #username
        │  ★★★★☆ [label]       → page.get_by_label("用户名")
        │  ★★★☆☆ [placeholder] → page.get_by_placeholder("请输入用户名")
        └─ 推荐: [data-testid="username-input"]
    """
    for i, elem in enumerate(elements, 1):
        tag_desc = f"<{elem.tag}"
        if elem.id:
            tag_desc += f"#{elem.id}"
        tag_desc += ">"
        if elem.type:
            tag_desc += f" type={elem.type}"

        print(f"\n  ┌─ {i}. {tag_desc}")
        if elem.text:
            print(f"  │  文本: {elem.text[:50]}")

        for sel in elem.selectors:
            print(f"  │  {sel['stability']} [{sel['strategy']:<12}] → {sel['selector']}")
            print(f"  │       {sel['reason']}")

        print(f"  └─ ✅ 推荐: {elem.best_selector}")


# ─── POM 骨架代码生成 ───


def generate_page_object(
    page: Page,
    class_name: str,
    page_path: str = "/",
    output_file: str | None = None,
) -> str:
    """
    分析当前页面，自动生成 Page Object 骨架代码

    选择器选取规则:
      - 优先使用 data-testid（如果有）
      - 其次使用 #id
      - 然后是 get_by_role / get_by_label / get_by_placeholder
      - 最后兜底用 CSS

    Args:
        page: Playwright Page 对象（需要已经打开了目标页面）
        class_name: 生成的类名，如 "LoginPage"
        page_path: 页面路径，如 "/login"
        output_file: 可选，输出到文件

    Returns:
        生成的 Python 代码字符串
    """
    elements = find_interactive_elements(page)

    # 将选择器分为两类：CSS 字符串 和 Playwright locator 方法调用
    # CSS 字符串 → 可以用 self.click("selector") 等 BasePage 方法
    # Playwright 方法 → 需要用 self.page.get_by_xxx() 直接调用
    lines_constants = []
    seen_names = set()

    for elem in elements:
        const_name = _to_constant_name(elem, seen_names)
        best = elem.best_selector
        strategy = elem.selector_strategy

        # 注释：显示策略和稳定性
        stability = elem.selectors[0]["stability"] if elem.selectors else ""
        lines_constants.append(f"    # {stability} [{strategy}] {_element_desc(elem)}")
        lines_constants.append(f"    {const_name} = '{best}'")
        lines_constants.append("")

    code = dedent(f'''\
        import allure
        from pages.base_page import BasePage


        class {class_name}(BasePage):
            """
            {class_name} — 自动生成的 Page Object 骨架
            页面路径: {page_path}
            注意: 选择器按稳定性优先级自动选取，可根据实际情况调整
            """

            # ---- 元素定位器 ----

        {chr(10).join(lines_constants)}

            # ---- 页面操作 ----

            @allure.step("打开页面")
            def open_page(self):
                self.open("{page_path}")
    ''')

    if output_file:
        out_path = Path(output_file)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(code, encoding="utf-8")
        log.info(f"Page Object 已生成: {out_path}")

    return code


def _element_desc(elem: ElementInfo) -> str:
    """生成元素的简短描述"""
    parts = [f"<{elem.tag}>"]
    if elem.type:
        parts.append(f"type={elem.type}")
    if elem.text:
        parts.append(f'"{elem.text[:30]}"')
    elif elem.placeholder:
        parts.append(f'placeholder="{elem.placeholder[:30]}"')
    elif elem.aria_label:
        parts.append(f'aria-label="{elem.aria_label[:30]}"')
    return " ".join(parts)


def _to_constant_name(elem: ElementInfo, seen: set) -> str:
    """生成不重复的 Python 常量名"""
    # 用最有意义的文本来命名
    label = (
        elem.data_testid
        or elem.id
        or elem.name_attr
        or elem.aria_label
        or elem.label_text
        or elem.placeholder
        or elem.text
        or elem.tag
    )

    # 清理特殊字符
    clean = "".join(c if c.isalnum() or c == " " else "_" for c in label)
    parts = clean.upper().split()

    # 添加类型后缀
    suffix_map = {
        "textbox": "INPUT", "searchbox": "INPUT", "password": "INPUT",
        "button": "BTN", "submit": "BTN",
        "link": "LINK",
        "checkbox": "CHECKBOX", "radio": "RADIO",
        "combobox": "SELECT", "select": "SELECT",
        "textarea": "TEXTAREA",
    }
    role = _infer_role({"tag": elem.tag, "type": elem.type, "aria_role": elem.aria_role})
    suffix = suffix_map.get(role, elem.tag.upper())

    name = "_".join(parts[:4] + [suffix])  # 最多取前 4 个词

    # 去重
    base_name = name
    counter = 2
    while name in seen:
        name = f"{base_name}_{counter}"
        counter += 1
    seen.add(name)

    return name


# ─── 页面对比（简化版 Healer） ───


def compare_snapshots(before: dict, after: dict) -> list[str]:
    """
    对比两次页面快照的差异

    这相当于简化版的 Playwright Agent "Healer" 的诊断工作：
    发现 UI 变化导致的测试失败原因。

    Args:
        before: 变更前的可访问性树快照
        after: 变更后的可访问性树快照

    Returns:
        差异描述列表
    """
    diffs: list[str] = []

    before_elements = _flatten_tree(before)
    after_elements = _flatten_tree(after)

    before_keys = {(e["role"], e["name"]) for e in before_elements}
    after_keys = {(e["role"], e["name"]) for e in after_elements}

    for role, name in before_keys - after_keys:
        diffs.append(f"[移除] {role}: {name}")
    for role, name in after_keys - before_keys:
        diffs.append(f"[新增] {role}: {name}")

    if diffs:
        log.warning(f"检测到 {len(diffs)} 处 UI 变化")
    else:
        log.info("页面结构未发生变化")

    return diffs


def _flatten_tree(node: dict) -> list[dict]:
    """将可访问性树展平为元素列表"""
    result = []
    if node.get("role") and node.get("role") != "none":
        result.append({"role": node["role"], "name": node.get("name", "")})
    for child in node.get("children", []):
        result.extend(_flatten_tree(child))
    return result
