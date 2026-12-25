# ql-scripts

青龙面板签到脚本集（Python）。

## 脚本一览

| 脚本 | 名称 | 定时 | 环境变量 |
| --- | --- | --- | --- |
| sino.py | 三诺健康签到 | 每天 09:07 | SINO_UNION_ID、SINO_OPEN_ID |
| mhs.py | 米哈社签到 | 每天 09:23 | MHS_USERNAME、MHS_PASSWORD、MHS_ENCRYPTED_DATA、MHS_IV |
| fnnas.py | 飞牛NAS签到 | 每天 09:41 | FNNAS_COOKIE |
| hifiti.py | HiFiTi 签到 | 每天 10:03 | HIFITI_USERNAME、HIFITI_PASSWORD |
| nodeloc.py | NodeLoc签到 | 每天 10:31 | NODELOC_COOKIE |
| v2ex.py | V2EX 签到 | 每天 10:49 | V2EX_COOKIE（只需 A2，续期自动回写 .env） |
| linuxsb.py | LinuxSB 签到 | 每天 11:05 | LINUXSB_COOKIE |
| aeonsgk.py | AEONSGK 签到 | 每天 11:21 | TG_API_ID、TG_API_HASH、TG_SESSION、PROXY_SOCKS5 |
| musepromote.py | MusePromote 签到 | 每天 11:37 | TG_API_ID、TG_API_HASH、TG_SESSION、PROXY_SOCKS5 |
| xueshan.py | 雪山群签到 | 每天 11:53 | TG_API_ID、TG_API_HASH、TG_SESSION、PROXY_SOCKS5 |

## 公共模块

- `lib/log.py`：统一日志，格式 `[时间] emoji 消息`
- `lib/utils.py`：依赖自动检查安装（ensure_deps）、本地 .env 加载、Server酱推送、AI 答题、随机延迟、验证码识别
- `lib/telegram.py`：Telegram 通用库，`send(机器人, 命令, 按钮文字)` 发命令点按钮读回复，`dialogs()` 列最近对话；首次本地跑 `python -m lib.telegram_login` 生成 TG_SESSION
- `_template.py.template`：新脚本模板，去掉 .template 后缀改 TODO 即可，非 py 后缀青龙不会建任务

## 约定

- 控制台按执行路径逐步打日志；有异常才推送，全部正常不推送
- 脚本头部顺序：`from lib import log, utils` → `utils.ensure_deps(...)` → 第三方库
- 本地开发：复制 `.env.example` 为 `.env` 填值（QL_ENV=dev 跳过随机延迟）；青龙在面板环境变量里配同名变量，不配 QL_ENV 即生产环境；.env 非空值优先于面板变量
- 推送：Server酱，UTILS_PUSH_URL 填专属地址、UTILS_PUSH_KEY 填密钥

## 青龙拉库

```text
ql repo https://github.com/binjoo/ql-scripts.git "" "" "utils|log" "" "py"
```

依赖不用手动装，脚本首次运行会自动 pip 安装缺失的包。
