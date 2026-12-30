#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('DNSHE群签到')
# cron: 0 51 8 * * *
"""
DNSHE 用户交流社区群组每日签到：发送 /checkin@DNSHEbot，展示机器人回复。
群组 ID -1003219886860，回复 30 秒后自动删除，lib 读取回复在删除前完成。
环境变量见 lib/telegram.py（TG_API_ID / TG_API_HASH / TG_SESSION / PROXY_SOCKS5）。
"""
from lib import log, utils, telegram

utils.random_delay(0, 600)
try:
    reply = telegram.send(-1003219886860, "/checkin@DNSHEbot")
    if reply and "已成功签到" in reply:
        log.info("今日已签到")
    elif reply and "签到成功" in reply:
        log.info(f"签到回复: {reply}")
    elif reply:
        log.warn(f"签到回复异常: {reply}")
        utils.push("DNSHE群签到异常", reply)
    else:
        log.warn("未收到签到回复")
        utils.push("DNSHE群签到异常", "未收到签到回复")
except Exception as e:
    log.error(f"签到失败: {type(e).__name__}: {e}")
    utils.push("DNSHE群签到异常", f"{type(e).__name__}: {e}")
