"""
知衡 · 综合评分逻辑（成员 C）

这是功能一的"算分"部分，独立成一个模块，方便单元测试，
也方便第 3 周做参数调整时只改这一个文件。

公式见 docs/api_contract.md 第 6 节：

    加权相似度 = Σ(维度值 × 权重) × 100
    score     = clamp(加权相似度 + Σ调整项, 0, 100) → 取整

直接运行本文件可以跑自测：
    python -m app.core.scoring
"""

from typing import Dict, List, Tuple

# ---------------------------------------------------------------
# 各模态的维度权重。改这里之前先改文档并升版本号。
# ---------------------------------------------------------------
WEIGHTS: Dict[str, Dict[str, float]] = {
    "text": {"style": 0.35, "plot": 0.30, "character": 0.20, "term": 0.15},
    "image": {"character_image": 0.40, "pose": 0.25, "color_style": 0.20, "text_logo": 0.15},
    "video": {"shot_reuse": 0.30, "person": 0.20, "dialogue": 0.20, "voiceprint": 0.15, "story": 0.15},
}

# 阈值（都在 0~1 之间）
AI_THRESHOLD = 0.60          # AI 生成概率超过这个值才加分
AI_BONUS = 6.0               # 加分幅度
COMMERCIAL_BONUS = 3.0       # 商业牟利为 high 时的加分
EXEMPTION_LINE = 0.40        # 原创占比达到这个值触发二创豁免
EXEMPTION_MAX = 20.0         # 豁免最多降 20 分
EXEMPTION_SMALL = 6.0        # 未达豁免线但原创 >= 0.20 时的小幅降级

LEVEL_BANDS: List[Tuple[float, str, str]] = [
    (39, "green", "低风险"),
    (74, "yellow", "中风险"),
    (100, "red", "高风险"),
]


def level_of(score: float) -> Tuple[str, str]:
    """把 0~100 的分数映射成 (level, 中文标签)。"""
    for upper, level, label in LEVEL_BANDS:
        if score <= upper:
            return level, label
    return "red", "高风险"


def weighted_similarity(modality: str, dimensions: Dict[str, float]) -> Tuple[float, List[dict]]:
    """
    计算加权相似度（0~100）。

    返回 (total, dims)，dims 是前端画雷达图要用的列表，
    每项带 contribution，前端直接显示"88% ×35% = 30.8"。
    """
    if modality not in WEIGHTS:
        raise ValueError(f"未知模态: {modality}")

    weights = WEIGHTS[modality]
    total = 0.0
    dims = []

    for key, weight in weights.items():
        value = float(dimensions.get(key, 0.0))
        value = max(0.0, min(1.0, value))       # 夹到 0~1，防止上游给错数据
        contribution = value * weight * 100
        total += contribution
        dims.append({
            "key": key,
            "name": DIM_NAME.get(key, key),
            "value": round(value, 4),
            "weight": weight,
            "contribution": round(contribution, 1),
        })

    return round(total, 1), dims


# 维度 key → 中文名（前端也用这份，改这里就够）
DIM_NAME: Dict[str, str] = {
    # 文本
    "style": "行文习惯", "plot": "故事剧情", "character": "人物设定", "term": "专属名词",
    # 图片
    "character_image": "角色形象", "pose": "动作与站位", "color_style": "色彩与画风", "text_logo": "画面文字 / Logo",
    # 视频
    "shot_reuse": "画面直接搬运", "person": "人物形象", "dialogue": "原声台词",
    "voiceprint": "声纹特征", "story": "故事剧情",
}


def adjustments(
    base: float,
    ai_generated_prob: float,
    commercial_level: str,
    originality: float,
) -> Tuple[List[dict], float]:
    """
    计算三个调整项。

    返回 (items, final)，items 直接进接口的 adjustments.items。
    """
    items = []
    final = base

    # ① AI 伪造成分
    if ai_generated_prob >= AI_THRESHOLD:
        items.append({
            "key": "ai_forge", "name": "AI 伪造成分", "delta": AI_BONUS,
            "reason": f"生成概率 {ai_generated_prob:.0%}，高于 {AI_THRESHOLD:.0%} 阈值",
        })
        final += AI_BONUS

    # ② 商业牟利
    if commercial_level == "high":
        items.append({
            "key": "commercial", "name": "商业牟利", "delta": COMMERCIAL_BONUS,
            "reason": "构成商业使用场景",
        })
        final += COMMERCIAL_BONUS

    # ③ 原创豁免（降级）
    if originality >= EXEMPTION_LINE:
        # 原创越高，降得越多，最多 20 分
        ratio = (originality - EXEMPTION_LINE) / (1 - EXEMPTION_LINE)
        cut = -round(EXEMPTION_MAX * ratio, 1)
        items.append({
            "key": "exemption", "name": "原创豁免", "delta": cut,
            "reason": f"原创占比 {originality:.0%}，触发二创豁免",
        })
        final += cut
    elif originality >= 0.20:
        items.append({
            "key": "exemption", "name": "原创豁免", "delta": -EXEMPTION_SMALL,
            "reason": f"原创仅 {originality:.0%}，未达 {EXEMPTION_LINE:.0%} 豁免线",
        })
        final -= EXEMPTION_SMALL
    else:
        items.append({
            "key": "exemption", "name": "原创豁免", "delta": 0.0,
            "reason": f"原创仅 {originality:.0%}，几乎无原创，不降级",
        })

    return items, final


def score_all(
    modality: str,
    dimensions: Dict[str, float],
    ai_generated_prob: float,
    commercial_level: str = "low",
    originality: float = 1.0,
) -> dict:
    """
    一次算完：加权相似度 + 调整项 + 最终分数 + 等级。

    这个函数的返回可以直接塞进 /tasks/{id}/precheck 的响应体。
    """
    base, dims = weighted_similarity(modality, dimensions)
    items, final_raw = adjustments(base, ai_generated_prob, commercial_level, originality)

    final = max(0.0, min(100.0, final_raw))
    score = int(round(final))
    level, label = level_of(score)

    return {
        "score": score,
        "level": level,
        "level_label": label,
        "radar": {"modality": modality, "total": base, "dims": dims},
        "adjustments": {"base": base, "items": items, "final": score},
    }


# ---------------------------------------------------------------
# 自测：python -m app.core.scoring
# ---------------------------------------------------------------
if __name__ == "__main__":
    demo = score_all(
        modality="text",
        dimensions={"style": 0.88, "plot": 0.82, "character": 0.64, "term": 0.71},
        ai_generated_prob=0.87,
        commercial_level="high",
        originality=0.28,
    )
    print("加权相似度:", demo["radar"]["total"])
    for it in demo["adjustments"]["items"]:
        print(f"  {it['name']}: {it['delta']:+.1f}  ({it['reason']})")
    print("最终分数:", demo["score"], demo["level"], demo["level_label"])

    assert demo["radar"]["total"] == 78.9, "加权相似度应为 78.9"
    assert demo["score"] == 82, "最终分数应为 82"
    assert demo["level"] == "red"
    print("\n✅ 自测通过：78.9 + 6.0 + 3.0 − 6.0 = 81.9 → 82（红）")
