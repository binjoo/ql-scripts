#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# new Env('三诺健康签到')
# cron: 0 7 9 * * *
"""
环境变量：
  SINO_UNION_ID / SINO_OPEN_ID   必填
  SINO_CLIENT_SECRET             可选，默认用脚本内置值（建议挪到环境变量）
本地开发：项目根目录 .env 里配（utils 自动加载）；青龙在面板环境变量里配。
"""
from lib import log, utils
utils.ensure_deps("requests")
import requests
import base64
import os
import random
import sys
import time

BASE_URL = "https://ican.sinocare.com/api"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 "
              "MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI "
              "MiniProgramEnv/Windows WindowsWechat/WMPF "
              "WindowsWechat(0x63090a13) UnifiedPCWindowsWechat(0xf2541012) XWEB/16389")
TIMEOUT = 20

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT,
                        "Content-Type": "application/json;charset=UTF-8"})

errors = []  # 只收集异常，有异常才推送，全部正常不推送


def req(method, path, **kw):
    """统一请求：超时 + 简单重试，返回 json dict 或 None"""
    url = f"{BASE_URL}{path}"
    retries = 3 if method == "GET" else 1  # POST 不重试，避免重复签到/答题/分享
    for attempt in range(retries):
        try:
            r = session.request(method, url, timeout=TIMEOUT, **kw)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            if attempt == retries - 1:
                log.error(f"{path} 请求失败: {type(e).__name__}: {e}")
                return None
            time.sleep(2 * (attempt + 1))
    return None


def ok(result):
    return bool(result) and result.get("code") == 200 and result.get("success")


def token():
    secret = os.getenv("SINO_CLIENT_SECRET") or "ac67459c7d3b6eb7522309uma766r00a"
    auth = base64.b64encode(f"miniapp-snjk:{secret}".encode()).decode()
    result = req("GET", "/sino-auth/oauth/token",
                 headers={"Authorization": f"Basic {auth}"},
                 params={"tenantId": "000000", "grant_type": "wechat",
                         "scope": "all", "type": "account",
                         "union_id": os.getenv("SINO_UNION_ID"),
                         "open_id": os.getenv("SINO_OPEN_ID")})
    if result and result.get("access_token"):
        session.headers["sino-auth"] = result["access_token"]
        log.success("获取 Token 成功")
        return True
    log.error(f"获取 Token 失败，接口返回: {result}")
    errors.append("获取 Token 失败，后续步骤跳过")
    return False


def sign():
    result = req("GET", "/sino-member/signRecord/sign")
    if ok(result):
        log.success("签到成功")
    elif "已签到" in str((result or {}).get("msg", "")):
        log.info("今日已签到")
    else:
        msg = (result or {}).get("msg", "无响应")
        log.error(f"签到失败: {msg}")
        errors.append(f"签到失败: {msg}")


QUESTION_TYPES = {"sn-radio": "单选题", "sn-checkbox": "多选题",
                  "sn-judge-select": "判断题"}


def question():
    result = req("GET", "/sino-social/dailyQuestion/getQuestion")
    if not ok(result) or not result.get("data"):
        msg = (result or {}).get("msg", "无响应")
        log.error(f"获取题目失败: {msg}")
        errors.append(f"获取题目失败: {msg}")
        return None, None
    data = result["data"]
    options = "\n".join(f"{o['sn']}. {o['name']}" for o in data.get("options", []))
    text = (f"题型：{QUESTION_TYPES.get(data.get('type'), data.get('type'))}\n"
            f"题目：{data.get('name')}\n选项：\n{options}\n")
    log.info(f"获取题目成功:\n{text}")
    if data.get("accountAnswer"):
        log.info(f"今日已作答，提交答案 {data['accountAnswer']}，正确答案 {data.get('answer')}")
        return None, None
    return data.get("questionId"), text


def answer(qid, ai_answer):
    result = req("POST", "/sino-social/dailyQuestion/getQuestionResult",
                 json={"questionId": qid,
                       "answerTime": random.randint(30, 120),
                       "accountAnswer": ai_answer})
    if ok(result):
        log.success(f"答题完成: {result.get('msg')}")
    else:
        msg = (result or {}).get("msg", "无响应")
        log.warn(f"答题失败: {msg}")
        errors.append(f"答题失败: {msg}")


TOPIC_IDS = ["1371669489529331713", "1186536896110239746",
             "1371671878402187266", "1186536755219374081",
             "1186535072896622594", "1255337546847363073",
             "1186535404691234818"]


def share_articles(count=2):
    result = req("POST",
                 "/sino-social/article_information/getArticleTopicListByTopicId",
                 json={"topicTypeId": random.choice(TOPIC_IDS),
                       "messageType": 1, "current": 1, "size": 10,
                       "title": "",
                       "descs": random.choice(["releaseTime", "sbrowseNum"])})
    records = (result or {}).get("data", {}).get("records") or []
    if not records:
        errors.append("分享失败: 文章列表为空")
        return
    done = 0
    for rec in random.sample(records, min(count, len(records))):
        r = req("POST", "/sino-social/sharerecord/addForArticle",
                json={"messageContentId": rec["id"], "shareType": 1})
        if ok(r):
            done += 1
        time.sleep(random.randint(2, 5))
    if done:
        log.success(f"分享文章 {done} 篇")
    else:
        log.error("分享文章失败: 全部未成功")
        errors.append("分享文章失败: 全部未成功")


def detail():
    result = req("POST", "/sino-member/integral/detail")
    data = (result or {}).get("data") or {}
    if "nowIntegral" in data:
        log.success(f"当前积分: {data['nowIntegral']}", "🥇")
    else:
        log.warn(f"积分查询失败: {(result or {}).get('msg', '无响应')}")


if __name__ == "__main__":
    if not os.getenv("SINO_UNION_ID") or not os.getenv("SINO_OPEN_ID"):
        log.error("环境变量 SINO_UNION_ID 或 SINO_OPEN_ID 未配置")
        utils.push("三诺健康签到", "环境变量未配置")
        sys.exit(1)

    if token():
        sign()
        qid, text = question()
        if qid and text:
            ai_answer = utils.ai(
                "我会发给你一个关于健康的题目，请仔细阅读题目，并告诉我选项。"
                "记住，只要告诉我选项即可，不需要内容。", text)
            if ai_answer:
                log.info(f"AI 答案: {ai_answer.strip()}")
                answer(qid, ai_answer.strip())
            else:
                log.error("AI 答题失败: 无返回")
                errors.append("AI 答题失败: 无返回")
        share_articles()
        detail()

    if errors:
        utils.push("三诺健康签到异常", "\n".join(errors))
