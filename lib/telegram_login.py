#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
首次登录生成 TG_SESSION：本地运行，输入手机号和验证码，
把输出的会话字符串填到 .env 和青龙变量 TG_SESSION。
会话字符串等同账号完全控制权，不要发给任何人、不要提交仓库。
"""
from . import log, utils
utils.ensure_deps("telethon", "socks", "python_socks")
import os
from telethon import TelegramClient
from telethon.sessions import StringSession
from .telegram import _proxy

api_id = os.getenv("TG_API_ID")
api_hash = os.getenv("TG_API_HASH")
if not api_id or not api_hash:
    raise SystemExit("先在 .env 配 TG_API_ID / TG_API_HASH（my.telegram.org 申请）")

with TelegramClient(StringSession(), int(api_id), api_hash, proxy=_proxy()) as tg:
    print("TG_SESSION=" + tg.session.save())
