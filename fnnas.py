#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('飞牛NAS签到')
# cron: 0 41 9 * * *
"""
环境变量：
  FNNAS_COOKIE  必填，只需保留 pvRK_2132_saltkey、pvRK_2132_auth
本地开发：项目根目录 .env 里配（utils 自动加载）；青龙在面板环境变量里配。
"""
from lib import log, utils
utils.ensure_deps("requests", "bs4")
import requests
import os
import sys
import time
from bs4 import BeautifulSoup

BASE_URL = "https://club.fnnas.com"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0")
TIMEOUT = 20

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})

errors = []  # 只收集异常，有异常才推送，全部正常不推送


def get_soup(path):
    """GET 页面并解析，失败重试 2 次，返回 BeautifulSoup 或 None。"""
    for attempt in range(3):
        try:
            r = session.get(f"{BASE_URL}{path}", timeout=TIMEOUT)
            r.raise_for_status()
            return BeautifulSoup(r.text, "html.parser")
        except Exception as e:
            if attempt == 2:
                log.error(f"{path} 请求失败: {type(e).__name__}: {e}")
                return None
            time.sleep(2 * (attempt + 1))
    return None


def sign_link():
    """打开签到页，判断登录状态，返回签到链接或 None。"""
    soup = get_soup("/plugin.php?id=zqlj_sign")
    if soup is None:
        errors.append("签到页请求失败")
        return None
    if soup.find("span", string="登录"):
        log.error("当前 COOKIE 已失效，请重新设置")
        errors.append("COOKIE 已失效，请重新设置")
        return None
    link = soup.select_one("div.signbtn a")
    if not link or not link.get("href"):
        log.error("未找到签到按钮，页面结构可能变了")
        errors.append("未找到签到按钮，页面结构可能变了")
        return None
    log.success("COOKIE 有效")
    return link.get("href").strip()


def sign(link):
    soup = get_soup(f"/{link}")
    if soup is None:
        errors.append("签到请求失败")
        return
    msg = soup.select_one("#messagetext p:first-child")
    text = msg.get_text().strip() if msg else "签到完成（无返回信息）"
    log.info(text)


def credits():
    soup = get_soup("/plugin.php?id=zqlj_sign")
    if soup is None:
        return
    for div in soup.select("div.bm"):
        strong = div.find("strong")
        if strong and "我的打卡动态" in strong.get_text():
            for item in div.select("ul.xl.xl1 li"):
                key, sep, value = item.get_text().strip().replace("：", ":", 1).partition(":")
                if sep:
                    log.info(f"{key.strip()}：{value.strip()}", "🥇")
            return
    log.warn("未找到打卡动态")


if __name__ == "__main__":
    cookie = os.getenv("FNNAS_COOKIE")
    if not cookie:
        log.error("环境变量 FNNAS_COOKIE 未配置")
        utils.push("飞牛NAS签到", "环境变量 FNNAS_COOKIE 未配置")
        sys.exit(1)
    session.headers["cookie"] = cookie

    link = sign_link()
    if link:
        sign(link)
        credits()

    if errors:
        utils.push("飞牛NAS签到异常", "\n".join(errors))
