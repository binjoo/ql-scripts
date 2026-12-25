#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('HiFiTi 签到')
# cron: 0 3 10 * * *
"""
环境变量：
  HIFITI_USERNAME / HIFITI_PASSWORD  必填
  PROXY_HTTP / PROXY_HTTPS           可选，代理地址
本地开发：项目根目录 .env 里配（utils 自动加载）；青龙在面板环境变量里配。
"""
from lib import log, utils
utils.ensure_deps("requests", "bs4")
import requests
import os
import sys
from bs4 import BeautifulSoup

BASE_URL = "https://www.hifiti.com"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36 Edg/157.0.0.0")
TIMEOUT = 20

session = requests.Session()
session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
    "sec-ch-ua": '"Not-A.Brand";v="99", "Microsoft Edge";v="157", "Chromium";v="157"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
})
proxies = {k: v for k, v in (("http", os.getenv("PROXY_HTTP")),
                             ("https", os.getenv("PROXY_HTTPS"))) if v}

errors = []  # 只收集异常，有异常才推送，全部正常不推送


def request(method, path, **kw):
    """统一请求，返回 response 或 None。POST 不重试，避免重复提交。"""
    try:
        r = session.request(method, f"{BASE_URL}{path}", proxies=proxies,
                            timeout=TIMEOUT, **kw)
        r.raise_for_status()
        return r
    except Exception as e:
        log.error(f"{path} 请求失败: {type(e).__name__}: {e}")
        return None


def post_json(path, referer, data):
    r = request("POST", path, data=data, headers={
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Origin": BASE_URL,
        "Referer": referer,
        "X-Requested-With": "XMLHttpRequest",
        "Accept": "text/plain, */*; q=0.01",
    })
    if r is None:
        return None
    try:
        return r.json()
    except ValueError:
        log.warn(f"{path} 返回不是 JSON，可能被拦截或页面结构变了")
        return None


def login():
    try:
        session.get(f"{BASE_URL}/", proxies=proxies, timeout=TIMEOUT)
    except Exception:
        pass
    result = post_json("/user-login.htm", f"{BASE_URL}/user-login.htm", {
        "email": os.getenv("HIFITI_USERNAME"),
        "password": utils.md5(os.getenv("HIFITI_PASSWORD")),
    })
    if result and result.get("code") == "0":
        log.success("登录成功")
        return True
    msg = (result or {}).get("message", "无响应")
    log.error(f"登录失败: {msg}")
    errors.append(f"登录失败: {msg}")
    return False


def sign():
    result = post_json("/sg_sign.htm", f"{BASE_URL}/", {})
    if result and result.get("code") == "0":
        log.success(f"签到成功，{result.get('message')}")
    elif "已经签过" in str((result or {}).get("message", "")):
        log.info(f"今日已签到，{result.get('message')}")
    else:
        msg = (result or {}).get("message", "无响应")
        log.warn(f"签到失败，{msg}")
        errors.append(f"签到失败，{msg}")


def credits():
    try:
        r = session.get(f"{BASE_URL}/my.htm", proxies=proxies,
                        timeout=TIMEOUT, headers={
                            "Accept": ("text/html,application/xhtml+xml,application/xml;"
                                       "q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8," 
                                       "application/signed-exchange;v=b3;q=0.7"),
                            "sec-fetch-dest": "document",
                            "sec-fetch-mode": "navigate",
                            "sec-fetch-site": "same-origin",
                            "sec-fetch-user": "?1",
                            "upgrade-insecure-requests": "1",
                        })
        r.raise_for_status()
    except Exception as e:
        log.warn(f"查金币失败: {type(e).__name__}: {e}") 
        return
    soup = BeautifulSoup(r.text, "html.parser")
    span = soup.find("span", class_="text-muted", string="金币：")
    em = span.find_next_sibling("em") if span else None
    if em:
        log.success(f"当前金币数量：{em.get_text(strip=True)}", "🪙")
    else:
        log.warn("未能找到金币数量")


if __name__ == "__main__":
    missing = [k for k in ("HIFITI_USERNAME", "HIFITI_PASSWORD")
               if not os.getenv(k)]
    if missing:
        log.error(f"环境变量未配置: {', '.join(missing)}")
        utils.push("HiFiTi 签到", f"环境变量未配置: {', '.join(missing)}")
        sys.exit(1)

    if login():
        sign()
        credits()

    if errors:
        utils.push("HiFiTi 签到异常", "\n".join(errors))
