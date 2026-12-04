# 实验一 · 大模型网页：通用对话与降级设计

实现「网关 → 规则引擎兜底 → /api/chat → 自由问答页」最小闭环。

- gateway.py   统一 OpenAI 兼容协议，失败返回 (False,None,None) 由调用方降级
- rule_engine.py  规则引擎兜底（source=rule）
- app.py       FastAPI：/api/chat（空消息 400、无 Key 降级）、/api/models
- static/index.html  自由问答页（回车发送、思考中禁用、来源徽标、textContent 防 XSS）

运行：
\\\
pip install fastapi uvicorn requests
python -m uvicorn app:app --port 8080
\\\
未配置 Key 时自动降级到规则引擎；配置 DEEPSEEK_API_KEY 后自动切换为真实模型（source=llm）。
