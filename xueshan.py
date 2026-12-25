#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('雪山群签到')
# cron: 0 53 11 * * *
"""
雪山群每日签到：给群组 @xueshan0001 发送「签到」，展示机器人回复。
环境变量见 lib/telegram.py（TG_API_ID / TG_API_HASH / TG_SESSION / PROXY_SOCKS5）。
"""
from lib import log, utils, telegram

utils.random_delay(0, 600)
try:
    reply = telegram.send("@xueshan0001", "签到")
    if reply and "已经签到" in reply:
        log.info("今日已签到")
    elif reply:
        log.info(f"签到回复: {reply}")
    else:
        log.warn("未收到签到回复")
except Exception as e:
    log.error(f"签到失败: {type(e).__name__}: {e}")
    utils.push("雪山群签到异常", f"{type(e).__name__}: {e}")
