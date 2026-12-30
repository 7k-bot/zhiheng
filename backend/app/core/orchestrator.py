"""
知衡 · 编排层（成员 C）—— 第 2 周的核心文件

它把三件事串起来：

    A/B 的特征结果  ──▶  规则引擎（rules）  ──▶  打分（scoring）  ──▶  接口响应

第 2 周之前，接口返回的是写死的 JSON；
现在，响应里的每一个数字都是算出来的，换了模态、换了文件，结果就跟着变。

这就是"真实数据替换假数据，打通功能一"。
"""

from typing import List

from app.core import provider, rules, scoring

# 底库总量（第 3 周接真实底库后从这里改）
KB_TOTAL = 12846


def _modality_of(files: List[dict]) -> str:
    for f in files:
        m = (f.get("modality") or "text").lower()
        if m in scoring.WEIGHTS:
            return m
    return "text"


def _ref_work(result: dict, files: List[dict], mode: str) -> dict:
    """找出"比对参照"，用于结论区的溯源说明。"""
    if mode == "targeted" and len(files) > 1:
        return {
            "work_id": files[1].get("file_id", ""),
            "title": files[1].get("filename", "参照文件"),
            "author": "用户上传",
            "published_at": "—",
        }

    # 自查模式：取相似度最高的那条 hit 指向的底库作品
    hits = [h for h in result.get("hits", []) if h.get("ref_work_id")]
    if hits:
        best = max(hits, key=lambda h: float(h.get("similarity", 0)))
        return {
            "work_id": best.get("ref_work_id", "kb_unknown"),
            "title": best.get("ref_title", "底库作品"),
            "author": best.get("ref_author", ""),
            "published_at": best.get("ref_published_at", ""),
        }

    return {"work_id": "", "title": "未命中底库作品", "author": "", "published_at": ""}


def _board(result: dict, sc: dict) -> dict:
    """防伪与合规看板。"""
    ai = float(result.get("ai_generated_prob", 0.0))
    commercial = result.get("commercial_level", "low")
    orig = float(result.get("originality", 1.0))

    return {
        "ai_generated_prob": round(ai, 4),
        "ai_generated_level": rules.status_of(ai),
        "commercial_level": commercial,
        "originality": round(orig, 4),
        "exemption_applied": orig >= 0.40,
        "exemption_line": 0.40,
        "items": [
            {
                "key": "ai", "name": "AI 生成概率",
                "value": round(ai, 4), "level": rules.status_of(ai),
                "note": f"模板化过渡与句长异常，判定{'高位' if ai >= 0.6 else '低位'}",
            },
            {
                "key": "commercial", "name": "商业牟利特征",
                "value": commercial,
                "level": {"high": "high", "medium": "medium", "low": "low"}.get(commercial, "low"),
                "note": {"high": "品牌指向、导购句式明显",
                         "medium": "存在轻度商业指向",
                         "low": "未见明显商业指向"}.get(commercial, ""),
            },
            {
                "key": "originality", "name": "原创 / 复用占比",
                "value": round(orig, 4),
                "level": "high" if orig >= 0.4 else ("medium" if orig >= 0.2 else "low"),
                "note": f"复用表述 {100 - round(orig * 100)}%",
            },
        ],
    }


def run_precheck(files: List[dict], mode: str = "self_check") -> dict:
    """
    跑完整个功能一的流程，返回可以直接丢给前端的结构（契约第 4.4 节）。

    files: [{"file_id": "f_0001", "filename": "...", "modality": "text", "char_count": 1842}]
    """
    if not files:
        raise ValueError("files 不能为空")

    modality = _modality_of(files)
    primary = files[0]

    # ① 拿特征（A/B 真实现 或 fixture）
    result, source = provider.get_result(
        modality=modality,
        file_path=primary.get("path", ""),
        file_id=primary.get("file_id", ""),
    )

    # ② 打分
    sc = scoring.score_all(
        modality=modality,
        dimensions=result.get("dimensions", {}),
        ai_generated_prob=float(result.get("ai_generated_prob", 0.0)),
        commercial_level=result.get("commercial_level", "low"),
        originality=float(result.get("originality", 1.0)),
    )

    # ③ 规则：标签 + 明细
    tags, tags_label = rules.build_tags(result)
    details = rules.build_details(result, sc["radar"]["dims"])

    # ④ 组装
    return {
        "mode": mode,
        "score": sc["score"],
        "level": sc["level"],
        "level_label": sc["level_label"],
        "tags": tags,
        "tags_label": tags_label,
        "comparison": {
            "scope": "kb" if mode == "self_check" else "targeted",
            "ref_work": _ref_work(result, files, mode),
            "kb_total": KB_TOTAL,
            "elapsed_ms": int(result.get("meta", {}).get("cost_ms", 0)),
        },
        "file": {
            "file_id": primary.get("file_id", ""),
            "filename": primary.get("filename", ""),
            "char_count": primary.get("char_count", 0),
            "sha256": primary.get("sha256", ""),
        },
        "radar": sc["radar"],
        "board": _board(result, sc),
        "adjustments": sc["adjustments"],
        "details": details,
        "_source": source,          # module / fixture，前端可显示"数据来源"，方便自检
    }


# ---------------------------------------------------------------
# 自测：python -m app.core.orchestrator
# ---------------------------------------------------------------
if __name__ == "__main__":
    demo_files = [{
        "file_id": "f_0001",
        "filename": "公众号推文_出租屋改造的7个细节.docx",
        "modality": "text",
        "char_count": 1842,
    }]
    out = run_precheck(demo_files, mode="self_check")

    print(f"数据来源: {out['_source']}")
    print(f"标签: {out['tags_label']}")
    print(f"综合相似度: {out['radar']['total']}")
    print(f"最终分数: {out['score']} ({out['level']})")
    print(f"明细行数: {len(out['details'])}")
    for d in out["details"]:
        print(f"  · {d['name']:14s} {d['status']:6s} {d['contribution']:+5.1f}  {d['basis'][:40]}")

    assert out["score"] == 82, "文本 fixture 应得 82 分"
    assert len(out["details"]) == 7, "文本应生成 7 行明细"
    print("\n✅ 编排层通过：特征 → 规则 → 打分 → 响应，全链路打通")
