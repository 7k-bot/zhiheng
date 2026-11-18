"""
知衡 · 所有对外接口（成员 C）

第 1 周的状态：接口全部存在，返回的是 mock 数据。
第 2 周把 _mock_precheck() 换成真实的算法调用即可，接口形状不变。

启动后打开 http://127.0.0.1:8000/docs 可以看到自动生成的接口文档。
"""

import json
import threading
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core import scoring

# 项目根目录：backend/app/api/routes.py -> 上溯 3 层到 zhiheng/
ROOT = Path(__file__).resolve().parents[3]
MOCK_FILE = ROOT / "mock" / "precheck_text.json"

router = APIRouter(prefix="/api/v1", tags=["知衡"])

# 内存里的任务表（第 2 周换成数据库）
TASKS: Dict[str, dict] = {}
FILES: Dict[str, dict] = {}
REPORTS: Dict[str, dict] = {}


# ============================================================
# 请求体定义
# ============================================================
class FileIn(BaseModel):
    """第 1 周的简化版上传：只传元信息，第 2 周换成 multipart 真上传。"""
    filename: str = Field(..., examples=["公众号推文_出租屋改造的7个细节.docx"])
    modality: str = Field("text", examples=["text", "image", "video"])
    char_count: int = Field(1842, examples=[1842])


class TaskIn(BaseModel):
    mode: str = Field(..., examples=["self_check", "targeted"])
    file_ids: List[str] = Field(..., examples=[["f_0001"]])
    options: dict = Field(default_factory=lambda: {"kb_scope": "all", "top_k": 5})


class KBQuery(BaseModel):
    modality: str = "text"
    vector: List[float]
    top_k: int = 5


class ReportIn(BaseModel):
    task_id: str
    template: str = "standard"


# ============================================================
# 工具函数
# ============================================================
def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _mock_precheck() -> dict:
    """读取 mock 数据。第 2 周替换成真实算法结果。"""
    if MOCK_FILE.exists():
        with open(MOCK_FILE, encoding="utf-8") as f:
            return json.load(f)
    raise HTTPException(status_code=503, detail="mock 数据缺失")


def _simulate_progress(task_id: str):
    """模拟任务推进：pending -> running(25/55/85) -> done。"""
    stages = [(0.5, 25, "parsing"), (1.2, 55, "feature"), (1.9, 85, "matching"), (2.5, 100, "scoring")]
    for delay, progress, stage in stages:
        time.sleep(delay - (0 if progress == 25 else 0))
        t = TASKS.get(task_id)
        if not t:
            return
        t.update({"status": "running", "progress": progress, "stage": stage,
                  "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00")})
    t = TASKS.get(task_id)
    if t:
        t.update({"status": "done", "progress": 100, "stage": "scoring",
                  "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00")})


# ============================================================
# 1. 健康检查
# ============================================================
@router.get("/health", summary="健康检查")
def health():
    return {"status": "ok", "service": "zhiheng", "version": "v1.0"}


# ============================================================
# 2. 上传文件（第 1 周为元信息版）
# ============================================================
@router.post("/files", summary="上传文件（第 1 周：只登记元信息）")
def upload_file(body: FileIn):
    file_id = _new_id("f")
    record = {
        "file_id": file_id,
        "filename": body.filename,
        "modality": body.modality,
        "size": 18432,
        "char_count": body.char_count,
        "sha256": "9f2c8e1b4a7d3f5c6e8a0b1d2c3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
    }
    FILES[file_id] = record
    return record


# ============================================================
# 3. 创建任务
# ============================================================
@router.post("/tasks", status_code=201, summary="创建比对任务")
def create_task(body: TaskIn):
    expected = 1 if body.mode == "self_check" else 2
    if len(body.file_ids) != expected:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "MODE_FILE_MISMATCH",
                              "message": f"{body.mode} 模式应传 {expected} 个文件",
                              "detail": {"received": len(body.file_ids)}}},
        )

    task_id = _new_id("t")
    TASKS[task_id] = {
        "task_id": task_id,
        "mode": body.mode,
        "file_ids": body.file_ids,
        "status": "pending",
        "progress": 0,
        "stage": "parsing",
        "error": None,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
    }
    threading.Thread(target=_simulate_progress, args=(task_id,), daemon=True).start()
    return {"task_id": task_id, "status": "pending", "mode": body.mode,
            "created_at": TASKS[task_id]["created_at"]}


# ============================================================
# 4. 查询任务状态
# ============================================================
@router.get("/tasks/{task_id}", summary="查询任务状态")
def get_task(task_id: str):
    t = TASKS.get(task_id)
    if not t:
        raise HTTPException(status_code=404, detail={"error": {"code": "TASK_NOT_FOUND",
                                                              "message": "任务不存在", "detail": None}})
    return {k: t[k] for k in ("task_id", "status", "progress", "stage", "error", "updated_at")}


# ============================================================
# 5. 功能一结果
# ============================================================
@router.get("/tasks/{task_id}/precheck", summary="获取功能一结果")
def get_precheck(task_id: str):
    t = TASKS.get(task_id)
    if not t:
        raise HTTPException(status_code=404, detail={"error": {"code": "TASK_NOT_FOUND",
                                                              "message": "任务不存在", "detail": None}})
    if t["status"] != "done":
        raise HTTPException(status_code=409, detail={"error": {"code": "TASK_NOT_READY",
                                                              "message": "任务尚未完成", "detail": None}})

    data = _mock_precheck()
    data["task_id"] = task_id
    data["mode"] = t["mode"]

    # 演示评分模块也是真的在算：用 mock 里的维度重算一遍，和写死的值对齐
    recalc = scoring.score_all(
        modality=data["radar"]["modality"],
        dimensions={d["key"]: d["value"] for d in data["radar"]["dims"]},
        ai_generated_prob=data["board"]["ai_generated_prob"],
        commercial_level=data["board"]["commercial_level"],
        originality=data["board"]["originality"],
    )
    data["score"] = recalc["score"]
    data["level"] = recalc["level"]
    data["level_label"] = recalc["level_label"]
    return data


# ============================================================
# 6. 功能二标记（第 3 周实现，先返回空结构）
# ============================================================
@router.get("/tasks/{task_id}/marks", summary="获取功能二标记（第 3 周实现）")
def get_marks(task_id: str):
    return {
        "task_id": task_id,
        "marks": [],
        "summary": {"by_color": {}, "by_severity": {}, "by_category": [], "conclusion": ""},
        "note": "第 3 周开发：接收 A、B 的坐标与时间戳后填充",
    }


# ============================================================
# 7. 生成报告
# ============================================================
@router.post("/reports", status_code=201, summary="生成合规报告（第 3 周实现）")
def create_report(body: ReportIn):
    report_id = _new_id("r")
    REPORTS[report_id] = {
        "report_id": report_id,
        "task_id": body.task_id,
        "status": "pending",
        "filename": f"AIGC版权合规研判报告_{body.task_id}.pdf",
        "pages": 0,
        "size": 0,
        "sha256_input": "9f2c8e1b4a7d…",
        "sha256_report": "",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        "download_url": f"/api/v1/reports/{report_id}/download",
        "note": "第 3 周开发：reportlab 生成 PDF + SHA-256 存证",
    }
    return REPORTS[report_id]


@router.get("/reports/{report_id}", summary="获取报告信息")
def get_report(report_id: str):
    r = REPORTS.get(report_id)
    if not r:
        raise HTTPException(status_code=404, detail={"error": {"code": "REPORT_NOT_FOUND",
                                                              "message": "报告不存在", "detail": None}})
    return r


# ============================================================
# 8. 底库检索
# ============================================================
@router.post("/kb/search", summary="底库向量检索")
def kb_search(body: KBQuery):
    # 第 1 周返回假的命中结果；第 2 周接入 app.kb.faiss_store.KBStore
    return {
        "hits": [
            {"work_id": "kb_1001", "title": "出租屋改造，我花了3000块", "score": 0.92, "modality": body.modality},
            {"work_id": "kb_1042", "title": "38㎡出租屋改造全记录", "score": 0.81, "modality": body.modality},
        ][: body.top_k],
        "elapsed_ms": 12,
        "backend": "mock",
    }
