"""运行时可调限制（热加载）。

和 token 文件同一套思路：按 mtime 缓存，外部改写后**下一次请求就生效**，
既不用重启进程，也不用重建镜像。

数值放在 ``data/limits.json``（data 目录是容器唯一挂载点，宿主机可直接编辑）：

    {
      "max_body_bytes": 33554432,
      "max_tokens_cap": 120000
    }

优先级：limits.json > config.json / 环境变量（启动时的兜底默认） > 内置默认。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .paths import data_dir

# 内置默认：32 MiB。
# 上游实测 5 MB 请求体（94 万 token）仍可用，真正的墙是 ~1M token 窗口，
# 所以这里的字节上限只用来兜住失控客户端（一次 body 全读进内存），不该拦正常请求。
_DEFAULTS: dict[str, int] = {
    "max_body_bytes": 32 * 1024 * 1024,
    "max_tokens_cap": 120_000,
}

# 允许在面板/接口里调的最小值，避免手滑写成 1 把服务锁死
_LOWER_BOUNDS = {"max_body_bytes": 1024, "max_tokens_cap": 16}
_UPPER_BOUNDS = {"max_body_bytes": 1024 * 1024 * 1024, "max_tokens_cap": 1_000_000}

_cache: dict[str, Any] = {"path": "", "mtime": None, "data": dict(_DEFAULTS)}


def limits_file() -> Path:
    """limits.json 的位置（跟随 WHUT_DATA_DIR，默认 <项目>/data）。"""
    return Path(data_dir()) / "limits.json"


def bootstrap(**defaults: Any) -> None:
    """启动时用 config.json / 环境变量的值当兜底默认，并确保文件存在。"""
    for key, value in defaults.items():
        is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
        if key in _DEFAULTS and is_number and int(value) > 0:
            _DEFAULTS[key] = int(value)
    _cache.update(path="", mtime=None, data=dict(_DEFAULTS))

    path = limits_file()
    if not path.exists():
        try:
            _write(path, dict(_DEFAULTS))
        except OSError:
            pass


def _clamp(key: str, value: Any, fallback: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return fallback
    value = int(value)
    low = _LOWER_BOUNDS.get(key, 1)
    high = _UPPER_BOUNDS.get(key, 2**62)
    return max(low, min(high, value))


def _coerce(raw: Any) -> dict[str, int]:
    data = dict(_DEFAULTS)
    if isinstance(raw, dict):
        for key, default in _DEFAULTS.items():
            if key in raw:
                data[key] = _clamp(key, raw[key], default)
    return data


def get_limits() -> dict[str, int]:
    """当前生效的限制。文件被改写后这里会自动重读（按 mtime）。"""
    path = limits_file()
    key = str(path)
    try:
        mtime = path.stat().st_mtime_ns
    except OSError:
        mtime = None

    if _cache["path"] != key or _cache["mtime"] != mtime:
        raw: Any = {}
        if mtime is not None:
            try:
                raw = json.loads(path.read_text(encoding="utf-8") or "{}")
            except (OSError, json.JSONDecodeError):
                # 文件写坏时不要打挂服务：退回默认值，运维改好自然恢复
                raw = {}
        _cache.update(path=key, mtime=mtime, data=_coerce(raw))
    return _cache["data"]


def max_body_bytes() -> int:
    return int(get_limits()["max_body_bytes"])


def max_tokens_cap() -> int:
    return int(get_limits()["max_tokens_cap"])


def _write(path: Path, data: dict[str, int]) -> None:
    """原子写：先写 .tmp 再 rename，避免编辑到一半被读到半截 JSON。"""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def save_limits(**patch: Any) -> dict[str, int]:
    """改文件即刻生效，无需重启。"""
    current = dict(get_limits())
    for key, value in patch.items():
        if key in _DEFAULTS and value is not None:
            current[key] = _clamp(key, value, current[key])
    path = limits_file()
    _write(path, current)
    _cache.update(path="", mtime=None)
    return get_limits()


def default_limits() -> dict[str, int]:
    return dict(_DEFAULTS)
