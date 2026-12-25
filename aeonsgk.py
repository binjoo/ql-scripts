#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('AEONSGK签到')
# cron: 0 21 11 * * *
"""
AEONSGK 每日签到：给 @AEONSGKBot 发送 /qd，再发 /help 读总积分。
环境变量见 lib/telegram.py（TG_API_ID / TG_API_HASH / TG_SESSION / PROXY_SOCKS5）。
"""
from lib import log, utils, telegram
import re

utils.random_delay(0, 600)
try:
    reply = telegram.send("@AEONSGKBot", "/qd") or ""
    match = re.search(r"查询积分 \+(\d+)", reply)
    if match:
        log.success(f"签到成功，查询积分 +{match.group(1)}")
    elif "已经签到" in reply:
        log.info("今日已签到")
    else:
        log.warn(f"签到回复: {reply}")
    help_reply = telegram.send("@AEONSGKBot", "/help") or ""
    match = re.search(r"积分:\s*(\d+)", help_reply)
    if match:
        log.info(f"当前积分 {match.group(1)}")
except Exception as e:
    log.error(f"签到失败: {type(e).__name__}: {e}")
    utils.push("AEONSGK签到异常", f"{type(e).__name__}: {e}")
