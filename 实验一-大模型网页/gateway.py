# -*- coding: utf-8 -*-
"""
gateway.py — 大模型网关

设计目标：系统所有大模型调用统一走 chat()，用一套 OpenAI 兼容协议
屏蔽供应商差异；任何失败（未配置 Key、网络异常、4xx、超时）都返回
(False, None, None)，由调用方降级到规则引擎，绝不向调用方抛异常。
"""
import os

import requests

# 供应商预设表：provider -> 配置。业务代码只认 provider 字符串。
PROVIDERS = {
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "api_key_env": "DEEPSEEK_API_KEY",
        "default_model": "deepseek-chat",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "api_key_env": "OPENAI_API_KEY",
        "default_model": "gpt-4o-mini",
    },
    "ollama": {
        "base_url": "http://127.0.0.1:11434/v1",
        "api_key_env": None,          # 本地模型无需 Key
        "default_model": "qwen2.5:7b",
    },
}

TIMEOUT = 30.0

# 最近一次失败原因，供 /api/models 与前端观测面板读取
last_error = None


def get_provider():
    return os.environ.get("LLM_PROVIDER", "deepseek")


def configured():
    """当前 provider 是否具备可用条件（有 Key，或本地模型无需 Key）。"""
    cfg = PROVIDERS.get(get_provider())
    if not cfg:
        return False
    if cfg["api_key_env"] is None:
        return True
    return bool(os.environ.get(cfg["api_key_env"]))


def chat(messages, temperature=0.7, model=None):
    """调用大模型。

    返回 (ok, reply, source)：
      ok=True  时 reply 为模型回复、source="llm"；
      ok=False 时 reply/source 为 None，调用方应降级到规则引擎。
    """
    global last_error
    provider = get_provider()
    cfg = PROVIDERS.get(provider)
    if not cfg:
        last_error = f"unknown provider: {provider}"
        return False, None, None

    api_key = cfg["api_key_env"] and os.environ.get(cfg["api_key_env"])
    if cfg["api_key_env"] and not api_key:
        last_error = f"API key not configured ({cfg['api_key_env']})"
        return False, None, None

    model = model or cfg["default_model"]
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    payload = {"model": model, "messages": messages, "temperature": temperature}

    try:
        r = requests.post(cfg["base_url"] + "/chat/completions",
                          headers=headers, json=payload, timeout=TIMEOUT)
    except requests.Timeout:
        last_error = f"timeout after {TIMEOUT}s"
        return False, None, None
    except requests.RequestException as e:
        last_error = f"network error: {type(e).__name__}"
        return False, None, None

    if r.status_code >= 400:
        last_error = f"HTTP {r.status_code}: {r.text[:200]}"
        return False, None, None

    try:
        data = r.json()
        reply = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, ValueError) as e:
        last_error = f"bad response: {type(e).__name__}"
        return False, None, None

    last_error = None
    return True, reply, "llm"
