# 知衡 · AIGC 内容版权比对与合规预检系统

> 面向创作者、版权方、内容平台的多模态侵权识别与风险前置排查系统。

## 团队成员与分工

| 成员 | 职责 | 负责文件 |
|---|---|---|
| **C** | 系统架构 / 业务引擎 / 前端主壳 | `backend/app/api/`、`backend/app/core/`、`backend/app/kb/`、`frontend/`、`docs/api_contract.md` |
| **A** | 文本 / 音频算法 + 文本前端组件 | `backend/app/features/text_audio/`、`frontend/src/components/text/` |
| **B** | 视觉 / 视频算法 + 视觉前端组件 | `backend/app/features/vision/`、`frontend/src/components/vision/` |

> **只改自己目录里的文件。** 需要改别人的，先在群里说一声。

## 目录结构

```
zhiheng/
├── backend/                 后端（Python / FastAPI）
│   ├── main.py              启动入口
│   ├── requirements.txt     依赖清单
│   └── app/
│       ├── api/routes.py    所有对外接口（C）
│       ├── core/scoring.py  综合评分逻辑（C）
│       ├── kb/faiss_store.py  底库封装（C）
│       └── features/        A、B 的特征提取模块（当前为空）
├── frontend/
│   └── mock/                前端原型（纯静态，双击可开）
│       ├── index.html       主壳 + 双模式入口 + 功能一
│       ├── app.js           渲染逻辑
│       └── data.js          假数据（第 2 周换成真接口）
├── mock/                    通用假数据 JSON（前后端共用）
└── docs/
    ├── api_contract.md      接口文档 —— 全组唯一真相
    └── git_5min.md          Git 五分钟上手
```

## 怎么跑

### 前端（最简单，不用装任何东西）

双击 `frontend/mock/index.html`，浏览器会打开。

### 后端

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

然后浏览器打开 http://127.0.0.1:8000/docs 就能看到所有接口。

## 接口文档

**`docs/api_contract.md` 是全组唯一的接口真相。**
任何人改了字段，必须同步更新这份文档，并在群里说一声。

## 每周交付

每周六（含当天）前：代码推到 GitHub，群里发运行截图或录屏。

- [x] 第 1 周：接口定义 + 全面并行开发
- [x] 第 2 周：真实数据替换假数据，打通功能一
- [ ] 第 3 周：标签分析与功能二、三闭环
- [ ] 第 4 周：全链路联调与部署

## 第 2 周做了什么（C）

功能一不再是"返回写死的 JSON"，而是真的走了一条流水线：

```
A/B 的特征模块(或样例) → rules 规则引擎 → scoring 打分 → 接口
   provider.py            rules.py        scoring.py   routes.py
                          orchestrator.py 负责串起来
```

| 文件 | 作用 |
|---|---|
| `app/core/orchestrator.py` | 编排层：拉特征 → 打标签 → 算分 → 组装响应 |
| `app/core/rules.py` | 规则引擎：维度值 → 状态 / 标签 / 判定依据 |
| `app/core/provider.py` | 适配层：A/B 写了就用真的，没写就退回 `mock/dimensions/*.json` |
| `backend/tests/test_pipeline.py` | 一条命令验证全链路 |

跑测试：

```bash
cd backend
python -m tests.test_pipeline
```

> A、B 交付后，`provider.py` 会自动切到他们的实现，**C 这边一行都不用改**。
> 想看当前用的是真模块还是样例，看接口返回里的 `_source` 字段。
