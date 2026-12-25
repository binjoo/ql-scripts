#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('NodeLoc签到')
# cron: 0 31 10 * * *
"""
环境变量：
  NODELOC_COOKIE  必填。浏览器登录 nodeloc.com 后，F12 → Network →
                  任意请求头里复制完整 Cookie。等同登录凭证，不要外发。
本地开发：项目根目录 .env 里配（utils 自动加载）；青龙在面板环境变量里配。
流程：判断登录 → 未登录推送提醒 → 已登录查今日状态 → 未签则签到 → 报告结果。
"""
from lib import log, utils
utils.ensure_deps("requests")
import requests
import os
import sys
import time

BASE_URL = "https://www.nodeloc.com"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
TIMEOUT = 20

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json",
                        "Referer": BASE_URL + "/"})

errors = []  # 只收集异常，有异常才推送，全部正常不推送


def req(method, path):
    """统一请求，返回 (状态码, json dict 或 None)。GET 重试，POST 不重试。"""
    retries = 3 if method == "GET" else 1
    for attempt in range(retries):
        try:
            r = session.request(method, f"{BASE_URL}{path}", timeout=TIMEOUT)
            try:
                return r.status_code, r.json()
            except ValueError:
                return r.status_code, None
        except Exception as e:
            if attempt == retries - 1:
                log.error(f"{path} 请求失败: {type(e).__name__}: {e}")
                return None, None
            time.sleep(2 * (attempt + 1))
    return None, None


def check_login():
    """判断登录，返回用户名或 None。"""
    status, data = req("GET", "/api/v1/me")
    if status in (401, 403):
        log.error("未登录，Cookie 已失效，请重新登录后更新 NODELOC_COOKIE")
        errors.append("未登录，Cookie 已失效，请更新 NODELOC_COOKIE")
        return None
    if status != 200 or not data:
        log.error(f"登录状态检查失败: HTTP {status}")
        errors.append(f"登录状态检查失败: HTTP {status}")
        return None
    user = data.get("user") or data
    username = user.get("username") or user.get("name") or "未知账号"
    log.success(f"已登录: {username}")
    return username


def points():
    status, data = req("GET", "/api/v1/points")
    if status == 200 and data:
        val = data.get("points", data.get("energy", data.get("balance")))
        if val is not None:
            log.info(f"当前能量: {val}", "🥇")


def sign():
    status, data = req("GET", "/api/v1/checkin")
    if status == 200 and data:
        checked = data.get("checked_in", data.get("checkedIn", data.get("done")))
        if checked:
            log.info("今日已签到")
            points()
            return
    status, data = req("POST", "/api/v1/checkin")
    if status == 409:
        log.info("今日已签到")
        points()
        return
    if status in (401, 403):
        log.error("签到时未登录，Cookie 已失效，请更新 NODELOC_COOKIE")
        errors.append("签到时未登录，Cookie 已失效")
        return
    if status == 200:
        msg = (data or {}).get("message") or (data or {}).get("msg") or ""
        gained = (data or {}).get("points") or (data or {}).get("energy") or ""
        log.success(f"签到成功 {msg} 获得能量: {gained}".strip())
        points()
    else:
        log.error(f"签到失败: HTTP {status} {data or ''}")
        errors.append(f"签到失败: HTTP {status}")


if __name__ == "__main__":
    cookie = os.getenv("NODELOC_COOKIE")
    if not cookie:
        log.error("环境变量 NODELOC_COOKIE 未配置")
        utils.push("NodeLoc签到", "环境变量 NODELOC_COOKIE 未配置")
        sys.exit(1)
    session.headers["Cookie"] = cookie

    utils.random_delay(0, 600)

    if check_login():
        sign()

    if errors:
        utils.push("NodeLoc签到异常", "\n".join(errors))
