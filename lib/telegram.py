#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram 通用库：登录账号、找机器人/群组、发命令、点按钮、读回复。
后续 telegram 脚本 import 本模块即可，不用重复写登录逻辑。

环境变量：
  TG_API_ID / TG_API_HASH  必填，my.telegram.org 申请
  TG_SESSION               必填，首次本地运行 telegram_login.py 扫码/验证码
                           登录后生成的会话字符串，填到 .env 和青龙变量
  PROXY_SOCKS5             可选，如 socks5://127.0.0.1:7890
"""
from . import log, utils
import asyncio
import os


def _telethon():
    utils.ensure_deps("telethon", "socks", "python_socks")
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    return TelegramClient, StringSession


def _proxy():
    url = os.getenv("PROXY_SOCKS5", "")
    if not url:
        return None
    from urllib.parse import urlparse
    parsed = urlparse(url)
    return (parsed.scheme, parsed.hostname, parsed.port)


def client():
    api_id = os.getenv("TG_API_ID")
    api_hash = os.getenv("TG_API_HASH")
    session = os.getenv("TG_SESSION")
    if not api_id or not api_hash or not session:
        raise RuntimeError("环境变量未配置: TG_API_ID / TG_API_HASH / TG_SESSION")
    TelegramClient, StringSession = _telethon()
    return TelegramClient(StringSession(session), int(api_id), api_hash,
                          proxy=_proxy(), timeout=15,
                          connection_retries=3, request_retries=3)


async def _send(chat, text, button=None, wait_reply=15):
    async with client() as tg:
        if not await tg.is_user_authorized():
            raise RuntimeError("Telegram 会话失效，请重新运行 telegram_login.py")
        entity = await tg.get_entity(chat)
        log.info(f"发送到 {chat}: {text}")
        message = await tg.send_message(entity, text)
        reply = None
        if button or wait_reply:
            await asyncio.sleep(3)
            async for item in tg.iter_messages(entity, limit=20):
                if item.id > message.id and not item.out and item.reply_to_msg_id == message.id:
                    reply = item
                    break
            if reply is None:
                async for item in tg.iter_messages(entity, limit=5):
                    if item.id > message.id and not item.out:
                        reply = item
                        break
        if button:
            if reply is None:
                raise RuntimeError("未收到机器人回复，无法点击按钮")
            await reply.click(text=button)
            log.info(f"点击按钮: {button}")
            await asyncio.sleep(3)
            async for item in tg.iter_messages(entity, limit=5):
                if item.id > reply.id and not item.out:
                    reply = item
                    break
        return reply.text if reply else None


def send(chat, text, button=None):
    """给机器人/群组发文本，可选按文字点回复里的按钮，返回最新回复文本。"""
    return asyncio.run(asyncio.wait_for(_send(chat, text, button), timeout=120))


async def _dialogs(limit=100):
    async with client() as tg:
        result = []
        async for dialog in tg.iter_dialogs(limit=limit):
            result.append((dialog.id, dialog.name,
                           getattr(dialog.entity, "username", None)))
        return result


def dialogs(limit=100):
    """列出最近对话，返回 [(id, 名称, username)]。"""
    return asyncio.run(asyncio.wait_for(_dialogs(limit), timeout=120))
