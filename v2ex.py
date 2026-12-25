#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('V2EX 签到')
# cron: 0 49 10 * * *
"""
环境变量：
  V2EX_COOKIE  必填，浏览器登录 v2ex.com 后复制的 Cookie（至少含 A2）
本地开发：项目根目录 .env 里配（utils 自动加载）；青龙在面板环境变量里配。
"""
from lib import log, utils
utils.ensure_deps("requests")
import requests
import os
import re
import sys

BASE_URL = "https://www.v2ex.com"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36 Edg/157.0.0.0")
TIMEOUT = (10, 30)

session = requests.Session()
session.proxies.update({k: v for k, v in (("http", os.getenv("PROXY_HTTP")),
                                           ("https", os.getenv("PROXY_HTTPS"))) if v})
session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": f"{BASE_URL}/mission/daily",
})
# Cookie 进 jar 不写死请求头：站点每次加载重发 PB3_SESSION，
# 领取请求必须带签到页刚下发的会话，写死旧 Cookie 会静默失败
for part in os.getenv("V2EX_COOKIE", "").split(";"):
    if "=" in part:
        name, value = part.strip().split("=", 1)
        session.cookies.set(name, value, domain="www.v2ex.com")

errors = []  # 只收集异常，有异常才推送，全部正常不推送


def save_cookie():
    a2 = session.cookies.get("A2", domain="www.v2ex.com")
    if not a2 or a2 in os.getenv("V2EX_COOKIE", ""):
        return
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    lines = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            lines = [l for l in f if not l.startswith("V2EX_COOKIE=")]
    lines.append(f"V2EX_COOKIE=A2={a2}\n")
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    log.info("Cookie 已更新，写入 .env")


def request(path):
    try:
        r = session.get(f"{BASE_URL}{path}", timeout=TIMEOUT)
        r.raise_for_status()
        return r
    except Exception as e:
        log.error(f"{path} 请求失败: {type(e).__name__}: {e}")
        return None


def days(html):
    m = re.search(r"已连续登录\s*(\d+)\s*天", html)
    return f"，已连续登录 {m.group(1)} 天" if m else ""


def sign():
    r = request("/mission/daily")
    if r is None:
        errors.append("打开签到页失败")
        return
    if "需要先登录" in r.text:
        log.error("登录失效，请更新 V2EX_COOKIE")
        errors.append("登录失效，请更新 V2EX_COOKIE")
        return
    log.success("登录有效")

    if "每日登录奖励已领取" in r.text:
        log.info(f"今日已签到{days(r.text)}")
        return

    m = re.search(r"redeem\?once=(.*?)'", r.text)
    if not m:
        log.warn("签到页没找到领取链接")
        errors.append("签到页没找到领取链接")
        return

    r = request(f"/mission/daily/redeem?once={m.group(1)}")
    if r is None:
        errors.append("领取请求失败")
        return
    if "已成功领取每日登录奖励" in r.text or "每日登录奖励已领取" in r.text:
        log.success(f"签到成功{days(r.text)}")
    else:
        log.warn("领取后未确认到已领取状态")
        errors.append("领取后未确认到已领取状态")


def balance():
    r = request("/balance")
    if r is None:
        return
    pattern = (r'<small class="gray">([^<]*)</small></td>\s*'
               r'<td class="d">每日登录奖励</td>\s*'
               r'<td class="d" style="text-align: right;">(.*?)</td>\s*'
               r'<td class="d" style="text-align: right;">(.*?)</td>')
    m = re.search(pattern, r.text, re.DOTALL)
    if m:
        amount = re.sub(r"<[^>]+>", "", m.group(2)).strip()
        total = re.sub(r"<[^>]+>", "", m.group(3)).strip()
        log.success(f"今日登录奖励：{amount}，余额：{total}", "🪙")


if __name__ == "__main__":
    if not os.getenv("V2EX_COOKIE"):
        log.error("环境变量未配置: V2EX_COOKIE")
        utils.push("V2EX 签到", "环境变量未配置: V2EX_COOKIE")
        sys.exit(1)

    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    in_env_file = False
    if os.path.exists(env_path):
        with open(env_path, encoding="utf-8") as f:
            in_env_file = any(l.startswith("V2EX_COOKIE=") and "A2=" in l
                              for l in f)
    log.info("Cookie 来源：.env" if in_env_file else "Cookie 来源：青龙变量")

    utils.random_delay(0, 600)
    sign()
    if not errors:
        balance()
        save_cookie()

    if errors:
        utils.push("V2EX 签到异常", "\n".join(errors))
