# 知衡 · 接口契约 api_contract.md

| 项 | 值 |
|---|---|
| 版本 | **v1.0**（第 1 周冻结版） |
| 维护人 | 成员 C |
| 冻结日期 | 2026-11-19 |
| 适用对象 | 前端、后端编排层、A（文本/音频）、B（视觉/视频） |

> **变更规则（重要）**
> 1. 本版本**只允许加字段，不允许删字段、改字段名、改类型**。
> 2. 任何人要改结构，先在群里说，由 C 改文档并升版本号（v1.1、v1.2…）。
> 3. A、B 实现时**照着第 6 节的 JSON 写**，字段名一个字母都别改。

---

## 1. 通用约定

| 项 | 约定 |
|---|---|
| Base URL | `http://127.0.0.1:8000/api/v1` |
| 编码 | UTF-8 |
| 请求/响应 | `application/json`（上传文件除外，用 `multipart/form-data`） |
| 时间格式 | ISO 8601 带时区，例：`2026-11-19T10:12:00+08:00` |
| 数值精度 | 相似度、概率统一用 **0~1 的小数**，保留 4 位；分数用 **0~100 的整数** |
| 主键格式 | 前缀 + 下划线 + 序号，例：`f_0001`（文件）、`t_0001`（任务）、`r_0001`（报告） |
| 鉴权 | 第 1~2 周不做，第 3 周再加 Token |

### 统一错误响应

所有接口出错时都返回这个结构，HTTP 状态码用 4xx/5xx：

```json
{
  "error": {
    "code": "FILE_TOO_LARGE",
    "message": "文件超过 100MB 限制",
    "detail": { "size": 134217728, "limit": 104857600 }
  }
}
```

---

## 2. 任务状态机

```
   POST /tasks
        │
        ▼
   ┌─────────┐   worker 取到任务   ┌─────────┐   全部完成   ┌──────┐
   │ pending │ ─────────────────▶ │ running │ ───────────▶ │ done │
   └─────────┘                     └─────────┘              └──────┘
                                        │
                                        │ 任何环节异常
                                        ▼
                                   ┌────────┐
                                   │ failed │
                                   └────────┘
```

| 状态 | 含义 | 前端表现 |
|---|---|---|
| `pending` | 已创建，等待处理 | 排队中… |
| `running` | 正在比对 | 显示进度条 + 当前阶段 |
| `done` | 完成，可以取结果 | 自动跳结果页 |
| `failed` | 失败 | 显示 `error` 与重试按钮 |

`progress` 用 0~100 的整数，`stage` 用下面四个值之一：
`parsing`（解析文件）→ `feature`（提特征）→ `matching`（比对底库）→ `scoring`（打分）。

---

## 3. 数据模型总览

| 模型 | 说明 | 谁产出 |
|---|---|---|
| `File` | 上传的文件元信息 | C |
| `Task` | 一次比对任务 | C |
| `DimensionResult` | **三个模态统一的结构**（核心！） | A / B |
| `PrecheckResult` | 功能一的结果（分数、雷达、看板、明细） | C 汇总 |
| `Mark` | 功能二的一条标记 | C 汇总 |
| `Report` | 合规报告 | C |

> **设计要点**：文本、图片、视频三种模态，A 和 B 都返回**同一个 `DimensionResult` 结构**，只是 `dimensions` 里的键不同。这样 C 的编排层只写一遍，不用为三种模态写三套逻辑。

---

## 4. 对外接口（前端 ↔ 后端）

### 4.1 上传文件

`POST /files`

请求：`multipart/form-data`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| file | binary | 是 | 单个文件 |
| modality | string | 是 | `text` / `image` / `video` |

响应 `200`：

```json
{
  "file_id": "f_0001",
  "filename": "公众号推文_出租屋改造的7个细节.docx",
  "modality": "text",
  "size": 18432,
  "char_count": 1842,
  "sha256": "9f2c8e1b4a7d3f5c6e8a0b1d2c3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e",
  "created_at": "2026-11-19T10:12:00+08:00"
}
```

---

### 4.2 创建比对任务

`POST /tasks`

请求：

```json
{
  "mode": "self_check",
  "file_ids": ["f_0001"],
  "options": { "kb_scope": "all", "top_k": 5 }
}
```

| 字段 | 类型 | 说明 |
|---|---|---|
| mode | string | `self_check` 智能自查（1 个文件）／`targeted` 定向对比（2 个文件） |
| file_ids | string[] | 自查传 1 个；定向对比传 2 个，顺序为 `[待测, 参照]` |
| options.kb_scope | string | `all` 全库／`none` 不查底库（定向对比必须为 `none`） |
| options.top_k | int | 返回前 K 个候选，默认 5 |

响应 `201`：

```json
{
  "task_id": "t_0001",
  "status": "pending",
  "mode": "self_check",
  "created_at": "2026-11-19T10:12:30+08:00"
}
```

---

### 4.3 查询任务状态

`GET /tasks/{task_id}`

响应 `200`：

```json
{
  "task_id": "t_0001",
  "status": "running",
  "progress": 45,
  "stage": "matching",
  "queue_position": 0,
  "error": null,
  "updated_at": "2026-11-19T10:12:41+08:00"
}
```

失败时：

```json
{
  "task_id": "t_0001",
  "status": "failed",
  "progress": 20,
  "stage": "feature",
  "error": { "code": "FEATURE_FAILED", "message": "文本特征提取失败：文件编码无法识别", "detail": null },
  "updated_at": "2026-11-19T10:12:41+08:00"
}
```

> 前端轮询间隔建议 800ms，`done` / `failed` 后停止。

---

### 4.4 获取功能一结果（预检）

`GET /tasks/{task_id}/precheck`

响应 `200`：

```json
{
  "task_id": "t_0001",
  "mode": "self_check",

  "score": 82,
  "level": "red",
  "level_label": "高风险",
  "tags": ["suspected_rewrite", "paragraph_copy", "ai_generated"],
  "tags_label": ["疑似洗稿", "段落级复制", "AI 生成痕迹"],

  "comparison": {
    "scope": "kb",
    "ref_work": { "work_id": "kb_1001", "title": "出租屋改造，我花了3000块", "author": "家居研究所", "published_at": "2024-09" },
    "kb_total": 12846,
    "elapsed_ms": 3200
  },

  "radar": {
    "modality": "text",
    "total": 78.9,
    "dims": [
      { "key": "style",     "name": "行文习惯", "value": 0.88, "weight": 0.35, "contribution": 30.8 },
      { "key": "plot",      "name": "故事剧情", "value": 0.82, "weight": 0.30, "contribution": 24.6 },
      { "key": "character", "name": "人物设定", "value": 0.64, "weight": 0.20, "contribution": 12.8 },
      { "key": "term",      "name": "专属名词", "value": 0.71, "weight": 0.15, "contribution": 10.7 }
    ]
  },

  "board": {
    "ai_generated_prob": 0.87,
    "ai_generated_level": "high",
    "commercial_level": "high",
    "originality": 0.28,
    "exemption_applied": false,
    "exemption_line": 0.40,
    "items": [
      { "key": "ai", "name": "AI 生成概率", "value": 0.87, "level": "high", "note": "模板化过渡 4 处、句长过于均匀" },
      { "key": "commercial", "name": "商业牟利特征", "value": "high", "level": "high", "note": "品牌指向 3 处、导购句式" },
      { "key": "originality", "name": "原创 / 复用占比", "value": 0.28, "level": "low", "note": "复用表述 72%" }
    ]
  },

  "adjustments": {
    "base": 78.9,
    "items": [
      { "key": "ai_forge",  "name": "AI 伪造成分", "delta": 6.0, "reason": "生成概率 87%，高于 60% 阈值" },
      { "key": "commercial", "name": "商业牟利",   "delta": 3.0, "reason": "构成商业使用场景" },
      { "key": "exemption",  "name": "原创豁免",   "delta": -6.0, "reason": "原创仅 28%，未达 40% 豁免线" }
    ],
    "final": 82
  },

  "details": [
    { "key": "style", "name": "行文习惯", "category": "文本维度", "value": 0.88, "status": "high", "contribution": 30.8,
      "basis": "第 2 段段落级复制 92%；第 9 段金句逐字重合 100%" },
    { "key": "plot", "name": "故事剧情", "category": "文本维度", "value": 0.82, "status": "high", "contribution": 24.6,
      "basis": "“7 个细节”排列顺序与底库完全同构" },
    { "key": "character", "name": "人物设定 · 立意偏离", "category": "文本维度", "value": 0.64, "status": "medium", "contribution": 12.8,
      "basis": "自称“从业八年设计师”与账号历史人设不符" },
    { "key": "term", "name": "专属名词", "category": "文本维度", "value": 0.71, "status": "medium", "contribution": 10.7,
      "basis": "“奶油风 / 微水泥 / 无主灯”三词组合同现" },
    { "key": "ai", "name": "AI 生成概率", "category": "伪造检测", "value": 0.87, "status": "high", "contribution": 6.0,
      "basis": "模板化过渡 4 处、句长分布过于均匀" },
    { "key": "commercial", "name": "商业牟利特征", "category": "合规研判", "value": "high", "status": "medium", "contribution": 3.0,
      "basis": "品牌指向 3 处、导购句式、文末带货入口" },
    { "key": "originality", "name": "原创演绎占比", "category": "合规研判", "value": 0.28, "status": "low", "contribution": -6.0,
      "basis": "未达 40% 二创豁免线，仅小幅降级" }
  ],

  "created_at": "2026-11-19T10:12:50+08:00"
}
```

**字段说明**

| 字段 | 说明 |
|---|---|
| `score` | 0~100 整数，越大越危险 |
| `level` | `green`（0~39）／`yellow`（40~74）／`red`（75~100） |
| `tags` | 机器可读的标签枚举，见第 7 节 |
| `radar.dims[].value` | 0~1，前端画雷达图时 ×100 显示 |
| `radar.total` | 加权综合相似度（×100 后即 78.9），保留 1 位小数 |
| `board.exemption_applied` | 是否触发二创豁免（原创 ≥ 40%） |
| `adjustments` | 分数如何从 `base` 变成 `final`，前端直接显示这条算式 |
| `details` | 功能一底部明细表的 7 行，`contribution` 带正负号 |

---

### 4.5 获取功能二标记

`GET /tasks/{task_id}/marks`

响应 `200`：

```json
{
  "task_id": "t_0001",
  "mode": "self_check",
  "files": [
    { "file_id": "f_0001", "filename": "公众号推文_出租屋改造的7个细节.docx", "role": "target" }
  ],
  "marks": [
    {
      "mark_id": "m_01",
      "seq": 1,
      "color": "red",
      "severity": "high",
      "confidence": 0.92,
      "category": "copy",
      "dim": "style",
      "loc": { "type": "para", "para": 2, "char_start": 12, "char_end": 86 },
      "fact": "与底库《出租屋改造，我花了3000块》第 3 段段落级重合",
      "conclusion": "句序、连接词与用词基本一致，属段落级复制",
      "evidence": [{ "ref_work_id": "kb_1001", "similarity": 0.92 }]
    },
    {
      "mark_id": "m_02",
      "seq": 2,
      "color": "orange",
      "severity": "high",
      "confidence": 0.68,
      "category": "rewrite",
      "dim": "style",
      "loc": { "type": "para", "para": 3, "char_start": 0, "char_end": 55 },
      "fact": "“先说墙面”句式模板与底库同款",
      "conclusion": "全文复用 4 次，属改写式复用而非原创表达",
      "evidence": []
    },
    {
      "mark_id": "m_05",
      "seq": 5,
      "color": "orange",
      "severity": "medium",
      "confidence": 0.91,
      "category": "face_swap",
      "dim": "ai_forge",
      "loc": { "type": "bbox", "bbox": [276, 62, 118, 132], "time_range": [65.0, 88.0] },
      "fact": "面部区域存在换脸痕迹",
      "conclusion": "光影方向与颈部分界线不一致，口型与语音存在 3 帧错位",
      "evidence": []
    }
  ],
  "summary": {
    "by_color": { "red": 3, "orange": 3, "yellow": 2 },
    "by_severity": { "high": 5, "medium": 3, "low": 0 },
    "by_category": [
      { "category": "copy", "name": "复制重合", "count": 3, "chars": 486 },
      { "category": "rewrite", "name": "改写洗稿", "count": 3 },
      { "category": "deviation", "name": "立意 / 设定偏离", "count": 2 }
    ],
    "conclusion": "风险集中在行文与信息编排层面：与底库存在段落级与金句级逐字重合，“7 个细节”排列顺序亦完全同构。"
  }
}
```

**`loc.type` 三种取值（关键，A/B 必须按这个给）**

| type | 用于 | 字段 |
|---|---|---|
| `para` | 文本 | `para`（段落序号，从 1 开始）、`char_start`、`char_end`（字符偏移，左闭右开） |
| `bbox` | 图片 / 视频帧 | `bbox` = `[x, y, w, h]`，相对原图像素 |
| `time` | 视频时段 | `time_range` = `[start_sec, end_sec]`，秒，保留 1 位小数 |

> 视频的换脸标记可能**同时**有 `bbox` 和 `time_range`，前端优先用 `time_range` 画时间轴，用 `bbox` 画画面框。

---

### 4.6 生成合规报告

`POST /reports`

请求：

```json
{ "task_id": "t_0001", "template": "standard" }
```

响应 `201`：

```json
{
  "report_id": "r_0001",
  "task_id": "t_0001",
  "status": "running",
  "created_at": "2026-11-19T10:15:00+08:00"
}
```

---

### 4.7 获取报告

`GET /reports/{report_id}`

响应 `200`：

```json
{
  "report_id": "r_0001",
  "task_id": "t_0001",
  "status": "done",
  "filename": "AIGC版权合规研判报告_t_0001.pdf",
  "pages": 6,
  "size": 842137,
  "sha256_input": "9f2c8e1b4a7d…",
  "sha256_report": "1a2b3c4d5e6f…",
  "created_at": "2026-11-19T10:15:02+08:00",
  "download_url": "/api/v1/reports/r_0001/download"
}
```

`GET /reports/{report_id}/download` 返回 `application/pdf` 二进制流。

---

### 4.8 底库检索（C 内部用，也可给 A/B 调试）

`POST /kb/search`

```json
{ "modality": "text", "vector": [0.12, -0.33, 0.88], "top_k": 5 }
```

响应：

```json
{
  "hits": [
    { "work_id": "kb_1001", "title": "出租屋改造，我花了3000块", "score": 0.92, "modality": "text" }
  ],
  "elapsed_ms": 12
}
```

---

## 5. 对内接口（A / B 的模块 → C 的编排层）

> 这一节**不是 HTTP 接口**，是 Python 函数的返回约定。
> A、B 写完后，C 直接调用，**不需要你们关心 HTTP**。

### 5.1 统一返回结构 `DimensionResult`

```python
# 三个模态共用这一个结构
{
  "modality": "text" | "image" | "video",
  "file_id": "f_0001",
  "dimensions": { "<维度key>": 0.0~1.0, ... },   # 各维度相似度
  "hits": [ <Hit>, ... ],                        # 命中的具体位置
  "ai_generated_prob": 0.0~1.0,                  # AI 生成概率
  "commercial_level": "low" | "medium" | "high", # 商业牟利特征（可缺省为 low）
  "originality": 0.0~1.0,                        # 原创占比
  "meta": { "model": "xxx", "cost_ms": 320 }
}
```

### 5.2 文本模态（A）

```json
{
  "modality": "text",
  "file_id": "f_0001",
  "dimensions": { "plot": 0.82, "character": 0.64, "term": 0.71, "style": 0.88 },
  "hits": [
    {
      "dim": "style",
      "para": 2,
      "char_start": 12,
      "char_end": 86,
      "similarity": 0.92,
      "ref_work_id": "kb_1001",
      "snippet": "很多博主都在说，出租屋改造的核心是“低成本高质感”……"
    }
  ],
  "ai_generated_prob": 0.87,
  "commercial_level": "high",
  "originality": 0.28,
  "meta": { "model": "tfidf+simhash", "cost_ms": 320 }
}
```

维度 key 固定为：`plot`（故事剧情）、`character`（人物设定）、`term`（专属名词）、`style`（行文习惯）。

### 5.3 图片模态（B）

```json
{
  "modality": "image",
  "file_id": "f_0002",
  "dimensions": { "character_image": 0.91, "pose": 0.77, "color_style": 0.64, "text_logo": 0.88 },
  "hits": [
    {
      "dim": "character_image",
      "bbox": [121, 167, 194, 212],
      "similarity": 0.91,
      "ref_work_id": "kb_2001",
      "ref_title": "星星兔 · 秋日"
    }
  ],
  "ai_generated_prob": 0.12,
  "commercial_level": "low",
  "originality": 0.74,
  "meta": { "model": "clip+orb", "cost_ms": 890 }
}
```

维度 key 固定为：`character_image`（角色形象）、`pose`（动作与站位）、`color_style`（色彩与画风）、`text_logo`（画面文字 / Logo）。

### 5.4 视频模态（B）

```json
{
  "modality": "video",
  "file_id": "f_0003",
  "dimensions": { "shot_reuse": 0.96, "person": 0.89, "dialogue": 0.78, "voiceprint": 0.82, "story": 0.67 },
  "hits": [
    { "dim": "shot_reuse", "start": 24.0, "end": 41.0, "similarity": 0.96, "ref_work_id": "kb_3001" },
    { "dim": "person", "bbox": [276, 62, 118, 132], "start": 65.0, "end": 88.0, "similarity": 0.89, "ref_work_id": "kb_3001" }
  ],
  "ai_generated_prob": 0.61,
  "commercial_level": "medium",
  "originality": 0.41,
  "meta": { "model": "ffmpeg+clip", "cost_ms": 4200 }
}
```

维度 key 固定为：`shot_reuse`（画面直接搬运）、`person`（人物形象）、`dialogue`（原声台词）、`voiceprint`（声纹特征）、`story`（故事剧情）。

---

## 6. 评分模型（C 实现，所有人可对照）

### 6.1 加权相似度

```
加权相似度 = Σ(维度值 × 权重) × 100
```

权重按模态写死（第 2 周可根据实测调，但必须改文档升版本）：

| 模态 | 维度权重 |
|---|---|
| 文本 | `style` 0.35、`plot` 0.30、`character` 0.20、`term` 0.15 |
| 图片 | `character_image` 0.40、`pose` 0.25、`color_style` 0.20、`text_logo` 0.15 |
| 视频 | `shot_reuse` 0.30、`person` 0.20、`dialogue` 0.20、`voiceprint` 0.15、`story` 0.15 |

**示例**：0.88×0.35 + 0.82×0.30 + 0.64×0.20 + 0.71×0.15 = 0.7890 → **78.9**

### 6.2 风险调整（按顺序执行）

| # | 条件 | 调整 | 说明 |
|---|---|---|---|
| 1 | `ai_generated_prob ≥ 0.60` | **+6.0** | AI 伪造成分 |
| 2 | `commercial_level == "high"` | **+3.0** | 商业牟利 |
| 3 | `originality ≥ 0.40` | **按比例降级**，最多 −20 | 触发二创豁免 |
| 3' | `0.20 ≤ originality < 0.40` | **−6.0** | 未达豁免线，小幅降级 |
| 3'' | `originality < 0.20` | **0** | 几乎无原创，不降级 |

### 6.3 最终分数与等级

```
score = clamp(base + Σdelta, 0, 100)  →  取整数
```

| 区间 | level | 文案 |
|---|---|---|
| 0 ~ 39 | `green` | 低风险 |
| 40 ~ 74 | `yellow` | 中风险 |
| 75 ~ 100 | `red` | 高风险 |

**完整示例**：78.9 + 6.0 + 3.0 − 6.0 = 81.9 → **82** → `red`

---

## 7. 枚举表

### 7.1 标签 `tags`

| code | 中文 | 典型来源 |
|---|---|---|
| `suspected_rewrite` | 疑似洗稿 | 文本 `style` 高 |
| `paragraph_copy` | 段落级复制 | 文本命中整段 |
| `ai_generated` | AI 生成痕迹 | `ai_generated_prob` 高 |
| `ai_face_swap` | AI 换脸 | 视频 `person` + 伪影 |
| `image_reuse` | 画面搬运 | 视频 `shot_reuse` 高 |
| `ip_infringement` | IP 形象重合 | 图片 `character_image` 高 |
| `brand_mark` | 品牌标志雷同 | 图片 `text_logo` 高 |
| `deviation` | 立意偏离 | 文本 `character` 高 |

### 7.2 其他枚举

| 枚举 | 取值 |
|---|---|
| `mode` | `self_check`、`targeted` |
| `status` | `pending`、`running`、`done`、`failed` |
| `level` | `green`、`yellow`、`red` |
| `severity` / `status`（明细行） | `high`、`medium`、`low` |
| `color`（标记） | `red`、`orange`、`yellow` |
| `category`（标记） | `copy`、`rewrite`、`deviation`、`ai_forge` |
| `modality` | `text`、`image`、`video` |

---

## 8. 错误码

| code | HTTP | 含义 |
|---|---|---|
| `INVALID_PARAM` | 400 | 参数缺失或格式错 |
| `MODE_FILE_MISMATCH` | 400 | 自查应传 1 个文件，定向对比应传 2 个 |
| `FILE_NOT_FOUND` | 404 | file_id 不存在 |
| `TASK_NOT_FOUND` | 404 | task_id 不存在 |
| `TASK_NOT_READY` | 409 | 任务还没完成，不能取结果 |
| `FILE_TOO_LARGE` | 413 | 超过 100MB |
| `UNSUPPORTED_TYPE` | 415 | 不支持的文件类型 |
| `FEATURE_FAILED` | 500 | A/B 的特征模块抛错 |
| `KB_UNAVAILABLE` | 503 | 底库未就绪 |

---

## 9. 版本记录

| 版本 | 日期 | 变更 | 人 |
|---|---|---|---|
| v1.0 | 2026-11-19 | 初版冻结：8 个对外接口 + 3 个模态统一结构 + 评分模型 | C |
| v1.1 | 2026-12-03 | **新增** `_source` 字段（`module` / `fixture`），标明数据来自真实模块还是样例；其余字段一个没动 | C |

> v1.1 是**增量**变更：v1.0 的字段全部保留，A、B 已写的代码不需要改。

---

## 10. 给 A、B 的三句话

1. **你只实现第 5 节的一个函数**，返回那个 dict，不用管 HTTP、不用管数据库。
2. **维度 key 别改名**（`style`、`plot`…），改了 C 的评分会静默算错。
3. **`hits` 里的定位信息（段落号 / bbox / 时间区间）一定要给**，功能二的标记全靠它，缺了第 3 周返工。
