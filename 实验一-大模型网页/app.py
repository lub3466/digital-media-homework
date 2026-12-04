# -*- coding: utf-8 -*-
"""
app.py — FastAPI 后端：通用对话接口 /api/chat + 静态前端

接口契约（见验收标准）：
  - 入参 message（默认 ""）、temperature（默认 0.7）；
  - 空消息返回 400，detail 为可读中文「消息不能为空」；
  - 有模型时调用网关，返回 {"reply": ..., "source": "llm"}；
  - 无模型/调用失败时降级规则引擎，返回 {"reply": 兜底话术, "source": "rule"}，不抛异常。
"""
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import gateway
import rule_engine

app = FastAPI(title="启思 · 通用对话")

SYSTEM_PROMPT = "你是启思学习助手，回答简洁、准确。"


class ChatRequest(BaseModel):
    message: str = ""
    temperature: float = 0.7


@app.post("/api/chat")
def chat(req: ChatRequest):
    # 1. 校验入参：空消息直接 400，可读中文
    if not req.message.strip():
        return JSONResponse(status_code=400, content={"detail": "消息不能为空"})

    # 2. 组装 messages（OpenAI 格式对话数组）
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": req.message},
    ]

    # 3. 调用网关；失败降级，绝不抛异常给前端
    ok, reply, source = gateway.chat(messages, temperature=req.temperature)
    if not ok:
        reply, source = rule_engine.reply(messages), "rule"

    return {"reply": reply, "source": source, "last_error": gateway.last_error}


@app.get("/api/models")
def models():
    return {
        "provider": gateway.get_provider(),
        "configured": gateway.configured(),
        "last_error": gateway.last_error,
    }


@app.get("/")
def index():
    return FileResponse("static/index.html")


app.mount("/static", StaticFiles(directory="static"), name="static")
