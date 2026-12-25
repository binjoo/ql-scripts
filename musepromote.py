#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('MusePromote签到')
# cron: 0 37 11 * * *
"""
MusePromote 每日签到：给 @MusePromoteBot 发送 /checkin，再发 /menu 读剩余机会。
环境变量见 lib/telegram.py（TG_API_ID / TG_API_HASH / TG_SESSION / PROXY_SOCKS5）。
"""
from lib import log, utils, telegram
import re

utils.random_delay(0, 600)
try:
    reply = telegram.send("@MusePromoteBot", "/checkin")
    log.info(f"签到回复: {reply}")
    menu = telegram.send("@MusePromoteBot", "/menu") or ""
    match = re.search(r"剩余机会：(\d+) 次", menu)
    if match:
        log.info(f"剩余机会 {match.group(1)} 次")
except Exception as e:
    log.error(f"签到失败: {type(e).__name__}: {e}")
    utils.push("MusePromote签到异常", f"{type(e).__name__}: {e}")
