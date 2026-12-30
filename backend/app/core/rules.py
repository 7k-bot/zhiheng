"""
知衡 · 规则引擎（成员 C）

作用：把 A、B 返回的"冷冰冰的数字"翻译成人能看懂的东西——
状态（严重 / 关注 / 偏低）、标签（疑似洗稿 / IP 形象重合…）、判定依据（第几段、哪个区域）。

这是第 2 周"打通功能一"的关键一环：
    特征模块(A/B) → 本文件 → 打分(scoring) → 接口
"""

from typing import Dict, List, Tuple

# 维度值 → 状态
STATUS_BANDS = [(0.80, "high"), (0.60, "medium"), (0.0, "low")]

# 维度 key → 中文名（与 scoring.DIM_NAME 保持一致，那里是唯一来源）
from app.core.scoring import DIM_NAME

# 模态 → 明细表里的"分类"列
CATEGORY_OF_MODALITY = {"text": "文本维度", "image": "图像维度", "video": "视频维度"}

# 标签码 → 中文
TAG_LABEL = {
    "suspected_rewrite": "疑似洗稿",
    "paragraph_copy": "段落级复制",
    "ai_generated": "AI 生成痕迹",
    "ai_face_swap": "AI 换脸",
    "image_reuse": "画面搬运",
    "ip_infringement": "IP 形象重合",
    "brand_mark": "品牌标志雷同",
    "deviation": "立意偏离",
}


def status_of(value: float) -> str:
    for line, status in STATUS_BANDS:
        if value >= line:
            return status
    return "low"


def fmt_time(sec: float) -> str:
    """65.0 -> '01:05'"""
    sec = max(0, int(round(sec)))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def describe_hit(hit: dict) -> str:
    """
    把一个 hit 翻译成人话，例如：
      '第 2 段相似度 92%'
      '区域 (121,167,194,212) 相似度 91%'
      '00:24–00:41 相似度 96%'
    """
    sim = int(round(float(hit.get("similarity", 0)) * 100))
    if "para" in hit:
        return f"第 {hit['para']} 段相似度 {sim}%"
    if "start" in hit and "end" in hit:
        return f"{fmt_time(hit['start'])}–{fmt_time(hit['end'])} 相似度 {sim}%"
    if "bbox" in hit:
        x, y, w, h = hit["bbox"]
        return f"区域 ({x},{y},{w},{h}) 相似度 {sim}%"
    return f"相似度 {sim}%"


def build_details(result: dict, radar_dims: List[dict]) -> List[dict]:
    """
    生成功能一底部明细表的每一行。

    radar_dims 来自 scoring.weighted_similarity()，带 contribution，
    这样明细表的"风险贡献"列和雷达图用的是同一份数据，不会对不上。
    """
    modality = result.get("modality", "text")
    category = CATEGORY_OF_MODALITY.get(modality, "维度")
    hits = result.get("hits", [])
    rows = []

    # ① 各维度行
    for d in radar_dims:
        # 找这个维度命中最重的一条，作为"判定依据"
        dim_hits = [h for h in hits if h.get("dim") == d["key"]]
        if dim_hits:
            best = max(dim_hits, key=lambda h: float(h.get("similarity", 0)))
            basis = describe_hit(best)
            if best.get("snippet"):
                basis += f"　·　{best['snippet']}"
        else:
            basis = "未检出与该维度相关的重合片段"

        rows.append({
            "key": d["key"],
            "name": DIM_NAME.get(d["key"], d["key"]),
            "category": category,
            "value": d["value"],
            "status": status_of(d["value"]),
            "contribution": d["contribution"],
            "basis": basis,
        })

    # ② AI 生成概率
    ai = float(result.get("ai_generated_prob", 0.0))
    rows.append({
        "key": "ai", "name": "AI 生成概率", "category": "伪造检测",
        "value": round(ai, 4), "status": status_of(ai),
        "contribution": 6.0 if ai >= 0.6 else 0.0,
        "basis": f"生成概率 {ai:.0%}，{'高于' if ai >= 0.6 else '低于'} 60% 阈值",
    })

    # ③ 商业牟利
    commercial = result.get("commercial_level", "low")
    rows.append({
        "key": "commercial", "name": "商业牟利特征", "category": "合规研判",
        "value": commercial,
        "status": {"high": "medium", "medium": "medium", "low": "low"}.get(commercial, "low"),
        "contribution": 3.0 if commercial == "high" else 0.0,
        "basis": {"high": "构成商业使用场景（品牌指向、导购句式）",
                  "medium": "存在轻度商业指向",
                  "low": "未见明显商业牟利特征"}.get(commercial, ""),
    })

    # ④ 原创演绎占比
    orig = float(result.get("originality", 1.0))
    if orig >= 0.40:
        cut, note = "按比例豁免", "已达 40% 二创豁免线"
    elif orig >= 0.20:
        cut, note = -6.0, "未达 40% 豁免线，仅小幅降级"
    else:
        cut, note = 0.0, "几乎无原创，不降级"
    rows.append({
        "key": "originality", "name": "原创演绎占比", "category": "合规研判",
        "value": round(orig, 4),
        "status": "high" if orig >= 0.4 else ("medium" if orig >= 0.2 else "low"),
        "contribution": cut if isinstance(cut, float) else 0.0,
        "basis": f"原创占比 {orig:.0%}，{note}",
    })

    return rows


def build_tags(result: dict) -> Tuple[List[str], List[str]]:
    """
    从维度值和命中情况推导风险标签。

    规则很朴素，但可解释——答辩时能一条条讲清楚为什么打这个标签。
    """
    dims: Dict[str, float] = result.get("dimensions", {})
    ai = float(result.get("ai_generated_prob", 0.0))
    modality = result.get("modality", "text")
    tags: List[str] = []

    if modality == "text":
        style = dims.get("style", 0)
        if style >= 0.85:
            # 行为类型 + 重合粒度，两个标签一起给，结论区信息更完整
            tags.append("suspected_rewrite")
            tags.append("paragraph_copy")
        elif style >= 0.60:
            tags.append("suspected_rewrite")
        if ai >= 0.60:
            tags.append("ai_generated")
        if dims.get("character", 0) >= 0.70:
            tags.append("deviation")

    elif modality == "image":
        if dims.get("character_image", 0) >= 0.70:
            tags.append("ip_infringement")
        if dims.get("text_logo", 0) >= 0.70:
            tags.append("brand_mark")
        if ai >= 0.60:
            tags.append("ai_generated")

    elif modality == "video":
        if dims.get("shot_reuse", 0) >= 0.80:
            tags.append("image_reuse")
        if dims.get("person", 0) >= 0.80 and ai >= 0.40:
            tags.append("ai_face_swap")
        if ai >= 0.60:
            tags.append("ai_generated")

    # 去重 + 最多 4 个
    seen, out = set(), []
    for t in tags:
        if t not in seen:
            seen.add(t)
            out.append(t)
    out = out[:4]

    return out, [TAG_LABEL[t] for t in out]
