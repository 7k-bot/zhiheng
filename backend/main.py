"""
知衡 · 后端启动入口（成员 C）

运行：
    cd backend
    pip install -r requirements.txt
    python -m uvicorn main:app --reload --port 8000

打开：
    http://127.0.0.1:8000/docs      自动生成的接口文档
    http://127.0.0.1:8000/api/v1/health   健康检查
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router

app = FastAPI(
    title="知衡 · AIGC 内容版权比对与合规预检系统",
    version="1.0.0",
    description="第 1 周原型：接口全部就绪，数据来自 mock。接口契约见 docs/api_contract.md",
)

# 允许前端本地调试跨域（第 4 周部署时改成具体域名）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/", include_in_schema=False)
def root():
    return {
        "service": "知衡 AIGC 版权合规预检系统",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
