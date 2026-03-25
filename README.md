# UI 自动化测试框架

基于 Python + Playwright + Pytest + Allure 的 Web UI 自动化测试脚手架。

## 项目结构

```
├── config/          # 环境配置
├── pages/           # Page Object 层
├── components/      # 可复用 UI 组件
├── api/             # API 辅助层（造数据/前置条件）
├── testcases/       # 测试用例 + conftest.py
├── testdata/        # 测试数据（YAML）
├── utils/           # 工具类（日志、截图、数据库）
├── reports/         # 报告输出目录
├── pytest.ini       # Pytest 配置
└── requirements.txt # 依赖清单
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 运行全部测试

```bash
pytest
```

### 3. 按标记运行

```bash
pytest -m smoke        # 冒烟测试
pytest -m regression   # 回归测试
```

### 4. 指定环境

```bash
TEST_ENV=staging pytest
```

### 5. 生成 Allure 报告

```bash
pytest --alluredir=reports/allure-results
allure serve reports/allure-results
```

## 设计要点

- **POM 模式**: `BasePage` 封装通用操作，各页面继承并定义业务方法
- **数据驱动**: YAML 存储测试数据，`pytest.mark.parametrize` 参数化
- **失败自动截图**: `conftest.py` 中通过 `pytest_runtest_makereport` hook 实现
- **Allure 集成**: `@allure.step` 装饰器记录操作步骤，截图自动附加到报告
- **Fixture 分层**: 浏览器 session 级别复用，上下文/页面 function 级别隔离
