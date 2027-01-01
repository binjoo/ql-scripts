#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('米哈社签到')
# cron: 0 23 9 * * *
"""
环境变量：
  MHS_USERNAME / MHS_PASSWORD        必填
  MHS_ENCRYPTED_DATA / MHS_IV        必填，抓 https://bxo30.xyz/api/user/qd
                                     请求中的 encryptedData 和 iv
本地开发：项目根目录 .env 里配（utils 自动加载）；青龙在面板环境变量里配。
"""
from lib import log, utils
utils.ensure_deps("requests", "Cryptodome")
import requests
import base64
import json
import os
import sys
from Cryptodome.Cipher import AES
from Cryptodome.Hash import SHA256

BASE_URL = "https://bxo30.xyz"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:148.0) Gecko/20100101 Firefox/148.0"
TIMEOUT = (5, 15)

session = requests.Session()
session.proxies.update({k: v for k, v in (("http", os.getenv("PROXY_HTTP")),
                                           ("https", os.getenv("PROXY_HTTPS"))) if v})
session.headers.update({
    "Accept": "application/json, text/plain, */*",
    "User-Agent": USER_AGENT,
    "Content-Type": "application/json;charset=UTF-8",
})

errors = []  # 只收集异常，有异常才推送，全部正常不推送


def post(path, token=None, payload=None):
    """POST 请求，返回 json dict 或 None。POST 不重试，避免重复提交。"""
    headers = {"Token": token} if token else {}
    try:
        r = session.post(f"{BASE_URL}{path}", json=payload, headers=headers,
                         timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        log.error(f"{path} 请求失败: {type(e).__name__}: {e}")
        return None


def decrypt(cipher_b64, iv_b64, key_text="mhs-1234-s981re-k071y2"):
    if not cipher_b64 or not iv_b64:
        log.error("解密失败: 接口未返回 data/iv")
        return None
    try:
        key = SHA256.new(key_text.encode()).digest()
        cipher = AES.new(key, AES.MODE_CBC, base64.b64decode(iv_b64))
        padded = cipher.decrypt(base64.b64decode(cipher_b64))
        plaintext = padded[:-padded[-1]].decode("utf-8")
        try:
            return json.loads(plaintext)
        except json.JSONDecodeError:
            return plaintext
    except Exception as e:
        log.error(f"解密失败: {e}")
        return None


def login():
    log.info("请求登录接口")
    result = post("/api/auth/login", payload={
        "userName": os.getenv("MHS_USERNAME"),
        "password": os.getenv("MHS_PASSWORD"),
    })
    if not result:
        errors.append("登录请求失败")
        return None
    data = decrypt(result.get("data"), result.get("iv"))
    token = data.get("token") if isinstance(data, dict) else None
    if not token:
        log.error(f"登录失败: {result.get('msg', '未拿到 token')}")
        errors.append(f"登录失败: {result.get('msg', '未拿到 token')}")
        return None
    log.success(f"登录成功: {result.get('msg')}")
    return token


def sign(token):
    result = post("/api/user/qd", token=token, payload={
        "encryptedData": os.getenv("MHS_ENCRYPTED_DATA"),
        "iv": os.getenv("MHS_IV"),
    })
    if not result:
        errors.append("签到请求失败")
        return
    if result.get("code") == 1:
        log.success(f"签到成功: {result.get('msg')}")
    else:
        log.warn(f"签到失败: {result.get('msg')}")
        errors.append(f"签到失败: {result.get('msg')}")


def info(token):
    result = post("/api/user/info", token=token)
    if not result:
        return
    data = decrypt(result.get("data"), result.get("iv"))
    if not isinstance(data, dict):
        log.warn("用户信息解密失败")
        return
    log.info(f"ID：{data.get('id')}")
    log.info(f"经验：{data.get('jy')}", "🥇")
    log.info(f"积分：{data.get('jf')}", "🥇")


if __name__ == "__main__":
    missing = [k for k in ("MHS_USERNAME", "MHS_PASSWORD",
                           "MHS_ENCRYPTED_DATA", "MHS_IV") if not os.getenv(k)]
    if missing:
        log.error(f"环境变量未配置: {', '.join(missing)}")
        utils.push("米哈社签到", f"环境变量未配置: {', '.join(missing)}")
        sys.exit(1)

    log.info("开始登录")
    token = login()
    if token:
        sign(token)
        info(token)

    if errors:
        utils.push("米哈社签到异常", "\n".join(errors))
