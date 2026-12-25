#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('LinuxSB 签到')
# cron: 0 5 11 * * *
"""
环境变量：
  LINUXSB_COOKIE  必填，浏览器登录 linux.sb 后复制的 Cookie（只需 bbs_auth）
本地开发：项目根目录 .env 里配（utils 自动加载）；青龙在面板环境变量里配。
签到接口对照开源项目 Eitan-S-23/NodeSeek-DeepFlood-LinuxSB-Checkin 的
linuxsb_daily.py requests 通道：GET /daily_checkin 取 _csrf 与签到状态，
POST /daily_checkin 提交 _csrf，响应 ok=1 为成功。站点间歇开启
Cloudflare 挑战时 requests 通道会被 403 拦截，此时报错推送，次日再试。
"""
from lib import log, utils
utils.ensure_deps("requests")
import requests
import os
import re
import sys

BASE_URL = "https://linux.sb"
CHECKIN_URL = f"{BASE_URL}/daily_checkin"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36 Edg/157.0.0.0")
TIMEOUT = (10, 30)
CSRF_RE = re.compile(r'name="_csrf"\s+value="([^"]+)"')
CHECKED_IN_TEXT = "已签到"  # 页面文案为「今天已签到」

session = requests.Session()
session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
})
session.proxies.update({k: v for k, v in (("http", os.getenv("PROXY_HTTP")),
                                           ("https", os.getenv("PROXY_HTTPS"))) if v})
for part in os.getenv("LINUXSB_COOKIE", "").split(";"):
    if "=" in part:
        name, value = part.strip().split("=", 1)
        if name not in ("cf_clearance", "__cf_bm"):
            session.cookies.set(name, value, domain="linux.sb")

errors = []  # 只收集异常，有异常才推送，全部正常不推送


def request(method, path, **kw):
    try:
        r = session.request(method, f"{BASE_URL}{path}", timeout=TIMEOUT, **kw)
        r.raise_for_status()
        return r
    except Exception as e:
        log.error(f"{path} 请求失败: {type(e).__name__}: {e}")
        return None


def overview():
    r = request("GET", "/daily_checkin",
                headers={"Accept": "text/html,application/xhtml+xml"})
    if r is None:
        return
    for label in ("连续天数", "累计签到"):
        match = re.search(rf"<strong>(\d+)</strong><span>{label}</span>", r.text)
        if match:
            log.info(f"{label} {match.group(1)}")
    match = re.search(r'data-user-follow-stat="points">积分 <b title="([\d,]+)"', r.text)
    if match:
        log.info(f"积分总额 {match.group(1)}")
    match = re.search(r'data-user-follow-stat="wallet">烧饼 <b title="([\d,]+)"', r.text)
    if match:
        log.info(f"烧饼 {match.group(1)}")


def sign():
    r = request("GET", "/daily_checkin",
                headers={"Accept": "text/html,application/xhtml+xml"})
    if r is None:
        errors.append("打开签到页失败")
        return
    html = r.text
    if "/login" in r.url or 'name="password"' in html:
        log.error("登录失效，请更新 LINUXSB_COOKIE")
        errors.append("登录失效，请更新 LINUXSB_COOKIE")
        return
    if CHECKED_IN_TEXT in html:
        log.success("今日已签到")
        overview()
        return
    match = CSRF_RE.search(html)
    csrf = match.group(1) if match else session.cookies.get("bbs_csrf")
    if not csrf:
        log.error("未找到 CSRF token")
        errors.append("未找到 CSRF token")
        return

    r = request("POST", "/daily_checkin", data={"_csrf": csrf},
                headers={"Accept": "application/json",
                         "X-Requested-With": "XMLHttpRequest",
                         "Referer": CHECKIN_URL})
    if r is None:
        errors.append("签到请求失败")
        return
    try:
        result = r.json()
    except ValueError:
        log.error("签到响应不是 JSON")
        errors.append("签到响应不是 JSON")
        return
    message = result.get("message", "")
    if result.get("ok") in (1, True, "1", "true"):
        log.success(f"签到成功{f'，{message}' if message else ''}")
        overview()
    elif any(word in message for word in ("已签到", "已打卡", "重复签到")):
        log.success("今日已签到")
    else:
        log.error(f"签到失败: {message}")
        errors.append(f"签到失败: {message}")


if __name__ == "__main__":
    if not os.getenv("LINUXSB_COOKIE"):
        log.error("环境变量未配置: LINUXSB_COOKIE")
        utils.push("LinuxSB 签到", "环境变量未配置: LINUXSB_COOKIE")
        sys.exit(1)

    utils.random_delay(0, 600)
    sign()

    if errors:
        utils.push("LinuxSB 签到异常", "\n".join(errors))
