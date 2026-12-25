# -*- coding: utf-8 -*-
"""统一日志：[时间] emoji 消息。每个级别可传第二个参数换 emoji，如 log.info("积分", "🥇")。"""
from datetime import datetime


def printf(message, emoji):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] {emoji} {message}", flush=True)


def info(message, emoji="ℹ️"):
    printf(message, emoji)


def success(message, emoji="✅"):
    printf(message, emoji)


def warn(message, emoji="⚠️"):
    printf(message, emoji)


warning = warn


def error(message, emoji="❌"):
    printf(message, emoji)


def debug(message, emoji="🔍"):
    printf(message, emoji)
