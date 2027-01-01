# -*- coding: utf-8 -*-
"""公共工具：本地 .env 加载、推送、AI、验证码识别、文件存取。

本地开发：在项目根目录放 .env（一行一个 KEY=值），import utils 时自动加载；
青龙发布：不带 .env，改在面板环境变量里配，同一份代码两边都能跑。
已存在的系统环境变量优先，.env 不会覆盖。
"""
import hashlib
import importlib.util
import os
import random
import subprocess
import sys
import time

from . import log

# 导入名 -> pip 包名（不一致的才需要写）
_PIP_NAMES = {"bs4": "beautifulsoup4", "dotenv": "python-dotenv",
              "PIL": "Pillow", "yaml": "PyYAML",
              "Cryptodome": "pycryptodomex", "Crypto": "pycryptodome",
              "socks": "PySocks", "python_socks": "python-socks"}


def ensure_deps(*modules):
    """检查依赖，缺了自动 pip 安装。脚本开头这样用：

        import log
        import utils
        utils.ensure_deps("requests", "bs4")
        import requests
        from bs4 import BeautifulSoup

    注意：必须在 import 第三方库之前调用，所以 utils 本身不顶层 import requests。
    """
    missing = [m for m in modules if importlib.util.find_spec(m) is None]
    if not missing:
        return True
    packages = [_PIP_NAMES.get(m, m) for m in missing]
    log.warn(f"缺少依赖 {', '.join(packages)}，自动安装中...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-q",
             "--timeout", "30", "--retries", "2", *packages],
            timeout=180)
        importlib.invalidate_caches()  # 让刚装好的包能被 import 到
        log.success(f"依赖安装完成: {', '.join(packages)}")
        return True
    except Exception as e:
        log.error(f"依赖安装失败，请在青龙依赖管理手动安装 {', '.join(packages)}: {e}")
        return False


def _requests():
    ensure_deps("requests")
    import requests
    return requests

TIMEOUT = 20


def _load_dotenv():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            value = value.strip().strip("'\"")
            if value:
                os.environ[key.strip()] = value


_load_dotenv()


def _arm_watchdog():
    """兜底超时：脚本总运行时间超过 QL_TIMEOUT 秒（默认 1200，0 关闭）
    直接退出，防止网络卡死时任务无限挂着。随机延迟最长 600 秒，
    默认值留足正常执行时间。仅 Linux/macOS 主线程有效，Windows 跳过。"""
    try:
        limit = int(os.getenv("QL_TIMEOUT", "1200"))
    except ValueError:
        limit = 1200
    if limit <= 0:
        return
    try:
        import signal
        if not hasattr(signal, "SIGALRM"):
            return

        def _on_timeout(signum, frame):
            log.error(f"运行超过 {limit} 秒，兜底超时退出")
            raise SystemExit(1)

        signal.signal(signal.SIGALRM, _on_timeout)
        signal.alarm(limit)
    except (ValueError, OSError):
        pass  # 非主线程等场景装不上就跳过，不影响脚本本身


_arm_watchdog()


def random_delay(start: int, end: int):
    """随机延迟 start~end 秒，避免每天固定时间规律被风控识别。
    本地调试不想等：环境变量 QL_ENV=dev 跳过（默认 prod 生产环境）。
    """
    if os.getenv("QL_ENV", "prod") == "dev":
        log.info("开发模式，跳过随机延迟")
        return
    delay = random.randint(start, end)
    log.info(f"随机延迟 {delay} 秒后执行")
    time.sleep(delay)


def md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def push(title: str, content: str, tags=None):
    """Server酱推送：POST {UTILS_PUSH_URL}/v1/send，Bearer UTILS_PUSH_KEY。
    UTILS_PUSH_URL 填专属推送地址，如 https://12103.max.ft07.com（末尾斜杠可有可无）。
    """
    base = (os.getenv("UTILS_PUSH_URL") or "").rstrip("/")
    key = os.getenv("UTILS_PUSH_KEY")
    if not base or not key:
        log.info("UTILS_PUSH_URL/UTILS_PUSH_KEY 未配置，跳过推送")
        return None
    try:
        r = _requests().post(
            f"{base}/v1/send",
            headers={"Authorization": f"Bearer {key}" , "Content-Type": "application/json"},
            json={"title": title, "desp": content, "tags": tags or []},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        log.success(f"通知发送完成，状态码 {r.status_code}")
        return r
    except Exception as e:
        log.error(f"通知发送异常: {type(e).__name__}: {e}")
        return None


def ai(system: str, content: str):
    token = os.getenv("UTILS_AI_TOKEN")
    model = os.getenv("UTILS_AI_MODEL")
    if not token or not model:
        log.warn("AI 请求失败，UTILS_AI_TOKEN 或 UTILS_AI_MODEL 未配置")
        return None
    if not content:
        log.warn("AI 请求失败，内容为空")
        return None
    try:
        r = _requests().post(
            "https://api.siliconflow.cn/v1/chat/completions",
            headers={"Authorization": f"Bearer {token}"},
            json={"model": model,
                  "messages": [{"role": "system", "content": system},
                               {"role": "user", "content": content}],
                  "stream": False},
            timeout=32,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        log.error(f"AI 请求异常: {type(e).__name__}: {e}")
        return None


def captcha(type_code: int, image_base64: str):
    token = os.getenv("CAPTCHA_TOKEN")
    if not token:
        log.warn("[CAPTCHA] CAPTCHA_TOKEN 未配置，跳过识别")
        return None
    try:
        r = _requests().post(
            "http://api.jfbym.com/api/YmServer/customApi",
            json={"token": token, "type": type_code, "image": image_base64},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        result = r.json()
        if result.get("code") == 10000:
            log.success(f"[CAPTCHA] 识别完成: {result.get('data', {}).get('data')}")
        else:
            log.warn(f"[CAPTCHA] 识别失败: {result.get('msg', '未知错误')}")
        return result
    except Exception as e:
        log.error(f"[CAPTCHA] 识别异常: {type(e).__name__}: {e}")
        return None


def save(file, content):
    with open(file, "w", encoding="utf-8") as f:
        f.write(content)


def load(file):
    if os.path.exists(file):
        with open(file, encoding="utf-8") as f:
            content = f.read().strip()
            if content:
                return content
    return None
