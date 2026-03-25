import os
from pathlib import Path

import yaml

# 项目根目录
ROOT_DIR = Path(__file__).resolve().parent.parent

# 各目录路径
CONFIG_DIR = ROOT_DIR / "config"
TESTDATA_DIR = ROOT_DIR / "testdata"
REPORTS_DIR = ROOT_DIR / "reports"
SCREENSHOTS_DIR = REPORTS_DIR / "screenshots"

# 确保输出目录存在
REPORTS_DIR.mkdir(exist_ok=True)
SCREENSHOTS_DIR.mkdir(exist_ok=True)


def load_settings() -> dict:
    """加载当前环境的配置"""
    settings_path = CONFIG_DIR / "settings.yaml"
    with open(settings_path, "r", encoding="utf-8") as f:
        all_config = yaml.safe_load(f)

    env = os.getenv("TEST_ENV", all_config.get("env", "test"))
    env_config = all_config.get(env, {})
    return env_config


# 全局配置实例
settings = load_settings()
