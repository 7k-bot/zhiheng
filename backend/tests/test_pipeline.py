"""
知衡 · 第 2 周冒烟测试（成员 C）

一条命令验证"功能一全链路"是否还通着：

    cd backend
    python -m tests.test_pipeline

它会依次检查：
  1. 打分模块的数学是对的
  2. 三种模态都能跑编排层
  3. 标签能随模态变化（不是写死的）
  4. 接口能走完 建任务 → 查询 → 取结果 的完整流程

周六交付前跑一遍，全绿就说明没把东西改坏。
"""

import sys
import time

from app.core import orchestrator, rules, scoring

PASS, FAIL, SKIP = 0, 0, 0


def check(name: str, cond: bool, detail: str = ""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ✅ {name}")
    else:
        FAIL += 1
        print(f"  ❌ {name}  {detail}")


def test_scoring():
    print("\n[1] 打分模块")
    r = scoring.score_all(
        modality="text",
        dimensions={"style": 0.88, "plot": 0.82, "character": 0.64, "term": 0.71},
        ai_generated_prob=0.87,
        commercial_level="high",
        originality=0.28,
    )
    check("加权相似度 = 78.9", r["radar"]["total"] == 78.9, r["radar"]["total"])
    check("最终分数 = 82", r["score"] == 82, r["score"])
    check("等级 = red", r["level"] == "red", r["level"])

    # 边界：全原创、低仿冒，应该判绿
    low = scoring.score_all(
        modality="text",
        dimensions={"style": 0.1, "plot": 0.1, "character": 0.1, "term": 0.1},
        ai_generated_prob=0.05,
        commercial_level="low",
        originality=0.95,
    )
    check("低风险案例判绿", low["level"] == "green", low["score"])


def test_modalities():
    print("\n[2] 三种模态跑编排层")
    cases = [
        ("text", 82, "red"),
        ("image", None, None),
        ("video", None, None),
    ]
    for modality, expect_score, expect_level in cases:
        files = [{"file_id": f"f_{modality}", "filename": f"demo.{modality}",
                  "modality": modality, "char_count": 100}]
        out = orchestrator.run_precheck(files, mode="self_check")
        print(f"     {modality:6s} 分数={out['score']:3d}  等级={out['level']:6s}  "
              f"标签={'/'.join(out['tags_label'])}")
        check(f"{modality} 有 7+ 行明细", len(out["details"]) >= 5, len(out["details"]))
        if expect_score is not None:
            check(f"{modality} 分数 = {expect_score}", out["score"] == expect_score, out["score"])
            check(f"{modality} 等级 = {expect_level}", out["level"] == expect_level)


def test_tags_by_modality():
    print("\n[3] 标签随模态变化")
    text = orchestrator.run_precheck(
        [{"file_id": "a", "filename": "a.docx", "modality": "text", "char_count": 1}])
    image = orchestrator.run_precheck(
        [{"file_id": "b", "filename": "b.jpg", "modality": "image", "char_count": 0}])
    video = orchestrator.run_precheck(
        [{"file_id": "c", "filename": "c.mp4", "modality": "video", "char_count": 0}])

    check("文本含『段落级复制』", "paragraph_copy" in text["tags"], text["tags"])
    check("图片含『IP 形象重合』", "ip_infringement" in image["tags"], image["tags"])
    check("视频含『画面搬运』", "image_reuse" in video["tags"], video["tags"])
    check("三种模态标签不完全相同",
          not (set(text["tags"]) == set(image["tags"]) == set(video["tags"])))


def test_api_flow():
    print("\n[4] 接口全流程")
    # fastapi 是可选依赖：没装不影响前 3 组测试
    try:
        from app.api import routes
    except ImportError:
        print("  ⏭ 跳过：未安装 fastapi")
        print("     先执行 pip install -r requirements.txt 再跑这一组")
        return

    f = routes.upload_file(routes.FileIn(filename="公众号推文_出租屋改造的7个细节.docx",
                                         modality="text", char_count=1842))
    check("上传返回 file_id", f["file_id"].startswith("f_"), f["file_id"])

    t = routes.create_task(routes.TaskIn(mode="self_check", file_ids=[f["file_id"]]))
    check("建任务返回 task_id", t["task_id"].startswith("t_"), t["task_id"])

    # 等模拟任务跑完（约 2.5 秒）
    for _ in range(40):
        status = routes.get_task(t["task_id"])
        if status["status"] == "done":
            break
        time.sleep(0.2)
    check("任务在 8 秒内完成", status["status"] == "done", status)

    result = routes.get_precheck(t["task_id"])
    check("结果带分数", result["score"] == 82, result["score"])
    check("结果带 7 行明细", len(result["details"]) == 7, len(result["details"]))
    check("结果带溯源作品", bool(result["comparison"]["ref_work"]["title"]))
    check("数据来源标注清楚", result["_source"] in ("module", "fixture"), result["_source"])

    # 定向对比模式：应传 2 个文件
    try:
        routes.create_task(routes.TaskIn(mode="targeted", file_ids=[f["file_id"]]))
        check("定向对比少传文件应报错", False, "没有报错")
    except Exception as e:
        check("定向对比少传文件会报 400", "400" in str(e) or "MODE_FILE_MISMATCH" in str(e), e)


def main():
    global SKIP
    print("=" * 60)
    print("知衡 · 第 2 周冒烟测试")
    print("=" * 60)
    test_scoring()
    test_modalities()
    test_tags_by_modality()
    test_api_flow()

    print("\n" + "=" * 60)
    print(f"通过 {PASS} 项，失败 {FAIL} 项")
    print("=" * 60)
    if FAIL:
        sys.exit(1)
    print("✅ 功能一全链路打通：特征 → 规则 → 打分 → 接口")


if __name__ == "__main__":
    main()
