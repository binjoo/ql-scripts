#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('XX签到')
# cron '0 10 * * *'
"""
新脚本模板：复制改名后改 TODO 处。
环境变量：
  XXX_COOKIE  必填。获取方式写清楚。
本地开发：项目根目录 .env 里配（utils 自动加载）；青龙在面板环境变量里配。
约定：控制台逐步打日志；有异常才推送，全部正常不推送。
"""
import log
import utils
utils.ensure_deps("requests")
import requests
import os
import sys
import time

BASE_URL = "https://example.com"  # TODO
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
TIMEOUT = 20

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})

errors = []  # 只收集异常，有异常才推送，全部正常不推送


def req(method, path, **kw):
    """统一请求，返回 response 或 None。GET 重试，POST 不重试。"""
    retries = 3 if method == "GET" else 1
    for attempt in range(retries):
        try:
            r = session.request(method, f"{BASE_URL}{path}", timeout=TIMEOUT, **kw)
            r.raise_for_status()
            return r
        except Exception as e:
            if attempt == retries - 1:
                log.error(f"{path} 请求失败: {type(e).__name__}: {e}")
                return None
            time.sleep(2 * (attempt + 1))
    return None


def sign():
    # TODO: 改成实际签到接口和成功判断
    r = req("POST", "/api/checkin")
    if r is None:
        errors.append("签到请求失败")
        return
    try:
        result = r.json()
    except ValueError:
        log.warn("签到返回不是 JSON，可能被拦截或页面结构变了")
        errors.append("签到返回不是 JSON")
        return
    if result.get("code") == 0:
        log.success(f"签到成功，{result.get('message')}")
    else:
        msg = result.get("message", "无响应")
        log.warn(f"签到失败，{msg}")
        errors.append(f"签到失败，{msg}")


if __name__ == "__main__":
    missing = [k for k in ("XXX_COOKIE",) if not os.getenv(k)]  # TODO
    if missing:
        log.error(f"环境变量未配置: {', '.join(missing)}")
        utils.push("XX签到", f"环境变量未配置: {', '.join(missing)}")
        sys.exit(1)
    session.headers["Cookie"] = os.getenv("XXX_COOKIE")

    # utils.random_delay(0, 600)  # 需要避风控时打开
    sign()

    if errors:
        utils.push("XX签到异常", "\n".join(errors))
