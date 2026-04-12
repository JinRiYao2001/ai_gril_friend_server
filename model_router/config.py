"""
路由表配置

加载优先级：
  1. routes.yaml（与本文件同目录）
  2. 环境变量 ROUTER_<MODEL>_URL（model 名大写，连字符改下划线）

routes.yaml 格式（见 routes.yaml.example）：
  model-name: http://host:port/v1

环境变量示例：
  ROUTER_LLM_URL=http://192.168.1.10:8080/v1
  ROUTER_EMBEDDING_URL=http://192.168.1.11:8080/v1
"""

import os
from pathlib import Path
from typing import Optional

_CONFIG_FILE = Path(__file__).parent / "routes.yaml"


def _load_routes() -> dict[str, str]:
    # 1. 优先读 YAML
    if _CONFIG_FILE.exists():
        try:
            import yaml
            with open(_CONFIG_FILE, encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            return {str(k): str(v).rstrip("/") for k, v in data.items() if v}
        except Exception as e:
            print(f"[model_router] 加载 routes.yaml 失败: {e}，回退到环境变量")

    # 2. 回退：环境变量 ROUTER_<MODEL>_URL
    routes: dict[str, str] = {}
    prefix, suffix = "ROUTER_", "_URL"
    for key, val in os.environ.items():
        if key.startswith(prefix) and key.endswith(suffix) and val:
            model = key[len(prefix): -len(suffix)].lower().replace("_", "-")
            routes[model] = val.rstrip("/")
    return routes


# 模块级路由表，进程启动时加载一次
ROUTES: dict[str, str] = _load_routes()


def get_backend_url(model: str) -> Optional[str]:
    """返回 model 对应的后端 base_url，找不到返回 None。"""
    return ROUTES.get(model)


def reload_routes() -> None:
    """热重载路由表（用于 /admin/reload 接口）。"""
    global ROUTES
    ROUTES = _load_routes()
