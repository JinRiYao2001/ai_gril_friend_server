"""
模型路由服务

OpenAI 兼容接口代理：根据请求体中的 model 字段，将请求转发到对应的后端地址。
支持流式（SSE）和非流式响应。

启动：
  uvicorn model_router.main:app --host 0.0.0.0 --port 9090

然后将主项目的 LLM_BASE_URL 设为 http://localhost:9090/v1 即可。
"""

import json
import logging

import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

from model_router.config import ROUTES, get_backend_url, reload_routes

logger = logging.getLogger("model_router")

app = FastAPI(title="Model Router", version="0.1.0")

# 后端请求超时：连接 10s，总体 5min（兼容长文本生成）
_TIMEOUT = httpx.Timeout(300.0, connect=10.0)

# 转发时不透传这些请求头（由 httpx 重新生成）
_SKIP_REQ_HEADERS = {"host", "content-length", "transfer-encoding", "connection"}

# 转发时不透传这些响应头
_SKIP_RESP_HEADERS = {"content-encoding", "transfer-encoding", "connection"}


def _build_forward_headers(request: Request) -> dict[str, str]:
    return {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in _SKIP_REQ_HEADERS
    }


async def _proxy(request: Request, path: str):
    """通用代理逻辑，适用于 chat/completions 和 embeddings。"""
    raw_body = await request.body()

    try:
        body_json: dict = json.loads(raw_body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="请求体必须是合法的 JSON")

    model: str = body_json.get("model", "")
    if not model:
        raise HTTPException(status_code=400, detail="请求体缺少 model 字段")

    backend = get_backend_url(model)
    if backend is None:
        raise HTTPException(
            status_code=404,
            detail=f"未找到 model={model!r} 的后端配置，当前路由表: {list(ROUTES)}",
        )

    target_url = f"{backend}/{path}"
    headers = _build_forward_headers(request)
    is_stream: bool = body_json.get("stream", False)

    logger.info("→ %s  model=%s  stream=%s  target=%s", path, model, is_stream, target_url)

    try:
        if is_stream:
            return await _stream_response(target_url, raw_body, headers)
        else:
            return await _json_response(target_url, raw_body, headers)
    except httpx.ConnectError as e:
        raise HTTPException(status_code=502, detail=f"无法连接后端 {backend}: {e}")
    except httpx.TimeoutException as e:
        raise HTTPException(status_code=504, detail=f"后端请求超时: {e}")


async def _json_response(url: str, body: bytes, headers: dict) -> JSONResponse:
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        resp = await client.post(url, content=body, headers=headers)

    # 尝试 JSON，失败则原文返回
    try:
        return JSONResponse(content=resp.json(), status_code=resp.status_code)
    except Exception:
        return JSONResponse(
            content={"error": resp.text}, status_code=resp.status_code
        )


async def _stream_response(url: str, body: bytes, headers: dict) -> StreamingResponse:
    """把后端的 SSE 流原样透传给客户端。"""

    async def _gen():
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            async with client.stream("POST", url, content=body, headers=headers) as resp:
                # 透传 SSE 数据块
                async for chunk in resp.aiter_bytes(chunk_size=None):
                    yield chunk

    return StreamingResponse(
        _gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ─── 路由 ────────────────────────────────────────────────────────────────────

@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    return await _proxy(request, "chat/completions")


@app.post("/v1/embeddings")
async def embeddings(request: Request):
    return await _proxy(request, "embeddings")


@app.get("/v1/models")
async def list_models():
    """列出路由表中所有可用的模型（兼容 OpenAI /v1/models）。"""
    return {
        "object": "list",
        "data": [
            {"id": model, "object": "model", "created": 0, "owned_by": "router"}
            for model in ROUTES
        ],
    }


# ─── 管理接口 ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "routes": ROUTES}


@app.post("/admin/reload")
async def admin_reload():
    """热重载 routes.yaml，无需重启服务。"""
    reload_routes()
    return {"status": "reloaded", "routes": ROUTES}
