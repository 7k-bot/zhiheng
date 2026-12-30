"""
知衡 · 特征模块适配层（成员 C）

作用：把"A、B 写好的函数"和"还没写好时的假数据"统一成一个入口。

第 2 周的现实是：A、B 的代码可能还没交，但 C 的流程必须能跑通。
所以这里做了一件事——**有真模块就用真的，没有就退回 fixture，接口形状完全一样。**

等 A、B 交付后，这里**一行都不用改**，自动就会切到他们的实现。
"""

import importlib
import json
from pathlib import Path
from typing import Optional, Tuple

ROOT = Path(__file__).resolve().parents[3]
FIXTURE_DIR = ROOT / "mock" / "dimensions"

# 模态 -> (模块路径, 函数名)
REGISTRY = {
    "text":  ("app.features.text_audio.extract", "extract_text"),
    "audio": ("app.features.text_audio.extract", "extract_audio"),
    "image": ("app.features.vision.extract",     "extract_image"),
    "video": ("app.features.vision.extract",     "extract_video"),
}

REQUIRED_KEYS = ("modality", "dimensions", "hits", "ai_generated_prob")


def _load_fixture(modality: str) -> Optional[dict]:
    path = FIXTURE_DIR / f"{modality}.json"
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _validate(result: dict) -> None:
    """结构不对就早报错，别让脏数据流到打分环节。"""
    if not isinstance(result, dict):
        raise ValueError("特征模块必须返回 dict")
    missing = [k for k in REQUIRED_KEYS if k not in result]
    if missing:
        raise ValueError(f"缺少必需字段: {missing}（见 api_contract 第 5 节）")
    if not isinstance(result.get("dimensions"), dict):
        raise ValueError("dimensions 必须是 dict")


def get_result(modality: str, file_path: str = "", file_id: str = "") -> Tuple[dict, str]:
    """
    返回 (DimensionResult, 数据来源)。

    数据来源只有两种：
      "module"  —— A/B 的真实实现
      "fixture" —— mock/dimensions/*.json（临时假数据）
    """
    mod_fn = REGISTRY.get(modality)
    if mod_fn:
        mod_name, fn_name = mod_fn
        try:
            module = importlib.import_module(mod_name)
            fn = getattr(module, fn_name, None)
            if fn is not None:
                result = fn(file_path, file_id)
                _validate(result)
                return result, "module"
        except NotImplementedError:
            pass                      # A/B 还没写，正常情况
        except Exception as e:        # 他们写了但报错，别炸整个服务
            print(f"[provider] {modality} 模块执行失败，退回 fixture: {e}")

    fixture = _load_fixture(modality)
    if fixture is None:
        raise FileNotFoundError(f"既没有 {modality} 的特征模块，也没有对应的 fixture")

    _validate(fixture)
    fixture["file_id"] = file_id or fixture.get("file_id", "")
    return fixture, "fixture"


# ---------------------------------------------------------------
# 自测：python -m app.core.provider
# ---------------------------------------------------------------
if __name__ == "__main__":
    for m in ("text", "image", "video"):
        r, src = get_result(m, "", f"f_demo_{m}")
        print(f"{m:6s} 来源={src:8s} 维度={list(r['dimensions'].keys())}")
    print("\n✅ 适配层正常：A/B 未实现时自动用 fixture")
