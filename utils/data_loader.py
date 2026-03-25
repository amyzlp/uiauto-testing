from pathlib import Path

import yaml

from config.config import TESTDATA_DIR


def load_yaml(filename: str) -> dict | list:
    """从 testdata 目录加载 YAML 文件"""
    filepath = TESTDATA_DIR / filename
    with open(filepath, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_testdata(filename: str, key: str | None = None) -> list[dict]:
    """加载测试数据，返回参数化所需的列表

    Args:
        filename: YAML 文件名
        key: 可选的顶层 key，用于提取嵌套数据
    """
    data = load_yaml(filename)
    if key:
        data = data[key]
    if isinstance(data, dict):
        return [data]
    return data
