# -*- coding: utf-8 -*-
"""
rule_engine.py — 规则引擎兜底

无 Key / 模型不可用时，由这里产出固定话术，source=rule。
原则：任何新增功能都不能假设大模型一定可用。
"""

FALLBACK = "当前使用离线规则模式，请先配置模型 Key，或选择知识点开始学习。"


def reply(_messages):
    """规则引擎不消费消息内容，统一返回兜底话术。"""
    return FALLBACK
