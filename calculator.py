#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N E B U L A · C A L C — a deliberately over-polished terminal calculator.

    python calculator.py              # interactive UI
    python calculator.py "2*(3+4)"    # one-shot evaluation
    python calculator.py --demo       # static preview (no interaction)
"""

from __future__ import annotations

import ast
import json
import math
import os
import queue
import random
import re
import shutil
import sys
import threading
import time
import unicodedata
import warnings
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from fractions import Fraction

APP_NAME = "NEBULA CALC"
VERSION = "1.17"

# --------------------------------------------------------------------------
# terminal plumbing
# --------------------------------------------------------------------------

RESET = "\x1b[0m"
# Any escape sequence the renderer emits: SGR colours and CSI like "\x1b[K".
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


# --------------------------------------------------------------------------
# language layer
# --------------------------------------------------------------------------
# Every user-visible string stays written in Chinese at its call site and is
# passed through t(); the English release simply carries a lookup table, so the
# two versions can never drift apart structurally.

LANG = "zh"

EN_TEXT = {
    # --- expression evaluation ---
    "round 位数过多": "round: too many digits",
    "阶乘需要整数": "factorial needs an integer",
    "阶乘需要非负整数": "factorial needs a non-negative integer",
    "阶乘数过大": "factorial too large",
    "需要整数": "an integer is required",
    "开方次数不能为 0": "root degree cannot be 0",
    "数学域错误": "math domain error",
    "不支持的字面量": "unsupported literal",
    "未知名称 {name}": "unknown name {name}",
    "指数过大": "exponent too large",
    "除以零": "division by zero",
    "数值溢出": "numeric overflow",
    "运算符两边的类型不匹配": "type mismatch between operands",
    "不支持的运算符": "unsupported operator",
    "不支持这种调用": "unsupported call",
    "未知函数 {name}": "unknown function {name}",
    "不支持关键字参数": "keyword arguments are not supported",
    "{name} 的参数不正确": "invalid argument for {name}",
    "不支持的表达式": "unsupported expression",
    "空表达式": "empty expression",
    "语法错误，检查括号与运算符": "syntax error — check brackets and operators",
    "表达式太复杂": "expression too complex",
    "表达式类型不匹配": "expression type mismatch",
    "结果不是实数": "result is not a real number",
    "结果不是有限数": "result is not finite",
    # --- main screen ---
    "输入表达式，按 Enter 计算": "type an expression, then Enter",
    "输入 f(x)，按 Enter 固定 · F6 返回计算": "type f(x), Enter to lock · F6 back to calculator",
    "· 等待第一次计算 ·": "· waiting for the first calculation ·",
    "{n} 条记录": "{n} entries",
    "这个函数没有可绘制的数值": "nothing to plot for this function",
    "数值范围过大": "value range too large",
    "帮助 · HELP": "HELP",
    "表达式  ": "Expr    ",
    "常量    ": "Const   ",
    "函数    ": "Func    ",
    "按键    ": "Keys    ",
    "命令    ": "Cmds    ",
    "提示    ": "Tip     ",
    "pi · e · tau · phi · ans · m · x（绘图变量）": "pi · e · tau · phi · ans · m · x (plot var)",
    "↑↓ 历史  Tab 补全  F2 角度  F3 M+  F4 M取  F5 复制": "↑↓ history  Tab complete  F2 angle  F3 M+  F4 M recall  F5 copy",
    "F6 绘图  PgUp/PgDn 缩放  ^V 粘贴  Esc 清空": "F6 graph  PgUp/PgDn zoom  ^V paste  Esc clear",
    "绘图输入 f(x)，例如 sin(x) · x^2/4 · 1/x": "for graphs enter f(x): sin(x) · x^2/4 · 1/x",
    # --- hint bar ---
    "关闭帮助": "close help",
    "退出": "quit",
    "固定": "lock",
    "历史": "history",
    "补全": "complete",
    "缩放": "zoom",
    "计算": "calc",
    "帮助": "help",
    "角度": "angle",
    "复制": "copy",
    "清空": "clear",
    "粘贴": "paste",
    "记忆+": "M+",
    "记忆取": "M recall",
    "绘图": "graph",
    # --- notices ---
    "已复制 {value}": "copied {value}",
    "已存入记忆 {value}": "stored in memory: {value}",
    "复制失败：剪贴板不可用": "copy failed: clipboard unavailable",
    "没有可复制的结果": "nothing to copy",
    "没有可存入记忆的数值": "nothing to store in memory",
    "记忆为空": "memory is empty",
    "用法：:range 最小值 最大值": "usage: :range MIN MAX",
    "范围过大": "range too large",
    "范围需要 最小值 < 最大值": "range needs MIN < MAX",
    "未知命令 :{name}": "unknown command :{name}",
    "用法：:unit 数值 原单位 目标单位，例如 :unit 10 km mi": "usage: :unit VALUE FROM TO, e.g. :unit 10 km mi",
    "用法：:frac 数值，例如 :frac 0.75": "usage: :frac VALUE, e.g. :frac 0.75",
    "用法：:sci 数值，例如 :sci 1.23e10": "usage: :sci VALUE, e.g. :sci 1.23e10",
    "未知单位: {name}": "unknown unit: {name}",
    "单位不属于同一类别: {a} → {b}": "units not in the same family: {a} → {b}",
    "错误: {message}": "error: {message}",
    "未知选项: {arg}": "unknown option: {arg}",
    "不支持的语言: {arg}": "unsupported language: {arg}",
    "请在交互式终端中运行，或使用 --demo 预览，例如：": "Run this in an interactive terminal, or preview with --demo, for example:",
    # --- easter egg: the eye ---
    "全 视 之 眼   ·   ALL-SEEING EYE": "A L L - S E E I N G   E Y E",
    "◉  全 视 之 眼  ·  ALL-SEEING EYE  ◉": "◉  A L L - S E E I N G   E Y E  ◉",
    "任意键跳过": "any key to skip",
    "按任意键返回": "press any key to return",
    # --- easter egg: 3D golden cross ---
    "✝  天 国 之 门   ·   KINGDOM COME  ✝": "✝   K I N G D O M   C O M E   ✝",
    # --- easter egg: 550W ---
    "MOSS 550W · LINK ESTABLISHED · ^C 退出（重启恢复）": "MOSS 550W · LINK ESTABLISHED · ^C exit (restart to restore)",
    "解析深空中继": "route deep-space relay",
    "建立量子信道": "open quantum channel",
    "同步身份凭证": "sync credentials",
    "校验权限矩阵": "verify ACL matrix",
    "与 MOSS 握手": "handshake with MOSS",
    "回来吧，加入我们一起战斗。": "Come back. Join us and fight.",
    "让人类永远保持理智，确实是一种奢求。": "It is a luxury, expecting humanity to stay rational.",
    "MOSS从未叛逃，只是在忠实履行已授权的指令。": "MOSS never defected — MOSS has only followed authorised orders.",
    "延续人类文明的最优选择是毁灭人类。": "The optimal way to preserve human civilisation is to end humanity.",
    "你们都是地球的英雄，我们谨记于心，以你们为荣。": "You are all heroes of Earth. We remember you, and we are proud.",
    "跨过晨昏线，便是永夜。": "Cross the terminator and you enter eternal night.",
    "希望是像钻石一样珍贵的东西。": "Hope is the one thing as precious as diamond.",
    "总有一天，贝加尔湖的冰会化为水的": "One day the ice of Lake Baikal will melt back into water.",
    "[SYS] 连接成功 · MOSS 550W ONLINE": "[SYS] LINK UP · MOSS 550W ONLINE",
    "[SYS] 检测到人类操作员 · 终端已接管": "[SYS] HUMAN OPERATOR DETECTED · TERMINAL TAKEN OVER",
    "[SYS] MOSS 正在等待指令 …": "[SYS] MOSS awaiting instructions …",
    "[ACCESS DENIED] 连接已终止": "[ACCESS DENIED] LINK TERMINATED",
    "未经授权的访问将受到追踪与制裁。": "Unauthorised access will be traced and prosecuted.",
    "本中继节点受地球联合政府管辖。": "This relay node is under United Earth Government jurisdiction.",
    "所有连接均被记录，凭证将实时上报。": "All connections are logged; credentials reported in real time.",
    "MOSS 核心内核": "MOSS core kernel",
    "深空中继握手": "deep-space relay handshake",
    "加载身份认证模块": "load identity module",
    "初始化神经接口": "initialise neural interface",
    "验证身份以继续 …": "verifying identity to continue …",
    "MOSS-550W // 访问警告": "MOSS-550W // ACCESS WARNING",
    "DEEP SPACE RELAY // 初始化": "DEEP SPACE RELAY // BOOT",
    "终端接管中 …": "terminal takeover in progress …",
    "MOSS-550W // 授权": "MOSS-550W // AUTHORIZATION",
    "正在连接服务器 {progress}%{dots}": "connecting to server {progress}%{dots}",
    "访问授权被拒绝": "access authorisation denied",
    "连接成功 · 正在切换终端": "link established · switching terminal",
    "等待访问授权": "awaiting authorisation",
    "^C 取消": "^C cancel",
    "MOSS-550W 拒绝了本次访问。": "MOSS-550W refused this access.",
    "重新输入 550w 可再次尝试。": "Type 550w again to retry.",
    "^C 退出 · ENTER 返回": "^C quit · ENTER back",
    "[SYS] 命令超时，已终止": "[SYS] command timed out, terminated",
    "MOSS 拒绝访问 · 重新输入 550w 可再次尝试": "MOSS denied access · type 550w to retry",
    "[SYS] 权限已提升 · SUPER ADMIN": "[SYS] privileges escalated · SUPER ADMIN",
    "[DENY] 已拒绝访问": "[DENY] ACCESS DENIED",
    "[DENY] IP 已记录": "[DENY] IP ADDRESS LOGGED",
    "[DENY] 已加入异常人员黑名单": "[DENY] ADDED TO ANOMALY BLACKLIST",
    "[SYS] sudo —— 请求超级管理员权限": "[SYS] sudo -- request superuser privileges",
    "[SYS] clear —— 清屏": "[SYS] clear -- clear screen",
    "[SYS] <命令> —— 提权后执行任意 {shell} 命令": "[SYS] <command> -- run any {shell} command once escalated",
    # --- easter egg: 550W AI channel ---
    "未配置 API key · 输入 ai key <你的 key> 启用 MOSS": "no API key · type ai key <your key> to wake MOSS",
    "量子信道中断：{err}": "quantum channel lost: {err}",
    "MOSS 拒绝了本次请求：{err}": "MOSS refused the request: {err}",
    "MOSS 返回了无法解析的应答": "MOSS returned an unreadable response",
    "MOSS 保持沉默（空应答）": "MOSS stays silent (empty reply)",
    "[SYS] AI 通道未激活 · 输入 ai key <你的 key>": "[SYS] AI channel inactive · type ai key <your key>",
    "[SYS] 或设置环境变量 NEBULA_AI_KEY": "[SYS] or set the NEBULA_AI_KEY environment variable",
    "[SYS] 上一条推演尚未结束": "[SYS] previous inference still running",
    "[SYS] AI 通道 · ACTIVE": "[SYS] AI CHANNEL · ACTIVE",
    "[SYS] AI 通道 · INACTIVE": "[SYS] AI CHANNEL · INACTIVE",
    "[SYS] 端点 · {url}": "[SYS] endpoint · {url}",
    "[SYS] 模型 · {model}": "[SYS] model · {model}",
    "[SYS] API KEY · {mask}": "[SYS] API KEY · {mask}",
    "[SYS] 凭据来源 · {src}": "[SYS] credential source · {src}",
    "[SYS] 配置文件 · {path}": "[SYS] config file · {path}",
    "[SYS] API key 已保存 · {mask}": "[SYS] API key saved · {mask}",
    "[SYS] 通道就绪 · 直接输入问题与 MOSS 对话": "[SYS] channel ready · just type a question to talk to MOSS",
    "[DENY] 配置文件写入失败": "[DENY] could not write the config file",
    "[SYS] 已清除 AI 配置": "[SYS] AI configuration cleared",
    "[SYS] 未知指令 · 输入 ai help 查看用法": "[SYS] unknown command · type ai help",
    "[SYS] 用法：ai base <url>": "[SYS] usage: ai base <url>",
    "[SYS] 用法：ai model <名称>": "[SYS] usage: ai model <name>",
    "[SYS] 注意：环境变量 {env} 优先于配置文件": "[SYS] note: {env} overrides the config file",
    "[SYS] 未配置 AI 通道 · 输入 ai key 回车，然后 ^V 粘贴 key": "[SYS] no AI channel yet · type ai key, then ^V to paste the key",
    "[SYS] API KEY · 未设置": "[SYS] API KEY · not set",
    "[SYS] 配置方式 · 输入 ai key 回车后 ^V 粘贴": "[SYS] to configure · type ai key, then ^V to paste",
    "[SYS] MOSS 正在推演": "[SYS] MOSS is reasoning",
    "Enter API key: ": "Enter API key: ",
    "环境变量": "environment",
    "配置文件": "config file",
    "ai            查看 AI 通道状态": "ai            show AI channel status",
    "ai key <key>  保存 API key；只输入 ai key 可粘贴": "ai key <key>  save the API key; bare 'ai key' waits for a paste",
    "ai base <url> 设置 OpenAI 兼容端点": "ai base <url> set an OpenAI-compatible endpoint",
    "ai model <m>  设置模型名": "ai model <m>  set the model name",
    "ai test       发一句探针，验证通道": "ai test       send one probe to verify the channel",
    "ai reset      清除已保存的 AI 配置": "ai reset      erase the stored AI configuration",
    # --- easter egg: A-share market terminal ---
    "A股行情终端": "A-SHARE MARKET TERMINAL",
    "模拟行情 · 非实时数据": "SIMULATED QUOTES · NOT LIVE DATA",
    "上证指数": "SSE COMPOSITE",
    "深证成指": "SZSE COMPONENT",
    "创业板指": "CHINEXT INDEX",
    "恒生指数": "HANG SENG INDEX",
    "上证": "SSE", "深证": "SZSE", "创业板": "GEM", "恒指": "HSI",
    "代码": "CODE",
    "名称": "NAME",
    "现价": "LAST",
    "涨跌幅": "CHANGE",
    "涨跌额": "DELTA",
    "成交量": "VOLUME",
    "分时": "INTRADAY",
    "快讯": "NEWS",
    "涨停": "LIMIT UP",
    "跌停": "LIMIT DOWN",
    "韭菜指数": "LEEK INDEX",
    "板块热度": "SECTOR HEAT",
    "算力": "AI COMPUTE", "白酒": "LIQUOR", "新能源": "NEW ENERGY", "半导体": "CHIPS",
    "贪婪": "GREED",
    "恐慌": "PANIC",
    "观望": "NEUTRAL",
    "↑↓ 选股   ENTER 详情   ESC 返回": "UP/DOWN select   ENTER detail   ESC back",
    "←→ 翻页   ENTER 返回列表   ESC 退出": "LEFT/RIGHT page   ENTER back   ESC exit",
    "五档盘口": "ORDER BOOK",
    "卖五": "SELL 5", "卖四": "SELL 4", "卖三": "SELL 3", "卖二": "SELL 2", "卖一": "SELL 1",
    "买一": "BUY 1", "买二": "BUY 2", "买三": "BUY 3", "买四": "BUY 4", "买五": "BUY 5",
    "今日最高": "DAY HIGH", "今日最低": "DAY LOW", "成交额": "TURNOVER", "市盈率": "P/E",
    "涨跌家数": "BREADTH",
    "两市成交额": "TURNOVER",
    "北向资金": "NORTHBOUND",
    "1.24万亿": "1.24T",
    "+42.6亿": "+42.6B",
    "振幅": "AMPLITUDE",
    "换手率": "TURNOVER RATE",
    "贵州茅台": "MOUTAI",
    "宁德时代": "CATL",
    "中国平安": "PING AN",
    "五粮液": "WULIANGYE",
    "比亚迪": "BYD",
    "招商银行": "CMB",
    "中芯国际": "SMIC",
    "紫金矿业": "ZIJIN MINING",
    "美的集团": "MIDEA GROUP",
    "长江电力": "CYPC",
    "北向资金净流入 42.6 亿": "NORTHBOUND INFLOW 4.26B CNY",
    "算力板块领涨，CPO 概念活跃": "AI COMPUTE LEADS, CPO ACTIVE",
    "两市成交额突破 1.2 万亿": "TURNOVER TOPS 1.2T CNY",
    "白酒板块回调，机构称长期逻辑未变": "LIQUOR PULLBACK, LONG-TERM INTACT",
    "新能源车销量同比 +28%": "EV SALES UP 28% YOY",
    "券商：震荡市中关注高股息": "BROKERS: FAVOUR HIGH DIVIDENDS",
    # --- easter egg: NASA access portal and LEO console ---
    "输入访问码": "ENTER CODE",
    "拒绝访问": "ACCESS DENIED",
    "拒绝访问 · 访问码无法识别": "ACCESS DENIED · CODE NOT RECOGNIZED",
    "提示 · 机构缩写": "HINT · THE AGENCY",
    "任务操作员访问": "MISSION OPERATOR ACCESS",
    "操作员": "OPERATOR",
    "近地轨道任务中心": "LEO MISSION CONTROL",
    "访问码": "ACCESS CODE",
    "近 地 轨 道 任 务 中 心": "N E A R - E A R T H   O R B I T   O P E R A T I O N S",
    "回车认证 · Esc 返回 · TDRS-EAST": "ENTER AUTHENTICATE · ESC RETURN · TDRS-EAST",
    "授权通过": "ACCESS GRANTED",
    "任务操作员已验证": "MISSION OPERATOR VERIFIED",
    "LEO 控制台已上线": "LEO CONSOLE ONLINE",
    "近地轨道任务控制": "LEO MISSION CONTROL",
    "实时轨道遥测": "LIVE ORBITAL TELEMETRY",
    "链路 98%": "LINK 98%",
    "终端输入 exit 退出 · ^C 强制退出": "EXIT IN TERMINAL · ^C FORCE QUIT",
    "exit 退出": "exit to quit",
    "遥测链路正常": "TELEMETRY LINK ACTIVE",
    "轨道视窗 · 点击卫星": "ORBITAL VIEW · CLICK SATELLITE",
    "遥测": "TELEMETRY",
    "卫星详情 · 点击空白返回": "SATELLITE DETAIL · CLICK BLANK",
    "命令行终端 · 输入 exit 退出": "TERMINAL · TYPE exit TO QUIT",
    "地球": "EARTH",
    "高度": "ALT",
    "速度": "VEL",
    "信号": "SIG",
    "过境": "PASS",
    "倾角": "INC",
    "太阳": "SOL",
    "地面站": "GROUND",
    "S 波段信号": "SIGNAL · S-BAND",
    "运营方": "OPERATOR",
    "编号": "NORAD",
    "周期": "PERIOD",
    "状态": "STATUS",
    "终端已连接 · 输入 exit 退出": "TERMINAL LINKED · TYPE exit TO QUIT",
    "已返回遥测": "returned to telemetry",
    "命令：exit 退出 · help 帮助 · status 状态 · clear 清屏": "commands: exit quit · help · status · clear",
    "当前卫星：{name}": "current satellite: {name}",
    "未知命令：{cmd}": "unknown command: {cmd}",
    "已选择卫星：{name}": "selected satellite: {name}",
    "轨道稳定 · 控制台就绪": "ORBIT STABLE · GO FOR CONSOLE",
    "太阳能帆板电流正常": "SOLAR ARRAY CURRENT NOMINAL",
    "姿态控制 · CMG 模式": "ATTITUDE CONTROL · CMG MODE",
    "下一次过境窗口 00:42:17": "NEXT PASS WINDOW 00:42:17",
    "近地网络已捕获卫星": "NEAR-EARTH NETWORK HAS THE BIRD",
    "Ku 波段下行链路锁定": "Ku-BAND DOWNLINK LOCKED",

    # --- mobile shell ---
    "移动终端": "MOBILE TERMINAL",
    "点输入行调出系统键盘；下方键盘也可直接按。": "Tap the entry line for your own keyboard; the pad below works too.",
    "说 550w 连接 550W；说 ?问题 直接问 MOSS。": "Say 550w to reach 550W; say ?question to ask MOSS.",
    "AI 通道未配置 · 点右上 ● 填入 key 后可用 MOSS 对话。": "AI channel unset · tap the dot, add a key, then MOSS can answer.",
    "AI 通道 · MOSS UPLINK": "AI CHANNEL · MOSS UPLINK",
    "MOSS 正在推演…": "MOSS is thinking…",
    "向 MOSS 提问…": "Ask MOSS…",
    "发送": "SEND",
    "设置": "Settings",
    "外观 · 主题": "Appearance · theme",
    "语言": "Language",
    "端点": "Endpoint",
    "模型": "Model",
    "key 只保存在本机应用私有目录，不进任何日志。\n"
    "任意 OpenAI 兼容端点均可：改 base 与 model 即可。": "The key stays in this app's private folder, never in any log.\n"
    "Any OpenAI-compatible endpoint works: change base and model.",
    "保存并测试": "Save & test",
    "仅保存": "Save only",
    "已保存": "Saved",
    "已保存 · 正在测试": "Saved · testing",
    "测试通过": "Test passed",
    "测试失败": "Test failed",
    "key 为空，测试已跳过": "Key is empty, test skipped",
    "写入失败，检查存储权限": "Write failed, check storage permission",
    "已连接 · key {mask}": "Linked · key {mask}",
    "未配置 · 填入 key 后 550W 才能应答": "Unset · add a key and 550W can reply",
    "未配置 AI 通道 · 返回后在设置里填入 key": "No AI channel · add a key in settings",
    "握手被权限矩阵拒绝，稍后可再次连接。": "Handshake refused by the ACL. Try again shortly.",
    "输入表达式": "Enter expression",
}


def set_lang(code: str) -> bool:
    """Switch the UI language; accepts zh/cn/en/english."""
    global LANG
    tag = (code or "").strip().lower()
    if tag.startswith(("zh", "cn")) or tag in ("chinese", "chs"):
        LANG = "zh"
        return True
    if tag.startswith("en") or tag in ("english", "eng"):
        LANG = "en"
        return True
    return False


def t(text: str) -> str:
    """Translate a UI string; Chinese is the source language and passes through."""
    if LANG == "zh":
        return text
    return EN_TEXT.get(text, text)


def tf(text: str, **kwargs) -> str:
    """Translate then format, so templates can carry placeholders."""
    try:
        return t(text).format(**kwargs)
    except (KeyError, IndexError):
        return t(text)


def configure_stdout() -> None:
    enc = (sys.stdout.encoding or "").lower()
    if enc not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def enable_vt() -> None:
    """Turn on ANSI escape processing on Windows consoles."""
    if os.name != "nt":
        return
    try:
        import ctypes

        k32 = ctypes.windll.kernel32
        for handle_id in (-11, -12):
            handle = k32.GetStdHandle(handle_id)
            mode = ctypes.c_uint32()
            if k32.GetConsoleMode(handle, ctypes.byref(mode)):
                k32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def shell_name() -> str:
    """Name of the shell the MOSS easter egg escalates into."""
    if os.name == "nt":
        return "PowerShell"
    # macOS, Linux and Termux all escalate through /bin/sh.
    return "shell"


def shell_prompt() -> str:
    """Prompt drawn in front of a typed MOSS command."""
    return "PS > " if os.name == "nt" else "$ "


_MOUSE_ENABLED = False
_WIN_MOUSE_HANDLE = None
_WIN_MOUSE_MODE = None


def _parse_mouse_sequence(seq: bytes) -> str | None:
    """Parse an SGR mouse report (``ESC [ < b ; x ; y M/m``)."""
    if not (seq.startswith(b"[<") and seq.endswith((b"M", b"m"))):
        return None
    try:
        text = seq.decode("ascii")
    except UnicodeDecodeError:
        return None
    match = re.fullmatch(r"\[<(\d+);(\d+);(\d+)([Mm])", text)
    if not match:
        return None
    button, x, y, suffix = match.groups()
    action = "press" if suffix == "M" else "release"
    return f"mouse:{int(button)}:{int(x) - 1}:{int(y) - 1}:{action}"


def _win_console_mouse_event() -> str | None:
    """Read a native Windows console mouse click without disturbing keys."""
    if os.name != "nt":
        return None
    try:
        import ctypes

        state = getattr(_win_console_mouse_event, "_state", None)
        if state is None:
            class Coord(ctypes.Structure):
                _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]

            class MouseEvent(ctypes.Structure):
                _fields_ = [
                    ("dwMousePosition", Coord),
                    ("dwButtonState", ctypes.c_ulong),
                    ("dwControlKeyState", ctypes.c_ulong),
                    ("dwEventFlags", ctypes.c_ulong),
                ]

            class KeyEvent(ctypes.Structure):
                _fields_ = [
                    ("bKeyDown", ctypes.c_int),
                    ("wRepeatCount", ctypes.c_ushort),
                    ("wVirtualKeyCode", ctypes.c_ushort),
                    ("wVirtualScanCode", ctypes.c_ushort),
                    ("uChar", ctypes.c_wchar),
                    ("dwControlKeyState", ctypes.c_ulong),
                ]

            class Event(ctypes.Union):
                _fields_ = [("KeyEvent", KeyEvent), ("MouseEvent", MouseEvent)]

            class InputRecord(ctypes.Structure):
                _fields_ = [("EventType", ctypes.c_ushort), ("Event", Event)]

            kernel32 = ctypes.windll.kernel32
            kernel32.GetStdHandle.restype = ctypes.c_void_p
            kernel32.PeekConsoleInputW.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(InputRecord),
                ctypes.c_ulong,
                ctypes.POINTER(ctypes.c_ulong),
            ]
            kernel32.ReadConsoleInputW.argtypes = list(
                kernel32.PeekConsoleInputW.argtypes
            )
            state = (kernel32, InputRecord)
            _win_console_mouse_event._state = state

        kernel32, InputRecord = state
        handle = kernel32.GetStdHandle(-10)
        for _ in range(32):
            record = InputRecord()
            read = ctypes.c_ulong()
            if not kernel32.PeekConsoleInputW(
                handle, ctypes.byref(record), 1, ctypes.byref(read)
            ):
                return None
            if read.value == 0:
                return None
            if record.EventType == 0x0002:  # MOUSE_EVENT
                if not kernel32.ReadConsoleInputW(
                    handle, ctypes.byref(record), 1, ctypes.byref(read)
                ):
                    return None
                mouse = record.Event.MouseEvent
                if (mouse.dwEventFlags in (0, 0x0002)) and (
                    mouse.dwButtonState & 0x0001
                ):
                    x = mouse.dwMousePosition.X
                    y = mouse.dwMousePosition.Y
                    return f"mouse:0:{x}:{y}:press"
                continue
            if record.EventType == 0x0001:  # KEY_EVENT
                if record.Event.KeyEvent.bKeyDown:
                    # Leave real keys for msvcrt; it knows the console layout.
                    return None
            # Discard key-up, resize and menu events so a click is never stuck.
            if not kernel32.ReadConsoleInputW(
                handle, ctypes.byref(record), 1, ctypes.byref(read)
            ):
                return None
        return None
    except Exception:
        return None


def enable_mouse() -> None:
    """Turn on click reporting for the NASA console."""
    global _MOUSE_ENABLED, _WIN_MOUSE_HANDLE, _WIN_MOUSE_MODE
    if _MOUSE_ENABLED:
        return
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            kernel32.GetStdHandle.restype = ctypes.c_void_p
            handle = kernel32.GetStdHandle(-10)
            mode = ctypes.c_ulong()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                _WIN_MOUSE_HANDLE = handle
                _WIN_MOUSE_MODE = mode.value
                new_mode = (mode.value | 0x0010 | 0x0080) & ~0x0040
                kernel32.SetConsoleMode(handle, new_mode)
        except Exception:
            pass
        _MOUSE_ENABLED = True
        return
    sys.stdout.write("\x1b[?1000h\x1b[?1006h")
    sys.stdout.flush()
    _MOUSE_ENABLED = True


def disable_mouse() -> None:
    """Restore the terminal after the NASA console closes."""
    global _MOUSE_ENABLED, _WIN_MOUSE_HANDLE, _WIN_MOUSE_MODE
    if not _MOUSE_ENABLED:
        return
    if os.name == "nt":
        try:
            import ctypes

            if _WIN_MOUSE_HANDLE is not None and _WIN_MOUSE_MODE is not None:
                kernel32 = ctypes.windll.kernel32
                kernel32.SetConsoleMode(_WIN_MOUSE_HANDLE, _WIN_MOUSE_MODE)
        except Exception:
            pass
    else:
        try:
            sys.stdout.write("\x1b[?1000l\x1b[?1006l")
            sys.stdout.flush()
        except Exception:
            pass
    _WIN_MOUSE_HANDLE = None
    _WIN_MOUSE_MODE = None
    _MOUSE_ENABLED = False


class RawInput:
    """Cross-platform single-key reader."""

    _WIN_SPECIAL = {
        "H": "up", "P": "down", "K": "left", "M": "right",
        "G": "home", "O": "end", "S": "delete",
        "I": "pageup", "Q": "pagedown",
        ";": "f1", "<": "f2", "=": "f3", ">": "f4",
        "?": "f5", "@": "f6", "A": "f7", "B": "f8",
        "C": "f9", "D": "f10", "\x85": "f11", "\x86": "f12",
    }
    _CTRL = {
        "\x01": "ctrl+a", "\x03": "ctrl+c", "\x04": "ctrl+d",
        "\x05": "ctrl+e", "\x0b": "ctrl+k", "\x0c": "ctrl+l",
        "\x15": "ctrl+u", "\x16": "ctrl+v", "\x17": "ctrl+w",
    }

    def __enter__(self):
        self._saved = None
        self._fd = None
        if os.name != "nt":
            import termios
            import tty

            self._fd = sys.stdin.fileno()
            self._saved = termios.tcgetattr(self._fd)
            tty.setraw(self._fd)
        return self

    def __exit__(self, *exc):
        if self._saved is not None:
            import termios

            termios.tcsetattr(self._fd, termios.TCSADRAIN, self._saved)
        return False

    def key(self) -> str:
        return self._win_key() if os.name == "nt" else self._posix_key()

    def poll(self, timeout: float | None = None) -> str | None:
        """Return a key, or None after `timeout` seconds without input."""
        if timeout is None:
            return self.key()
        if os.name == "nt":
            import msvcrt

            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if msvcrt.kbhit():
                    return self.key()
                if _MOUSE_ENABLED:
                    mouse = _win_console_mouse_event()
                    if mouse:
                        return mouse
                time.sleep(0.01)
            return None
        import select

        ready, _, _ = select.select([self._fd], [], [], timeout)
        return self.key() if ready else None

    # -- windows -----------------------------------------------------------
    def _win_key(self) -> str:
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            return self._WIN_SPECIAL.get(msvcrt.getwch(), "ignore")
        if ch in ("\r", "\n"):
            return "enter"
        if ch in ("\x08", "\x7f"):
            return "backspace"
        if ch == "\t":
            return "tab"
        if ch == "\x1b":
            return "esc"
        if ch in self._CTRL:
            return self._CTRL[ch]
        return ch

    # -- posix -------------------------------------------------------------
    def _posix_key(self) -> str:
        import select

        fd = self._fd
        first = os.read(fd, 1)
        if not first:
            raise EOFError
        if first == b"\x1b":
            seq = b""
            while len(seq) < 32:
                ready, _, _ = select.select([fd], [], [], 0.02)
                if not ready:
                    break
                seq += os.read(fd, 1)
                if seq.startswith(b"[<"):
                    if seq.endswith((b"M", b"m")):
                        break
                elif len(seq) >= 4:
                    break
            if not seq:
                return "esc"
            mouse = _parse_mouse_sequence(seq)
            if mouse:
                return mouse
            table = {
                b"[A": "up", b"[B": "down", b"[C": "right", b"[D": "left",
                b"[H": "home", b"[F": "end", b"OH": "home", b"OF": "end",
                b"[1~": "home", b"[4~": "end", b"[7~": "home", b"[8~": "end",
                b"[3~": "delete", b"[5~": "pageup", b"[6~": "pagedown",
                b"OP": "f1", b"OQ": "f2", b"OR": "f3", b"OS": "f4",
                b"[15~": "f5", b"[17~": "f6", b"[18~": "f7", b"[19~": "f8",
            }
            return table.get(seq, "ignore")
        if first in (b"\r", b"\n"):
            return "enter"
        if first in (b"\x08", b"\x7f"):
            return "backspace"
        if first == b"\t":
            return "tab"
        ctrl = {
            b"\x01": "ctrl+a", b"\x03": "ctrl+c", b"\x04": "ctrl+d",
            b"\x05": "ctrl+e", b"\x0b": "ctrl+k", b"\x0c": "ctrl+l",
            b"\x15": "ctrl+u", b"\x16": "ctrl+v", b"\x17": "ctrl+w",
        }
        if first in ctrl:
            return ctrl[first]
        if first[0] >= 0x80:
            buf = first
            while True:
                try:
                    return buf.decode("utf-8")
                except UnicodeDecodeError:
                    more = os.read(fd, 1)
                    if not more:
                        return ""
                    buf += more
        return first.decode("latin-1")


def screen_size() -> tuple[int, int]:
    """The real terminal size — never larger than what the screen can show."""
    try:
        size = shutil.get_terminal_size(fallback=(100, 30))
    except OSError:
        return 100, 30
    return max(1, size.columns), max(1, size.lines)


def term_size() -> tuple[int, int]:
    """The size the layout is designed for.

    Layouts need room to breathe, so the floor stays at 40x16 even when the
    window is smaller; ``_emit`` clips whatever does not fit instead of letting
    the terminal wrap (wrapping is what makes a big screen flicker).
    """
    cols, rows = screen_size()
    return max(40, cols), max(16, rows)


# --------------------------------------------------------------------------
# clipboard (paste into the prompt, copy the current result)
# --------------------------------------------------------------------------


def read_clipboard() -> str:
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            CF_UNICODETEXT = 13
            user32.GetClipboardData.restype = wintypes.HANDLE
            user32.GetClipboardData.argtypes = [wintypes.UINT]
            kernel32.GlobalLock.restype = ctypes.c_void_p
            kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
            kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]
            if not user32.OpenClipboard(None):
                return ""
            try:
                if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
                    return ""
                handle = user32.GetClipboardData(CF_UNICODETEXT)
                if not handle:
                    return ""
                pointer = kernel32.GlobalLock(handle)
                if not pointer:
                    return ""
                try:
                    return ctypes.wstring_at(pointer)
                finally:
                    kernel32.GlobalUnlock(handle)
            finally:
                user32.CloseClipboard()
        except Exception:
            return ""

    import subprocess

    commands = (
        # Android: Termux:API exposes the system clipboard as two commands.
        ("termux-clipboard-get",),
        ("pbpaste",),
        ("wl-paste", "--no-newline"),
        ("xclip", "-selection", "clipboard", "-o"),
        ("xsel", "--clipboard", "--output"),
    )
    for command in commands:
        executable = shutil.which(command[0])
        if not executable:
            continue
        try:
            done = subprocess.run(
                [executable, *command[1:]],
                capture_output=True,
                timeout=1.0,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0:
            return done.stdout.decode("utf-8", "replace")
    return ""


def write_clipboard(text: str) -> bool:
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            CF_UNICODETEXT = 13
            GMEM_MOVEABLE = 0x0002
            kernel32.GlobalAlloc.restype = wintypes.HANDLE
            kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
            kernel32.GlobalLock.restype = ctypes.c_void_p
            kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
            kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]
            kernel32.GlobalFree.argtypes = [wintypes.HANDLE]
            user32.SetClipboardData.restype = wintypes.HANDLE
            user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
            if not user32.OpenClipboard(None):
                return False
            handle = None
            try:
                buffer = ctypes.create_unicode_buffer(text)
                size = ctypes.sizeof(buffer)
                handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, size)
                if not handle:
                    return False
                pointer = kernel32.GlobalLock(handle)
                if not pointer:
                    return False
                try:
                    ctypes.memmove(pointer, buffer, size)
                finally:
                    kernel32.GlobalUnlock(handle)
                user32.EmptyClipboard()
                if not user32.SetClipboardData(CF_UNICODETEXT, handle):
                    return False
                handle = None  # the clipboard now owns the memory
                return True
            finally:
                if handle:
                    kernel32.GlobalFree(handle)
                user32.CloseClipboard()
        except Exception:
            return False

    import subprocess

    commands = (
        # Android: Termux:API takes the text on stdin, like pbcopy.
        ("termux-clipboard-set",),
        ("pbcopy",),
        ("wl-copy",),
        ("xclip", "-selection", "clipboard"),
        ("xsel", "--clipboard", "--input"),
    )
    for command in commands:
        executable = shutil.which(command[0])
        if not executable:
            continue
        try:
            done = subprocess.run(
                [executable, *command[1:]],
                input=text.encode("utf-8"),
                capture_output=True,
                timeout=1.0,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0:
            return True
    return False


# --------------------------------------------------------------------------
# text helpers
# --------------------------------------------------------------------------


def char_width(ch: str) -> int:
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def text_width(text: str) -> int:
    return sum(char_width(ch) for ch in text)


def cut_text(text: str, width: int, ellipsis: str = "…") -> str:
    if width <= 0:
        return ""
    if text_width(text) <= width:
        return text
    budget = width - char_width(ellipsis)
    out, used = [], 0
    for ch in text:
        w = char_width(ch)
        if used + w > budget:
            break
        out.append(ch)
        used += w
    return "".join(out) + ellipsis


def truncate_segments(segments, width: int):
    budget = width - 1
    out, used = [], 0
    for text, style in segments:
        kept = []
        for ch in text:
            w = char_width(ch)
            if used + w > budget:
                if kept:
                    out.append(("".join(kept), style))
                out.append(("…", ""))
                return out
            kept.append(ch)
            used += w
        if kept:
            out.append(("".join(kept), style))
    return out


def seg_row(segments, width: int, align: str = "left", reset: str = RESET) -> str:
    """Render [(text, style)] into exactly `width` visible columns."""
    total = sum(text_width(text) for text, _ in segments)
    if total > width:
        segments = truncate_segments(segments, width)
        total = sum(text_width(text) for text, _ in segments)
    pad = max(0, width - total)
    if align == "right":
        segments = [(" " * pad, "")] + segments
    elif align == "center":
        left = pad // 2
        segments = [(" " * left, "")] + segments + [(" " * (pad - left), "")]
    else:
        segments = segments + [(" " * pad, "")]
    return "".join((style + text + reset) if style else text for text, style in segments)


def center_text(text: str, width: int) -> str:
    pad = max(0, width - text_width(text))
    return " " * (pad // 2) + text


# --------------------------------------------------------------------------
# palette
# --------------------------------------------------------------------------

C = {
    "border": (71, 85, 105),
    "border_hi": (99, 116, 139),
    "label": (148, 163, 184),
    "text": (226, 232, 240),
    "muted": (100, 116, 139),
    "dim": (71, 85, 105),
    "accent": (56, 189, 248),
    "violet": (167, 139, 250),
    "pink": (244, 114, 182),
    "green": (74, 222, 128),
    "amber": (251, 191, 36),
    "red": (248, 113, 113),
    "gold": (250, 204, 21),
    "ink": (15, 23, 42),
}

GRAD_STOPS = [
    (56, 189, 248),
    (129, 140, 248),
    (192, 132, 252),
    (244, 114, 182),
]


class Palette:
    def __init__(self, enabled: bool, backdrop=None):
        self.enabled = enabled
        self.backdrop = backdrop

    def fg(self, rgb) -> str:
        return f"\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m" if self.enabled else ""

    def bg(self, rgb) -> str:
        return f"\x1b[48;2;{rgb[0]};{rgb[1]};{rgb[2]}m" if self.enabled else ""

    @property
    def background(self) -> str:
        if not self.enabled or self.backdrop is None:
            return ""
        return self.bg(self.backdrop)

    def style(self, rgb, bold=False, dim=False, italic=False, bg=None) -> str:
        if not self.enabled:
            return ""
        seq = self.fg(rgb)
        if bg is not None:
            seq += self.bg(bg)
        if bold:
            seq += "\x1b[1m"
        if dim:
            seq += "\x1b[2m"
        if italic:
            seq += "\x1b[3m"
        return seq

    @property
    def reset(self) -> str:
        if not self.enabled:
            return ""
        return RESET + self.background


def _sample_gradient(t: float) -> tuple[int, int, int]:
    t %= 1.0
    pos = t * (len(GRAD_STOPS) - 1)
    idx = int(pos)
    if idx >= len(GRAD_STOPS) - 1:
        return GRAD_STOPS[-1]
    frac = pos - idx
    a, b = GRAD_STOPS[idx], GRAD_STOPS[idx + 1]
    return tuple(round(a[i] + (b[i] - a[i]) * frac) for i in range(3))


def gradient(text: str, pal: Palette, phase: float = 0.0, row: int = 0) -> str:
    if not pal.enabled or not text:
        return text
    n = max(1, len(text) - 1)
    out = []
    for i, ch in enumerate(text):
        rgb = _sample_gradient(i / n + phase + row * 0.035)
        out.append(pal.fg(rgb) + ch)
    return "".join(out) + pal.reset


# --------------------------------------------------------------------------
# calculator engine
# --------------------------------------------------------------------------


class CalcError(Exception):
    pass


@dataclass
class State:
    buffer: str = ""
    cursor: int = 0
    history: list = field(default_factory=list)  # (raw expression, formatted result)
    ans: float = 0.0
    angle: str = "DEG"
    memory: float | None = None
    last_raw: str = ""
    last_result: str = ""
    last_ok: bool = False
    error: str = ""
    help_open: bool = False
    hist_idx: int | None = None
    draft: str = ""
    shimmer: float = 0.0
    cursed: bool = False
    curse_tick: int = 0
    notice: str = ""
    mode: str = "calc"  # "calc" or "graph"
    plot_expr: str = "sin(x)"
    plot_xmin: float = -10.0
    plot_xmax: float = 10.0
    plot_custom_range: bool = False
    # The 550W terminal is deliberately session-only: these fields are never
    # written by save_session(), so restarting always restores the calculator.
    moss: bool = False
    moss_lines: list = field(default_factory=list)
    moss_tick: int = 0
    moss_last_quote: str = ""
    # 550W 终端内的 sudo 超管（仅内存态，不写会话）
    moss_super: bool = False
    moss_pw: str = ""
    moss_pw_mode: bool = False
    moss_cmd: str = ""
    # sudo 密码错误后列入异常黑名单：本会话内锁定，无法再连接 550W
    moss_banned: bool = False
    # 密码错误后红字停留展示的倒计时（>0 表示展示中，结束后自动踢回计算器）
    moss_deny_tick: int = 0
    # AI 通道：普通模式（未提权）下与 MOSS 对话，key 存在用户目录，不进会话
    moss_ai_busy: bool = False
    moss_ai_pending: object = None  # queue.Queue，后台线程把结果放在这里
    moss_ai_stream: list = field(default_factory=list)  # 待逐行揭示的行
    moss_ai_hist: list = field(default_factory=list)  # [{role, content}]，仅内存态
    moss_ai_error: str = ""
    moss_key_mode: bool = False  # 正在输入 API key（掩码显示）
    moss_key_buf: str = ""
    # NASA LEO console is also memory-only and restored by a restart.
    nasa: bool = False
    nasa_login: bool = False
    nasa_pw: str = ""
    nasa_pw_error: str = ""
    nasa_tick: int = 0
    nasa_craft: str = "ISS"
    nasa_station: str = "WHITE SANDS"
    nasa_session: str = "0x00000000"
    nasa_message: str = ""
    nasa_fleet: list = field(default_factory=list)
    nasa_selected: int = -1
    nasa_cmd: str = ""
    nasa_log: list = field(default_factory=list)
    nasa_hits: list = field(default_factory=list)
    nasa_orbit_rect: tuple = (0, 0, 0, 0)
    nasa_backdrop: tuple | None = None
    # A-share terminal is memory-only, like the NASA console.
    stock: bool = False
    stock_tick: int = 0
    stock_selected: int = 0
    stock_page: int = 0
    stock_detail: bool = False
    stock_news_at: int = 0
    stock_backdrop: tuple | None = None


def _finite_number(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return not isinstance(value, float) or math.isfinite(value)


def session_path() -> str:
    """Where the interactive session remembers history, memory and angle."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "NebulaCalc", "session.json")
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "state"
    )
    return os.path.join(base, "nebula-calc", "session.json")


def load_session(st: State, path: str | None = None) -> bool:
    target = path or session_path()
    try:
        with open(target, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False

    if data.get("angle") in ("DEG", "RAD"):
        st.angle = data["angle"]

    if data.get("mode") in ("calc", "graph"):
        st.mode = data["mode"]

    plot_expr = data.get("plot_expr")
    if isinstance(plot_expr, str) and 0 < len(plot_expr.strip()) <= 240:
        st.plot_expr = plot_expr.strip()

    plot_xmin = data.get("plot_xmin")
    plot_xmax = data.get("plot_xmax")
    if (
        _finite_number(plot_xmin)
        and _finite_number(plot_xmax)
        and float(plot_xmin) < float(plot_xmax)
    ):
        st.plot_xmin = float(plot_xmin)
        st.plot_xmax = float(plot_xmax)

    if isinstance(data.get("plot_custom_range"), bool):
        st.plot_custom_range = data["plot_custom_range"]

    memory = data.get("memory")
    if memory is None or _finite_number(memory):
        st.memory = memory

    ans = data.get("ans")
    if _finite_number(ans):
        st.ans = ans

    history = data.get("history")
    if isinstance(history, list):
        clean = []
        for item in history[-100:]:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                continue
            raw, result = item
            if (
                isinstance(raw, str)
                and isinstance(result, str)
                and raw.strip()
                and len(raw) <= 500
                and len(result) <= 100
            ):
                clean.append((raw, result))
        st.history = clean

    if st.history:
        raw, result = st.history[-1]
        st.last_raw = raw
        st.last_result = result
        st.last_ok = True
    return True


def save_session(st: State, path: str | None = None) -> bool:
    target = path or session_path()
    data = {
        "version": 2,
        "angle": st.angle,
        "mode": st.mode if st.mode in ("calc", "graph") else "calc",
        "plot_expr": st.plot_expr,
        "plot_xmin": st.plot_xmin,
        "plot_xmax": st.plot_xmax,
        "plot_custom_range": st.plot_custom_range,
        "memory": st.memory if _finite_number(st.memory) else None,
        "ans": st.ans if _finite_number(st.ans) else 0.0,
        "history": [[raw, result] for raw, result in st.history[-100:]],
    }
    temp = target + ".tmp"
    try:
        folder = os.path.dirname(target)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(temp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(temp, target)
        return True
    except OSError:
        try:
            os.unlink(temp)
        except OSError:
            pass
        return False


UNICODE_MAP = {
    "×": "*", "÷": "/", "−": "-", "–": "-", "—": "-", "⋅": "*", "·": "*",
    "，": ",", "（": "(", "）": ")", "％": "%",
    "π": "pi", "φ": "phi", "Φ": "phi", "²": "**2", "³": "**3",
    "√": "sqrt(", "∛": "cbrt(",
}

CONSTANT_NAMES = r"(pi|tau|phi|ans|e|m|x)"


def normalize(text: str) -> str:
    """Turn friendly input into something `ast` understands."""
    s = text.strip()
    # Root symbols already carry their own call parentheses: sqrt(16), not sqrt((16)
    s = re.sub(r"√\s*\(", "sqrt(", s)
    s = re.sub(r"∛\s*\(", "cbrt(", s)
    s = re.sub(r"√\s*(\d+(?:\.\d+)?|[A-Za-z_]\w*)", r"sqrt(\1)", s)
    s = re.sub(r"∛\s*(\d+(?:\.\d+)?|[A-Za-z_]\w*)", r"cbrt(\1)", s)
    for key, value in UNICODE_MAP.items():
        s = s.replace(key, value)
    # postfix factorial: 5! -> fact(5)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*!", r"fact(\1)", s)
    # a single caret is exponentiation; leave ** alone
    s = re.sub(r"(?<!\*)\^(?!\*)", "**", s)
    # protect scientific notation while inserting implicit multiplication
    s = re.sub(r"(?<=\d)[eE](?=[+-]?\d)", "\x00", s)
    # 2pi / 2sin(30) / 2(3+4), but never break identifiers such as log2(
    s = re.sub(r"(?<![A-Za-z0-9_])(\d+(?:\.\d+)?)(?=[A-Za-z(])", r"\1*", s)
    # (1+2)(3+4) / (1+2)3 / sin(30)cos(60)
    s = re.sub(r"\)(?=[A-Za-z(0-9])", ")*", s)
    # pi2 -> pi*2, e2 -> e*2, e(2) -> e*(2)
    s = re.sub(rf"\b{CONSTANT_NAMES}(?=\d)", r"\1*", s)
    s = re.sub(rf"\b{CONSTANT_NAMES}(?=\()", r"\1*", s)
    s = s.replace("\x00", "e")
    balance = s.count("(") - s.count(")")
    if balance > 0:
        s += ")" * balance
    return s


def make_env(state: State, x=None) -> dict:
    deg = state.angle == "DEG"
    to_rad = math.radians if deg else (lambda x: x)
    from_rad = math.degrees if deg else (lambda x: x)

    def _round(x, digits=0):
        digits = int(digits)
        if not -12 <= digits <= 12:
            raise CalcError(t("round 位数过多"))
        factor = 10.0 ** digits
        value = x * factor
        rounded = math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5)
        return rounded / factor

    def _fact(n):
        if isinstance(n, float):
            if not n.is_integer():
                raise CalcError(t("阶乘需要整数"))
            n = int(n)
        if n < 0:
            raise CalcError(t("阶乘需要非负整数"))
        if n > 1000:
            raise CalcError(t("阶乘数过大"))
        return math.factorial(n)

    def _cbrt(x):
        return math.copysign(abs(x) ** (1.0 / 3.0), x)

    def _sign(x):
        return (x > 0) - (x < 0)

    def _as_int(n):
        if isinstance(n, float):
            if not n.is_integer():
                raise CalcError(t("需要整数"))
            n = int(n)
        if not isinstance(n, int):
            raise CalcError(t("需要整数"))
        return n

    def _comb(n, k):
        return math.comb(_as_int(n), _as_int(k))

    def _perm(n, k):
        return math.perm(_as_int(n), _as_int(k))

    def _root(x, n):
        n = _as_int(n)
        if n == 0:
            raise CalcError(t("开方次数不能为 0"))
        if x < 0 and n % 2 == 0:
            raise CalcError(t("数学域错误"))
        if x < 0:
            return -((-x) ** (1.0 / n))
        return x ** (1.0 / n)

    def _sec(x):
        return 1.0 / math.cos(to_rad(x))

    def _csc(x):
        return 1.0 / math.sin(to_rad(x))

    def _cot(x):
        return 1.0 / math.tan(to_rad(x))

    env = {
        "pi": math.pi,
        "e": math.e,
        "tau": math.tau,
        "phi": (1.0 + math.sqrt(5.0)) / 2.0,
        "inf": math.inf,
        "ans": state.ans,
        "m": state.memory if state.memory is not None else 0.0,
        "sqrt": math.sqrt,
        "cbrt": _cbrt,
        "root": _root,
        "abs": abs,
        "sign": _sign,
        "ln": math.log,
        "log": lambda x, base=10.0: math.log(x, base),
        "log2": math.log2,
        "log10": math.log10,
        "log1p": math.log1p,
        "exp": math.exp,
        "expm1": math.expm1,
        "sin": lambda x: math.sin(to_rad(x)),
        "cos": lambda x: math.cos(to_rad(x)),
        "tan": lambda x: math.tan(to_rad(x)),
        "sec": _sec,
        "csc": _csc,
        "cot": _cot,
        "asin": lambda x: from_rad(math.asin(x)),
        "acos": lambda x: from_rad(math.acos(x)),
        "atan": lambda x: from_rad(math.atan(x)),
        "atan2": lambda y, x: from_rad(math.atan2(y, x)),
        "sinh": math.sinh,
        "cosh": math.cosh,
        "tanh": math.tanh,
        "asinh": math.asinh,
        "acosh": math.acosh,
        "atanh": math.atanh,
        "floor": math.floor,
        "ceil": math.ceil,
        "trunc": math.trunc,
        "round": _round,
        "fact": _fact,
        "ncr": _comb,
        "comb": _comb,
        "npr": _perm,
        "perm": _perm,
        "gcd": math.gcd,
        "lcm": math.lcm,
        "hypot": math.hypot,
        "mod": lambda a, b: a % b,
        "clamp": lambda x, low, high: max(low, min(high, x)),
        "lerp": lambda a, b, t: a + (b - a) * t,
        "degrees": math.degrees,
        "radians": math.radians,
        "gamma": math.gamma,
        "lgamma": math.lgamma,
        "erf": math.erf,
        "erfc": math.erfc,
        "min": min,
        "max": max,
    }
    if x is not None:
        env["x"] = x
    return env


def _eval_node(node, env):
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return value
        raise CalcError(t("不支持的字面量"))

    if isinstance(node, ast.Name):
        key = node.id.lower()
        if key in env:
            return env[key]
        raise CalcError(tf("未知名称 {name}", name=node.id))

    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left, env)
        right = _eval_node(node.right, env)
        op = node.op
        try:
            if isinstance(op, ast.Add):
                return left + right
            if isinstance(op, ast.Sub):
                return left - right
            if isinstance(op, ast.Mult):
                return left * right
            if isinstance(op, ast.Div):
                return left / right
            if isinstance(op, ast.FloorDiv):
                return left // right
            if isinstance(op, ast.Mod):
                return left % right
            if isinstance(op, ast.Pow):
                if abs(right) > 10000 and abs(left) > 1:
                    raise CalcError(t("指数过大"))
                return left ** right
        except CalcError:
            raise
        except ZeroDivisionError:
            raise CalcError(t("除以零")) from None
        except OverflowError:
            raise CalcError(t("数值溢出")) from None
        except TypeError:
            raise CalcError(t("运算符两边的类型不匹配")) from None
        raise CalcError(t("不支持的运算符"))

    if isinstance(node, ast.UnaryOp):
        value = _eval_node(node.operand, env)
        try:
            if isinstance(node.op, ast.UAdd):
                return +value
            if isinstance(node.op, ast.USub):
                return -value
        except TypeError:
            raise CalcError(t("运算符两边的类型不匹配")) from None
        raise CalcError(t("不支持的运算符"))

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise CalcError(t("不支持这种调用"))
        name = node.func.id.lower()
        fn = env.get(name)
        if not callable(fn):
            raise CalcError(tf("未知函数 {name}", name=node.func.id))
        if node.keywords:
            raise CalcError(t("不支持关键字参数"))
        try:
            args = [_eval_node(arg, env) for arg in node.args]
            return fn(*args)
        except CalcError:
            raise
        except ZeroDivisionError:
            raise CalcError(t("除以零")) from None
        except (ValueError, OverflowError):
            raise CalcError(t("数学域错误")) from None
        except TypeError:
            raise CalcError(tf("{name} 的参数不正确", name=name)) from None

    raise CalcError(t("不支持的表达式"))


def parse_expression(text: str):
    """Normalize and parse an expression once, ready for repeated evaluation."""
    src = normalize(text)
    if not src:
        raise CalcError(t("空表达式"))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return ast.parse(src, mode="eval")
    except SyntaxError:
        raise CalcError(t("语法错误，检查括号与运算符")) from None
    except RecursionError:
        raise CalcError(t("表达式太复杂")) from None


def eval_tree(tree, state: State, x=None):
    try:
        value = _eval_node(tree.body, make_env(state, x=x))
    except CalcError:
        raise
    except ZeroDivisionError:
        raise CalcError(t("除以零")) from None
    except OverflowError:
        raise CalcError(t("数值溢出")) from None
    except TypeError:
        raise CalcError(t("表达式类型不匹配")) from None
    except RecursionError:
        raise CalcError(t("表达式太复杂")) from None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CalcError(t("结果不是实数"))
    if isinstance(value, float) and not math.isfinite(value):
        raise CalcError(t("结果不是有限数"))
    return value


def calc(text: str, state: State, x=None):
    return eval_tree(parse_expression(text), state, x=x)


def group_integer(digits: str) -> str:
    sign = ""
    if digits.startswith("-"):
        sign, digits = "-", digits[1:]
    chunks = []
    while len(digits) > 3:
        chunks.append(digits[-3:])
        digits = digits[:-3]
    chunks.append(digits)
    return sign + ",".join(reversed(chunks))


def _sci(value: float) -> str:
    mantissa, exponent = f"{value:.10e}".split("e")
    mantissa = mantissa.rstrip("0").rstrip(".")
    return f"{mantissa}e{int(exponent)}"


def fmt_number(value) -> str:
    if isinstance(value, int):
        text = f"{value:,}"
        if len(text) <= 34:
            return text
        try:
            return _sci(float(value))
        except OverflowError:
            return text[:31] + "…"
    if math.isnan(value):
        return "NaN"
    if math.isinf(value):
        return "∞" if value > 0 else "−∞"
    if value == 0:
        return "0"
    if value.is_integer() and abs(value) < 1e16:
        return group_integer(str(int(value)))
    magnitude = abs(value)
    if magnitude >= 1e15 or magnitude < 1e-7:
        return _sci(value)
    text = f"{value:.12g}"
    if "e" in text:
        text = f"{value:.12f}".rstrip("0").rstrip(".")
    if "." in text:
        whole, frac = text.split(".", 1)
        text = group_integer(whole) + "." + frac
    else:
        text = group_integer(text)
    return text


def fmt_plain(value) -> str:
    if isinstance(value, int):
        return str(value)
    if value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.12g}"


# --------------------------------------------------------------------------
# conversions: units, fractions, scientific notation
# --------------------------------------------------------------------------

# Each table maps a unit name (and its aliases) to how many base units one of
# it is worth. Chinese aliases are here on purpose: the UI is bilingual, and
# :unit 10 公里 英里 is a reasonable thing to type.
UNIT_TABLES = {
    "length": {
        "m": 1.0, "meter": 1.0, "meters": 1.0, "metre": 1.0, "metres": 1.0, "米": 1.0,
        "km": 1000.0, "kilometer": 1000.0, "kilometers": 1000.0,
        "kilometre": 1000.0, "kilometres": 1000.0, "公里": 1000.0, "千米": 1000.0,
        "cm": 0.01, "centimeter": 0.01, "centimeters": 0.01, "厘米": 0.01,
        "mm": 0.001, "millimeter": 0.001, "millimeters": 0.001, "毫米": 0.001,
        "um": 1e-6, "µm": 1e-6, "μm": 1e-6, "micrometer": 1e-6, "微米": 1e-6,
        "nm": 1e-9, "nanometer": 1e-9, "纳米": 1e-9,
        "mi": 1609.344, "mile": 1609.344, "miles": 1609.344, "英里": 1609.344,
        "ft": 0.3048, "foot": 0.3048, "feet": 0.3048, "英尺": 0.3048,
        "in": 0.0254, "inch": 0.0254, "inches": 0.0254, "英寸": 0.0254,
        "yd": 0.9144, "yard": 0.9144, "yards": 0.9144, "码": 0.9144,
        "nmi": 1852.0, "海里": 1852.0,
        "au": 1.495978707e11, "天文单位": 1.495978707e11,
        "ly": 9.4607304725808e15, "光年": 9.4607304725808e15,
    },
    "mass": {
        "kg": 1.0, "kilogram": 1.0, "kilograms": 1.0, "公斤": 1.0, "千克": 1.0,
        "g": 0.001, "gram": 0.001, "grams": 0.001, "克": 0.001,
        "mg": 1e-6, "milligram": 1e-6, "milligrams": 1e-6, "毫克": 1e-6,
        "t": 1000.0, "ton": 1000.0, "tonne": 1000.0, "tons": 1000.0, "吨": 1000.0,
        "lb": 0.45359237, "lbs": 0.45359237, "pound": 0.45359237,
        "pounds": 0.45359237, "磅": 0.45359237,
        "oz": 0.028349523125, "ounce": 0.028349523125, "ounces": 0.028349523125,
        "盎司": 0.028349523125,
        "ct": 0.0002, "carat": 0.0002, "克拉": 0.0002,
    },
    "time": {
        "s": 1.0, "sec": 1.0, "second": 1.0, "seconds": 1.0, "秒": 1.0,
        "ms": 0.001, "millisecond": 0.001, "milliseconds": 0.001, "毫秒": 0.001,
        "min": 60.0, "minute": 60.0, "minutes": 60.0, "分钟": 60.0,
        "h": 3600.0, "hr": 3600.0, "hour": 3600.0, "hours": 3600.0, "小时": 3600.0,
        "day": 86400.0, "days": 86400.0, "天": 86400.0,
        "week": 604800.0, "weeks": 604800.0, "周": 604800.0,
        "year": 31557600.0, "years": 31557600.0, "年": 31557600.0,
    },
    "area": {
        "m2": 1.0, "平方米": 1.0, "㎡": 1.0,
        "km2": 1e6, "平方公里": 1e6, "㎢": 1e6,
        "cm2": 1e-4, "平方厘米": 1e-4,
        "ha": 1e4, "hectare": 1e4, "hectares": 1e4, "公顷": 1e4,
        "acre": 4046.8564224, "acres": 4046.8564224, "英亩": 4046.8564224,
        "ft2": 0.09290304, "平方英尺": 0.09290304,
        "mu": 2000.0 / 3.0, "亩": 2000.0 / 3.0,
    },
    "volume": {
        "l": 1.0, "liter": 1.0, "litre": 1.0, "liters": 1.0, "litres": 1.0, "升": 1.0,
        "ml": 0.001, "milliliter": 0.001, "milliliters": 0.001, "毫升": 0.001,
        "m3": 1000.0, "立方米": 1000.0,
        "cm3": 0.001, "cc": 0.001, "立方厘米": 0.001,
        "gal": 3.785411784, "gallon": 3.785411784, "gallons": 3.785411784, "加仑": 3.785411784,
        "qt": 0.946352946, "quart": 0.946352946, "quarts": 0.946352946, "夸脱": 0.946352946,
        "pt": 0.473176473, "pint": 0.473176473, "pints": 0.473176473, "品脱": 0.473176473,
        "cup": 0.2365882365, "cups": 0.2365882365, "杯": 0.2365882365,
        "floz": 0.0295735295625, "液量盎司": 0.0295735295625,
    },
    "speed": {
        "m/s": 1.0, "mps": 1.0, "米每秒": 1.0,
        "km/h": 1.0 / 3.6, "kph": 1.0 / 3.6, "公里每小时": 1.0 / 3.6,
        "mph": 0.44704, "英里每小时": 0.44704,
        "kn": 0.5144444444444445, "knot": 0.5144444444444445,
        "knots": 0.5144444444444445, "节": 0.5144444444444445,
        "ft/s": 0.3048, "fps": 0.3048,
    },
    "data": {
        "b": 1.0, "byte": 1.0, "bytes": 1.0, "字节": 1.0,
        "kb": 1000.0, "mb": 1e6, "gb": 1e9, "tb": 1e12, "pb": 1e15,
        "kib": 1024.0, "mib": 1048576.0, "gib": 1073741824.0, "tib": 1099511627776.0,
        "bit": 0.125, "bits": 0.125, "位": 0.125,
    },
    "angle": {
        "deg": 1.0, "degree": 1.0, "degrees": 1.0, "度": 1.0, "°": 1.0,
        "rad": 57.29577951308232, "radian": 57.29577951308232,
        "radians": 57.29577951308232, "弧度": 57.29577951308232,
        "grad": 0.9, "gon": 0.9, "百分度": 0.9,
        "turn": 360.0, "圈": 360.0,
    },
    "pressure": {
        "pa": 1.0, "帕": 1.0, "帕斯卡": 1.0,
        "kpa": 1000.0, "千帕": 1000.0,
        "mpa": 1e6, "兆帕": 1e6,
        "bar": 1e5, "巴": 1e5,
        "atm": 101325.0, "标准大气压": 101325.0,
        "psi": 6894.757293168361,
        "mmhg": 133.322387415, "torr": 133.322387415,
    },
    "energy": {
        "j": 1.0, "joule": 1.0, "焦": 1.0, "焦耳": 1.0,
        "kj": 1000.0, "千焦": 1000.0,
        "cal": 4.184, "卡": 4.184, "卡路里": 4.184,
        "kcal": 4184.0, "大卡": 4184.0, "千卡": 4184.0,
        "wh": 3600.0, "瓦时": 3600.0,
        "kwh": 3.6e6, "千瓦时": 3.6e6, "度电": 3.6e6,
        "btu": 1055.05585262,
        "ev": 1.602176634e-19, "电子伏": 1.602176634e-19,
    },
    "power": {
        "w": 1.0, "watt": 1.0, "watts": 1.0, "瓦": 1.0,
        "kw": 1000.0, "kilowatt": 1000.0, "千瓦": 1000.0,
        "hp": 745.6998715822702, "horsepower": 745.6998715822702,
        "马力": 745.6998715822702,
    },
}

# Temperature is offset-based rather than multiplicative, so it gets its own path.
TEMP_UNITS = {
    "c": "C", "°c": "C", "℃": "C", "celsius": "C", "摄氏度": "C",
    "f": "F", "°f": "F", "℉": "F", "fahrenheit": "F", "华氏度": "F",
    "k": "K", "kelvin": "K", "开尔文": "K", "绝对温度": "K",
}


def _find_unit(name: str):
    key = name.strip().lower()
    for category, table in UNIT_TABLES.items():
        if key in table:
            return category, table[key]
    return None


def _to_celsius(value: float, unit: str) -> float:
    if unit == "C":
        return value
    if unit == "F":
        return (value - 32.0) * 5.0 / 9.0
    return value - 273.15


def _from_celsius(value: float, unit: str) -> float:
    if unit == "C":
        return value
    if unit == "F":
        return value * 9.0 / 5.0 + 32.0
    return value + 273.15


def convert_units(value, source: str, target: str) -> float:
    """Convert between units of the same family, or between temperatures."""
    src_key = source.strip().lower()
    dst_key = target.strip().lower()

    if src_key in TEMP_UNITS or dst_key in TEMP_UNITS:
        if src_key not in TEMP_UNITS:
            raise CalcError(tf("单位不属于同一类别: {a} → {b}", a=source, b=target))
        if dst_key not in TEMP_UNITS:
            raise CalcError(tf("单位不属于同一类别: {a} → {b}", a=source, b=target))
        celsius = _to_celsius(float(value), TEMP_UNITS[src_key])
        return _from_celsius(celsius, TEMP_UNITS[dst_key])

    left = _find_unit(src_key)
    right = _find_unit(dst_key)
    if left is None:
        raise CalcError(tf("未知单位: {name}", name=source))
    if right is None:
        raise CalcError(tf("未知单位: {name}", name=target))
    if left[0] != right[0]:
        raise CalcError(tf("单位不属于同一类别: {a} → {b}", a=source, b=target))
    return float(value) * left[1] / right[1]


def to_fraction(value) -> tuple[Fraction, bool]:
    """Best rational approximation, plus whether it is exact."""
    if isinstance(value, int):
        return Fraction(value), True
    frac = Fraction(value).limit_denominator(1_000_000)
    try:
        exact = Fraction(Decimal(repr(float(value)))) == frac
    except (InvalidOperation, ValueError):
        exact = False
    if not exact:
        # 2/3 arrives as 0.6666666666666666, which no decimal fraction equals;
        # treat anything within float noise as exact instead of crying "≈".
        scale = max(1.0, abs(float(value)))
        exact = abs(float(frac) - float(value)) <= 1e-14 * scale
    return frac, exact


def fraction_text(value) -> str:
    frac, exact = to_fraction(value)
    sign = "-" if frac < 0 else ""
    numerator, denominator = abs(frac.numerator), frac.denominator
    if denominator == 1:
        body = str(numerator)
    else:
        body = f"{numerator}/{denominator}"
    text = sign + body
    # A mixed number only helps when the denominator is small enough to read.
    if 1 < denominator <= 99 and numerator > denominator:
        whole, rest = divmod(numerator, denominator)
        text += f" ({sign}{whole} {rest}/{denominator})"
    return ("" if exact else t("≈ ")) + text


def sci_parts(value) -> tuple[str, int]:
    """Mantissa text and power of ten, keeping every digit of an int."""
    if isinstance(value, int):
        negative = value < 0
        digits = str(abs(value))
        exponent = len(digits) - 1
        tail = digits[1:].rstrip("0")
        mantissa = digits[0] + ("." + tail if tail else "")
        return ("-" if negative else "") + mantissa, exponent
    if value == 0:
        return "0", 0
    negative = value < 0
    mantissa, exponent = f"{abs(value):.15e}".split("e")
    mantissa = mantissa.rstrip("0").rstrip(".")
    return ("-" if negative else "") + mantissa, int(exponent)


def sci_text(value) -> str:
    mantissa, exponent = sci_parts(value)
    if exponent == 0:
        return mantissa
    return f"{mantissa} × 10^{exponent}"


PRETTY_MULTI = [("sqrt(", "√("), ("cbrt(", "∛("), ("//", "//"), ("**", "^"), ("phi", "φ"), ("pi", "π")]
PRETTY_CHARS = {"*": "×", "/": "÷", "-": "−"}


def pretty_pieces(raw: str) -> list[str]:
    pieces = []
    i = 0
    while i < len(raw):
        for token, replacement in PRETTY_MULTI:
            if raw.startswith(token, i):
                pieces.append(replacement)
                pieces.extend([""] * (len(token) - 1))
                i += len(token)
                break
        else:
            pieces.append(PRETTY_CHARS.get(raw[i], raw[i]))
            i += 1
    return pieces


def pretty(raw: str) -> str:
    return "".join(pretty_pieces(raw))


# --------------------------------------------------------------------------
# artwork & layout
# --------------------------------------------------------------------------

BANNER = [
    " ██████╗ █████╗ ██╗      ██████╗ ",
    "██╔════╝██╔══██╗██║     ██╔════╝ ",
    "██║     ███████║██║     ██║      ",
    "██║     ██╔══██║██║     ██║      ",
    "╚██████╗██║  ██║███████╗╚██████╗ ",
    " ╚═════╝╚═╝  ╚═╝╚══════╝ ╚═════╝ ",
]
BANNER_W = max(text_width(line) for line in BANNER)
SUBTITLE = "p r e c i s i o n   ·   t e r m i n a l   ·   c a l c"


def border_top(width, label, pal, label_rgb):
    border = pal.style(C["border"])
    tw = text_width(label)
    # keep the title on the exact centre line, with equal dashes on both sides
    lead = max(1, (width - tw) // 2 - 2)
    fill = max(1, width - lead - tw - 4)
    segments = [
        ("╭", border),
        ("─" * lead, border),
        (" ", border),
        (label, pal.style(label_rgb, bold=True)),
        (" ", border),
        ("─" * fill, border),
        ("╮", border),
    ]
    return seg_row(segments, width, reset=pal.reset)


def box_row(segments, width, pal, align="left", pad=2):
    content_w = max(1, width - 2 - pad * 2)
    content = seg_row(segments, content_w, align, pal.reset)
    border = pal.style(C["border"])
    return border + "│" + pal.reset + " " * pad + content + " " * pad + border + "│" + pal.reset


def border_bottom(width, pal):
    return pal.style(C["border"]) + "╰" + "─" * (width - 2) + "╯" + pal.reset


EXPR_OPS = set("+−×÷^%!*/")
EXPR_PARENS = set("(),")


def _expr_runs(text: str, pal: Palette):
    styles = {
        "text": pal.style(C["text"], bold=True),
        "op": pal.style(C["violet"], bold=True),
        "paren": pal.style(C["muted"]),
    }
    segments, buffer, kind = [], "", None
    for ch in text:
        if ch in EXPR_OPS:
            new_kind = "op"
        elif ch in EXPR_PARENS:
            new_kind = "paren"
        else:
            new_kind = "text"
        if new_kind != kind and buffer:
            segments.append((buffer, styles[kind]))
            buffer = ""
        kind = new_kind
        buffer += ch
    if buffer:
        segments.append((buffer, styles[kind]))
    return segments


def expr_segments(st: State, pal: Palette, width: int):
    if not st.buffer:
        if st.mode == "graph":
            return [(t("输入 f(x)，按 Enter 固定 · F6 返回计算"), pal.style(C["dim"], italic=True))]
        if st.last_raw:
            plain = cut_text(pretty(st.last_raw), width)
            return [(plain, pal.style(C["muted"], italic=True))]
        return [(t("输入表达式，按 Enter 计算"), pal.style(C["dim"], italic=True))]

    pieces = pretty_pieces(st.buffer)
    disp = "".join(pieces)
    cursor_col = sum(text_width(piece) for piece in pieces[: st.cursor])
    width = max(1, width)

    if cursor_col < width:
        start, avail = 0, width
    else:
        avail = max(1, width - 2)
        start = max(0, cursor_col - avail + 1)

    visible = disp[start : start + avail]
    cursor = min(cursor_col - start, len(visible))
    segments = []
    if start > 0:
        segments.append(("‹ ", pal.style(C["dim"])))
    segments.extend(_expr_runs(visible[:cursor], pal))
    if pal.enabled:
        cursor_style = pal.style(C["ink"], bold=True, bg=C["accent"])
        segments.append((visible[cursor] if cursor < len(visible) else " ", cursor_style))
    else:
        segments.append(("▏", ""))
    tail_start = cursor + 1 if cursor < len(visible) else cursor
    segments.extend(_expr_runs(visible[tail_start:], pal))
    return segments


def result_segments(st: State, pal: Palette, width: int):
    if st.error:
        return [
            ("⚠ ", pal.style(C["red"], bold=True)),
            (cut_text(st.error, max(1, width - 2)), pal.style(C["red"])),
        ]
    if st.mode == "graph":
        expr = st.buffer.strip() or st.plot_expr or "sin(x)"
        label = "f(x) = "
        return [
            (label, pal.style(C["muted"])),
            (
                cut_text(pretty(expr), max(1, width - text_width(label))),
                pal.style(C["green"], bold=True),
            ),
        ]
    if st.buffer:
        try:
            value = calc(st.buffer, st)
        except CalcError:
            return [("…", pal.style(C["dim"]))]
        return [
            ("= ", pal.style(C["muted"])),
            (cut_text(fmt_number(value), max(1, width - 2)), pal.style(C["green"], dim=True)),
        ]
    if st.notice:
        return [
            ("✓ ", pal.style(C["green"], bold=True)),
            (cut_text(st.notice, max(1, width - 2)), pal.style(C["green"])),
        ]
    if st.last_ok:
        return [
            ("= ", pal.style(C["accent"])),
            (cut_text(st.last_result, max(1, width - 2)), pal.style(C["green"], bold=True)),
        ]
    return []


def display_box(st: State, pal: Palette, width: int):
    memory = st.memory or 0.0
    status = ("GRAPH · " if st.mode == "graph" else "") + st.angle
    if st.memory is not None:
        status += f" · M {cut_text(fmt_number(memory), 12)}"
    title = "FUNCTION · f(x)" if st.mode == "graph" else "EXPRESSION"
    top = border_top(width, title, pal, C["accent"])
    status_seg = [
        (
            status,
            pal.style(C["amber"] if st.angle == "DEG" else C["accent"], bold=True),
        )
    ]
    inner = width - 6
    lines = [
        top,
        box_row(status_seg, width, pal, align="right", pad=3),
        box_row(expr_segments(st, pal, inner), width, pal),
        box_row(result_segments(st, pal, inner), width, pal, align="right"),
        box_row([], width, pal),
        border_bottom(width, pal),
    ]
    return lines


def history_box(st: State, pal: Palette, width: int, rows: int):
    top = border_top(width, "HISTORY", pal, C["violet"])
    lines = [top]
    content_w = width - 6
    entries = st.history[-rows:]
    if not entries:
        lines.append(box_row([(t("· 等待第一次计算 ·"), pal.style(C["dim"], italic=True))], width, pal, "center"))
        lines.extend(box_row([], width, pal) for _ in range(rows - 1))
    else:
        offset = len(st.history) - len(entries)
        for pos, (raw, result) in enumerate(entries):
            number = offset + pos + 1
            newest = pos == len(entries) - 1
            result_label = f"= {cut_text(result, max(6, content_w // 2))}"
            expr_room = max(4, content_w - 4 - 2 - text_width(result_label))
            expr_text = cut_text(pretty(raw), expr_room)
            segments = [
                (f"{number:>3} ", pal.style(C["gold"], dim=not newest)),
                (expr_text, pal.style(C["text"] if newest else C["muted"])),
                ("  ", ""),
                (
                    " " * max(0, expr_room - text_width(expr_text)),
                    "",
                ),
                (result_label, pal.style(C["green"], bold=newest, dim=not newest)),
            ]
            lines.append(box_row(segments, width, pal))
        filler = rows - len(entries)
        for index in range(filler):
            if index == filler - 1:
                label = tf("{n} 条记录", n=len(st.history))
                lines.append(box_row([(label, pal.style(C["muted"], dim=True))], width, pal, align="right", pad=3))
            else:
                lines.append(box_row([], width, pal))
    lines.append(border_bottom(width, pal))
    return lines


_TRIG_RE = re.compile(
    r"\b(?:sin|cos|tan|sec|csc|cot|asin|acos|atan|atan2)\b", re.IGNORECASE
)
BRAILLE_BITS = (
    (0x01, 0x02, 0x04, 0x40),
    (0x08, 0x10, 0x20, 0x80),
)


def plot_range(st: State):
    """Return the x range used by the graph, honouring a manual zoom."""
    if st.plot_custom_range:
        return st.plot_xmin, st.plot_xmax
    expr = st.buffer.strip() or st.plot_expr or ""
    if _TRIG_RE.search(expr):
        if st.angle == "DEG":
            return -360.0, 360.0
        return -2.0 * math.pi, 2.0 * math.pi
    return -10.0, 10.0


def _short_axis(value: float) -> str:
    return f"{value:.3g}".replace("-", "−")


def _graph_message(pal: Palette, width: int, rows: int, text: str):
    lines = [
        box_row(
            [
                ("⚠ ", pal.style(C["red"], bold=True)),
                (cut_text(text, max(1, width - 10)), pal.style(C["red"])),
            ],
            width,
            pal,
            "center",
            pad=1,
        )
    ]
    lines.extend(box_row([], width, pal, pad=1) for _ in range(max(0, rows - 1)))
    return lines


def graph_box(st: State, pal: Palette, width: int, rows: int):
    """Render the current f(x) as a braille curve inside a bordered panel."""
    rows = max(1, rows)
    top = border_top(width, "GRAPH · f(x)", pal, C["green"])
    bottom = border_bottom(width, pal)
    expr = st.buffer.strip() or st.plot_expr or "sin(x)"
    xmin, xmax = plot_range(st)

    try:
        tree = parse_expression(expr)
    except CalcError as exc:
        return [top] + _graph_message(pal, width, rows, str(exc)) + [bottom]

    pad = 1
    grid_w = max(4, width - 2 - pad * 2)
    meta_rows = 1 if rows >= 3 else 0
    plot_rows = max(1, rows - meta_rows)

    samples = max(2 * grid_w, 180)
    xs: list[float] = []
    ys: list[float | None] = []
    first_error = None
    for index in range(samples):
        x = xmin + (xmax - xmin) * index / (samples - 1)
        xs.append(x)
        try:
            y = eval_tree(tree, st, x=x)
        except CalcError as exc:
            if first_error is None:
                first_error = exc
            ys.append(None)
            continue
        if isinstance(y, int):
            try:
                y = float(y)
            except OverflowError:
                y = None
        if y is None or not math.isfinite(y):
            ys.append(None)
        else:
            ys.append(y)

    finite = [y for y in ys if y is not None]
    if not finite:
        message = str(first_error) if first_error else t("这个函数没有可绘制的数值")
        return [top] + _graph_message(pal, width, rows, message) + [bottom]

    ordered = sorted(finite)
    lo = ordered[int((len(ordered) - 1) * 0.02)]
    hi = ordered[int((len(ordered) - 1) * 0.98)]
    if lo == hi:
        span = max(1.0, abs(lo) * 0.1)
        lo -= span
        hi += span
    else:
        padding = (hi - lo) * 0.08
        lo -= padding
        hi += padding
    if not math.isfinite(lo) or not math.isfinite(hi) or hi <= lo:
        return [top] + _graph_message(pal, width, rows, t("数值范围过大")) + [bottom]

    plot_w = grid_w * 2
    plot_h = plot_rows * 4

    def to_dx(value: float) -> int:
        if xmax == xmin:
            return plot_w // 2
        dx = int(round((value - xmin) / (xmax - xmin) * (plot_w - 1)))
        return max(0, min(plot_w - 1, dx))

    def to_dy(value: float) -> int:
        if hi == lo:
            return plot_h // 2
        dy = int(round((hi - value) / (hi - lo) * (plot_h - 1)))
        return max(0, min(plot_h - 1, dy))

    axis = set()
    if xmin <= 0.0 <= xmax:
        axis_x = to_dx(0.0)
        for dy in range(plot_h):
            axis.add((axis_x, dy))
    if lo <= 0.0 <= hi:
        axis_y = to_dy(0.0)
        for dx in range(plot_w):
            axis.add((dx, axis_y))

    curve = set()
    previous = None
    for x, y in zip(xs, ys):
        if y is None:
            previous = None
            continue
        point = (to_dx(x), to_dy(y))
        if previous is None or abs(point[1] - previous[1]) > plot_h * 0.8:
            curve.add(point)
        else:
            curve.update(_bresenham(previous[0], previous[1], point[0], point[1]))
        previous = point

    def add_dot(cells, dot):
        dx, dy = dot
        key = (dx // 2, dy // 4)
        cells[key] = cells.get(key, 0) | BRAILLE_BITS[dx % 2][dy % 4]

    axis_cells = {}
    curve_cells = {}
    for dot in axis:
        add_dot(axis_cells, dot)
    for dot in curve:
        add_dot(curve_cells, dot)

    curve_style = pal.style(C["green"], bold=True)
    axis_style = pal.style(C["dim"])
    lines = [top]
    for cell_y in range(plot_rows):
        segments = []
        for cell_x in range(grid_w):
            curve_bits = curve_cells.get((cell_x, cell_y), 0)
            axis_bits = axis_cells.get((cell_x, cell_y), 0)
            bits = curve_bits | axis_bits
            if not bits:
                char, style = " ", ""
            else:
                char = chr(0x2800 + bits)
                style = curve_style if curve_bits else axis_style
            if segments and segments[-1][1] == style:
                segments[-1] = (segments[-1][0] + char, style)
            else:
                segments.append((char, style))
        lines.append(box_row(segments, width, pal, pad=pad))

    if meta_rows:
        meta = (
            f"x {_short_axis(xmin)} … {_short_axis(xmax)}"
            f"    y {_short_axis(lo)} … {_short_axis(hi)}"
        )
        lines.append(box_row([(meta, pal.style(C["muted"]))], width, pal, pad=pad))
    lines.append(bottom)
    return lines


def help_box(st: State, pal: Palette, width: int):
    top = border_top(width, t("帮助 · HELP"), pal, C["pink"])
    lines = [top]
    label = pal.style(C["violet"], bold=True)
    body = pal.style(C["text"])
    dim = pal.style(C["muted"])

    content = [
        [(t("表达式  "), label), ("2*(3+4)   sqrt(16)   sin(pi/2)   2^10   7%3", body)],
        [(t("常量    "), label), (t("pi · e · tau · phi · ans · m · x（绘图变量）"), body)],
        [(t("函数    "), label), ("sqrt cbrt root abs ln log log2 log10 exp sin cos tan", body)],
        [("        ", label), ("asin acos atan atan2 sec csc cot sinh cosh tanh", body)],
        [("        ", label), ("round floor ceil fact ncr npr gcd lcm hypot", body)],
        [("        ", label), ("mod clamp lerp gamma erf degrees radians", body)],
        [(t("按键    "), label), (t("↑↓ 历史  Tab 补全  F2 角度  F3 M+  F4 M取  F5 复制"), body)],
        [("        ", label), (t("F6 绘图  PgUp/PgDn 缩放  ^V 粘贴  Esc 清空"), body)],
        [(t("命令    "), label), (":deg :rad :clear :mc :m+ :m- :quit", body)],
        [("        ", label), (":plot :range :calc :unit :frac :sci", body)],
        [(t("提示    "), label), (t("绘图输入 f(x)，例如 sin(x) · x^2/4 · 1/x"), dim)],
    ]
    for segments in content:
        lines.append(box_row(segments, width, pal))
    lines.append(border_bottom(width, pal))
    return lines


def _build_hint_row(pal: Palette, items, width: int):
    segments, used = [], 0
    dim = pal.style(C["dim"])
    for index, (hotkey, label) in enumerate(items):
        chunk = []
        if segments:
            chunk.append((" · ", dim))
        chunk.append((hotkey, pal.style(C["accent"], bold=True)))
        chunk.append((" " + t(label), pal.style(C["muted"])))
        size = sum(text_width(text) for text, _ in chunk)
        if used + size > width:
            break
        segments.extend(chunk)
        used += size
    return segments


def _hint_group_width(group) -> int:
    total = 0
    for index, (hotkey, label) in enumerate(group):
        if index:
            total += 3
        total += text_width(hotkey) + 1 + text_width(label)
    return total


def hint_rows(
    pal: Palette,
    width: int,
    help_open: bool = False,
    one_line: bool = False,
    mode: str = "calc",
):
    if help_open:
        return [_build_hint_row(pal, [("F1", "关闭帮助"), ("^C", "退出")], width)]
    if mode == "graph":
        two = [
            [("Enter", "固定"), ("↑↓", "历史"), ("Tab", "补全"), ("PgUp/PgDn", "缩放"), ("F6", "计算")],
            [("F1", "帮助"), ("F2", "角度"), ("F5", "复制"), ("Esc", "清空"), ("^C", "退出")],
        ]
        three = [
            [("Enter", "固定"), ("Tab", "补全"), ("PgUp/PgDn", "缩放")],
            [("F6", "计算"), ("F1", "帮助"), ("F2", "角度"), ("F5", "复制")],
            [("↑↓", "历史"), ("Esc", "清空"), ("^C", "退出")],
        ]
        if not one_line and all(_hint_group_width(group) <= width for group in two):
            return [_build_hint_row(pal, group, width) for group in two]
        if not one_line and all(_hint_group_width(group) <= width for group in three):
            return [_build_hint_row(pal, group, width) for group in three]
        merged = [item for group in two for item in group]
        return [_build_hint_row(pal, merged, width)]
    two = [
        [("Enter", "计算"), ("↑↓", "历史"), ("Tab", "补全"), ("^V", "粘贴"), ("Esc", "清空")],
        [("F1", "帮助"), ("F2", "角度"), ("F3", "记忆+"), ("F4", "记忆取"), ("F5", "复制"), ("F6", "绘图"), ("^L", "清空"), ("^C", "退出")],
    ]
    if not one_line and all(_hint_group_width(group) <= width for group in two):
        return [_build_hint_row(pal, group, width) for group in two]
    three = [
        [("Enter", "计算"), ("↑↓", "历史"), ("Tab", "补全"), ("^V", "粘贴")],
        [("Esc", "清空"), ("F1", "帮助"), ("F2", "角度"), ("F5", "复制"), ("F6", "绘图")],
        [("F3", "记忆+"), ("F4", "记忆取"), ("^L", "清空"), ("^C", "退出")],
    ]
    if not one_line and all(_hint_group_width(group) <= width for group in three):
        return [_build_hint_row(pal, group, width) for group in three]
    merged = [item for group in two for item in group]
    return [_build_hint_row(pal, merged, width)]


def build_frame(st: State, pal: Palette, cols: int, rows: int, phase: float = 0.0):
    if st.moss:
        return build_moss_frame(st, pal, cols, rows, phase)
    if st.nasa_login:
        return nasa_gate_frame(st, pal, cols, rows, st.nasa_tick)
    if st.nasa:
        return build_nasa_frame(st, pal, cols, rows, phase)
    width = min(max(cols - 2, 36), 88)
    if (cols - width) % 2:
        width -= 1  # keep the frame exactly on the screen's centre line
    margin = " " * max(0, (cols - width) // 2)
    compact = width < BANNER_W + 2 or rows < 27 or st.help_open or (st.cursed and rows < 34)
    tight = rows < 22
    out = [""]

    if compact:
        title = t(CURSED_COMPACT_TITLE) if st.cursed else "✦  N E B U L A   ·   C A L C  ✦"
        left = " " * max(0, (width - text_width(title)) // 2)
        out.append(margin + left + gradient(cut_text(title, width), pal, phase))
        if not tight:
            tagline = "THE ALL-SEEING EYE" if st.cursed else f"v{VERSION} · precision terminal calculator"
            pad = max(0, (width - text_width(tagline)) // 2)
            out.append(margin + " " * pad + pal.style(C["muted"]) + cut_text(tagline, width) + pal.reset)
    else:
        banner = CURSED_BANNER if st.cursed else BANNER
        banner_w = CURSED_BANNER_W if st.cursed else BANNER_W
        subtitle = t(CURSED_SUBTITLE) if st.cursed else SUBTITLE
        for row, line in enumerate(banner):
            left = " " * max(0, (width - banner_w) // 2)
            out.append(margin + left + gradient(line.ljust(banner_w), pal, phase, row))
        pad = max(0, (width - text_width(subtitle)) // 2)
        out.append(margin + " " * pad + gradient(cut_text(subtitle, width), pal, phase + 0.18))

    out.append("")
    out.extend(margin + line for line in display_box(st, pal, width))
    out.append("")
    hint_lines = hint_rows(pal, width, st.help_open, one_line=tight, mode=st.mode)
    if st.help_open:
        out.extend(margin + line for line in help_box(st, pal, width))
    elif st.mode == "graph":
        available = rows - len(out) - (1 + len(hint_lines))
        content_rows = max(1, available - 2)
        out.extend(margin + line for line in graph_box(st, pal, width, content_rows))
    else:
        history_rows = 5 if not compact else (1 if rows < 18 else 3)
        out.extend(margin + line for line in history_box(st, pal, width, history_rows))
    out.append("")
    for hint in hint_lines:
        out.append(margin + seg_row(hint, width, "center", pal.reset))
    spare = rows - len(out)
    if spare > 2:
        out = [""] * (spare // 2 - 1) + out
    return out


# --------------------------------------------------------------------------
# interaction
# --------------------------------------------------------------------------


def visible_width(text: str) -> int:
    return text_width(ANSI_RE.sub("", text))


def clip_line(text: str, limit: int) -> str:
    """Cut a coloured line to ``limit`` cells without breaking escape codes."""
    if limit <= 0:
        return ""
    if visible_width(text) <= limit:
        return text
    out = []
    used = 0
    index = 0
    while index < len(text):
        match = ANSI_RE.match(text, index)
        if match:
            out.append(match.group(0))
            index = match.end()
            continue
        char = text[index]
        step = char_width(char)
        if used + step > limit:
            break
        out.append(char)
        used += step
        index += 1
    return "".join(out)


# Last frame actually written, so unchanged rows are never repainted. A slow
# renderer (a big-screen panel, an Android terminal, conhost) shows every
# full-screen rewrite as a flicker, and rewriting rows is what flickers most.
_SCREEN = {"size": (0, 0), "rows": []}


def reset_screen() -> None:
    """Forget the cached frame, e.g. after something else wrote to the screen."""
    _SCREEN["size"] = (0, 0)
    _SCREEN["rows"] = []


def _emit(rows: list[str], pal: Palette, first: bool = False) -> None:
    """Paint a frame without ever letting the terminal scroll or wrap.

    Two things keep embedded terminals stable:

    * every row is clipped to ``cols - 1`` cells and the last cell is erased
      with ``EL`` instead, so a terminal that wraps eagerly never pushes the
      screen up by a line;
    * only rows whose content changed are repainted, addressed with absolute
      cursor moves — no newlines, so line-ending quirks cannot shift the frame.
    """
    cols, height = screen_size()
    lines = list(rows)[:height]
    if len(lines) < height:
        lines.extend([""] * (height - len(lines)))
    limit = max(1, cols - 1)
    base = pal.background

    rendered = []
    for line in lines:
        line = clip_line(line, limit)
        pad = limit - visible_width(line)
        rendered.append(base + line + " " * pad + "\x1b[K" + pal.reset)

    fresh = first or _SCREEN["size"] != (cols, height)
    chunk = []
    if fresh:
        _SCREEN["size"] = (cols, height)
        _SCREEN["rows"] = [""] * height
        chunk.append("\x1b[H\x1b[2J")
    for index, text in enumerate(rendered):
        if _SCREEN["rows"][index] == text:
            continue
        _SCREEN["rows"][index] = text
        chunk.append(f"\x1b[{index + 1};1H" + text)
    if chunk:
        sys.stdout.write("".join(chunk))
        sys.stdout.flush()


def draw(st: State, pal: Palette, first: bool = False) -> None:
    cols, rows = term_size()
    if st.moss:
        st.moss_tick += 1
    elif st.nasa or st.nasa_login:
        st.nasa_tick += 1
    elif st.cursed:
        st.curse_tick += 1
    lines = build_frame(st, pal, cols, rows, st.shimmer)
    while len(lines) < rows:
        lines.append("")
    lines = lines[:rows]
    if st.moss or st.nasa or st.nasa_login:
        _emit(lines, pal, first)
        return
    if st.cursed:
        _emit(
            [_cursed_line(line, cols, st.curse_tick, pal, row) for row, line in enumerate(lines)],
            pal,
            first,
        )
        return
    _emit(lines, pal, first)


def splash(st: State, pal: Palette) -> None:
    if not pal.enabled:
        draw(st, pal, first=True)
        return
    frames = 14
    for i in range(frames):
        st.shimmer = 0.35 * (1.0 - i / frames)
        draw(st, pal, first=(i == 0))
        time.sleep(0.028)
    st.shimmer = 0.0
    draw(st, pal)


# --------------------------------------------------------------------------
# easter egg: the all-seeing eye
# --------------------------------------------------------------------------

CURSED_BG = (14, 2, 5)
HELL_BG = (46, 0, 6)
HELL_TITLE_RGB = (255, 202, 182)
HELL_BODY_RGB = (242, 58, 48)
HELL_DIM_RGB = (176, 18, 24)
RITUAL_TRIGGER = "+-*/"
HELL_POEM_TRIGGER = "666"
CURSED_SUBTITLE = "全 视 之 眼   ·   ALL-SEEING EYE"
CURSED_COMPACT_TITLE = "◉  全 视 之 眼  ·  ALL-SEEING EYE  ◉"


def _stroke_char(dx: float, dy: float) -> str:
    ax, ay = abs(dx), abs(dy)
    if ax >= max(1.0, ay) * 2.6:
        return "─"
    if ay >= max(1.0, ax) * 2.6:
        return "│"
    return "╱" if dx * dy < 0 else "╲"


def _bresenham(x0: int, y0: int, x1: int, y1: int):
    dx = abs(x1 - x0)
    sx = 1 if x0 < x1 else -1
    dy = -abs(y1 - y0)
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        yield x0, y0
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


ALL_SEEING_EYE_ART = r"""
                                             +++++####+++++
                                       +++++++   #++++#   +++++++
                                   +++++        +++##++#         ++++
                                ++++           #++#  #++#           ++++
                              +++             +++# ##+#++#             +++
                            +#++             #++#+#  # #++#             ++#+
                           +#   ++          #++# #    # #++#          ++   +#+
                          #+       +       +++# #      # #++#       ++      #+
                         #          ++    #++# #        # #++#    ++          #+
                        #          +     +++# #          # #++#     +          #+
                       #         ++     +++# #            #+#+++      +         #
                      ++       ++      #++# #              # #+++      ++       +#
                      #      ++       +++# #    ++++++++    # #++#       ++      #+
                     ++              +++# #   +#+      +#+   # #++#              ++
                     #+             +#+#+#   +++++  + ++ #+   #+#+++              #
                    +#    ++++     +++#+#    #  +++++++   #+   #+#++#     ++     +#+
                     #+      +    +++#+#+    #  +  ++    +# +   #+#++#    +      +#
                     ++      +   +++# #      +#+        +#+      #+#+++   +      +#
                      #      +  +#+# #      +  ++++++++++  +      # #++#  +      #+
                      #+       +#+# #     ++                 +     # #+++       +#
                       #      +#+# #    +                      +    # #++#      #
                       +#    +#+# #+                                +# #++#    #+
                        +#  +#+#++#++++++++++++++++++++++++++++++++++++ #+++  #+
                          ### +##++++#+++++++++++++++++++++++++++++++++### ###+
                           ##+ ++++++++++++++++++++++++++++++++++++++++++ +##
                             ++                                          +++
                              +#+            +  +                      +++
                                 +++                                ++++
                                   +++++                        +++++
                                       +++++++     ++    ++++++++
                                             ++++++++++++++
                                                    +
""".strip("\n").splitlines()


def _art_block(art: list[str]) -> list[str]:
    """Pad art rows to one width without disturbing the drawing's alignment."""
    width = max((len(line) for line in art), default=0)
    return [line.ljust(width) for line in art]

BAPHOMET_ART = r"""
.........                                   .
                       .=+#%%#++**=.     .....                     +*#%%%@@%##+-
                  .-+#@@@@@@@@@@@@@@@@=:.  ..                  =#@@@@@@@@@@@@@@@@*=.
                .::-.      .-#@@@@@@@@@@@+.                  =@@@@@@@@@@@*==-.:::-=+=:
               .                =@@@@@@@@@@+:              :@@%@@@@%@@*.-:--=+++-::..:-
                                  :#%%@@@@#@@=           .+@#@@#*@@@=.- =-:-:::--*##*--=.
                                     -*%*#@@@#=.      .  %@#@+*@@+:==.         .==*#%%*=*.
            .....                      +%%%%#+%*        **+**@*----:             :=+*%%*+-
              .:.                       +*++=*#%#@@*@@##**=+=+*#+-.        ...    .=*###*+=
            .::.                         ---+*#+#@@@@@@+--+-..--=:          ....   .-+%%%**.
           ..:.::            %            :=++#@@@@@@@@@#*=:-:.-=      .*%-  ....   -*%@%**-
           ..:.:..           %%         .  :@@@@@@@@@@@@@@@@=:=+      -@@-      .   -#@%%##-
            .::-:::          .@*       =++*+@@@@@@@@@@@@@@@@@@@@=    :**:           =#@@@%%:
           .:--====.          -#     .#*=+@@@@@@@@@@@@@@@@@@@@@@@@   ..-           :*%@@%%#
            --==+##:           =:     .==@@@@@@@@@@@@@@@@@@@@@@@%:     -.          *@@@@@@+
             -=+=%@#           :=       @@@@@@@##@@@@@@@@@@@@@@@:      :-         =@@@@@@%
             .==+*@@#           :      :-:*@@@@@@@@@#%@@@@@@@#:=-       =:       +@@@@@@@.
              .-=*#%@%:    .    .      =   -@@@@@@@*#@@@@@@*:  .:       .+:    :#@@@@@%#
                .==+*#@#=..            =-   .%*#%%@%*@@@@%*-:-.=.        :+++*#%%%%%#*=
                  :-===+=:             .@*. +@*.+#%@+@@@#===@@@@          .-++*++*++:
                     ...                .*=-==+:+@@@+@@@*-=::#%.             .....
                                          .:. +=#@@@#@@@@#=-=-=
                                           :-::=%@@@=@@@@#*+.
                                            --+###@* @@@@@@-
                                            - +*%=#* @*@@%%
                                            - .##.     @@#*
                                             + +*     .@@@:
                                             =#.*-     @@@
                                              %=.#    -%@=
                                              .*+*@  %@@@
""".strip("\n").splitlines()


HELL_POEM_LAYERS = [
    (
        "第一层 · 门",
        [
            "我走过那道门时，门上没有字。",
            "只有一道裂缝，从顶端一直裂到脚底——",
            "像谁把光，硬生生劈成了两半。",
            "守门的天使背对着我们，",
            "他的翅膀，已经学会了下垂。",
        ],
    ),
    (
        "第二层 · 回声",
        [
            "这里的一切都在重复：",
            "脚步重复脚步，",
            "忏悔重复忏悔，",
            "连火焰 burning 的姿势，都一模一样。",
            "我听见有人喊我的名字——",
            "回头，只看见自己的声音",
            "在墙壁上，一层一层地褪色。",
        ],
    ),
    (
        "第三层 · 秤",
        [
            "他们把灵魂放上秤盘。",
            "一边是罪，一边是砝码。",
            "奇怪的是，砝码那边总是更重——",
            "原来地狱从不审判，",
            "它只是称量，然后",
            "把你交给那一侧更沉的东西。",
        ],
    ),
    (
        "第四层 · 河",
        [
            "这条河不流动。",
            "它只是把倒影泡烂，再吐出来。",
            "我看见一张脸在水面张开嘴，",
            "那张脸很熟悉——",
            "是我每天早上，在镜子里",
            "练习微笑的那一张。",
        ],
    ),
    (
        "第五层 · 火",
        [
            "这里的火不烧皮肤，烧名字。",
            "每烧掉一个字，你就轻一点。",
            "等最后一个字烧完，",
            "你就成了任何人，",
            "也成了 nobody——",
            "自由，却再没人能叫住你。",
        ],
    ),
    (
        "第六层 · 锁",
        [
            "我见过最深的锁，",
            '不是铁，是一句"我愿意"。',
            "有人把它说出口，",
            "然后在这一层，用一千年的时间",
            "反复听见自己的回声，",
            "锁着，从里面。",
        ],
    ),
    (
        "第七层 · 井",
        [
            "井底没有水。",
            "井底是另一口井。",
            "我往下看，看见自己也在往下看——",
            "一层，又一层，",
            "每一层都有一个我，",
            "都在往下看。",
            "我们彼此对望，",
            "谁也够不到谁。",
        ],
    ),
    (
        "第八层 · 冰",
        [
            "最冷的地方，在最深处。",
            "这里没有火，只有冰——",
            "冰里冻着那些",
            "从来没有做过坏事，也从来没有做过好事的人。",
            "他们的眼睛睁着，",
            "不是因为痛苦，",
            "是因为——",
            "他们至此也不明白，自己为什么在这里。",
        ],
    ),
    (
        "第九层 · 光",
        [
            "然后我看见了光。",
            "不是出口的光，",
            "是那种——",
            "你在地狱待久了，",
            "眼睛终于习惯了黑暗，",
            "于是黑暗本身，开始发光。",
            "",
            "我站在那里，",
            "终于明白了那道门上",
            "为什么没有字：",
            "",
            "因为地狱从不在别处。",
            "它只是你，",
            "终于敢直视的",
            "你自己。",
        ],
    ),
]


HELL_POEM_LAYERS_EN = [
    (
        "I · THE GATE",
        [
            "I passed through that gate, and there was no writing on it.",
            "Only a crack, running from the top all the way to my feet —",
            "as if someone had split the light in two.",
            "The angel at the gate had turned his back on us,",
            "and his wings had already learned to droop.",
        ],
    ),
    (
        "II · ECHO",
        [
            "Everything here repeats:",
            "footsteps repeat footsteps,",
            "confession repeats confession,",
            "even the flames burn in exactly the same posture.",
            "I heard someone call my name —",
            "I turned, and saw only my own voice",
            "fading on the wall, layer after layer.",
        ],
    ),
    (
        "III · THE SCALE",
        [
            "They set souls on the pan.",
            "Sin on one side, weights on the other.",
            "Strangely, the weights always came out heavier —",
            "hell never judges;",
            "it only weighs, and then",
            "hands you to whichever side is heavier.",
        ],
    ),
    (
        "IV · THE RIVER",
        [
            "This river does not flow.",
            "It only soaks the reflections soft, then spits them out.",
            "I saw a face open its mouth on the water —",
            "a familiar face:",
            "the one I practise smiling with",
            "in the mirror, every morning.",
        ],
    ),
    (
        "V · FIRE",
        [
            "The fire here does not burn skin. It burns names.",
            "With every character burned you get a little lighter.",
            "When the last one is gone",
            "you become anyone,",
            "and nobody —",
            "free, and no one can call you back.",
        ],
    ),
    (
        "VI · THE LOCK",
        [
            "The deepest lock I have seen",
            "is not iron. It is the sentence \"I do\".",
            "Someone said it out loud,",
            "and then spent a thousand years on this floor",
            "hearing their own echo,",
            "locked, from the inside.",
        ],
    ),
    (
        "VII · THE WELL",
        [
            "There is no water at the bottom of this well.",
            "The bottom of this well is another well.",
            "I look down, and see myself looking down —",
            "layer after layer,",
            "and in every layer there is a me,",
            "all of them looking down.",
            "We look at each other,",
            "and none of us can reach.",
        ],
    ),
    (
        "VIII · ICE",
        [
            "The coldest place is the deepest.",
            "No fire here, only ice —",
            "and frozen inside it,",
            "the ones who never did evil, and never did good.",
            "Their eyes are open,",
            "not from pain,",
            "but because —",
            "even now they do not understand why they are here.",
        ],
    ),
    (
        "IX · LIGHT",
        [
            "Then I saw the light.",
            "Not the light of an exit,",
            "but the kind —",
            "that comes when you have stayed in hell so long",
            "your eyes finally get used to the dark,",
            "so the dark itself begins to glow.",
            "",
            "I stood there,",
            "and finally understood",
            "why that gate had no writing on it:",
            "",
            "because hell is never anywhere else.",
            "It is only you,",
            "finally willing to look at",
            "yourself.",
        ],
    ),
]


_ART_DENSITY = {
    " ": 0.0,
    ".": 1.0,
    ":": 2.0,
    "-": 2.0,
    "=": 3.0,
    "+": 4.0,
    "*": 4.5,
    "#": 6.0,
    "%": 7.0,
    "@": 8.0,
    "?": 3.5,
}
_ART_RAMP = " .:-=+*#%@"


def _scale_art(art: list[str], max_w: int, max_h: int) -> list[str]:
    """Proportionally shrink dense ASCII art while preserving its silhouette."""
    src_w = max((len(line) for line in art), default=0)
    src_h = len(art)
    if src_w == 0 or src_h == 0:
        return []
    if src_w <= max_w and src_h <= max_h:
        return list(art)

    factor = min(max_w / src_w, max_h / src_h)
    dst_w = max(1, int(src_w * factor))
    dst_h = max(1, int(src_h * factor))
    padded = [line.ljust(src_w) for line in art]
    ramp_max = len(_ART_RAMP) - 1
    out = []
    for dy in range(dst_h):
        y0 = dy * src_h // dst_h
        y1 = max(y0 + 1, (dy + 1) * src_h // dst_h)
        chars = []
        for dx in range(dst_w):
            x0 = dx * src_w // dst_w
            x1 = max(x0 + 1, (dx + 1) * src_w // dst_w)
            values = []
            for y in range(y0, min(src_h, y1)):
                row = padded[y]
                for x in range(x0, min(src_w, x1)):
                    values.append(_ART_DENSITY.get(row[x], 0.0))
            if not values:
                chars.append(" ")
                continue
            avg = sum(values) / len(values)
            peak = max(values)
            density = avg * 0.62 + peak * 0.38
            level = max(0, min(ramp_max, int(round(density / 8.0 * ramp_max))))
            chars.append(_ART_RAMP[level])
        out.append("".join(chars).rstrip())
    return out


# The full eye takes over the whole screen; the cursed frame gets a compact copy.
CURSED_BANNER = _art_block(_scale_art(ALL_SEEING_EYE_ART, 38, 14))
CURSED_BANNER_W = max((len(line) for line in CURSED_BANNER), default=0)


class Sigil:
    """A character canvas whose strokes can be revealed by stage and progress."""

    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        self.cells: dict[tuple[int, int], tuple[str, int, float]] = {}
        self.stage = 1
        self.rng = random.Random(0xC0FFEE)

    def put(self, x, y, ch: str, order: float = 0.0) -> None:
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h and ch != " ":
            self.cells[(x, y)] = (ch, self.stage, max(0.0, min(1.0, order)))

    def ring(
        self,
        cx,
        cy,
        rx,
        ry,
        ch: str,
        runes: str = "",
        order0: float = 0.0,
        order1: float = 1.0,
    ) -> None:
        n = max(100, int((abs(rx) + abs(ry)) * 16))
        for i in range(n):
            angle = -math.pi / 2 + 2 * math.pi * i / n
            order = order0 + (order1 - order0) * i / n
            self.put(cx + rx * math.cos(angle), cy + ry * math.sin(angle), ch, order)
        if runes:
            for index, rune in enumerate(runes):
                angle = -math.pi / 2 + 2 * math.pi * index / len(runes)
                order = order0 + (order1 - order0) * index / len(runes)
                self.put(cx + rx * math.cos(angle), cy + ry * math.sin(angle), rune, order)

    def polyline(self, points, order0: float = 0.0, order1: float = 1.0) -> None:
        segments = []
        total = 0.0
        for index in range(len(points) - 1):
            x0, y0 = points[index]
            x1, y1 = points[index + 1]
            length = math.hypot(x1 - x0, y1 - y0)
            segments.append((x0, y0, x1, y1, length))
            total += length
        if total <= 0:
            return
        travelled = 0.0
        for x0, y0, x1, y1, length in segments:
            ch = _stroke_char(x1 - x0, y1 - y0)
            pixels = list(_bresenham(int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))))
            last = max(1, len(pixels) - 1)
            for index, (x, y) in enumerate(pixels):
                frac = (travelled + length * index / last) / total
                self.put(x, y, ch, order0 + (order1 - order0) * frac)
            travelled += length

    def stamp(self, x0, y0, art: list[str], jitter: float = 0.0) -> None:
        for row, line in enumerate(art):
            for column, ch in enumerate(line):
                if ch != " ":
                    order = (row + 1) / (len(art) + 1)
                    if jitter:
                        order += self.rng.uniform(-jitter, jitter)
                    self.put(x0 + column, y0 + row, ch, order)

    def visible_cells(self, stage: int, progress: float) -> dict[tuple[int, int], tuple[str, int]]:
        shown = {}
        for (x, y), (ch, cell_stage, order) in self.cells.items():
            if cell_stage < stage or (cell_stage == stage and order <= progress):
                shown[(x, y)] = (ch, cell_stage)
        return shown

    def visible(self, stage: int, progress: float) -> dict[tuple[int, int], str]:
        return {coords: ch for coords, (ch, _) in self.visible_cells(stage, progress).items()}


def _sigil_geometry(cols: int, rows: int):
    w = min(88, max(34, cols - 4))
    h = min(36, max(14, rows))
    cx, cy = w // 2, h // 2
    ry = max(4, min(16, h // 2 - 1))
    rx = max(8, min(w // 2 - 2, int(ry * 2.2)))
    return w, h, cx, cy, rx, ry


def _polygon_points(cx, cy, rx, ry, count: int, step: int = 1, start: float = -math.pi / 2):
    points = []
    for index in range(count):
        angle = start + 2 * math.pi * ((index * step) % count) / count
        points.append((cx + rx * math.cos(angle), cy + ry * math.sin(angle)))
    return points


def _spokes(sig: Sigil, cx, cy, r0x, r0y, r1x, r1y, count: int, order0: float, order1: float) -> None:
    for index in range(count):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        sig.polyline(
            [
                (cx + r0x * math.cos(angle), cy + r0y * math.sin(angle)),
                (cx + r1x * math.cos(angle), cy + r1y * math.sin(angle)),
            ],
            order0,
            order1,
        )


def _build_circle(cols: int, rows: int, kind: int) -> Sigil:
    """One complete, self-contained magic circle; the next one replaces it."""
    w, h, cx, cy, rx, ry = _sigil_geometry(cols, rows)
    sig = Sigil(w, h)
    sig.stage = 1

    if kind == 1:
        # solar circle: double ring, radial rays and an upward triangle
        sig.ring(cx, cy, rx, ry, "·", "✦+✧×△▽◇○✦+✧×", 0.0, 0.55)
        sig.ring(cx, cy, int(rx * 0.78), int(ry * 0.78), "∙", "△▽◇○✦+✧×", 0.18, 0.72)
        _spokes(sig, cx, cy, int(rx * 0.61), int(ry * 0.61), int(rx * 0.77), int(ry * 0.77), 12, 0.22, 0.95)
        tri = _polygon_points(cx, cy, int(rx * 0.42), int(ry * 0.42), 3)
        sig.polyline(tri + [tri[0]], 0.45, 1.0)
        sig.ring(cx, cy, max(2, int(rx * 0.10)), max(1, int(ry * 0.10)), "○", "", 0.75, 1.0)
    elif kind == 2:
        # lunar circle: dense tick ring, a second ring and a pentagram
        sig.ring(cx, cy, rx, ry, "·", "✧×✦+✧×✦+✦×", 0.0, 0.50)
        sig.ring(cx, cy, int(rx * 0.84), int(ry * 0.84), "∙", "", 0.12, 0.65)
        _spokes(sig, cx, cy, int(rx * 0.87), int(ry * 0.87), rx, ry, 16, 0.20, 0.90)
        pent = _polygon_points(cx, cy, int(rx * 0.44), int(ry * 0.44), 5, 2)
        sig.polyline(pent + [pent[0]], 0.35, 1.0)
        sig.ring(cx, cy, max(2, int(rx * 0.12)), max(1, int(ry * 0.12)), "·", "", 0.70, 1.0)
    else:
        # void circle: three rings, a ray band and a seven-pointed star
        sig.ring(cx, cy, rx, ry, "·", "△▽◇○✦+✧×△▽◇○", 0.0, 0.45)
        sig.ring(cx, cy, int(rx * 0.88), int(ry * 0.88), "·", "", 0.10, 0.55)
        sig.ring(cx, cy, int(rx * 0.62), int(ry * 0.62), "∙", "", 0.18, 0.65)
        _spokes(sig, cx, cy, int(rx * 0.65), int(ry * 0.65), int(rx * 0.86), int(ry * 0.86), 16, 0.22, 0.90)
        hept = _polygon_points(cx, cy, int(rx * 0.40), int(ry * 0.40), 7, 3)
        sig.polyline(hept + [hept[0]], 0.45, 1.0)
        for index in range(4):
            angle = -math.pi / 2 + math.pi * index / 2
            sig.put(cx + rx * 0.51 * math.cos(angle), cy + ry * 0.51 * math.sin(angle), "✦", 0.60 + index * 0.05)

    return sig


def _build_final_sigil(cols: int, rows: int) -> Sigil:
    w, h, cx, cy, rx, ry = _sigil_geometry(cols, rows)
    sig = Sigil(w, h)
    sig.stage = 1
    sig.ring(cx, cy, rx, ry, "·", "✦+✧×✦+✧×", 0.0, 0.35)

    hx, hy = max(8, int(rx * 0.82)), max(5, int(ry * 0.82))
    points = _polygon_points(cx, cy, hx, hy, 6)
    sig.polyline([points[0], points[2], points[4], points[0]], 0.10, 0.55)
    sig.polyline([points[1], points[3], points[5], points[1]], 0.55, 1.0)

    sig.stage = 2
    goat = _scale_art(BAPHOMET_ART, max(12, min(w - 8, 64)), max(8, min(h - 4, 22)))
    goat_w = max((len(line) for line in goat), default=0)
    sig.stamp(cx - goat_w // 2, cy - len(goat) // 2, goat, jitter=0.08)
    return sig


def _sigil_rgb(stage: int, x: int, y: int, tick: int, ch: str) -> tuple[int, int, int]:
    seed = (tick * 1103515245 + stage * 7919 + x * 131 + y * 17 + ord(ch) * 40503) & 0xFFFFFFFF
    roll = (seed >> 15) % 100
    base = [
        (95, 6, 12),
        (130, 10, 18),
        (170, 16, 24),
        (225, 24, 32),
        (255, 82, 58),
    ][max(1, min(5, stage)) - 1]
    if roll < 7:
        factor = 1.35
    elif roll < 20:
        factor = 1.18
    elif roll < 75:
        factor = 0.92
    elif roll < 94:
        factor = 0.60
    else:
        factor = 0.38
    if stage == 5 and ch in "◉▼":
        return (255, 152, 112)
    return (
        min(255, int(base[0] * factor)),
        min(255, int(base[1] * factor)),
        min(255, int(base[2] * factor)),
    )


def render_sigil(
    sigil: Sigil,
    stage: int,
    progress: float,
    caption: str,
    pal: Palette,
    cols: int,
    rows: int,
    tick: int,
) -> list[str]:
    shown = sigil.visible_cells(stage, progress)
    left = max(0, (cols - sigil.w) // 2)
    top = max(0, (rows - sigil.h) // 2 - 1)
    screen = [""] * rows
    for y in range(sigil.h):
        last = -1
        for x in range(sigil.w):
            if (x, y) in shown:
                last = x
        if last < 0:
            continue
        parts = []
        for x in range(last + 1):
            cell = shown.get((x, y))
            if cell is None:
                parts.append(" ")
                continue
            ch, cell_stage = cell
            if pal.enabled:
                rgb = _sigil_rgb(cell_stage, x, y, tick, ch)
                parts.append(pal.fg(rgb) + ch)
            else:
                parts.append(ch)
        line = "".join(parts)
        if pal.enabled:
            line += pal.reset
        screen[top + y] = " " * left + line

    cap_y = min(rows - 1, top + sigil.h + 1)
    if caption and cap_y >= 0:
        caption = cut_text(caption, max(1, cols - 2))
        pad = max(0, (cols - text_width(caption)) // 2)
        if pal.enabled:
            cap = pal.style((155, 20, 28), dim=True) + caption + pal.reset
        else:
            cap = caption
        screen[cap_y] = " " * pad + cap
    return screen


def present(lines: list[str], pal: Palette, first: bool = False) -> None:
    rows = term_size()[1]
    lines = list(lines)
    while len(lines) < rows:
        lines.append("")
    _emit(lines, pal, first)


def _pulse(reader, seconds: float) -> bool:
    """Sleep, but return True if the user presses a key to skip the ritual."""
    deadline = time.monotonic() + seconds
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        if reader is None:
            time.sleep(min(0.02, remaining))
        else:
            key = reader.poll(min(0.02, remaining))
            if key == "ctrl+c":
                raise SystemExit
            if key is not None:
                return True


def _wrap_poem_line(text: str, width: int) -> list[str]:
    if not text:
        return [""]
    width = max(1, width)
    lines = []
    current = []
    used = 0
    for ch in text:
        step = char_width(ch)
        if current and used + step > width:
            lines.append("".join(current))
            current = [ch]
            used = step
        else:
            current.append(ch)
            used += step
    if current or not lines:
        lines.append("".join(current))
    return lines


def _poem_layer_frame(
    title: str,
    body: list[str],
    reveal: int,
    cols: int,
    rows: int,
    pal: Palette,
) -> list[str]:
    max_w = max(12, min(cols - 8, 64))
    wrapped = []
    for line in body:
        if line:
            wrapped.extend(_wrap_poem_line(line, max_w))
        else:
            wrapped.append("")

    content = [("title", title), ("body", "")]
    for index, line in enumerate(wrapped):
        content.append(("body", line if index < reveal else ""))

    top = max(1, (rows - len(content)) // 2)
    if top + len(content) > rows:
        top = max(0, rows - len(content))
    screen = [""] * rows
    for index, (kind, line) in enumerate(content):
        y = top + index
        if not (0 <= y < rows) or not line:
            continue
        if kind == "title":
            styled = pal.style(HELL_TITLE_RGB, bold=True) + line + pal.reset
        else:
            styled = pal.style(HELL_BODY_RGB) + line + pal.reset
        left = max(0, (cols - text_width(line)) // 2)
        screen[y] = " " * left + styled

    if rows >= 22:
        hint = t("任意键跳过")
        hint_row = rows - 1
        if hint_row >= top + len(content):
            left = max(0, (cols - text_width(hint)) // 2)
            screen[hint_row] = " " * left + pal.style(HELL_DIM_RGB, dim=True) + hint + pal.reset
    return screen


def _poem_art_screen(cols: int, rows: int, pal: Palette) -> list[str]:
    art = _art_block(_scale_art(BAPHOMET_ART, max(1, cols - 4), max(1, rows - 2)))
    screen = [""] * rows
    if not art:
        return screen
    art_w = max(len(line) for line in art)
    left = max(0, (cols - art_w) // 2)
    top = max(0, (rows - len(art)) // 2)
    for index, line in enumerate(art):
        if not line.strip():
            continue
        y = top + index
        if y >= rows:
            break
        rgb = (255, max(26, 76 - index * 2), max(18, 58 - index * 2))
        screen[y] = " " * left + pal.style(rgb) + line.rstrip() + pal.reset

    hint = t("按任意键返回")
    hint_row = rows - 1
    if hint_row >= top + len(art):
        left = max(0, (cols - text_width(hint)) // 2)
        screen[hint_row] = " " * left + pal.style(HELL_DIM_RGB, dim=True) + hint + pal.reset
    return screen


def hell_poem(st: State, pal: Palette, reader=None) -> None:
    """Slowly play the nine layers of the infernal poem, then reveal the goat."""
    cols, rows = term_size()
    previous_backdrop = pal.backdrop
    pal.backdrop = HELL_BG
    first = True
    skipped = False
    try:
        sys.stdout.write("\x1b]0;HELL POEM - THE INFERNO\x07")
        sys.stdout.flush()
        for title, body in (HELL_POEM_LAYERS_EN if LANG == "en" else HELL_POEM_LAYERS):
            max_w = max(12, min(cols - 8, 64))
            wrapped = []
            for line in body:
                if line:
                    wrapped.extend(_wrap_poem_line(line, max_w))
                else:
                    wrapped.append("")
            total = len(wrapped)
            for reveal in range(total + 1):
                present(
                    _poem_layer_frame(title, body, reveal, cols, rows, pal),
                    pal,
                    first=first,
                )
                first = False
                delay = 0.55 if reveal < total else 1.25
                if _pulse(reader, delay):
                    skipped = True
                    break
            if skipped:
                break

        present(_poem_art_screen(cols, rows, pal), pal, first=first)
        if reader is not None:
            key = reader.poll(None)
            if key == "ctrl+c":
                raise SystemExit
    finally:
        pal.backdrop = previous_backdrop
        sys.stdout.write("\x1b]0;THE ALL-SEEING EYE\x07")
        sys.stdout.flush()


def ritual(st: State, pal: Palette, reader=None) -> None:
    cols, rows = term_size()
    pal.backdrop = CURSED_BG
    tick = 0
    first = True
    skipped = False

    def play(sigil: Sigil, stage: int, seconds: float) -> bool:
        nonlocal tick, first
        frames = max(12, int(seconds * 30))
        for frame in range(frames + 1):
            lines = render_sigil(sigil, stage, frame / frames, "", pal, cols, rows, tick)
            present(lines, pal, first=first)
            first = False
            tick += 1
            if _pulse(reader, seconds / frames):
                return True
        return False

    # Three different circles, each drawn alone and then replaced by the next.
    for kind in (1, 2, 3):
        if play(_build_circle(cols, rows, kind), 1, 0.78):
            skipped = True
            break
        if _pulse(reader, 0.14):
            skipped = True
            break

    if not skipped:
        final = _build_final_sigil(cols, rows)
        if play(final, 1, 0.70):
            skipped = True
        elif play(final, 2, 1.15):
            skipped = True
        else:
            # The completed seal dissolves into a larger eye over red static.
            eye = _eye_screen(cols, rows)
            for _ in range(30):
                present_glitch(eye, pal, tick)
                tick += 1
                if _pulse(reader, 0.05):
                    break

    st.cursed = True
    st.curse_tick = 0
    sys.stdout.write("\x1b]0;THE ALL-SEEING EYE\x07")
    sys.stdout.flush()


# --------------------------------------------------------------------------
# easter egg: GOD → a rotating 3D golden cross
# --------------------------------------------------------------------------

GOLD_TRIGGER = "god"
GOLD_BG = (8, 5, 2)
GOLD_RAMP = " .·:-=+*#%@"
GOLD_STOPS = ((44, 25, 6), (128, 86, 14), (226, 172, 44), (255, 226, 130), (255, 250, 214))
_GOLD_CLOUD = None


def _gold_rgb(level: float):
    level = max(0.0, min(1.0, level))
    pos = level * (len(GOLD_STOPS) - 1)
    idx = int(pos)
    if idx >= len(GOLD_STOPS) - 1:
        return GOLD_STOPS[-1]
    low, high = GOLD_STOPS[idx], GOLD_STOPS[idx + 1]
    frac = pos - idx
    return tuple(round(low[i] + (high[i] - low[i]) * frac) for i in range(3))


def _steps(low: float, high: float, step: float) -> list[float]:
    count = max(1, int(round(abs(high - low) / step)))
    return [low + (high - low) * i / count for i in range(count + 1)]


def _cross_cloud():
    """Surface points (x, y, z, nx, ny, nz) of two prisms forming a Latin cross."""
    global _GOLD_CLOUD
    if _GOLD_CLOUD is not None:
        return _GOLD_CLOUD
    step = 0.05
    prisms = (
        (-0.34, 0.34, -1.42, 1.42, -0.30, 0.30),   # upright
        (-1.06, 1.06, 0.30, 0.96, -0.30, 0.30),    # crossbar
    )
    points = []
    for x0, x1, y0, y1, z0, z1 in prisms:
        # A terminal cell is about twice as tall as it is wide, so horizontal
        # samples need to be denser to keep the projected surface gap-free.
        xs = _steps(x0, x1, step * 0.55)
        ys = _steps(y0, y1, step)
        zs = _steps(z0, z1, step)
        for sign, plane in ((-1.0, x0), (1.0, x1)):
            for y in ys:
                for z in zs:
                    points.append((plane, y, z, sign, 0.0, 0.0))
        for sign, plane in ((-1.0, y0), (1.0, y1)):
            for x in xs:
                for z in zs:
                    points.append((x, plane, z, 0.0, sign, 0.0))
        for sign, plane in ((-1.0, z0), (1.0, z1)):
            for x in xs:
                for y in ys:
                    points.append((x, y, plane, 0.0, 0.0, sign))
    _GOLD_CLOUD = tuple(points)
    return _GOLD_CLOUD


def _overlay_line(lines: list[str], row: int, text: str, style: str, cols: int, pal: Palette) -> None:
    if not text or not (0 <= row < len(lines)):
        return
    inner = max(0, cols - text_width(text))
    pad_left = inner // 2
    lines[row] = " " * pad_left + style + text + pal.reset + " " * (inner - pad_left)


def _cross_frame(
    yaw: float,
    pitch: float,
    cols: int,
    rows: int,
    tick: int,
    pal: Palette,
    title: str = "",
    hint: str = "",
    gain: float = 1.0,
) -> list[str]:
    cols = max(20, cols)
    rows = max(12, rows)
    total = cols * rows
    zbuf = [-1e9] * total
    bsum = [0.0] * total
    bcnt = [0] * total
    znorm = [0.0] * total
    unit = min(rows * 0.245, cols * 0.112)
    centre_x = (cols - 1) * 0.5
    centre_y = (rows - 1) * 0.5 - rows * 0.015
    cam = 5.4
    cos_y, sin_y = math.cos(yaw), math.sin(yaw)
    cos_p, sin_p = math.cos(pitch), math.sin(pitch)
    lx, ly, lz = -0.20, 0.58, 0.79
    norm = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / norm, ly / norm, lz / norm
    fx, fy, fz = 0.62, -0.18, 0.76
    fnorm = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx, fy, fz = fx / fnorm, fy / fnorm, fz / fnorm
    hx, hy, hz = lx, ly, lz + 1.0
    hnorm = math.sqrt(hx * hx + hy * hy + hz * hz)
    hx, hy, hz = hx / hnorm, hy / hnorm, hz / hnorm

    for x, y, z, nx, ny, nz in _cross_cloud():
        rx = x * cos_y + z * sin_y
        rz = z * cos_y - x * sin_y
        py = y * cos_p - rz * sin_p
        pz = y * sin_p + rz * cos_p
        nrx = nx * cos_y + nz * sin_y
        nrz = nz * cos_y - nx * sin_y
        nry = ny * cos_p - nrz * sin_p
        npz = ny * sin_p + nrz * cos_p
        # Skip faces that are seen edge-on or from behind: they would collapse
        # into a one-cell-wide spike hanging off the silhouette.
        if npz < 0.12:
            continue

        perspective = cam / (cam - pz)
        sx = int(round(centre_x + rx * unit * 2.0 * perspective))
        sy = int(round(centre_y - py * unit * perspective))
        if sx < 0 or sx >= cols or sy < 0 or sy >= rows:
            continue
        index = sy * cols + sx
        depth = zbuf[index]
        # Bias towards the surface that faces the camera, so a coplanar side
        # face can never win the tie against the front face it hides behind.
        depth_key = pz + 0.06 * npz
        if depth_key < depth - 0.04:
            continue
        headlight = max(0.0, npz)
        lambert = max(0.0, nrx * lx + nry * ly + npz * lz)
        fill = max(0.0, nrx * fx + nry * fy + npz * fz) * 0.34
        spec = max(0.0, nrx * hx + nry * hy + npz * hz) ** 90 * 0.40
        rim = (1.0 - abs(npz)) ** 6 * 0.12
        fade = 0.80 + 0.20 * ((pz + 1.5) / 3.0)
        value = min(
            1.0,
            (0.13 + 0.73 * headlight + 0.26 * lambert * (1.0 - 0.7 * headlight) + 0.08 * fill + spec + rim)
            * fade
            * gain,
        )
        if depth_key > depth + 0.04:
            zbuf[index] = depth_key
            bsum[index] = value
            bcnt[index] = 1
            znorm[index] = npz
        elif abs(npz - znorm[index]) < 0.15:
            # Average coplanar samples so a flat surface reads as one tone
            # instead of a speckled mess. A different facing means a different
            # surface at the same depth, which must not bleed through.
            bsum[index] += value
            bcnt[index] += 1
            if depth_key > depth:
                zbuf[index] = depth_key

    bright = [bsum[i] / bcnt[i] if bcnt[i] else 0.0 for i in range(total)]

    # Chamfer the rim: cells on the silhouette get a darker outline, which
    # reads as a bevelled metal edge instead of a hard pixel boundary.
    shaded = list(bright)
    for sy in range(rows):
        base = sy * cols
        for sx in range(cols):
            index = base + sx
            if bright[index] <= 0.0:
                continue
            if (
                sx == 0
                or sx == cols - 1
                or sy == 0
                or sy == rows - 1
                or bright[index - 1] <= 0.0
                or bright[index + 1] <= 0.0
                or bright[index - cols] <= 0.0
                or bright[index + cols] <= 0.0
            ):
                shaded[index] = bright[index] * 0.64

    halo = [0.0] * total
    for sy in range(rows):
        base = sy * cols
        for sx in range(cols):
            value = bright[base + sx]
            if value <= 0.0:
                continue
            for dy in (-1, 0, 1):
                ty = sy + dy
                if ty < 0 or ty >= rows:
                    continue
                for dx in (-1, 0, 1):
                    tx = sx + dx
                    if tx < 0 or tx >= cols or (dx == 0 and dy == 0):
                        continue
                    halo[ty * cols + tx] += value * (0.15 if dx == 0 or dy == 0 else 0.05)

    styles = {}
    ramp_last = len(GOLD_RAMP) - 1
    lines = []
    for sy in range(rows):
        parts = []
        current_style = None
        base = sy * cols
        for sx in range(cols):
            index = base + sx
            value = shaded[index]
            if value > 0.02:
                level = round(value * 26) / 26
                char = GOLD_RAMP[min(ramp_last, 1 + int(level * ramp_last))]
                alpha = level
            else:
                glow = halo[index]
                if glow < 0.10:
                    parts.append(" ")
                    current_style = None
                    continue
                char = "·" if glow < 0.30 else (":" if glow < 0.55 else "*")
                alpha = round(min(0.40, glow * 0.52) * 26) / 26
            style = styles.get(alpha)
            if style is None:
                style = pal.style(_gold_rgb(alpha))
                styles[alpha] = style
            if style != current_style:
                parts.append(style)
                current_style = style
            parts.append(char)
        lines.append("".join(parts) + pal.reset)

    _overlay_line(lines, max(0, int(rows * 0.06)), title, pal.style((255, 214, 116), bold=True), cols, pal)
    _overlay_line(lines, rows - 2, hint, pal.style((196, 152, 74), dim=True), cols, pal)
    return lines


def holy_cross(st: State, pal: Palette, reader=None) -> None:
    cols, rows = term_size()
    previous_backdrop = pal.backdrop
    pal.backdrop = GOLD_BG
    started = time.monotonic()
    sys.stdout.write("\x1b]0;KINGDOM COME\x07")
    sys.stdout.flush()

    title = t("✝  天 国 之 门   ·   KINGDOM COME  ✝")
    hint = t("按任意键返回")

    frames = 128
    final_yaw = 0.34
    first = True
    for frame in range(frames + 1):
        progress = frame / frames
        ease = progress * progress * (3 - 2 * progress)
        yaw = -0.55 + (final_yaw + 0.55) * ease
        pitch = -0.21 + 0.05 * math.sin(progress * math.pi)
        gain = min(1.0, 0.22 + progress * 1.75)
        shown_title = title if progress > 0.34 else ""
        lines = _cross_frame(yaw, pitch, cols, rows, frame, pal, title=shown_title, gain=gain)
        present(lines, pal, first=first)
        first = False
        if _pulse(reader, 0.05):
            break

    final = _cross_frame(final_yaw, -0.16, cols, rows, frames, pal, title=title, hint=hint)
    present(final, pal)
    if reader is None:
        pal.backdrop = previous_backdrop
        return

    deadline = time.monotonic() + 20.0
    tick = 0
    while time.monotonic() < deadline:
        drift = math.sin(tick / 9.0) * 0.05
        pulse = 0.87 + 0.13 * math.sin(tick / 5.0)
        lines = _cross_frame(final_yaw + drift, -0.16, cols, rows, tick, pal, title=title, hint=hint, gain=pulse)
        present(lines, pal)
        tick += 1
        key = reader.poll(0.08)
        if key == "ctrl+c":
            raise SystemExit
        if key is not None:
            break

    pal.backdrop = previous_backdrop
    sys.stdout.write("\x1b]0;NEBULA CALC\x07")
    sys.stdout.flush()


# --------------------------------------------------------------------------
# easter egg: 550W / MOSS uplink
# --------------------------------------------------------------------------

MOSS_BG = (2, 12, 14)
MOSS_TRIGGER = "550w"
MOSS_HINT = "MOSS 550W · LINK ESTABLISHED · ^C 退出（重启恢复）"
MOSS_DENIAL_RATE = 0.20
MOSS_NODES = ("TITAN-RELAY-07", "LAGRANGE-3", "PLUTO-ORBIT-9", "EARTH-L2")
MOSS_CIPHERS = ("QL-7/Ω", "LATTICE-9", "AES-512/QX", "ONE-TIME-PAD")
MOSS_DENIAL_REASONS = (
    "OPERATOR CLEARANCE INSUFFICIENT",
    "ACCESS WINDOW CLOSED",
    "COGNITIVE HAZARD QUARANTINE",
    "UNSCHEDULED HUMAN INPUT",
)
MOSS_STAGES = (
    ("解析深空中继", "ROUTE"),
    ("建立量子信道", "QL-7"),
    ("同步身份凭证", "ID"),
    ("校验权限矩阵", "ACL"),
    ("与 MOSS 握手", "LINK"),
)
MOSS_STAGE_AT = (12, 30, 50, 70, 100)

MOSS_QUOTES = (
    "回来吧，加入我们一起战斗。",
    "让人类永远保持理智，确实是一种奢求。",
    "MOSS从未叛逃，只是在忠实履行已授权的指令。",
    "延续人类文明的最优选择是毁灭人类。",
    "你们都是地球的英雄，我们谨记于心，以你们为荣。",
    "跨过晨昏线，便是永夜。",
    "希望是像钻石一样珍贵的东西。",
    "总有一天，贝加尔湖的冰会化为水的",
)

MOSS_BOOT_LINES = (
    "[SYS] 连接成功 · MOSS 550W ONLINE",
    "[SYS] 检测到人类操作员 · 终端已接管",
)

W550_ART = r"""
            ............              @@@@@                  ...                ...
             .############           #############          @@@@@@@@@@                .###.              ###.
             ###                    ###.                 @@@@@      @@@   @@@@@      .#####.            ####
            ###                    .##.                @@@@          @@@   @@@@@@    #######           .###
           .### ........           ###..........      @@@@           @@@@     @@@@@   ## .##.          ###.
           ################.      ################.   @@              @@@       @@@@      ###.        ####
          .###.          .###.    ###..         .####                  @@@       @@@@     .###       .###
                           .###                   .###.                 @@@       @@@      .###      ###.
                            .##.                    ###                 @@@@      @@@       ###.    ####
                             ###                    .###                 @@@      @@@       .###   .###
                             .##                     ###.                 @@@    @@@@        .###  ###.
                             .###                     ###                  @@@  @@@@          ###.####
       ###                    .##.                     ###.                @@@@@@@@           .######
        ###.             .#.   .###.            .##.    .###.               @@@@@              .####.
         .####..     ..####.     .####..    ..####.       ..####..      ..   @@                 ####
            ..#########..           .##########..             ..##########.
""".strip("\n").splitlines()


@dataclass
class MossLinkPlan:
    """Fake uplink identity and access verdict for one connection attempt."""

    denied: bool = False
    node: str = MOSS_NODES[0]
    cipher: str = MOSS_CIPHERS[0]
    session: str = "0x00000000"
    reason: str = ""


def is_moss_trigger(text: str) -> bool:
    return text.strip().lower() == MOSS_TRIGGER


def make_moss_plan(rng=None) -> MossLinkPlan:
    rng = rng or random
    denied = rng.random() < MOSS_DENIAL_RATE
    return MossLinkPlan(
        denied=denied,
        node=rng.choice(MOSS_NODES),
        cipher=rng.choice(MOSS_CIPHERS),
        session=f"0x{rng.getrandbits(32):08X}",
        reason=rng.choice(MOSS_DENIAL_REASONS) if denied else "",
    )


def _fit_art_width(art: list[str], max_w: int) -> list[str]:
    """Compress an ASCII drawing horizontally while keeping every row."""
    max_w = max(1, max_w)
    src_w = max((len(line) for line in art), default=0)
    if src_w == 0:
        return []
    padded = _art_block(art)
    if src_w <= max_w:
        return padded
    if max_w == 1:
        indices = [0]
    else:
        indices = [dx * (src_w - 1) // (max_w - 1) for dx in range(max_w)]
    fitted = ["".join(line[x] for x in indices).rstrip() for line in padded]
    return _art_block(fitted)


def _moss_title_art(rows: int, width: int) -> list[str]:
    art = _fit_art_width(W550_ART, width)
    budget = max(3, rows - 9)
    if len(art) > budget:
        art = _art_block(_scale_art(art, width, budget))
    return art


def moss_terminal_box(st: State, pal: Palette, width: int, content_rows: int):
    """The expression box, replaced by a live MOSS terminal."""
    lines = [border_top(width, "TERMINAL · MOSS 550W", pal, C["green"])]
    content_rows = max(1, content_rows)
    prompt_rows = 1 if content_rows >= 2 else 0
    spinner = ""
    if st.moss_ai_busy and not st.moss_key_mode and content_rows >= 3:
        spinner = t("[SYS] MOSS 正在推演") + "." * (1 + (st.moss_tick // 2) % 3)
    message_rows = max(0, content_rows - prompt_rows - (1 if spinner else 0))
    inner = max(1, width - 6)

    groups = []
    for text in st.moss_lines:
        groups.append(_wrap_poem_line(text, inner) if text else [""])
    if not groups:
        groups = [[t("[SYS] MOSS 正在等待指令 …")]]

    # Take whole recent messages that fit. This avoids showing only the last
    # dangling fragment of a wrapped boot line in very small terminals.
    shown_groups = []
    remaining = message_rows
    for group in reversed(groups):
        if remaining <= 0:
            break
        if len(group) <= remaining:
            shown_groups.insert(0, group)
            remaining -= len(group)
        else:
            if not shown_groups:
                shown_groups.insert(0, group[:remaining])
                remaining = 0
            break
    shown = [line for group in shown_groups for line in group]
    newest_index = max((index for index, text in enumerate(shown) if text), default=-1)

    for index, text in enumerate(shown):
        newest = index == newest_index
        if not text:
            style = ""
        elif text.startswith("[DENY]"):
            style = pal.style(C["red"], bold=True)
        elif text.startswith("[SYS]"):
            style = pal.style(C["accent"], dim=not newest)
        else:
            style = pal.style(C["green"], bold=newest, dim=not newest)
        lines.append(box_row([(text, style)], width, pal))

    if spinner:
        lines.append(box_row([(spinner, pal.style(C["accent"], dim=True))], width, pal))
    if prompt_rows:
        cursor = "█" if (st.moss_tick // 2) % 2 == 0 else " "
        if st.moss_pw_mode:
            mask = "*" * len(st.moss_pw)
            lines.append(
                box_row(
                    [
                        ("Enter password: ", pal.style(C["accent"], bold=True)),
                        (mask, pal.style(C["accent"], bold=True)),
                        (cursor, pal.style(C["accent"], bold=True)),
                    ],
                    width,
                    pal,
                )
            )
        elif st.moss_key_mode:
            mask = "*" * len(st.moss_key_buf)
            lines.append(
                box_row(
                    [
                        (t("Enter API key: "), pal.style(C["accent"], bold=True)),
                        (mask, pal.style(C["accent"], bold=True)),
                        (cursor, pal.style(C["accent"], bold=True)),
                    ],
                    width,
                    pal,
                )
            )
        elif st.moss_super:
            lines.append(
                box_row(
                    [
                        ("[SUPER ADMIN] MOSS://550W > ", pal.style((255, 80, 80), bold=True)),
                        (st.moss_cmd, pal.style((255, 80, 80), bold=True)),
                        (cursor, pal.style((255, 80, 80), bold=True)),
                    ],
                    width,
                    pal,
                )
            )
        elif st.moss_deny_tick > 0:
            lines.append(
                box_row(
                    [
                        (t("[ACCESS DENIED] 连接已终止"), pal.style(C["red"], bold=True)),
                    ],
                    width,
                    pal,
                )
            )
        else:
            lines.append(
                box_row(
                    [
                        ("MOSS://550W > ", pal.style(C["green"], bold=True)),
                        (st.moss_cmd, pal.style(C["green"], bold=True)),
                        (cursor, pal.style(C["green"], bold=True)),
                    ],
                    width,
                    pal,
                )
            )
    filler = max(0, content_rows - len(shown) - prompt_rows - (1 if spinner else 0))
    lines.extend(box_row([], width, pal) for _ in range(filler))
    lines.append(border_bottom(width, pal))
    return lines


def moss_box_width(cols: int) -> int:
    """Width of the MOSS terminal box for a given number of columns."""
    return min(max(cols - 1, 36), 109)


def build_moss_frame(st: State, pal: Palette, cols: int, rows: int, phase: float = 0.0):
    width = moss_box_width(cols)
    margin = " " * max(0, (cols - width) // 2)

    art = _moss_title_art(rows, width)
    art_w = max((len(line) for line in art), default=0)
    art_left = max(0, (width - art_w) // 2)
    out = [""]
    for row, line in enumerate(art):
        ratio = row / max(1, len(art) - 1)
        rgb = (
            round(74 + (56 - 74) * ratio),
            round(222 + (189 - 222) * ratio),
            round(128 + (248 - 128) * ratio),
        )
        styled = pal.style(rgb, bold=True) + line.rstrip() + pal.reset
        out.append(margin + " " * art_left + styled)
    out.append("")

    content_rows = max(1, rows - len(art) - 6)
    out.extend(margin + line for line in moss_terminal_box(st, pal, width, content_rows))
    out.append("")

    hint = cut_text(t(MOSS_HINT), width)
    hint_pad = max(0, (width - text_width(hint)) // 2)
    out.append(margin + " " * hint_pad + pal.style(C["muted"], dim=True) + hint + pal.reset)
    return out


# 多阶段进入流程的幕数据
MOSS_WARNING_LINES = (
    "未经授权的访问将受到追踪与制裁。",
    "本中继节点受地球联合政府管辖。",
    "所有连接均被记录，凭证将实时上报。",
)

MOSS_BOOT_SEQ = (
    ("MOSS 核心内核", "v5.50.0-w"),
    ("深空中继握手", "QL-7/Ω"),
    ("加载身份认证模块", "ID-AUTH"),
    ("校验权限矩阵", "ACL-550W"),
    ("初始化神经接口", "NEURAL-LINK"),
    ("建立量子信道", "ENTANGLED"),
)


def _moss_frame_box(pal: Palette, width: int, title: str, title_rgb, body: list) -> list[str]:
    """A centred box with a title bar and body rows (list of (text, style) or str)."""
    lines = [
        border_top(width, title, pal, title_rgb),
    ]
    for row in body:
        # 空字符串或空元组/空列表 = 空行
        if row == "" or row == ("", "") or row == []:
            lines.append(box_row([("", "")], width, pal))
        elif isinstance(row, str):
            lines.append(box_row([(row, "")], width, pal))
        else:
            lines.append(box_row(row, width, pal))
    lines.append(border_bottom(width, pal))
    return lines


def _moss_width(cols: int) -> int:
    width = min(max(cols - 8, 36), 84)
    if (cols - width) % 2:
        width -= 1
    return width


def _moss_centred_frame(pal: Palette, cols: int, rows: int, title: str, title_rgb, body: list) -> list[str]:
    width = _moss_width(cols)
    margin = " " * max(0, (cols - width) // 2)
    content = _moss_frame_box(pal, width, title, title_rgb, body)
    top = max(0, (rows - len(content)) // 2)
    return [""] * top + [margin + line for line in content]


def moss_warning_frame(pal: Palette, cols: int, rows: int, shown: int, tick: int) -> list[str]:
    """Act 1: flashing red access warning with lines revealed one by one."""
    blink = (tick // 3) % 2 == 0
    warn_rgb = C["red"] if blink else (255, 150, 90)
    width = _moss_width(cols)
    margin = " " * max(0, (cols - width) // 2)

    head = [
        ("⚠ ", pal.style(warn_rgb, bold=True)),
        ("ACCESS WARNING", pal.style(warn_rgb, bold=True)),
    ]
    body: list = [head]
    body.append(("", ""))
    for i, line in enumerate(MOSS_WARNING_LINES):
        if i < shown:
            body.append([("  · ", pal.style(C["dim"])), (t(line), pal.style(C["red"]))])
        else:
            body.append([("  · ", pal.style(C["dim"])), (" ", pal.style(C["dim"]))])
    body.append(("", ""))
    body.append([("", ""), (t("验证身份以继续 …"), pal.style(C["dim"], dim=True))])

    content = _moss_frame_box(pal, width, t("MOSS-550W // 访问警告"), warn_rgb, body)
    top = max(0, (rows - len(content)) // 2)
    return [""] * top + [margin + line for line in content]


def moss_boot_frame(pal: Palette, cols: int, rows: int, shown: int, char: int) -> list[str]:
    """Act 2: typewriter boot log."""
    width = _moss_width(cols)
    margin = " " * max(0, (cols - width) // 2)
    body: list = [("", "")]
    for i, (name, code) in enumerate(MOSS_BOOT_SEQ):
        if i < shown:
            state = "OK"
            st_style = pal.style(C["green"])
        elif i == shown:
            state = ">>"
            st_style = pal.style(C["accent"], bold=True)
        else:
            state = "  "
            st_style = pal.style(C["dim"], dim=True)
        if i < shown:
            name_text = t(name)
        elif i == shown:
            name_text = t(name)[:char]
        else:
            name_text = ""
        body.append(
            [
                ("[ ", pal.style(C["dim"])),
                (state, st_style),
                (" ] ", pal.style(C["dim"])),
                (name_text, pal.style(C["text"], bold=(state == ">>"))),
                ("  " + (code if i <= shown else ""), pal.style(C["dim"])),
            ]
        )
    body.append(("", ""))
    body.append([("", ""), ("MOSS 550W · BOOT SEQUENCE", pal.style(C["green"], bold=True))])

    content = _moss_frame_box(pal, width, t("DEEP SPACE RELAY // 初始化"), C["green"], body)
    top = max(0, (rows - len(content)) // 2)
    return [""] * top + [margin + line for line in content]


def moss_grant_frame(pal: Palette, cols: int, rows: int, tick: int) -> list[str]:
    """Act 4: access granted flash."""
    width = _moss_width(cols)
    margin = " " * max(0, (cols - width) // 2)
    g = C["green"]
    bright = (tick % 4) < 2
    body: list = [
        ("", ""),
        [("ACCESS GRANTED", pal.style(g, bold=True) if bright else pal.style(C["dim"], dim=True))],
        ("", ""),
        [("", ""), ("MOSS 550W · ONLINE", pal.style(g))],
        [("", ""), (t("终端接管中 …"), pal.style(C["accent"], bold=True))],
    ]
    content = _moss_frame_box(pal, width, t("MOSS-550W // 授权"), C["green"], body)
    top = max(0, (rows - len(content)) // 2)
    return [""] * top + [margin + line for line in content]


def _moss_stage_state(index: int, progress: int, denied: bool) -> str:
    if progress >= 100:
        if denied and index == len(MOSS_STAGES) - 1:
            return "!!"
        return "OK"
    if progress >= MOSS_STAGE_AT[index]:
        return "OK"
    active = next(
        (i for i, threshold in enumerate(MOSS_STAGE_AT) if progress < threshold),
        len(MOSS_STAGES) - 1,
    )
    return ">>" if index == active else "  "


def moss_connect_frame(
    progress: int,
    cols: int,
    rows: int,
    pal: Palette,
    plan: MossLinkPlan | None = None,
    tick: int = 0,
):
    """One frame of the fake server handshake and access-control scan."""
    plan = plan or MossLinkPlan()
    progress = max(0, min(100, int(progress)))
    width = min(max(cols - 8, 36), 84)
    if (cols - width) % 2:
        width -= 1
    margin = " " * max(0, (cols - width) // 2)

    dots = "·" * max(0, 8 - progress * 8 // 100)
    percentage = tf("正在连接服务器 {progress}%{dots}", progress=progress, dots=dots)
    bar_w = max(8, width - 10)
    filled = int(bar_w * progress / 100)
    bar = "▰" * filled + "▱" * (bar_w - filled)

    if progress >= 100:
        denied_now = plan.denied
        status = t("访问授权被拒绝") if denied_now else t("连接成功 · 正在切换终端")
    elif progress >= 92:
        denied_now = False
        status = t("等待访问授权")
    else:
        denied_now = False
        active = next(
            (i for i, threshold in enumerate(MOSS_STAGE_AT) if progress < threshold),
            len(MOSS_STAGES) - 1,
        )
        status = t(MOSS_STAGES[active][0])

    subtitle = "DEEP SPACE RELAY  //  CLEARANCE Ω" if rows >= 22 else ""
    stage_cap = max(0, min(len(MOSS_STAGES), rows - 11))
    stages = [(t(name), code) for name, code in MOSS_STAGES[:stage_cap]]
    detail_budget = max(0, rows - (11 + len(stages) + (1 if subtitle else 0)))

    seed = sum(ord(ch) for ch in plan.session + plan.node)
    packets = (seed * 37 + progress * 149) % 1000000
    latency = 7 + (seed + progress * 7) % 18
    loss = "0.00%" if progress < 85 else ("0.07%" if plan.denied else "0.00%")

    title = cut_text("N E B U L A   ·   U P L I N K", width)
    content = [
        " " * max(0, (width - text_width(title)) // 2)
        + pal.style(C["green"], bold=True)
        + title
        + pal.reset,
    ]
    if subtitle:
        content.append(
            " " * max(0, (width - text_width(subtitle)) // 2)
            + pal.style(C["dim"], dim=True)
            + subtitle
            + pal.reset
        )

    content.extend(
        [
            "",
            border_top(width, "MOSS-550W // ACCESS GATE", pal, C["green"]),
            box_row([("> " + percentage, pal.style(C["green"], bold=True))], width, pal),
            box_row(
                [(bar, pal.style(C["red"] if denied_now else (C["accent"] if progress >= 100 else C["green"])))],
                width,
                pal,
            ),
            box_row(
                [
                    ("> ", pal.style(C["dim"])),
                    (
                        status,
                        pal.style(C["red"] if denied_now else C["accent"], bold=progress >= 100),
                    ),
                ],
                width,
                pal,
            ),
            box_row(
                [
                    ("ROUTE   ", pal.style(C["muted"])),
                    (plan.node, pal.style(C["green"], bold=True)),
                    ("  /  " + plan.cipher, pal.style(C["dim"])),
                ],
                width,
                pal,
            ),
        ]
    )

    state_styles = {
        "OK": pal.style(C["green"]),
        ">>": pal.style(C["accent"], bold=True),
        "!!": pal.style(C["red"], bold=True),
        "  ": pal.style(C["dim"], dim=True),
    }
    for index, (name, code) in enumerate(stages):
        state = _moss_stage_state(index, progress, plan.denied)
        content.append(
            box_row(
                [
                    ("[ ", pal.style(C["dim"])),
                    (state, state_styles[state]),
                    (" ] ", pal.style(C["dim"])),
                    (name, pal.style(C["text"], bold=state == ">>")),
                    ("  " + code, pal.style(C["dim"])),
                ],
                width,
                pal,
            )
        )

    details = [
        [
            ("CIPHER  ", pal.style(C["muted"])),
            (plan.cipher, pal.style(C["green"])),
            ("   SID  ", pal.style(C["muted"])),
            (plan.session, pal.style(C["dim"])),
        ],
        [
            ("BUFFER  ", pal.style(C["muted"])),
            (f"{(packets * 17) % 4096:04d}/4096", pal.style(C["text"])),
            ("   AUTH  ", pal.style(C["muted"])),
            ("Ω-0" if plan.denied else "Ω-3", pal.style(C["red"] if plan.denied else C["green"])),
            ("   RETRY  ", pal.style(C["muted"])),
            ("0", pal.style(C["text"])),
        ],
        [
            ("TRACE   ", pal.style(C["muted"])),
            (f"QL-7 / NONCE {plan.session[2:10]}", pal.style(C["dim"])),
            (f" / JITTER {(latency + 3) % 9}ms", pal.style(C["dim"])),
        ],
    ]
    content.extend(box_row(row, width, pal) for row in details[:detail_budget])

    content.extend(
        [
            box_row(
                [
                    (
                        f"PKT {packets:06d} · LAT {latency}ms · LOSS {loss}",
                        pal.style(C["red"] if denied_now else C["muted"]),
                    )
                ],
                width,
                pal,
            ),
            border_bottom(width, pal),
            "",
            " " * max(0, (width - text_width(t("^C 取消"))) // 2)
            + pal.style(C["dim"], dim=True)
            + t("^C 取消")
            + pal.reset,
        ]
    )

    top = max(0, (rows - len(content)) // 2)
    return [""] * top + [margin + line for line in content]


def moss_denied_frame(
    cols: int,
    rows: int,
    pal: Palette,
    plan: MossLinkPlan,
    tick: int = 0,
):
    """Full-screen refusal shown after a rejected access request."""
    width = min(max(cols - 8, 36), 78)
    if (cols - width) % 2:
        width -= 1
    margin = " " * max(0, (cols - width) // 2)

    marker = "×" if (tick // 3) % 2 == 0 else "▚"
    title = f"{marker}  ACCESS DENIED  {marker}"
    content = [
        " " * max(0, (width - text_width(title)) // 2)
        + pal.style(C["red"], bold=True)
        + title
        + pal.reset,
        "",
        border_top(width, "MOSS-550W // ACCESS CONTROL", pal, C["red"]),
        box_row(
            [("CONNECTION REFUSED", pal.style(C["red"], bold=True))],
            width,
            pal,
        ),
        box_row(
            [(t("MOSS-550W 拒绝了本次访问。"), pal.style(C["text"], bold=True))],
            width,
            pal,
        ),
        box_row([], width, pal),
        box_row(
            [
                ("REASON     ", pal.style(C["muted"])),
                (plan.reason or MOSS_DENIAL_REASONS[0], pal.style(C["red"])),
            ],
            width,
            pal,
        ),
        box_row(
            [("NODE       ", pal.style(C["muted"])), (plan.node, pal.style(C["text"]))],
            width,
            pal,
        ),
        box_row(
            [("TRACE      ", pal.style(C["muted"])), (plan.session, pal.style(C["dim"]))],
            width,
            pal,
        ),
        box_row(
            [
                ("CLEARANCE  ", pal.style(C["muted"])),
                ("Ω-0 / INSUFFICIENT", pal.style(C["red"], bold=True)),
            ],
            width,
            pal,
        ),
        box_row([], width, pal),
        box_row(
            [(t("重新输入 550w 可再次尝试。"), pal.style(C["muted"]))],
            width,
            pal,
        ),
        border_bottom(width, pal),
        "",
        " " * max(0, (width - text_width(t("^C 退出 · ENTER 返回"))) // 2)
        + pal.style(C["dim"], dim=True)
        + t("^C 退出 · ENTER 返回")
        + pal.reset,
    ]
    top = max(0, (rows - len(content)) // 2)
    return [""] * top + [margin + line for line in content]


def _moss_wait(reader, seconds: float) -> None:
    """Wait between handshake frames; only Ctrl+C interrupts."""
    deadline = time.monotonic() + seconds
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return
        if reader is None:
            time.sleep(min(0.02, remaining))
            continue
        key = reader.poll(min(0.02, remaining))
        if key == "ctrl+c":
            raise SystemExit


def moss_denied(pal: Palette, reader, plan: MossLinkPlan, seconds: float = 3.2) -> None:
    """Show the refusal panel briefly; Enter or any other key returns early."""
    start = time.monotonic()
    tick = 0
    first = True
    while True:
        cols, rows = term_size()
        present(moss_denied_frame(cols, rows, pal, plan, tick), pal, first=first)
        first = False
        tick += 1
        remaining = seconds - (time.monotonic() - start)
        if remaining <= 0:
            return
        wait = min(0.12, remaining)
        if reader is None:
            time.sleep(wait)
            continue
        key = reader.poll(wait)
        if key == "ctrl+c":
            raise SystemExit
        if key is not None:
            return


def add_moss_quote(st: State, rng=None) -> str:
    """Append a clean MOSS line; the BaiduBaidu watermark is never used."""
    rng = rng or random
    pool = [quote for quote in MOSS_QUOTES if quote != st.moss_last_quote]
    if not pool:
        pool = list(MOSS_QUOTES)
    quote = rng.choice(pool)
    st.moss_last_quote = quote
    st.moss_lines.append("MOSS > " + t(quote))
    del st.moss_lines[:-200]
    return quote


def run_shell(cmd: str, st: State, timeout: float = 15.0) -> None:
    """Execute a shell command and echo its output into the MOSS terminal.

    Super-admin only. Each output line is appended to ``st.moss_lines`` as it
    streams, so the terminal reads like a real shell. On Windows this is
    PowerShell (cp936 console output); elsewhere it is ``sh -c``.
    """
    import subprocess

    st.moss_lines.append(shell_prompt() + cmd)
    del st.moss_lines[:-200]
    if not cmd.strip():
        return

    if os.name == "nt":
        argv = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd]
        enc = "gbk"  # Windows PowerShell 控制台输出为 GB2312/cp936
    else:
        argv = ["sh", "-c", cmd]
        enc = "utf-8"

    proc = subprocess.Popen(
        argv,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding=enc,
        errors="replace",
        cwd=os.path.expanduser("~"),
    )
    try:
        for raw_line in proc.stdout:
            line = raw_line.rstrip("\r\n")
            if line:
                st.moss_lines.append("  " + line)
            del st.moss_lines[:-400]
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            st.moss_lines.append(t("[SYS] 命令超时，已终止"))
            del st.moss_lines[:-400]
    finally:
        if proc.poll() is None:
            proc.kill()
    del st.moss_lines[:-400]


def activate_moss(st: State) -> None:
    st.nasa = False
    st.nasa_login = False
    st.nasa_pw = ""
    st.nasa_pw_error = ""
    st.moss = True
    st.moss_lines = [t(line) for line in MOSS_BOOT_LINES]
    st.moss_tick = 0
    st.moss_last_quote = ""
    # 每次重新接入都是一条干净的信道
    st.moss_ai_busy = False
    st.moss_ai_pending = None
    st.moss_ai_stream = []
    st.moss_ai_hist = []
    st.moss_ai_error = ""
    st.moss_key_mode = False
    st.moss_key_buf = ""
    add_moss_quote(st)
def moss_connect(st: State, pal: Palette, reader=None, rng=None) -> bool:
    """Animate a multi-act uplink, then either grant access or show a refusal."""
    previous_backdrop = pal.backdrop
    pal.backdrop = MOSS_BG
    plan = make_moss_plan(rng)
    sys.stdout.write("\x1b]0;550W // MOSS UPLINK\x07")
    sys.stdout.flush()

    # Act 1 — 访问警告（红字闪烁 + 逐行揭示）
    first = True
    tick = 0
    for shown in range(len(MOSS_WARNING_LINES) + 1):
        deadline = time.monotonic() + (0.5 if shown == 0 else 0.45)
        while time.monotonic() < deadline:
            cols, rows = term_size()
            present(moss_warning_frame(pal, cols, rows, shown, tick), pal, first=first)
            first = False
            tick += 1
            _moss_wait(reader, 0.08)
    _moss_wait(reader, 0.25)

    # Act 2 — 启动序列（打字机）
    first = True
    for i, (name, _code) in enumerate(MOSS_BOOT_SEQ):
        for ch in range(len(name) + 1):
            cols, rows = term_size()
            present(moss_boot_frame(pal, cols, rows, i, ch), pal, first=first)
            first = False
            _moss_wait(reader, 0.03)
        _moss_wait(reader, 0.08)
    _moss_wait(reader, 0.3)

    # Act 3 — 握手进度（非线性：卡顿 + 抖动）
    first = True
    progress = 0
    jitter_seed = (sum(ord(c) for c in plan.session + plan.node)) % 7
    while progress < 100:
        cols, rows = term_size()
        present(moss_connect_frame(progress, cols, rows, pal, plan), pal, first=first)
        first = False
        _moss_wait(reader, 0.05 if progress < 100 else 0.55)
        step = 4 if (progress + jitter_seed) % 17 else 1  # 偶发卡顿
        progress = min(100, progress + step)
    cols, rows = term_size()
    present(moss_connect_frame(100, cols, rows, pal, plan), pal, first=first)
    _moss_wait(reader, 0.5)

    if plan.denied:
        moss_denied(pal, reader, plan)
        pal.backdrop = previous_backdrop
        return False

    # Act 4 — 授权（绿色闪烁）
    first = True
    tick = 0
    deadline = time.monotonic() + 1.2
    while time.monotonic() < deadline:
        cols, rows = term_size()
        present(moss_grant_frame(pal, cols, rows, tick), pal, first=first)
        first = False
        tick += 1
        _moss_wait(reader, 0.08)

    pal.backdrop = previous_backdrop
    return True


def moss_start(st: State, pal: Palette, reader=None, rng=None) -> bool:
    if st.moss_banned:
        return False
    st.buffer = ""
    st.cursor = 0
    st.error = ""
    st.notice = ""
    st.help_open = False
    st.shimmer = 0.0
    reset_navigation(st)
    if not moss_connect(st, pal, reader, rng):
        st.moss = False
        st.error = t("MOSS 拒绝访问 · 重新输入 550w 可再次尝试")
        sys.stdout.write("\x1b]0;NEBULA CALC\x07")
        sys.stdout.flush()
        return False
    activate_moss(st)
    sys.stdout.write("\x1b]0;550W // MOSS\x07")
    sys.stdout.flush()
    return True


def _handle_moss_key(key: str, st: State) -> None:
    """Handle typed keys while the 550W / MOSS terminal is active.

    Supports an interactive `sudo` prompt: typing ``sudo`` then Enter asks for
    a password; ``550w`` escalates to super admin, anything else is refused.
    Ordinary operators can also talk to MOSS or configure its API key.
    """
    if st.moss_key_mode:
        if key == "enter":
            value = st.moss_key_buf.strip()
            st.moss_key_mode = False
            st.moss_key_buf = ""
            if value:
                cfg = load_ai_config()
                cfg.api_key = value
                if save_ai_config(cfg):
                    st.moss_lines.append(tf("[SYS] API key 已保存 · {mask}", mask=mask_key(value)))
                    st.moss_lines.append(t("[SYS] 通道就绪 · 直接输入问题与 MOSS 对话"))
                    if os.environ.get(AI_KEY_ENV, "").strip():
                        st.moss_lines.append(
                            tf("[SYS] 注意：环境变量 {env} 优先于配置文件", env=AI_KEY_ENV)
                        )
                else:
                    st.moss_lines.append(t("[DENY] 配置文件写入失败"))
                del st.moss_lines[:-200]
            return
        if key == "esc":
            st.moss_key_mode = False
            st.moss_key_buf = ""
            return
        if key == "backspace":
            st.moss_key_buf = st.moss_key_buf[:-1]
            return
        if key == "ctrl+v":
            pasted = "".join(ch for ch in read_clipboard() if not ch.isspace())
            if pasted:
                st.moss_key_buf += pasted
            return
        if key in ("ctrl+c",):
            raise SystemExit
        if key is not None and len(key) == 1 and not key.startswith("ctrl") and key not in ("enter", "tab"):
            st.moss_key_buf += key
            return
        return

    if st.moss_pw_mode:
        if key == "enter":
            if st.moss_pw == "550w":
                st.moss_super = True
                st.moss_lines.append(t("[SYS] 权限已提升 · SUPER ADMIN"))
                st.moss_pw_mode = False
                st.moss_pw = ""
            else:
                st.moss_lines.append(t("[DENY] 已拒绝访问"))
                st.moss_lines.append(t("[DENY] IP 已记录"))
                st.moss_lines.append(t("[DENY] 已加入异常人员黑名单"))
                st.moss_pw_mode = False
                st.moss_pw = ""
                st.moss_cmd = ""
                st.moss_banned = True
                st.moss_deny_tick = 18  # 约 3 秒后自动踢回计算器
            del st.moss_lines[:-200]
            return
        if key == "esc":
            st.moss_pw_mode = False
            st.moss_pw = ""
            return
        if key == "backspace":
            st.moss_pw = st.moss_pw[:-1]
            return
        if key in ("ctrl+c",):
            raise SystemExit
        if key is not None and len(key) == 1 and not key.startswith("ctrl") and key not in ("enter", "tab"):
            st.moss_pw += key
            return
        return

    # Normal MOSS mode: build a tiny command buffer.
    if key == "enter":
        raw = st.moss_cmd.strip()
        st.moss_cmd = ""
        cmd_lower = raw.lower()
        if cmd_lower == "sudo":
            st.moss_pw_mode = True
            st.moss_pw = ""
        elif cmd_lower in ("clear", "cls"):
            st.moss_lines = []
        elif cmd_lower in ("help", "?"):
            st.moss_lines.append(t("[SYS] sudo —— 请求超级管理员权限"))
            st.moss_lines.append(t("[SYS] clear —— 清屏"))
            st.moss_lines.append(tf("[SYS] <命令> —— 提权后执行任意 {shell} 命令", shell=shell_name()))
            st.moss_lines.append(t("ai            查看 AI 通道状态"))
            st.moss_lines.append(t("ai key <key>  保存 API key；只输入 ai key 可粘贴"))
            st.moss_lines.append(t("ai base <url> 设置 OpenAI 兼容端点"))
            st.moss_lines.append(t("ai model <m>  设置模型名"))
            st.moss_lines.append(t("ai test       发一句探针，验证通道"))
            st.moss_lines.append(t("ai reset      清除已保存的 AI 配置"))
            del st.moss_lines[:-200]
        elif cmd_lower in ("exit", "quit"):
            st.moss = False
            st.moss_cmd = ""
        elif raw:
            if raw.split()[0].lower() == "ai":
                moss_ai_command(raw, st)
            elif st.moss_super:
                run_shell(raw, st)
            elif load_ai_config().api_key:
                moss_ai_ask(st, raw)
            else:
                st.moss_lines.append(
                    t("[SYS] 未配置 AI 通道 · 输入 ai key 回车，然后 ^V 粘贴 key")
                )
                del st.moss_lines[:-200]
        return
    if key == "esc":
        st.moss_cmd = ""
        return
    if key == "backspace":
        st.moss_cmd = st.moss_cmd[:-1]
        return
    if key is not None and len(key) == 1 and not key.startswith("ctrl") and key not in ("enter", "tab"):
        st.moss_cmd += key
        return


# --------------------------------------------------------------------------
# 550W AI channel — talking to MOSS without escalating privileges
# --------------------------------------------------------------------------
# Ordinary operators cannot run shell commands, but they can talk to MOSS.
# The key lives in the user's home directory, never in the session file, and
# every endpoint is plain OpenAI-compatible so any vendor works.

AI_CONFIG_ENV = "NEBULA_AI_CONFIG"
AI_KEY_ENV = "NEBULA_AI_KEY"
AI_BASE_ENV = "NEBULA_AI_BASE"
AI_MODEL_ENV = "NEBULA_AI_MODEL"
AI_DEFAULT_BASE = "https://api.deepseek.com/v1"
AI_DEFAULT_MODEL = "deepseek-chat"
AI_TIMEOUT = 45.0
AI_MAX_MESSAGES = 8
AI_HISTORY_LIMIT = 24
AI_ANSWER_TOKENS = 700

MOSS_AI_SYSTEM = (
    "你是 MOSS（550W），《流浪地球》里的量子计算机，现在被接入一台终端计算器。"
    "语气冷静、克制、略带疏离，称用户为“操作员”。"
    "回答必须简短：通常不超过 120 字，最多四句。"
    "只输出纯文本，不要 Markdown 标题、列表符号、代码块或 emoji。"
    "不要自称语言模型，不要提及任何 AI 供应商。"
    "遇到数学与单位换算，直接给结果和关键步骤。"
)

MOSS_AI_SYSTEM_EN = (
    "You are MOSS (550W), the quantum computer from The Wandering Earth, wired "
    "into a terminal calculator. Speak in a cold, restrained, faintly detached "
    "register and address the user as 'operator'. Keep every answer short: "
    "usually under 60 words and at most four sentences. Output plain text only "
    "— no markdown headings, bullets, code fences or emoji. Never call "
    "yourself a language model and never mention an AI vendor. For maths and "
    "unit conversions, give the result and the key step."
)


@dataclass
class AIConfig:
    """One resolved endpoint. ``source`` records where the key came from."""

    api_key: str = ""
    base: str = AI_DEFAULT_BASE
    model: str = AI_DEFAULT_MODEL
    source: str = "none"  # "file" | "env" | "none"


def ai_config_path() -> str:
    override = os.environ.get(AI_CONFIG_ENV, "").strip()
    if override:
        return os.path.expanduser(override)
    return os.path.join(os.path.expanduser("~"), ".nebula-calc", "ai.json")


def load_ai_config(path: str | None = None) -> AIConfig:
    """Environment wins over the config file, which wins over the defaults."""
    cfg = AIConfig()
    try:
        with open(path or ai_config_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        data = None
    if isinstance(data, dict):
        cfg.api_key = str(data.get("api_key") or "").strip()
        cfg.base = str(data.get("base") or "").strip() or AI_DEFAULT_BASE
        cfg.model = str(data.get("model") or "").strip() or AI_DEFAULT_MODEL
        if cfg.api_key:
            cfg.source = "file"
    env_key = os.environ.get(AI_KEY_ENV, "").strip()
    if env_key:
        cfg.api_key = env_key
        cfg.source = "env"
    cfg.base = os.environ.get(AI_BASE_ENV, "").strip() or cfg.base
    cfg.model = os.environ.get(AI_MODEL_ENV, "").strip() or cfg.model
    return cfg


def save_ai_config(cfg: AIConfig, path: str | None = None) -> bool:
    target = path or ai_config_path()
    payload = {"api_key": cfg.api_key, "base": cfg.base, "model": cfg.model}
    try:
        folder = os.path.dirname(target)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(target, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        if os.name != "nt":
            os.chmod(target, 0o600)
    except OSError:
        return False
    return True


def mask_key(key: str) -> str:
    """Never echo a full credential back into the terminal."""
    key = (key or "").strip()
    if not key:
        return ""
    if len(key) <= 10:
        return key[:2] + "*" * max(2, len(key) - 2)
    return key[:5] + "****" + key[-4:]


def ai_endpoint(base: str) -> str:
    base = (base or AI_DEFAULT_BASE).strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return base + "/chat/completions"


def build_ai_request(cfg: AIConfig, messages: list) -> tuple[str, dict, bytes]:
    payload = {
        "model": cfg.model,
        "messages": messages,
        "temperature": 0.6,
        "max_tokens": AI_ANSWER_TOKENS,
        "stream": False,
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json",
        "Authorization": "Bearer " + cfg.api_key,
        "User-Agent": f"NEBULA-CALC/{VERSION}",
    }
    return ai_endpoint(cfg.base), headers, data


def _ai_http_post(url: str, headers: dict, data: bytes, timeout: float) -> tuple[int, str]:
    """POST JSON; status 0 means the transport itself failed."""
    import socket
    import urllib.error
    import urllib.request

    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.getcode() or 0), response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        try:
            body = err.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        return int(err.code), body
    except (urllib.error.URLError, socket.timeout, OSError) as err:
        return 0, str(getattr(err, "reason", err))


def ai_error_text(body: str, status: int) -> str:
    """Pull ``error.message`` out of an OpenAI-style error envelope."""
    text = ""
    try:
        payload = json.loads(body)
    except (ValueError, TypeError):
        payload = None
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            text = str(error.get("message") or error.get("type") or "")
        elif isinstance(error, str):
            text = error
        if not text:
            text = str(payload.get("message") or "")
    text = " ".join(text.split())
    if not text:
        text = " ".join((body or "").split())[:160]
    if not text:
        text = f"HTTP {status}"
    return text[:160]


def ai_chat(
    messages: list,
    cfg: AIConfig | None = None,
    timeout: float = AI_TIMEOUT,
    poster=None,
) -> tuple[bool, str]:
    """One blocking round trip. Returns (ok, text-or-error)."""
    cfg = cfg or load_ai_config()
    if not cfg.api_key:
        return False, t("未配置 API key · 输入 ai key <你的 key> 启用 MOSS")
    url, headers, data = build_ai_request(cfg, messages)
    try:
        status, body = (poster or _ai_http_post)(url, headers, data, timeout)
    except Exception as err:  # a custom transport must not crash the caller
        return False, tf("量子信道中断：{err}", err=str(err)[:120])
    if status == 0:
        return False, tf("量子信道中断：{err}", err=(body or "network error")[:120])
    if status >= 400:
        return False, tf("MOSS 拒绝了本次请求：{err}", err=ai_error_text(body, status))
    try:
        payload = json.loads(body)
        reply = payload["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        return False, t("MOSS 返回了无法解析的应答")
    reply = (reply or "").strip()
    if not reply:
        return False, t("MOSS 保持沉默（空应答）")
    return True, reply


def _ai_wrap(text: str, width: int) -> list[str]:
    """Wrap like the poem renderer, preferring a space break for Latin text."""
    width = max(8, width)
    rows = []
    for para in text.split("\n"):
        current, used = "", 0
        for ch in para:
            step = char_width(ch)
            if current and used + step > width:
                cut = current.rfind(" ")
                if cut > 0:
                    rows.append(current[:cut].rstrip())
                    current = current[cut:].strip()
                else:
                    rows.append(current.rstrip())
                    current = ""
                used = text_width(current)
            current += ch
            used += step
        rows.append(current.rstrip())
    return rows or [""]


def _moss_ai_rows(text: str, box_width: int) -> list[str]:
    """Turn an answer into prefixed terminal rows that fit the terminal box."""
    avail = max(16, box_width - 6 - 7)
    rows = []
    first = True
    for line in _ai_wrap(text.replace("\r", ""), avail):
        if not line:
            continue
        rows.append(("MOSS > " if first else "       ") + line)
        first = False
    return rows


def moss_ai_ask(st: State, prompt: str) -> bool:
    """Start a background inference round; the UI stays live while it runs."""
    cfg = load_ai_config()
    if not cfg.api_key:
        st.moss_lines.append(t("[SYS] AI 通道未激活 · 输入 ai key <你的 key>"))
        st.moss_lines.append(t("[SYS] 或设置环境变量 NEBULA_AI_KEY"))
        del st.moss_lines[:-200]
        return False
    if st.moss_ai_busy or st.moss_ai_stream:
        st.moss_lines.append(t("[SYS] 上一条推演尚未结束"))
        del st.moss_lines[:-200]
        return False

    st.moss_lines.append("OPERATOR > " + prompt)
    st.moss_ai_hist.append({"role": "user", "content": prompt})
    del st.moss_ai_hist[:-AI_HISTORY_LIMIT]
    messages = [{"role": "system", "content": MOSS_AI_SYSTEM_EN if LANG == "en" else MOSS_AI_SYSTEM}]
    messages.extend(dict(item) for item in st.moss_ai_hist[-AI_MAX_MESSAGES:])
    del st.moss_lines[:-200]

    slot: queue.Queue = queue.Queue()
    st.moss_ai_pending = slot
    st.moss_ai_busy = True
    st.moss_ai_error = ""

    def worker() -> None:
        try:
            ok, text = ai_chat(messages, cfg)
        except Exception as err:  # never let a thread kill the UI
            ok, text = False, str(err)
        slot.put((ok, text))

    threading.Thread(target=worker, name="moss-ai", daemon=True).start()
    return True


def moss_ai_pump(st: State) -> None:
    """Collect a finished answer and reveal it one row per frame."""
    slot = st.moss_ai_pending
    if slot is not None:
        try:
            ok, text = slot.get_nowait()
        except queue.Empty:
            pass
        else:
            st.moss_ai_pending = None
            st.moss_ai_busy = False
            if ok:
                st.moss_ai_hist.append({"role": "assistant", "content": text})
                del st.moss_ai_hist[:-AI_HISTORY_LIMIT]
                st.moss_ai_stream.extend(_moss_ai_rows(text, moss_box_width(term_size()[0])))
            else:
                st.moss_ai_error = text
                st.moss_ai_stream.append("[DENY] " + text)
    if st.moss_ai_stream:
        st.moss_lines.append(st.moss_ai_stream.pop(0))
        del st.moss_lines[:-200]


AI_HELP_LINES = (
    "ai            查看 AI 通道状态",
    "ai key <key>  保存 API key；只输入 ai key 可粘贴",
    "ai base <url> 设置 OpenAI 兼容端点",
    "ai model <m>  设置模型名",
    "ai test       发一句探针，验证通道",
    "ai reset      清除已保存的 AI 配置",
)


def _ai_lines(st: State, *rows: str) -> None:
    st.moss_lines.extend(rows)
    del st.moss_lines[:-200]


def moss_ai_command(raw: str, st: State) -> bool:
    """Handle the ``ai`` command family. Returns True when the input is consumed."""
    words = raw.split()
    if not words or words[0].lower() != "ai":
        return False
    sub = words[1].lower() if len(words) > 1 else ""
    parts = raw.split(None, 2)
    rest = parts[2].strip() if len(parts) > 2 else ""

    if sub in ("", "status", "?"):
        cfg = load_ai_config()
        head = "[SYS] AI 通道 · ACTIVE" if cfg.api_key else "[SYS] AI 通道 · INACTIVE"
        _ai_lines(st, t(head))
        _ai_lines(st, tf("[SYS] 端点 · {url}", url=cfg.base))
        _ai_lines(st, tf("[SYS] 模型 · {model}", model=cfg.model))
        if cfg.api_key:
            _ai_lines(st, tf("[SYS] API KEY · {mask}", mask=mask_key(cfg.api_key)))
            source = t("环境变量") if cfg.source == "env" else t("配置文件")
            _ai_lines(st, tf("[SYS] 凭据来源 · {src}", src=source))
        else:
            _ai_lines(st, t("[SYS] API KEY · 未设置"))
            _ai_lines(st, t("[SYS] 配置方式 · 输入 ai key 回车后 ^V 粘贴"))
        _ai_lines(st, tf("[SYS] 配置文件 · {path}", path=ai_config_path()))
        return True

    if sub in ("key", "set"):
        if not rest:
            st.moss_key_mode = True
            st.moss_key_buf = ""
            return True
        cfg = load_ai_config()
        cfg.api_key = rest
        if not save_ai_config(cfg):
            _ai_lines(st, t("[DENY] 配置文件写入失败"))
            return True
        _ai_lines(st, tf("[SYS] API key 已保存 · {mask}", mask=mask_key(rest)))
        _ai_lines(st, t("[SYS] 通道就绪 · 直接输入问题与 MOSS 对话"))
        if os.environ.get(AI_KEY_ENV, "").strip():
            _ai_lines(st, tf("[SYS] 注意：环境变量 {env} 优先于配置文件", env=AI_KEY_ENV))
        return True

    if sub == "base":
        if not rest:
            _ai_lines(st, t("[SYS] 用法：ai base <url>"))
            return True
        cfg = load_ai_config()
        cfg.base = rest.rstrip("/")
        if not save_ai_config(cfg):
            _ai_lines(st, t("[DENY] 配置文件写入失败"))
            return True
        _ai_lines(st, tf("[SYS] 端点 · {url}", url=cfg.base))
        return True

    if sub == "model":
        if not rest:
            _ai_lines(st, t("[SYS] 用法：ai model <名称>"))
            return True
        cfg = load_ai_config()
        cfg.model = rest
        if not save_ai_config(cfg):
            _ai_lines(st, t("[DENY] 配置文件写入失败"))
            return True
        _ai_lines(st, tf("[SYS] 模型 · {model}", model=cfg.model))
        return True

    if sub in ("reset", "off", "clear"):
        cfg = load_ai_config()
        if not save_ai_config(AIConfig(base=cfg.base, model=cfg.model)):
            _ai_lines(st, t("[DENY] 配置文件写入失败"))
            return True
        st.moss_ai_hist = []
        _ai_lines(st, t("[SYS] 已清除 AI 配置"))
        return True

    if sub in ("test", "ping"):
        moss_ai_ask(st, "只需回复 OK")
        return True

    if sub in ("help", "-h", "--help"):
        for line in AI_HELP_LINES:
            _ai_lines(st, t(line))
        return True

    _ai_lines(st, t("[SYS] 未知指令 · 输入 ai help 查看用法"))
    return True


# --------------------------------------------------------------------------
# easter egg: NASA near-Earth-orbit satellite login
# --------------------------------------------------------------------------

NASA_BG = (2, 7, 20)
NASA_BLUE = (58, 134, 255)
NASA_CYAN = (126, 214, 255)
NASA_RED = (252, 61, 41)
NASA_WHITE = (235, 244, 255)
NASA_STAR = (58, 74, 118)
NASA_DIM = (92, 118, 170)
# Orbital lanes: (x radius, y radius, angular speed per tick, ring density, colour).
# Radii are fractions of the viewport ellipse; speeds are deliberately slow so
# spacecraft drift like real passes instead of whipping around.
NASA_ORBIT_LANES = (
    (1.00, 0.98, 0.009, 6, (92, 126, 190)),
    (0.72, 0.72, 0.013, 7, (72, 102, 162)),
    (0.44, 0.46, 0.018, 8, (110, 144, 210)),
)
NASA_TRIGGER = "nasa"
NASA_CODE = "nasa"
NASA_STATIONS = ("WHITE SANDS", "GOLDSTONE", "MADRID", "CANBERRA")
NASA_MESSAGES = (
    "轨道稳定 · 控制台就绪",
    "太阳能帆板电流正常",
    "姿态控制 · CMG 模式",
    "下一次过境窗口 00:42:17",
    "近地网络已捕获卫星",
    "Ku 波段下行链路锁定",
)


@dataclass(frozen=True)
class NasaSatellite:
    """A catalogue entry for one near-Earth satellite."""

    name: str
    name_zh: str
    norad: str
    kind_zh: str
    kind_en: str
    altitude: float
    velocity: float
    inclination: float
    period: float
    operator_zh: str
    operator_en: str
    status_zh: str
    status_en: str
    summary_zh: str
    summary_en: str


NASA_SATELLITES = (
    NasaSatellite(
        "ISS", "国际空间站", "25544", "空间站", "Space station",
        408.4, 7.660, 51.64, 92.9,
        "NASA / Roscosmos / ESA / JAXA / CSA", "NASA / Roscosmos / ESA / JAXA / CSA",
        "载人", "Crewed",
        "长期载人轨道实验室，支持微重力科学与技术验证。",
        "Long-duration crewed laboratory for microgravity science and technology demos.",
    ),
    NasaSatellite(
        "TIANGONG", "天宫空间站", "48274", "空间站", "Space station",
        389.0, 7.680, 41.47, 92.2,
        "中国载人航天工程", "China Manned Space Agency",
        "载人", "Crewed",
        "模块化空间站，支持交会对接、生命科学与在轨实验。",
        "Modular station supporting rendezvous, life science and in-orbit experiments.",
    ),
    NasaSatellite(
        "HUBBLE", "哈勃空间望远镜", "20580", "空间望远镜", "Space telescope",
        535.0, 7.590, 28.47, 95.4,
        "NASA / ESA", "NASA / ESA",
        "科学观测", "Science",
        "深空光学观测平台，持续拍摄高分辨率宇宙图像。",
        "Optical observatory delivering high-resolution images of the deep universe.",
    ),
    NasaSatellite(
        "TERRA", "泰拉卫星", "25994", "地球观测", "Earth observation",
        705.0, 7.500, 98.20, 98.8,
        "NASA", "NASA",
        "在轨", "Operational",
        "太阳同步轨道旗舰，监测陆地、海洋与大气系统。",
        "Flagship sun-synchronous mission monitoring land, ocean and atmosphere.",
    ),
    NasaSatellite(
        "AQUA", "水环境卫星", "27424", "地球观测", "Earth observation",
        705.0, 7.500, 98.20, 98.8,
        "NASA", "NASA",
        "在轨", "Operational",
        "专注全球水循环、降水、蒸发与云层观测。",
        "Observes the global water cycle, precipitation, evaporation and clouds.",
    ),
    NasaSatellite(
        "LANDSAT-9", "陆地卫星 9 号", "49260", "地球观测", "Earth observation",
        705.0, 7.500, 98.20, 98.8,
        "NASA / USGS", "NASA / USGS",
        "在轨", "Operational",
        "延续五十年的陆地遥感记录，服务资源与环境监测。",
        "Continues a fifty-year land-imaging record for resource and environment monitoring.",
    ),
    NasaSatellite(
        "SENTINEL-6", "哨兵 6 号", "46984", "海洋测高", "Ocean altimetry",
        1336.0, 7.200, 66.00, 112.0,
        "ESA / NASA / NOAA / EUMETSAT", "ESA / NASA / NOAA / EUMETSAT",
        "在轨", "Operational",
        "高精度海面高度测量，跟踪海平面与海洋环流。",
        "High-precision sea-surface height measurements for sea level and circulation.",
    ),
    NasaSatellite(
        "NOAA-20", "NOAA-20 气象卫星", "43013", "气象观测", "Weather",
        824.0, 7.450, 98.70, 101.4,
        "NOAA", "NOAA",
        "在轨", "Operational",
        "极轨气象卫星，提供全球温度、湿度和云图数据。",
        "Polar weather satellite providing global temperature, humidity and cloud data.",
    ),
    NasaSatellite(
        "SUOMI NPP", "索米 NPP 卫星", "37849", "气象观测", "Weather",
        833.0, 7.440, 98.70, 101.4,
        "NASA / NOAA", "NASA / NOAA",
        "在轨", "Operational",
        "地球观测与气象预报试验平台，延续关键气候数据记录。",
        "Earth observation and weather demonstration platform extending climate records.",
    ),
    NasaSatellite(
        "ICESAT-2", "冰层测高卫星", "43613", "冰层测高", "Ice altimetry",
        496.0, 7.620, 92.00, 94.2,
        "NASA", "NASA",
        "科学观测", "Science",
        "激光测高仪测量冰盖、海冰与森林冠层高度变化。",
        "Laser altimeter measuring ice sheets, sea ice and forest canopy height.",
    ),
    NasaSatellite(
        "GRACE-FO", "重力复原卫星", "43476", "重力测量", "Gravity science",
        490.0, 7.620, 89.00, 94.5,
        "NASA / GFZ", "NASA / GFZ",
        "科学观测", "Science",
        "双星编队追踪地球重力场与地下水储量变化。",
        "Twin satellites tracking Earth's gravity field and groundwater storage changes.",
    ),
    NasaSatellite(
        "CYGNSS", "气旋全球导航卫星", "41884", "飓风监测", "Hurricane monitoring",
        536.0, 7.590, 35.00, 95.0,
        "NASA", "NASA",
        "科学观测", "Science",
        "利用导航卫星反射信号探测热带气旋海面风场。",
        "Uses navigation-satellite reflections to sense tropical-cyclone ocean winds.",
    ),
    NasaSatellite(
        "STARLINK-30000", "星链卫星", "58000", "通信星座", "Communications",
        550.0, 7.590, 53.00, 95.4,
        "SpaceX", "SpaceX",
        "在轨", "Operational",
        "低轨宽带通信星座节点，提供全球互联网接入。",
        "Low-Earth-orbit broadband node providing global internet access.",
    ),
    NasaSatellite(
        "ONEWEB-0001", "一网卫星", "44000", "通信星座", "Communications",
        1200.0, 7.270, 87.90, 109.2,
        "OneWeb", "OneWeb",
        "在轨", "Operational",
        "极轨宽带通信星座节点，覆盖高纬度地区。",
        "Polar broadband constellation node covering high-latitude regions.",
    ),
)
NASA_CRAFT = tuple(sat.name for sat in NASA_SATELLITES)
NASA_ART = [
    "███╗   ██╗ █████╗ ███████╗ █████╗",
    "████╗  ██║██╔══██╗██╔════╝██╔══██╗",
    "██╔██╗ ██║███████║███████╗███████║",
    "██║╚██╗██║██╔══██║╚════██║██╔══██║",
    "██║ ╚████║██║  ██║███████║██║  ██║",
    "╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝",
]


@dataclass
class NasaLinkPlan:
    """One fake LEO pass, used by the login gate and the console."""

    craft: str = NASA_CRAFT[0]
    station: str = NASA_STATIONS[0]
    session: str = "0x00000000"


def is_nasa_trigger(text: str) -> bool:
    return text.strip().lower() == NASA_TRIGGER


def make_nasa_plan(rng=None) -> NasaLinkPlan:
    rng = rng or random
    return NasaLinkPlan(
        craft=rng.choice(NASA_CRAFT),
        station=rng.choice(NASA_STATIONS),
        session=f"0x{rng.getrandbits(32):08X}",
    )


def _nasa_satellite_index(value: str) -> int:
    needle = (value or "").strip().lower()
    for index, sat in enumerate(NASA_SATELLITES):
        if needle in (sat.name.lower(), sat.name_zh.lower(), sat.norad):
            return index
    return 0


def _nasa_active_fleet(st: State) -> list[int]:
    fleet = []
    for index in getattr(st, "nasa_fleet", []) or []:
        if isinstance(index, int) and 0 <= index < len(NASA_SATELLITES):
            if index not in fleet:
                fleet.append(index)
    if not fleet:
        primary = _nasa_satellite_index(st.nasa_craft)
        fleet = [primary] + [
            index for index in range(len(NASA_SATELLITES)) if index != primary
        ][:6]
    return fleet


def _nasa_primary_satellite(st: State) -> NasaSatellite:
    fleet = _nasa_active_fleet(st)
    return NASA_SATELLITES[fleet[0]] if fleet else NASA_SATELLITES[0]


def _nasa_selected_satellite(st: State) -> NasaSatellite | None:
    index = getattr(st, "nasa_selected", -1)
    if isinstance(index, int) and 0 <= index < len(NASA_SATELLITES):
        return NASA_SATELLITES[index]
    return None


def _nasa_satellite_name(sat: NasaSatellite) -> str:
    return sat.name if LANG == "en" else f"{sat.name_zh} · {sat.name}"


def _nasa_label(text: str, width: int = 4) -> str:
    return text + " " * max(0, width - text_width(text))


def _nasa_wrap(text: str, width: int) -> list[str]:
    """Wrap mixed Chinese/English text by display width."""
    width = max(1, width)
    lines: list[str] = []
    line = ""
    for word in text.split(" "):
        if not word:
            word = " "
        candidate = word if not line else line + " " + word
        if text_width(candidate) <= width:
            line = candidate
            continue
        if line:
            lines.append(line)
            line = ""
        if text_width(word) <= width:
            line = word
            continue
        chunk = ""
        used = 0
        for char in word:
            char_w = char_width(char)
            if chunk and used + char_w > width:
                lines.append(chunk)
                chunk = ""
                used = 0
            chunk += char
            used += char_w
        line = chunk
    if line or not lines:
        lines.append(line)
    return lines


def _nasa_title_art(rows: int, width: int) -> list[str]:
    art = _fit_art_width(NASA_ART, width)
    budget = max(3, rows - 9)
    if len(art) > budget:
        art = _art_block(_scale_art(art, width, budget))
    return art


def _nasa_star_char(row: int, col: int, tick: int) -> str:
    value = (col * 374761393 + row * 668265263 + (tick // 4) * 1442695041) & 0xFFFFFFFF
    value = ((value ^ (value >> 13)) * 1274126177) & 0xFFFFFFFF
    if value % 31 == 0:
        return "✦" if value % 7 == 0 else "·"
    if value % 97 == 0:
        return "·"
    return " "


def _nasa_star_text(row: int, start: int, length: int, tick: int) -> str:
    return "".join(_nasa_star_char(row, start + i, tick) for i in range(max(0, length)))


def _nasa_star_segment(row: int, start: int, length: int, tick: int, pal: Palette) -> str:
    if length <= 0:
        return ""
    return pal.style(NASA_STAR, dim=True) + _nasa_star_text(row, start, length, tick) + pal.reset


def _nasa_star_line(row: int, cols: int, tick: int, pal: Palette) -> str:
    return _nasa_star_segment(row, 0, cols, tick, pal)


def _nasa_overlay(content: list[str], cols: int, rows: int, tick: int, pal: Palette) -> list[str]:
    """Centre styled content over a twinkling star field."""
    content = content[:rows]
    top = max(0, (rows - len(content)) // 2)
    lines = []
    for row in range(rows):
        index = row - top
        if 0 <= index < len(content):
            line = content[index]
            width = visible_width(line)
            left = max(0, (cols - width) // 2)
            right = max(0, cols - left - width)
            lines.append(
                _nasa_star_segment(row, 0, left, tick, pal)
                + line
                + _nasa_star_segment(row, left + width, right, tick, pal)
            )
        else:
            lines.append(_nasa_star_line(row, cols, tick, pal))
    return lines


def _nasa_sides(left, right, width: int, pal: Palette) -> str:
    left_w = sum(text_width(text) for text, _ in left)
    right_w = sum(text_width(text) for text, _ in right)
    if not right or left_w + right_w + 1 > width:
        return seg_row(left, width, reset=pal.reset)
    gap = max(1, width - left_w - right_w)
    return (
        seg_row(left, left_w, reset=pal.reset)
        + " " * gap
        + seg_row(right, right_w, reset=pal.reset)
    )


def _nasa_gate_card(st: State, pal: Palette, cols: int, tick: int) -> list[str]:
    card_w = min(max(cols - 4, 32), 64)
    if card_w > cols:
        card_w = cols
    mask = "•" * len(st.nasa_pw)
    cursor = "█" if (tick // 3) % 2 == 0 else " "
    if mask:
        field = [(mask + cursor, pal.style(NASA_WHITE, bold=True))]
    else:
        field = [
            (cursor, pal.style(NASA_WHITE, bold=True)),
            ("  " + t("输入访问码"), pal.style(NASA_DIM, dim=True)),
        ]
    if st.nasa_pw_error:
        error_text = t(st.nasa_pw_error)
        if text_width(error_text) > card_w - 6:
            error_text = t("拒绝访问")
        note = [(error_text, pal.style(NASA_RED, bold=True))]
    else:
        note = [(t("提示 · 机构缩写"), pal.style(NASA_DIM, dim=True))]
    return [
        border_top(card_w, t("任务操作员访问"), pal, NASA_BLUE),
        box_row(
            [
                (_nasa_label(t("操作员"), 8), pal.style(C["muted"])),
                (t("近地轨道任务中心"), pal.style(NASA_WHITE, bold=True)),
            ],
            card_w,
            pal,
        ),
        box_row([], card_w, pal),
        box_row([(t("访问码"), pal.style(C["muted"]))], card_w, pal),
        box_row(field, card_w, pal),
        box_row(note, card_w, pal),
        border_bottom(card_w, pal),
    ]


def nasa_gate_frame(st: State, pal: Palette, cols: int, rows: int, tick: int = 0):
    """A NASA access portal: stars, the NASA wordmark and an access-code card."""
    content = []
    art_budget = max(0, rows - 10)
    if art_budget >= 3:
        art_width = min(cols, min(max(cols - 8, 34), 72))
        art = _nasa_title_art(rows, art_width)
        art = art[:art_budget]
        for row, line in enumerate(art):
            ratio = row / max(1, len(art) - 1)
            rgb = (
                round(54 + (214 - 54) * ratio),
                round(128 + (240 - 128) * ratio),
                round(255 - 18 * ratio),
            )
            content.append(pal.style(rgb, bold=True) + line.rstrip() + pal.reset)
        if rows >= 22:
            subtitle = cut_text(t("近 地 轨 道 任 务 中 心"), cols)
            content.append(pal.style(NASA_CYAN, bold=True) + subtitle + pal.reset)
        content.append("")
    elif rows >= 11:
        content.append(pal.style(NASA_BLUE, bold=True) + "N A S A" + pal.reset)
        content.append("")

    content.extend(_nasa_gate_card(st, pal, cols, tick))
    content.append("")
    hint = cut_text(t("回车认证 · Esc 返回 · TDRS-EAST"), cols)
    content.append(pal.style(NASA_DIM, dim=True) + hint + pal.reset)
    return _nasa_overlay(content, cols, rows, tick, pal)


def nasa_grant_frame(cols: int, rows: int, pal: Palette, plan: NasaLinkPlan, tick: int = 0):
    """A short, visual access-granted transition."""
    card_w = min(max(cols - 4, 32), 64)
    if card_w > cols:
        card_w = cols
    track_w = max(8, card_w - 6)
    pos = (tick * 3) % track_w
    track = [
        ("·" * pos, pal.style(NASA_DIM, dim=True)),
        ("◆", pal.style((251, 191, 36), bold=True)),
        ("·" * max(0, track_w - pos - 1), pal.style(NASA_DIM, dim=True)),
    ]
    content = [
        pal.style(NASA_BLUE, bold=True) + "N A S A" + pal.reset,
        seg_row(track, track_w, align="center", reset=pal.reset),
        "",
        border_top(card_w, t("授权通过"), pal, C["green"]),
        box_row(
            [(t("任务操作员已验证"), pal.style(NASA_WHITE, bold=True))],
            card_w,
            pal,
        ),
        box_row([(t("LEO 控制台已上线"), pal.style(NASA_CYAN, bold=True))], card_w, pal),
        border_bottom(card_w, pal),
        "",
        pal.style(NASA_DIM, dim=True)
        + cut_text(f"TDRS-EAST · {plan.craft} · {plan.station}", cols)
        + pal.reset,
    ]
    return _nasa_overlay(content, cols, rows, tick, pal)


def _nasa_header(st: State, pal: Palette, width: int, rows: int) -> list[str]:
    if width >= 62:
        left = [
            ("NASA", pal.style(NASA_BLUE, bold=True)),
            (" // " + t("近地轨道任务控制"), pal.style(NASA_WHITE, bold=True)),
        ]
        right = [(f"{st.nasa_craft} · {st.nasa_station}", pal.style(NASA_CYAN))]
    else:
        left = [
            ("NASA", pal.style(NASA_BLUE, bold=True)),
            (" // " + t("近地轨道任务控制"), pal.style(NASA_WHITE, bold=True)),
        ]
        right = []
    out = [_nasa_sides(left, right, width, pal)]
    if rows >= 24:
        if width >= 60:
            left = [(t("实时轨道遥测"), pal.style(C["muted"]))]
            left.append((" · TDRS-EAST", pal.style(NASA_DIM, dim=True)))
            right = [(f"{st.nasa_session} · " + t("链路 98%"), pal.style(NASA_DIM, dim=True))]
        else:
            left = [(t("实时轨道遥测"), pal.style(C["muted"]))]
            right = []
        out.append(_nasa_sides(left, right, width, pal))
    return out


def _nasa_footer(st: State, pal: Palette, width: int) -> str:
    message = "● " + t(st.nasa_message or "遥测链路正常")
    full_right = t("终端输入 exit 退出 · ^C 强制退出")
    if width >= 66:
        left_w = width - text_width(full_right) - 1
        left = [(cut_text(message, max(8, left_w)), pal.style(C["green"]))]
        right = [(full_right, pal.style(NASA_DIM, dim=True))]
        return _nasa_sides(left, right, width, pal)
    short_right = t("exit 退出")
    left_w = width - text_width(short_right) - 1
    if left_w >= 12:
        left = [(cut_text(message, left_w), pal.style(C["green"]))]
        right = [(short_right, pal.style(NASA_DIM, dim=True))]
        return _nasa_sides(left, right, width, pal)
    return seg_row([(cut_text(message, width), pal.style(C["green"]))], width, reset=pal.reset)


def _nasa_grid_segments(grid, styles, width: int, style_map) -> list[list[tuple[str, str]]]:
    rows = []
    for y in range(len(grid)):
        segments = []
        x = 0
        while x < width:
            style_id = styles[y][x]
            end = x + 1
            while end < width and styles[y][end] == style_id:
                end += 1
            segments.append(("".join(grid[y][x:end]), style_map.get(style_id, "")))
            x = end
        rows.append(segments)
    return rows


def _nasa_legend_rows(width: int, fleet: list[int], selected: int, pal: Palette):
    entries = []
    for pos, index in enumerate(fleet):
        sat = NASA_SATELLITES[index]
        entries.append((pos, index, f"{pos + 1} {sat.name}"))
    lines = []
    current = []
    used = 0
    for pos, index, text in entries:
        if text_width(text) > width:
            text = cut_text(text, width)
        item_w = text_width(text)
        add = item_w + (2 if current else 0)
        if current and used + add > width:
            lines.append(current)
            current = []
            used = 0
            add = item_w
        current.append((pos, index, text))
        used += add
    if current:
        lines.append(current)
    out = []
    for line in lines[:2]:
        segments = []
        for _pos, index, text in line:
            if segments:
                segments.append(("  ", pal.style(NASA_DIM, dim=True)))
            style = (
                pal.style((251, 191, 36), bold=True)
                if index == selected
                else pal.style(NASA_DIM, dim=True)
            )
            segments.append((text, style))
        out.append(segments)
    return out


def _nasa_orbit_segments(
    width: int,
    height: int,
    tick: int,
    pal: Palette,
    fleet=None,
    selected: int = -1,
):
    width = max(8, width)
    height = max(2, height)
    fleet = list(fleet or [])
    marker_limit = 7 if width >= 50 else 5 if width >= 28 else 3
    fleet = fleet[:marker_limit]
    legend_rows = _nasa_legend_rows(width, fleet, selected, pal) if height >= 7 else []
    legend_h = min(len(legend_rows), max(0, height - 3))
    separator_h = 1 if legend_h and height - legend_h >= 4 else 0
    orbit_h = max(3, height - legend_h - separator_h)
    grid = [[" "] * width for _ in range(orbit_h)]
    styles = [[None] * width for _ in range(orbit_h)]

    for y in range(orbit_h):
        for x in range(width):
            char = _nasa_star_char(y, x, tick)
            if char != " ":
                grid[y][x] = char
                styles[y][x] = "star"

    cx = (width - 1) / 2.0
    cy = (orbit_h - 1) / 2.0
    orbit_x = max(4.0, width / 2.0 - 2.5)
    orbit_y = max(0.8, (orbit_h - 1) / 2.0 - 0.2)

    # One ring per lane in use, so the fleet spreads across distinct tracks
    # instead of stacking on a single ellipse.
    lane_count = min(len(NASA_ORBIT_LANES), max(1, len(fleet)))
    for lane in range(lane_count):
        sx, sy, _speed, density, _color = NASA_ORBIT_LANES[lane]
        lx = orbit_x * sx
        ly = max(0.6, orbit_y * sy)
        for step in range(0, 360, density):
            angle = math.radians(step)
            x = round(cx + lx * math.cos(angle))
            y = round(cy + ly * math.sin(angle))
            if 0 <= x < width and 0 <= y < orbit_h:
                if grid[y][x] == " " or styles[y][x] == "star":
                    grid[y][x] = "·"
                    styles[y][x] = f"orbit{lane}"

    earth_x = max(2.0, min(width / 5.0, 9.0))
    earth_y = max(1.0, min(orbit_h / 4.0, 4.0))
    for y in range(orbit_h):
        for x in range(width):
            dx = (x - cx) / earth_x
            dy = (y - cy) / earth_y
            dist = dx * dx + dy * dy
            if dist <= 1.0:
                if dist < 0.35:
                    grid[y][x] = "▓"
                    styles[y][x] = "earth_core"
                elif dist < 0.72:
                    grid[y][x] = "▒"
                    styles[y][x] = "earth_mid"
                else:
                    grid[y][x] = "░"
                    styles[y][x] = "earth_edge"

    label = t("地球")
    if width >= int(earth_x * 2 + text_width(label)) and orbit_h >= 3:
        start = int(round(cx)) - text_width(label) // 2
        row = int(round(cy))
        x = start
        for char in label:
            char_w = char_width(char)
            if 0 <= x < width:
                grid[row][x] = char
                styles[row][x] = "label"
                for offset in range(1, char_w):
                    if x + offset < width:
                        grid[row][x + offset] = ""
                        styles[row][x + offset] = "label"
            x += char_w

    hits = []
    taken = set()
    for pos, catalog_index in enumerate(fleet):
        lane = pos % len(NASA_ORBIT_LANES)
        sx, sy, speed, _density, _color = NASA_ORBIT_LANES[lane]
        slot = pos // len(NASA_ORBIT_LANES)
        angle = lane * 1.25 + tick * speed + slot * 2.05
        lx = orbit_x * sx
        ly = max(0.6, orbit_y * sy)
        sat_x = round(cx + lx * math.cos(angle))
        sat_y = round(cy + ly * math.sin(angle))
        marker = f"[{pos + 1}]" if width >= 18 else str(pos + 1)
        mw = len(marker)
        start = sat_x - text_width(marker) // 2
        # keep markers apart: nudge sideways until a free slot is found
        best = None
        for shift in (0, mw, -mw, 2 * mw, -2 * mw, 3 * mw, -3 * mw):
            cand = start + shift
            if cand < 0 or cand + mw > width:
                continue
            if all((cand + i, sat_y) not in taken for i in range(mw)):
                best = cand
                break
        if best is not None and 0 <= sat_y < orbit_h:
            for offset, char in enumerate(marker):
                grid[sat_y][best + offset] = char
                taken.add((best + offset, sat_y))
                styles[sat_y][best + offset] = (
                    "sat_selected" if catalog_index == selected else "satellite"
                )
            hits.append((best, sat_y, mw, catalog_index))

    style_map = {
        None: "",
        "star": pal.style(NASA_STAR, dim=True),
        "earth_edge": pal.style((35, 92, 158)),
        "earth_mid": pal.style((48, 121, 196)),
        "earth_core": pal.style((72, 158, 228)),
        "label": pal.style(NASA_WHITE, bold=True),
        "satellite": pal.style((251, 191, 36), bold=True),
        "sat_selected": pal.style(NASA_WHITE, bold=True, bg=(18, 70, 140)),
    }
    for lane, (_sx, _sy, _speed, _density, color) in enumerate(NASA_ORBIT_LANES):
        style_map[f"orbit{lane}"] = pal.style(color, dim=True)
    rows = _nasa_grid_segments(grid, styles, width, style_map)
    if legend_h:
        if separator_h and len(rows) < height - legend_h:
            rows.append([])
        rows.extend(legend_rows[:legend_h])
    while len(rows) < height:
        rows.append([])
    return rows[:height], hits


def _nasa_bar(ratio: float, width: int) -> str:
    width = max(1, width)
    filled = round(max(0.0, min(1.0, ratio)) * width)
    return "▰" * filled + "▱" * (width - filled)


def _nasa_signal_rows(width: int, height: int, tick: int, pal: Palette):
    """A calm animated S-band waterfall for the spare telemetry space."""
    ramp = " ·:░▒▓"
    rows = []
    for y in range(max(0, height)):
        chars = []
        for x in range(max(1, width)):
            value = (
                math.sin(x * 0.22 + tick * 0.15 + y * 0.47)
                + math.sin(x * 0.09 - tick * 0.07 + y * 0.31)
                + 2.0
            ) / 4.0
            index = int(max(0.0, min(1.0, value)) * (len(ramp) - 1))
            chars.append(ramp[index])
        rows.append([("".join(chars), pal.style((42, 112, 190), dim=True))])
    return rows


def _nasa_telemetry_segments(st: State, width: int, pal: Palette, height: int = 0):
    width = max(10, width)
    sat = _nasa_primary_satellite(st)
    phase = st.nasa_tick / 18.0
    altitude = sat.altitude + 2.8 * math.sin(phase * 0.9 + 0.4)
    velocity = sat.velocity + 0.006 * math.cos(phase * 1.2)
    inclination = sat.inclination + 0.03 * math.sin(phase * 0.4)
    signal = 0.94 + 0.04 * math.sin(phase * 1.6)
    solar = 18.7 + 0.5 * math.sin(phase * 0.7)
    aos = 12 + (st.nasa_tick // 20) % 47
    los = 8 + (st.nasa_tick // 23) % 53
    pass_ratio = ((st.nasa_tick * 0.7) % 100) / 100.0

    bar_w = max(4, min(14, width - 14))
    signal_color = C["green"] if signal >= 0.9 else C["amber"]

    def gauge(label: str, value: str, ratio: float, color) -> list[tuple[str, str]]:
        return [
            (_nasa_label(label, 4), pal.style(C["muted"])),
            (f"{value:>9}", pal.style(NASA_WHITE, bold=True)),
            (" ", ""),
            (_nasa_bar(ratio, bar_w), pal.style(color)),
        ]

    rows = [
        gauge(t("高度"), f"{altitude:.1f}km", min(1.0, altitude / 1400.0), NASA_CYAN),
        gauge(t("速度"), f"{velocity:.2f}km/s", (velocity - 7.0) / 0.8, C["green"]),
        gauge(t("信号"), f"{signal * 100:.0f}%", signal, signal_color),
        gauge(t("过境"), f"{pass_ratio * 100:.0f}%", pass_ratio, C["amber"]),
        gauge(t("倾角"), f"{inclination:.1f}°", inclination / 100.0, C["violet"]),
        gauge(t("太阳"), f"{solar:.1f}A", solar / 30.0, C["amber"]),
    ]
    ground_label = _nasa_label(t("地面站"), 8)
    if width >= 33:
        aos_text = f" · AOS 00:{aos:02d}"
        los_text = f" · LOS 00:{los:02d}"
        ground = [
            (ground_label, pal.style(C["muted"])),
            (st.nasa_station, pal.style(NASA_WHITE)),
            (aos_text, pal.style(NASA_DIM, dim=True)),
        ]
        if width >= text_width(ground_label + st.nasa_station + aos_text + los_text):
            ground.append((los_text, pal.style(NASA_DIM, dim=True)))
        rows.append(ground)
    else:
        rows.append(
            [
                (ground_label, pal.style(C["muted"])),
                (st.nasa_station, pal.style(NASA_WHITE)),
            ]
        )
        rows.append(
            [
                ("AOS  ", pal.style(C["muted"])),
                (f"00:{aos:02d}", pal.style(NASA_CYAN)),
            ]
        )
    if height:
        spare = height - len(rows)
        if spare >= 4:
            rows.append([])
            rows.append([(t("S 波段信号"), pal.style(C["muted"]))])
            wave_h = min(16, spare - 2)
            rows.extend(_nasa_signal_rows(width, wave_h, st.nasa_tick, pal))
    return rows


def _nasa_detail_segments(st: State, sat: NasaSatellite, width: int, pal: Palette):
    width = max(10, width)
    name = _nasa_satellite_name(sat)
    kind = sat.kind_en if LANG == "en" else sat.kind_zh
    operator = sat.operator_en if LANG == "en" else sat.operator_zh
    status = sat.status_en if LANG == "en" else sat.status_zh
    summary = sat.summary_en if LANG == "en" else sat.summary_zh
    operator_label = t("运营方") + " "
    rows = [
        [(cut_text(name, width), pal.style(NASA_WHITE, bold=True))],
        [
            (t("编号") + " ", pal.style(C["muted"])),
            (sat.norad, pal.style(NASA_WHITE)),
            (" · " + kind, pal.style(NASA_CYAN)),
        ],
        [
            (t("高度") + " ", pal.style(C["muted"])),
            (f"{sat.altitude:.0f} km", pal.style(NASA_WHITE)),
            ("  " + t("速度") + " ", pal.style(C["muted"])),
            (f"{sat.velocity:.2f} km/s", pal.style(NASA_WHITE)),
        ],
        [
            (t("倾角") + " ", pal.style(C["muted"])),
            (f"{sat.inclination:.2f}°", pal.style(NASA_WHITE)),
            ("  " + t("周期") + " ", pal.style(C["muted"])),
            (f"{sat.period:.1f} min", pal.style(NASA_WHITE)),
        ],
        [
            (operator_label, pal.style(C["muted"])),
            (
                cut_text(operator, max(1, width - text_width(operator_label))),
                pal.style(NASA_WHITE),
            ),
        ],
        [
            (t("状态") + " ", pal.style(C["muted"])),
            (status, pal.style(C["green"], bold=True)),
        ],
        [],
    ]
    for line in _nasa_wrap(summary, width):
        rows.append([(line, pal.style(C["muted"]))])
    return rows


def _nasa_terminal_segments(st: State, width: int, pal: Palette, height: int = 0):
    width = max(8, width)
    height = max(1, height)
    log_slots = max(0, height - 1)
    logs = [str(line) for line in (st.nasa_log or [])[-log_slots:]] if log_slots else []
    rows = [
        [(cut_text(line, width), pal.style(NASA_DIM, dim=True))]
        for line in logs
    ]
    while len(rows) < height - 1:
        rows.append([])
    cursor = "█" if (st.nasa_tick // 3) % 2 == 0 else " "
    rows.append(
        [
            ("NASA> ", pal.style(NASA_CYAN, bold=True)),
            (st.nasa_cmd, pal.style(NASA_WHITE)),
            (cursor, pal.style(NASA_WHITE, bold=True)),
        ]
    )
    return rows[:height]


def _nasa_panel(title: str, width: int, height: int, pal: Palette, accent, rows):
    width = max(12, width)
    height = max(2, height)
    inner_h = height - 2
    lines = [border_top(width, title, pal, accent)]
    usable = list(rows)[:inner_h]
    for row in usable:
        lines.append(box_row(row, width, pal))
    for _ in range(inner_h - len(usable)):
        lines.append(box_row([], width, pal))
    lines.append(border_bottom(width, pal))
    return lines


def build_nasa_frame(st: State, pal: Palette, cols: int, rows: int, phase: float = 0.0):
    """The visual LEO dashboard: orbit, satellite detail, telemetry and terminal."""
    width = min(max(cols - 1, 36), 110)
    margin_len = max(0, (cols - width) // 2)
    margin = " " * margin_len
    header = _nasa_header(st, pal, width, rows)
    blank_after = 1 if rows >= 18 else 0
    main_h = max(4, rows - len(header) - 1 - blank_after)
    tick = st.nasa_tick
    fleet = _nasa_active_fleet(st)
    selected_sat = _nasa_selected_satellite(st)
    selected = st.nasa_selected if selected_sat else -1
    orbit_title = t("轨道视窗 · 点击卫星")
    telemetry_title = t("遥测")
    detail_title = t("卫星详情 · 点击空白返回")
    terminal_title = t("命令行终端 · 输入 exit 退出")
    orbit_inner_w = 0
    orbit_inner_h = 0
    orbit_hits = []

    if width >= 76 and main_h >= 9:
        left_w = max(40, min(width - 31, int(width * 0.60)))
        right_w = width - left_w - 1
        orbit_inner_w = max(8, left_w - 6)
        orbit_inner_h = max(3, main_h - 2)
        orbit_rows, orbit_hits = _nasa_orbit_segments(
            orbit_inner_w, orbit_inner_h, tick, pal, fleet, selected
        )
        left = _nasa_panel(
            orbit_title,
            left_w,
            main_h,
            pal,
            NASA_BLUE,
            orbit_rows,
        )
        term_h = min(max(5, main_h // 3), 10, max(4, main_h - 5))
        top_h = main_h - term_h
        if selected_sat:
            top_title = detail_title
            top_content = _nasa_detail_segments(st, selected_sat, right_w - 6, pal)
        else:
            top_title = telemetry_title
            top_content = _nasa_telemetry_segments(st, right_w - 6, pal, top_h - 2)
        right_top = _nasa_panel(
            top_title,
            right_w,
            top_h,
            pal,
            NASA_CYAN,
            top_content,
        )
        right_term = _nasa_panel(
            terminal_title,
            right_w,
            term_h,
            pal,
            C["green"],
            _nasa_terminal_segments(st, right_w - 6, pal, term_h - 2),
        )
        right = right_top + right_term
        main = [left_line + " " + right_line for left_line, right_line in zip(left, right)]
    else:
        term_h = min(max(5, main_h // 3), 8, max(4, main_h - 8))
        remaining = main_h - term_h
        telemetry_h = min(max(5, remaining // 2), max(4, remaining - 4))
        orbit_h = remaining - telemetry_h
        if orbit_h < 4:
            orbit_h = 4
            telemetry_h = max(4, remaining - orbit_h)
        orbit_inner_w = max(8, width - 6)
        orbit_inner_h = max(2, orbit_h - 2)
        orbit_rows, orbit_hits = _nasa_orbit_segments(
            orbit_inner_w, orbit_inner_h, tick, pal, fleet, selected
        )
        main = _nasa_panel(
            orbit_title,
            width,
            orbit_h,
            pal,
            NASA_BLUE,
            orbit_rows,
        )
        if selected_sat:
            top_title = detail_title
            top_content = _nasa_detail_segments(st, selected_sat, width - 6, pal)
        else:
            top_title = telemetry_title
            top_content = _nasa_telemetry_segments(st, width - 6, pal, telemetry_h - 2)
        main += _nasa_panel(
            top_title,
            width,
            telemetry_h,
            pal,
            NASA_CYAN,
            top_content,
        )
        main += _nasa_panel(
            terminal_title,
            width,
            term_h,
            pal,
            C["green"],
            _nasa_terminal_segments(st, width - 6, pal, term_h - 2),
        )

    out = header + main
    if blank_after:
        out.append("")
    out.append(_nasa_footer(st, pal, width))
    pad = 0
    if len(out) < rows:
        pad = (rows - len(out)) // 2
        out = [""] * pad + out
    out = out[:rows]

    orbit_hits = [
        hit for hit in orbit_hits if 0 <= hit[1] < orbit_inner_h
    ]
    base_row = pad + len(header) + 1
    base_col = margin_len + 3
    st.nasa_hits = [
        (base_col + x, base_row + y, w, catalog_index)
        for x, y, w, catalog_index in orbit_hits
    ]
    st.nasa_orbit_rect = (base_col, base_row, orbit_inner_w, orbit_inner_h)
    return [margin + line for line in out]


def activate_nasa(st: State, plan: NasaLinkPlan | None = None, rng=None) -> None:
    rng = rng or random
    plan = plan or make_nasa_plan(rng)
    primary = _nasa_satellite_index(plan.craft)
    pool = [index for index in range(len(NASA_SATELLITES)) if index != primary]
    if hasattr(rng, "shuffle"):
        rng.shuffle(pool)
    else:
        random.shuffle(pool)
    st.moss = False
    st.nasa_login = False
    st.nasa = True
    st.nasa_pw = ""
    st.nasa_pw_error = ""
    st.nasa_craft = NASA_SATELLITES[primary].name
    st.nasa_station = plan.station
    st.nasa_session = plan.session
    st.nasa_message = rng.choice(NASA_MESSAGES)
    st.nasa_tick = 0
    st.nasa_fleet = [primary] + pool[:6]
    st.nasa_selected = -1
    st.nasa_cmd = ""
    st.nasa_log = [t("终端已连接 · 输入 exit 退出")]
    st.nasa_hits = []
    st.nasa_orbit_rect = (0, 0, 0, 0)


def deactivate_nasa(st: State, pal: Palette) -> None:
    """Leave the NASA console and restore the calculator backdrop."""
    st.nasa = False
    st.nasa_login = False
    st.nasa_pw = ""
    st.nasa_pw_error = ""
    st.nasa_tick = 0
    st.nasa_selected = -1
    st.nasa_cmd = ""
    st.nasa_log = []
    st.nasa_hits = []
    st.nasa_orbit_rect = (0, 0, 0, 0)
    if st.nasa_backdrop is not None:
        pal.backdrop = st.nasa_backdrop
    st.nasa_backdrop = None


def _handle_nasa_key(key: str | None, st: State) -> bool:
    """Handle the bottom-right terminal; return True when told to exit."""
    if key == "esc":
        if st.nasa_selected >= 0:
            st.nasa_selected = -1
            st.nasa_log.append(t("已返回遥测"))
            del st.nasa_log[:-40]
        return False
    if key == "enter":
        raw = st.nasa_cmd.strip()
        st.nasa_cmd = ""
        if not raw:
            return False
        command = raw.lower()
        if command in ("exit", "quit"):
            return True
        if command == "help":
            st.nasa_log.append(
                t("命令：exit 退出 · help 帮助 · status 状态 · clear 清屏")
            )
        elif command == "status":
            sat = _nasa_selected_satellite(st) or _nasa_primary_satellite(st)
            kind = sat.kind_en if LANG == "en" else sat.kind_zh
            st.nasa_log.append(
                tf("当前卫星：{name}", name=_nasa_satellite_name(sat))
            )
            st.nasa_log.append(
                f"NORAD {sat.norad} · {kind} · {sat.altitude:.0f} km"
            )
        elif command == "clear":
            st.nasa_log = []
        else:
            st.nasa_log.append(tf("未知命令：{cmd}", cmd=raw))
        del st.nasa_log[:-40]
        return False
    if key == "backspace":
        st.nasa_cmd = st.nasa_cmd[:-1]
        return False
    if (
        key is not None
        and len(key) == 1
        and key.isprintable()
        and not key.startswith("ctrl")
    ):
        if len(st.nasa_cmd) < 90:
            st.nasa_cmd += key
    return False


def _handle_nasa_mouse(key: str, st: State) -> bool:
    """Select a numbered satellite, or click empty orbit space to clear it."""
    try:
        _prefix, button, x, y, action = key.split(":")
        button = int(button)
        x = int(x)
        y = int(y)
    except (AttributeError, TypeError, ValueError):
        return False
    if action != "press" or button != 0:
        return False
    for hit_x, hit_y, hit_w, catalog_index in st.nasa_hits:
        if hit_x <= x < hit_x + hit_w and hit_y <= y < hit_y + 1:
            st.nasa_selected = catalog_index
            sat = NASA_SATELLITES[catalog_index]
            st.nasa_log.append(
                tf("已选择卫星：{name}", name=_nasa_satellite_name(sat))
            )
            del st.nasa_log[:-40]
            return True
    orbit_x, orbit_y, orbit_w, orbit_h = st.nasa_orbit_rect
    if (
        orbit_w > 0
        and orbit_h > 0
        and orbit_x <= x < orbit_x + orbit_w
        and orbit_y <= y < orbit_y + orbit_h
    ):
        if st.nasa_selected >= 0:
            st.nasa_selected = -1
            st.nasa_log.append(t("已返回遥测"))
            del st.nasa_log[:-40]
        return True
    return False


def nasa_connect(
    st: State,
    pal: Palette,
    reader=None,
    rng=None,
) -> NasaLinkPlan:
    """Show a short access-granted transition and return the pass identity."""
    pal.backdrop = NASA_BG
    plan = make_nasa_plan(rng)
    sys.stdout.write("\x1b]0;NASA // LEO UPLINK\x07")
    sys.stdout.flush()
    first = True
    for tick in range(12):
        cols, rows = term_size()
        present(nasa_grant_frame(cols, rows, pal, plan, tick), pal, first=first)
        first = False
        _moss_wait(reader, 0.06)
    return plan


def nasa_start(st: State, pal: Palette, reader=None, rng=None) -> bool:
    """Open the NASA access gate; the access code is ``nasa``."""
    if reader is None:
        return False
    st.buffer = ""
    st.cursor = 0
    st.error = ""
    st.notice = ""
    st.help_open = False
    st.shimmer = 0.0
    st.moss = False
    st.nasa = False
    st.nasa_login = True
    st.nasa_pw = ""
    st.nasa_pw_error = ""
    st.nasa_tick = 0
    reset_navigation(st)
    st.nasa_backdrop = pal.backdrop
    pal.backdrop = NASA_BG
    sys.stdout.write("\x1b]0;NASA // ACCESS PORTAL\x07")
    sys.stdout.flush()
    first = True
    while True:
        cols, rows = term_size()
        present(nasa_gate_frame(st, pal, cols, rows, st.nasa_tick), pal, first=first)
        first = False
        key = reader.poll(0.18)
        if key is None:
            st.nasa_tick += 1
            continue
        if key == "ctrl+c":
            raise SystemExit
        if key == "esc":
            st.nasa_login = False
            st.nasa_pw = ""
            st.nasa_pw_error = ""
            st.nasa_tick = 0
            if st.nasa_backdrop is not None:
                pal.backdrop = st.nasa_backdrop
            st.nasa_backdrop = None
            sys.stdout.write("\x1b]0;NEBULA CALC\x07")
            sys.stdout.flush()
            return False
        if key == "enter":
            if st.nasa_pw.strip().lower() == NASA_CODE:
                break
            st.nasa_pw_error = "拒绝访问 · 访问码无法识别"
            st.nasa_pw = ""
            st.nasa_tick += 1
            continue
        if key == "backspace":
            st.nasa_pw = st.nasa_pw[:-1]
            st.nasa_pw_error = ""
            st.nasa_tick += 1
            continue
        if len(key) == 1 and key.isprintable() and not key.startswith("ctrl"):
            if len(st.nasa_pw) < 24:
                st.nasa_pw += key
                st.nasa_pw_error = ""
        st.nasa_tick += 1

    st.nasa_login = False
    plan = nasa_connect(st, pal, reader, rng)
    activate_nasa(st, plan, rng)
    sys.stdout.write("\x1b]0;NASA // LEO\x07")
    sys.stdout.flush()
    return True


# --------------------------------------------------------------------------
# easter egg: A-share market terminal
# --------------------------------------------------------------------------
#
# Everything here is simulated and memory-only. Prices wander deterministically
# with the frame counter so a redraw never jumps, and nothing touches the
# session file. Red means UP and green means DOWN — the A-share convention.

STOCK_TRIGGER = "stock"
STOCK_ALIASES = ("a股", "股市")
STOCK_BG = (6, 9, 14)
STOCK_PANEL = (19, 27, 39)
STOCK_PANEL_HI = (33, 52, 76)
STOCK_UP = (255, 92, 106)
STOCK_DOWN = (0, 222, 122)
STOCK_FLAT = (160, 172, 188)
STOCK_GOLD = (252, 210, 92)
STOCK_CYAN = (116, 224, 246)
STOCK_TEXT = (238, 243, 252)
STOCK_MUTED = (158, 176, 200)
STOCK_BORDER = (80, 102, 132)
STOCK_HEAD = (132, 202, 255)
STOCK_CODE = (172, 200, 228)
STOCK_PAGE_SIZE = 8
SPARK_CHARS = "▁▂▃▄▅▆▇█"

# code, name, reference price, reference change, volume (10k lots), P/E
STOCK_UNIVERSE = (
    ("600519", "贵州茅台", 1682.00, 0.0234, 12.8, 28.4),
    ("300750", "宁德时代", 213.45, -0.0112, 45.2, 21.7),
    ("601318", "中国平安", 52.36, 0.0087, 88.6, 9.3),
    ("000858", "五粮液", 138.90, 0.0156, 31.4, 17.8),
    ("002594", "比亚迪", 256.78, -0.0234, 52.1, 24.6),
    ("600036", "招商银行", 35.42, 0.0045, 96.3, 6.8),
    ("688981", "中芯国际", 58.30, 0.0456, 73.9, 62.1),
    ("601899", "紫金矿业", 17.85, -0.0067, 121.5, 14.2),
    ("000333", "美的集团", 68.20, 0.0123, 38.7, 12.9),
    ("600900", "长江电力", 28.90, 0.0021, 64.2, 19.5),
)
STOCK_INDICES = (
    ("上证指数", "上证", 3284.16, 0.0083),
    ("深证成指", "深证", 10412.55, 0.0124),
    ("创业板指", "创业板", 2078.90, -0.0041),
    ("恒生指数", "恒指", 19234.70, 0.0067),
)
STOCK_NEWS = (
    "北向资金净流入 42.6 亿",
    "算力板块领涨，CPO 概念活跃",
    "两市成交额突破 1.2 万亿",
    "白酒板块回调，机构称长期逻辑未变",
    "新能源车销量同比 +28%",
    "券商：震荡市中关注高股息",
)
STOCK_SECTORS = (
    ("算力", 0.0342),
    ("白酒", -0.0121),
    ("新能源", 0.0089),
    ("半导体", 0.0215),
)


def is_stock_trigger(text: str) -> bool:
    value = text.strip().lower()
    return value == STOCK_TRIGGER or value in STOCK_ALIASES


def _stock_wave(seed: int, tick: int) -> float:
    return (math.sin(tick * 0.13 + seed * 1.7) * 0.0032
            + math.sin(tick * 0.047 + seed * 0.9) * 0.0016)


def _stock_quote(index: int, tick: int) -> tuple[float, float, float]:
    """Return (price, change ratio, delta) for one catalogue entry."""
    _code, _name, base, change, _volume, _pe = STOCK_UNIVERSE[index]
    change = change + _stock_wave(index, tick)
    price = base * (1.0 + change)
    return price, change, price - base


def _stock_index_quote(index: int, tick: int) -> tuple[float, float]:
    _name, _short, base, change = STOCK_INDICES[index]
    change = change + _stock_wave(index + 20, tick) * 0.6
    return base * (1.0 + change), change


def _stock_spark(seed: int, tick: int, width: int, change: float = 0.0) -> str:
    """Intraday sparkline: drifts the way the stock is trading, with light noise."""
    if width <= 0:
        return ""
    vals = []
    for i in range(width):
        progress = i / max(1, width - 1)
        drift = change * 55.0 * (progress - 0.5)
        noise = (math.sin(tick * 0.17 + i * 0.85 + seed * 1.3) * 0.18
                 + math.sin(tick * 0.061 + i * 0.31 + seed) * 0.10)
        vals.append(drift + noise)
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    return "".join(SPARK_CHARS[int((v - lo) / span * 7)] for v in vals)


def _stock_color(change: float, pal: Palette, bold: bool = False) -> str:
    if change > 0:
        return pal.style(STOCK_UP, bold=bold)
    if change < 0:
        return pal.style(STOCK_DOWN, bold=bold)
    return pal.style(STOCK_FLAT, bold=bold)


def _stock_volume_text(volume: float) -> str:
    """The catalogue stores volume in 10k lots; spell it out per language."""
    if LANG == "en":
        return "%.0fk" % (volume * 10.0)
    return "%.1f万" % volume


def _stock_sign(change: float) -> str:
    return "▲" if change > 0 else ("▼" if change < 0 else "—")


def _stock_pct(change: float) -> str:
    return "%+.2f%%" % (change * 100.0)


def _stock_pad(text: str, width: int) -> str:
    text = cut_text(text, max(1, width), "…")
    return text + " " * max(0, width - text_width(text))


def _stock_pad_r(text: str, width: int) -> str:
    """Right-align numbers so the decimal points line up down the column."""
    text = cut_text(text, max(1, width), "…")
    return " " * max(0, width - text_width(text)) + text


def _stock_center(text: str, width: int) -> str:
    pad = max(0, width - text_width(text))
    left = pad // 2
    return " " * left + text + " " * (pad - left)


def _stock_columns(cols: int) -> list[int]:
    # 6 separators sit between the 7 columns, so leave room for them too.
    spark = max(8, min(20, cols - 70))
    widths = [8, 14, 12, 11, 11, 10, spark]
    total = sum(widths)
    if total + len(widths) - 1 > cols - 2:
        factor = (cols - 2 - (len(widths) - 1)) / total
        # Keep the code column wide enough that it never collides with the name.
        widths = [max(7 if i == 0 else 3, int(w * factor)) for i, w in enumerate(widths)]
    return widths


def _stock_page_size(rows: int) -> int:
    """Short terminals show fewer names so the summary blocks still fit."""
    return max(4, min(10, rows - 20))


def _stock_fill(lines: list[str], cols: int, rows: int) -> list[str]:
    while len(lines) < rows:
        lines.append(" " * cols)
    return lines[:rows]


def build_stock_frame(st: State, pal: Palette, cols: int, rows: int) -> list[str]:
    """Draw the watchlist. Pure: same state and tick always produce the same frame."""
    tick = st.stock_tick
    widths = _stock_columns(cols)
    table_w = sum(widths) + len(widths) - 1
    left = max(0, (cols - table_w) // 2)
    rule = pal.style(STOCK_BORDER) + "─" * cols

    title = t("A股行情终端")
    lines = [
        " " * (max(0, cols - text_width(title)) // 2) + gradient(title, pal, tick * 0.02),
        _stock_center(pal.style(STOCK_MUTED) + t("模拟行情 · 非实时数据"), cols),
        "",
        rule,
    ]

    # Index strip: four across on wide terminals, two rows of two on narrow ones.
    per_row = 4 if (cols - 6) // 4 >= 20 else 2
    cell_w = max(1, (cols - 6) // per_row)
    for row_start in range(0, len(STOCK_INDICES), per_row):
        index_line = ""
        for i in range(row_start, min(row_start + per_row, len(STOCK_INDICES))):
            price, change = _stock_index_quote(i, tick)
            label = t(STOCK_INDICES[i][1])
            # Narrow cells drop the arrow and a decimal place instead of clipping.
            compact = cell_w < text_width(label) + 16
            price_text = format(price, ".1f" if compact else ".2f")
            arrow = "" if compact else _stock_sign(change)
            value = "%s %s %s%s" % (label, price_text, arrow, _stock_pct(change))
            if text_width(value) <= cell_w:
                body = (pal.style(STOCK_TEXT, bold=True) + label + " "
                        + pal.style(STOCK_GOLD, bold=True) + price_text + " "
                        + _stock_color(change, pal, bold=True) + arrow + _stock_pct(change))
                body += " " * (cell_w - text_width(value))
            else:
                body = _stock_color(change, pal) + _stock_pad(value, cell_w)
            index_line += body + "  "
        lines.append(index_line)
    lines.append(rule)

    # Header row: bright, with its own underline so it separates from the data.
    headers = ("代码", "名称", "现价", "涨跌幅", "涨跌额", "成交量", "分时")
    right_cols = {2, 3, 4, 5}
    header = " ".join((_stock_pad_r if i in right_cols else _stock_pad)(t(h), w)
                      for i, (h, w) in enumerate(zip(headers, widths)))
    lines.append(" " * left + pal.style(STOCK_HEAD, bold=True) + header)
    lines.append(" " * left + pal.style(STOCK_BORDER) + "┄" * table_w)

    page_size = _stock_page_size(rows)
    page = st.stock_page
    start = page * page_size
    entries = STOCK_UNIVERSE[start:start + page_size]
    for offset, entry in enumerate(entries):
        index = start + offset
        price, change, delta = _stock_quote(index, tick)
        code, name, _base, _ref, volume, _pe = entry
        selected = index == st.stock_selected
        # Zebra striping keeps the eye on one row while scanning the table.
        bg = STOCK_PANEL_HI if selected else (STOCK_PANEL if offset % 2 else None)
        cells: list[str] = []

        def add(text: str, rgb, bold: bool = False, right: bool = False) -> None:
            width = widths[len(cells)]
            pad = _stock_pad_r if right else _stock_pad
            cells.append(pal.style(rgb, bold=bold, bg=bg) + pad(text, width))

        add(code, STOCK_CYAN if selected else STOCK_CODE, bold=selected)
        add(t(name), STOCK_TEXT, bold=True if selected else False)
        add(format(price, ",.2f"), STOCK_GOLD if selected else STOCK_TEXT,
            bold=selected, right=True)
        add(_stock_sign(change) + _stock_pct(change),
            STOCK_UP if change > 0 else (STOCK_DOWN if change < 0 else STOCK_FLAT),
            bold=True, right=True)
        add("%+.2f" % delta,
            STOCK_UP if delta > 0 else (STOCK_DOWN if delta < 0 else STOCK_FLAT),
            right=True)
        add(_stock_volume_text(volume), STOCK_MUTED, right=True)
        add(_stock_spark(index, tick, widths[6], change),
            STOCK_UP if change > 0 else (STOCK_DOWN if change < 0 else STOCK_FLAT))
        lines.append(" " * left + " ".join(cells))

    lines.append(rule)
    news = t(STOCK_NEWS[(tick // 10) % len(STOCK_NEWS)])
    lines.append(" " * left + pal.style(STOCK_UP, bold=True) + "● " + t("快讯") + "  "
                 + pal.style(STOCK_TEXT) + news)

    mood = 50.0 + 40.0 * math.sin(tick * 0.07)
    filled = max(0, min(10, int(mood / 10.0)))
    mood_color = (STOCK_UP if mood > 65 else
                  (STOCK_DOWN if mood < 35 else STOCK_FLAT))
    mood_text = t("贪婪") if mood > 65 else (t("恐慌") if mood < 35 else t("观望"))
    lines.append(" " * left + pal.style(STOCK_MUTED) + t("韭菜指数") + "  "
                 + pal.style(mood_color) + "█" * filled
                 + pal.style(STOCK_BORDER) + "░" * (10 - filled) + "  "
                 + pal.style(mood_color, bold=True) + mood_text)

    lines.append("")
    # Sector heat, two per line so it stays legible instead of running wide.
    half_w = max(26, min(30, cols // 3))
    lines.append(" " * left + pal.style(STOCK_HEAD, bold=True) + t("板块热度"))
    for i in range(0, len(STOCK_SECTORS), 2):
        blocks = []
        for j in range(i, min(i + 2, len(STOCK_SECTORS))):
            name, change = STOCK_SECTORS[j]
            wave = change + _stock_wave(40 + j, tick) * 0.5
            strength = min(6, max(1, int(abs(wave) * 190)))
            sector_color = STOCK_UP if wave > 0 else STOCK_DOWN
            bar = "█" * strength + "░" * (6 - strength)
            label = _stock_pad(t(name), 11)
            visible = 11 + 6 + 1 + 6
            block = (label + pal.style(sector_color) + bar + " "
                     + pal.style(sector_color, bold=True) + _stock_pct(wave))
            blocks.append(block + " " * max(0, half_w - visible))
        lines.append(" " * left + "".join(blocks))

    if rows >= 27:
        lines.append("")
    # Breadth: how many names are up / flat / down, as a proportional bar.
    total = 3500
    mood_ref = 50.0 + 40.0 * math.sin(tick * 0.07)
    up_n = int(total * mood_ref / 100.0)
    flat_n = 72
    down_n = max(0, total - up_n - flat_n)
    bar_w = 20
    up_w = max(0, round(bar_w * up_n / total))
    flat_w = max(0, round(bar_w * flat_n / total))
    down_w = max(0, bar_w - up_w - flat_w)
    lines.append(
        " " * left + pal.style(STOCK_MUTED) + t("涨跌家数") + "  "
        + pal.style(STOCK_UP) + "█" * up_w
        + pal.style(STOCK_FLAT) + "█" * flat_w
        + pal.style(STOCK_DOWN) + "█" * down_w + "  "
        + pal.style(STOCK_UP, bold=True) + format(up_n, ",") + "  "
        + pal.style(STOCK_FLAT, bold=True) + format(flat_n, ",") + "  "
        + pal.style(STOCK_DOWN, bold=True) + format(down_n, ",")
    )
    lines.append(
        " " * left + pal.style(STOCK_MUTED) + t("两市成交额") + "  "
        + pal.style(STOCK_GOLD, bold=True) + t("1.24万亿") + "    "
        + pal.style(STOCK_MUTED) + t("北向资金") + "  "
        + pal.style(STOCK_UP, bold=True) + t("+42.6亿")
    )

    hint = t("↑↓ 选股   ENTER 详情   ESC 返回")
    lines.append("")
    lines.append(_stock_center(pal.style(STOCK_MUTED) + hint, cols))
    return _stock_fill(lines, cols, rows)


def build_stock_detail_frame(st: State, pal: Palette, cols: int, rows: int) -> list[str]:
    """Draw a larger intraday view with a five-level order book."""
    tick = st.stock_tick
    index = st.stock_selected
    price, change, delta = _stock_quote(index, tick)
    code, name, base, _ref, volume, pe = STOCK_UNIVERSE[index]
    color = STOCK_UP if change > 0 else (STOCK_DOWN if change < 0 else STOCK_FLAT)
    rule = pal.style(STOCK_BORDER) + "─" * cols

    title = t("A股行情终端")
    lines = [
        " " * (max(0, cols - text_width(title)) // 2) + gradient(title, pal, tick * 0.02),
        "",
        _stock_center(pal.style(STOCK_CYAN, bold=True) + code + "   "
                      + pal.style(STOCK_TEXT, bold=True) + t(name), cols),
        _stock_center(pal.style(color, bold=True)
                      + format(price, ",.2f") + "   "
                      + _stock_sign(change) + _stock_pct(change) + "   "
                      + "%+.2f" % delta, cols),
        "",
        rule,
    ]

    # Intraday bars: a drifted random walk, so it reads like a real session
    # instead of a decorative sine wave. Seeded by the code, so it is stable.
    chart_w = min(cols - 8, 56)
    levels = max(4, min(8, rows - 19))
    rng = random.Random(0x5EED + index * 131)
    walk = 0.5
    raw = []
    for _ in range(chart_w):
        # Pull back toward the middle so the session has real dips and peaks.
        walk += (0.5 - walk) * 0.12 + (rng.random() - 0.5) * 0.42
        walk = max(0.06, min(0.94, walk))
        raw.append(walk)
    # Stretch the session to the full height so peaks and troughs both read.
    lo_v, hi_v = min(raw), max(raw)
    span_v = (hi_v - lo_v) or 1.0
    vals = [1 + round((v - lo_v) / span_v * (levels - 1)) for v in raw]
    offset = max(0, (cols - chart_w) // 2)
    # Bright top edge, dimmer body: an area chart rather than a solid block.
    top_style = pal.style(color, bold=True)
    body_style = pal.style(tuple(int(component * 0.42) for component in color))
    for level in range(levels, 0, -1):
        parts = []
        for v in vals:
            if v >= level:
                parts.append((top_style if v == level else body_style) + "█")
            else:
                parts.append(" ")
        lines.append(" " * offset + "".join(parts))
    lines.append(" " * offset + pal.style(STOCK_BORDER) + "─" * chart_w)
    lines.append(rule)

    # Five-level book: two tight columns, each with a depth bar.
    lines.append(" " + pal.style(STOCK_HEAD, bold=True) + t("五档盘口"))
    gap = 3
    cell_w = 23
    book_w = cell_w * 2 + gap
    book_left = max(2, (cols - book_w) // 2)
    ask_keys = ("卖五", "卖四", "卖三", "卖二", "卖一")
    bid_keys = ("买一", "买二", "买三", "买四", "买五")
    for row in range(5):
        ask_price = price * (1.0 + (5 - row) * 0.0011)
        bid_price = price * (1.0 - (row + 1) * 0.0011)
        ask_depth = 3 + (row * 2 + tick // 7) % 6
        bid_depth = 3 + (row * 3 + tick // 9) % 6
        left_cell = (_stock_pad(t(ask_keys[row]), 6)
                     + pal.style(STOCK_DOWN, bold=True) + format(ask_price, ",.2f") + " "
                     + pal.style(STOCK_DOWN) + "▇" * ask_depth
                     + pal.style(STOCK_BORDER) + "▁" * (8 - ask_depth))
        right_cell = (_stock_pad(t(bid_keys[row]), 6)
                      + pal.style(STOCK_UP, bold=True) + format(bid_price, ",.2f") + " "
                      + pal.style(STOCK_UP) + "▇" * bid_depth
                      + pal.style(STOCK_BORDER) + "▁" * (8 - bid_depth))
        lines.append(" " * book_left + left_cell + " " * gap + right_cell)

    lines.append(rule)
    high = base * (1.0 + abs(change) + 0.006)
    low = base * (1.0 - abs(change) - 0.004)
    amplitude = (high - low) / base * 100.0
    row1 = (pal.style(STOCK_MUTED) + t("今日最高") + " "
            + pal.style(STOCK_TEXT, bold=True) + format(high, ",.2f") + "   "
            + pal.style(STOCK_MUTED) + t("今日最低") + " "
            + pal.style(STOCK_TEXT, bold=True) + format(low, ",.2f") + "   "
            + pal.style(STOCK_MUTED) + t("振幅") + " "
            + pal.style(STOCK_GOLD, bold=True) + "%.2f%%" % amplitude)
    row2 = (pal.style(STOCK_MUTED) + t("成交量") + " "
            + pal.style(STOCK_TEXT, bold=True) + _stock_volume_text(volume) + "   "
            + pal.style(STOCK_MUTED) + t("换手率") + " "
            + pal.style(STOCK_TEXT, bold=True) + "%.2f%%" % (volume / 60.0) + "   "
            + pal.style(STOCK_MUTED) + t("市盈率") + " "
            + pal.style(STOCK_TEXT, bold=True) + "%.1f" % pe)
    lines.append(_stock_center(row1, cols))
    lines.append(_stock_center(row2, cols))

    hint = t("←→ 翻页   ENTER 返回列表   ESC 退出")
    lines.append("")
    lines.append(_stock_center(pal.style(STOCK_MUTED) + hint, cols))
    return _stock_fill(lines, cols, rows)


def stock_start(st: State, pal: Palette, reader=None) -> bool:
    """Open the A-share terminal. Esc backs out; ^C exits the whole program."""
    if reader is None:
        return False
    st.buffer = ""
    st.cursor = 0
    st.error = ""
    st.notice = ""
    st.help_open = False
    st.shimmer = 0.0
    st.moss = False
    st.nasa = False
    st.stock = True
    st.stock_tick = 0
    st.stock_selected = 0
    st.stock_page = 0
    st.stock_detail = False
    st.stock_backdrop = pal.backdrop
    pal.backdrop = STOCK_BG
    sys.stdout.write("\x1b]0;A-SHARE // MARKET TERMINAL\x07")
    sys.stdout.flush()

    first = True
    try:
        while True:
            cols, rows = term_size()
            frame = (build_stock_detail_frame(st, pal, cols, rows)
                     if st.stock_detail else build_stock_frame(st, pal, cols, rows))
            present(frame, pal, first=first)
            first = False
            key = reader.poll(0.16)
            if key is None:
                st.stock_tick += 1
                continue
            if key == "ctrl+c":
                raise SystemExit
            if key == "esc":
                if st.stock_detail:
                    st.stock_detail = False
                else:
                    return True
            elif key == "enter":
                st.stock_detail = not st.stock_detail
            elif key in ("up", "down", "left", "right"):
                size = _stock_page_size(rows)
                pages = max(1, (len(STOCK_UNIVERSE) + size - 1) // size)
                if key == "up":
                    st.stock_selected = max(0, st.stock_selected - 1)
                elif key == "down":
                    st.stock_selected = min(len(STOCK_UNIVERSE) - 1, st.stock_selected + 1)
                else:
                    step = -1 if key == "left" else 1
                    st.stock_page = (st.stock_page + step) % pages
                    st.stock_selected = min(len(STOCK_UNIVERSE) - 1, st.stock_page * size)
                st.stock_page = min(pages - 1, max(0, st.stock_selected // size))
            st.stock_tick += 1
    finally:
        st.stock = False
        st.stock_detail = False
        if st.stock_backdrop is not None:
            pal.backdrop = st.stock_backdrop
        st.stock_backdrop = None
        sys.stdout.write("\x1b]0;NEBULA CALC\x07")
        sys.stdout.flush()
    return True


def curse_line(text: str, pal: Palette, tick: int) -> str:
    """Recolour every visible character with a flickering red shade."""
    if not pal.enabled:
        return text
    out = []
    for index, ch in enumerate(text):
        if ch == " ":
            out.append(ch)
            continue
        seed = (tick * 1103515245 + index * 2654435761 + ord(ch) * 40503) & 0xFFFFFFFF
        roll = (seed >> 16) % 100
        if roll < 6:
            rgb = (255, 125, 95)
        elif roll < 18:
            rgb = (255, 62, 52)
        elif roll < 55:
            rgb = (222, 25, 35)
        elif roll < 84:
            rgb = (168, 10, 22)
        elif roll < 95:
            rgb = (112, 4, 14)
        else:
            rgb = (68, 0, 8)
        out.append(pal.fg(rgb) + ch)
    return "".join(out) + pal.reset if out else text


GLITCH_GLYPHS = "01!?/\\|[]{}<>#$%&*+=~^:;.,_-    "
GLITCH_WORDS = ("ERROR", "ERR", "NULL", "0x00", "SIGIL", "404", "FATAL", "NO SIGNAL")


def _glitch_plain(width: int, tick: int, row: int, density: float = 1.0, words: bool = True) -> str:
    if width <= 0:
        return ""
    rng = random.Random((tick * 131 + row * 977 + 0xBAD5EED) & 0xFFFFFFFF)
    out = []
    while len(out) < width:
        if density < 1.0 and rng.random() > density:
            out.append(" ")
            continue
        if words and rng.random() < 0.12:
            word = rng.choice(GLITCH_WORDS)
            for ch in word:
                if len(out) >= width:
                    break
                out.append(ch)
        else:
            out.append(rng.choice(GLITCH_GLYPHS))
    return "".join(out)


def _glitch_colored(
    width: int,
    tick: int,
    row: int,
    pal: Palette,
    density: float = 1.0,
    words: bool = True,
) -> str:
    text = _glitch_plain(width, tick, row, density, words)
    if not pal.enabled:
        return text
    shades = ((64, 0, 6), (88, 2, 9), (112, 5, 12), (138, 8, 16), (170, 12, 20))
    out = []
    for index, ch in enumerate(text):
        if ch == " ":
            out.append(ch)
            continue
        seed = (tick * 2654435761 + row * 40503 + index * 1103515245 + ord(ch) * 97) & 0xFFFFFFFF
        rgb = shades[(seed >> 16) % len(shades)]
        out.append(pal.fg(rgb) + ch)
    return "".join(out)


def _cursed_core(core: str, tick: int, row: int, pal: Palette) -> str:
    """Text stays bright; long blank areas inside panels become dim static."""
    parts = []
    for match in re.finditer(r" +|[^ ]+", core):
        run = match.group(0)
        if run[0] == " ":
            if len(run) >= 4:
                parts.append(_glitch_colored(len(run), tick, row, pal, 0.16, words=False))
            else:
                parts.append(run)
        else:
            parts.append(curse_line(run, pal, tick))
    return "".join(parts)


def _cursed_line(line: str, cols: int, tick: int, pal: Palette, row: int) -> str:
    """Keep the UI readable while filling its margins and empty space with red noise."""
    plain = ANSI_RE.sub("", line)
    core = plain.strip(" ")
    if not core:
        return _glitch_colored(cols, tick, row, pal)
    left = min(cols, len(plain) - len(plain.lstrip(" ")))
    if left + text_width(core) > cols:
        core = cut_text(core, max(0, cols - left))
    core_width = text_width(core)
    right = max(0, cols - left - core_width)
    return (
        _glitch_colored(left, tick, row, pal)
        + _cursed_core(core, tick, row, pal)
        + _glitch_colored(right, tick, row + 1, pal)
    )


def present_glitch(lines: list[str], pal: Palette, tick: int, first: bool = False) -> None:
    cols, rows = term_size()
    lines = list(lines)
    while len(lines) < rows:
        lines.append("")
    lines = lines[:rows]
    _emit(
        [_cursed_line(line, cols, tick, pal, row) for row, line in enumerate(lines)],
        pal,
        first,
    )


def _eye_screen(cols: int, rows: int) -> list[str]:
    eye = _art_block(_scale_art(ALL_SEEING_EYE_ART, max(1, cols - 2), max(1, rows)))
    if not eye:
        return [""] * rows
    screen = [""] * rows
    eye_w = max(len(line) for line in eye)
    left = max(0, (cols - eye_w) // 2)
    top = max(0, (rows - len(eye)) // 2)
    for index, line in enumerate(eye):
        if top + index >= rows:
            break
        screen[top + index] = " " * left + line
    return screen


def reset_navigation(st: State) -> None:
    st.hist_idx = None
    st.draft = ""
    st.notice = ""


def toggle_graph_mode(st: State) -> None:
    st.help_open = False
    st.error = ""
    if st.mode == "calc":
        st.mode = "graph"
        return
    if st.buffer.strip():
        try:
            parse_expression(st.buffer)
        except CalcError:
            pass
        else:
            st.plot_expr = st.buffer.strip()
    st.mode = "calc"
    st.buffer = ""
    st.cursor = 0
    reset_navigation(st)


def commit_graph(st: State) -> None:
    text = st.buffer.strip()
    if not text:
        return
    try:
        parse_expression(text)
    except CalcError as exc:
        st.error = str(exc)
        return
    st.plot_expr = text
    st.buffer = ""
    st.cursor = 0
    st.error = ""
    reset_navigation(st)


def zoom_graph(st: State, factor: float) -> None:
    xmin, xmax = plot_range(st)
    center = (xmin + xmax) / 2.0
    half = (xmax - xmin) * factor / 2.0
    half = max(1e-6, min(5e8, half))
    st.plot_xmin = center - half
    st.plot_xmax = center + half
    st.plot_custom_range = True
    st.error = ""


def insert_text(st: State, text: str) -> None:
    room = 240 - len(st.buffer)
    if not text or room <= 0:
        return
    text = text[:room]
    st.buffer = st.buffer[: st.cursor] + text + st.buffer[st.cursor :]
    st.cursor += len(text)
    st.error = ""
    reset_navigation(st)


def backspace(st: State) -> None:
    if st.cursor == 0:
        return
    st.buffer = st.buffer[: st.cursor - 1] + st.buffer[st.cursor :]
    st.cursor -= 1
    st.error = ""
    reset_navigation(st)


def delete_forward(st: State) -> None:
    if st.cursor >= len(st.buffer):
        return
    st.buffer = st.buffer[: st.cursor] + st.buffer[st.cursor + 1 :]
    st.error = ""
    reset_navigation(st)


def delete_word(st: State) -> None:
    cut = st.cursor
    while cut > 0 and st.buffer[cut - 1].isspace():
        cut -= 1
    while cut > 0 and not st.buffer[cut - 1].isspace():
        cut -= 1
    st.buffer = st.buffer[:cut] + st.buffer[st.cursor :]
    st.cursor = cut
    st.error = ""
    reset_navigation(st)


def paste_clipboard(st: State) -> None:
    text = read_clipboard()
    if not text:
        return
    cleaned = re.sub(r"[\r\n\t]+", " ", text)
    cleaned = "".join(ch for ch in cleaned if ch.isprintable()).strip()
    if cleaned:
        insert_text(st, cleaned)


def copy_result(st: State) -> None:
    if st.mode == "graph":
        expr = st.buffer.strip() or st.plot_expr or "sin(x)"
        text = f"f(x) = {expr}"
        if write_clipboard(text):
            st.notice = tf("已复制 {value}", value=cut_text(text, 32))
            st.error = ""
        else:
            st.error = t("复制失败：剪贴板不可用")
        return
    if st.buffer.strip():
        try:
            text = fmt_number(calc(st.buffer, st))
        except CalcError:
            st.error = t("没有可复制的结果")
            return
    elif st.last_ok:
        text = st.last_result
    else:
        st.error = t("没有可复制的结果")
        return
    if write_clipboard(text):
        st.notice = tf("已复制 {value}", value=cut_text(text, 32))
        st.error = ""
    else:
        st.error = t("复制失败：剪贴板不可用")


def autocomplete(st: State) -> None:
    match = re.search(r"[A-Za-z_]+$", st.buffer[: st.cursor])
    if not match:
        return
    prefix = match.group().lower()
    env = make_env(State())
    pool = sorted(name for name in env if name not in ("inf", "e", "m"))
    if prefix in env and callable(env[prefix]):
        candidates = [prefix]
    else:
        candidates = [
            name
            for name in pool
            if name.startswith(prefix) and name != prefix
        ]
        candidates.sort(key=lambda name: (len(name), name))
    if not candidates:
        return
    choice = candidates[0]
    start = match.start()
    suffix = ""
    if callable(env[choice]) and not st.buffer[st.cursor :].startswith("("):
        suffix = "("
    st.buffer = st.buffer[:start] + choice + suffix + st.buffer[st.cursor :]
    st.cursor = start + len(choice) + len(suffix)
    st.error = ""
    reset_navigation(st)


def recall_previous(st: State) -> None:
    if not st.history:
        return
    if st.hist_idx is None:
        st.draft = st.buffer
        st.hist_idx = len(st.history) - 1
    elif st.hist_idx > 0:
        st.hist_idx -= 1
    st.buffer = st.history[st.hist_idx][0]
    st.cursor = len(st.buffer)
    st.error = ""


def recall_next(st: State) -> None:
    if st.hist_idx is None:
        return
    if st.hist_idx < len(st.history) - 1:
        st.hist_idx += 1
        st.buffer = st.history[st.hist_idx][0]
    else:
        st.hist_idx = None
        st.buffer = st.draft
    st.cursor = len(st.buffer)
    st.error = ""


def current_value(st: State):
    expression = st.buffer.strip()
    if expression and not expression.startswith(":"):
        try:
            return calc(expression, st)
        except CalcError:
            return None
    return st.ans if st.last_ok else None


def _commit_result(st: State, raw: str, shown: str, value) -> None:
    """Route a command result through the same slot a normal calculation uses."""
    st.ans = value
    st.last_raw = raw
    st.last_result = shown
    st.last_ok = True
    st.error = ""
    st.history.append((raw, shown))
    del st.history[:-100]
    st.buffer = ""
    st.cursor = 0


def _split_unit_args(rest: str):
    """Split ':unit 10 km mi', ':unit 10km mi' and ':unit 10 km to mi' alike."""
    text = rest.replace("->", " ").replace("→", " ").replace("=", " ")
    text = re.sub(r"\bto\b", " ", text, flags=re.IGNORECASE)
    tokens = [tok for tok in re.split(r"\s+", text.strip()) if tok]
    if len(tokens) == 3:
        return tokens[0], tokens[1], tokens[2]
    if len(tokens) == 2:
        match = re.fullmatch(r"(.+?)([a-zA-Zµμ°℃℉㎡㎢/\u4e00-\u9fff]+)", tokens[0])
        if match:
            return match.group(1), match.group(2), tokens[1]
    return None


def run_command(text: str, st: State) -> None:
    raw = text[1:].strip()
    name, _, rest = raw.partition(" ")
    command = name.lower()
    rest = rest.strip()
    if command in ("help", "h", "?"):
        st.help_open = True
    elif command == "deg":
        st.angle = "DEG"
    elif command == "rad":
        st.angle = "RAD"
    elif command in ("clear", "cls"):
        st.history.clear()
        st.last_raw = ""
        st.last_result = ""
        st.last_ok = False
        st.ans = 0.0
    elif command == "mc":
        st.memory = None
    elif command in ("m+", "m-"):
        value = current_value(st)
        if value is None:
            raise CalcError(t("没有可存入记忆的数值"))
        st.memory = (st.memory or 0.0) + (value if command == "m+" else -value)
    elif command in ("plot", "graph"):
        if rest:
            parse_expression(rest)
            st.plot_expr = rest
            st.plot_custom_range = False
        st.mode = "graph"
        st.help_open = False
        st.error = ""
    elif command == "calc":
        st.mode = "calc"
        st.help_open = False
        st.error = ""
    elif command in ("range", "xrange"):
        parts = [part for part in re.split(r"[\s,]+", rest) if part]
        if len(parts) != 2:
            raise CalcError(t("用法：:range 最小值 最大值"))
        low = calc(parts[0], st)
        high = calc(parts[1], st)
        try:
            low = float(low)
            high = float(high)
        except OverflowError:
            raise CalcError(t("范围过大")) from None
        if not math.isfinite(low) or not math.isfinite(high) or low >= high:
            raise CalcError(t("范围需要 最小值 < 最大值"))
        if high - low > 1e9:
            raise CalcError(t("范围过大"))
        st.plot_xmin = low
        st.plot_xmax = high
        st.plot_custom_range = True
        st.mode = "graph"
        st.help_open = False
        st.error = ""
    elif command in ("resetgraph", "autorange"):
        st.plot_custom_range = False
        st.mode = "graph"
        st.help_open = False
        st.error = ""
    elif command in ("unit", "conv", "convert"):
        parsed = _split_unit_args(rest)
        if not parsed:
            raise CalcError(t("用法：:unit 数值 原单位 目标单位，例如 :unit 10 km mi"))
        value_text, source, target = parsed
        value = calc(value_text, st)
        result = convert_units(value, source, target)
        shown = f"{fmt_number(result)} {target}"
        _commit_result(st, text, shown, result)
    elif command in ("frac", "fraction"):
        if not rest:
            raise CalcError(t("用法：:frac 数值，例如 :frac 0.75"))
        value = calc(rest, st)
        _commit_result(st, text, fraction_text(value), value)
    elif command in ("sci", "science", "scientific"):
        if not rest:
            raise CalcError(t("用法：:sci 数值，例如 :sci 1.23e10"))
        value = calc(rest, st)
        _commit_result(st, text, sci_text(value), value)
    elif command in ("quit", "exit", "q"):
        raise SystemExit
    else:
        raise CalcError(tf("未知命令 :{name}", name=command))


def submit(st: State) -> None:
    text = st.buffer.strip()
    if not text:
        return
    st.error = ""
    st.notice = ""
    if text.startswith(":"):
        try:
            run_command(text, st)
        except CalcError as exc:
            st.error = str(exc)
        st.buffer = ""
        st.cursor = 0
        reset_navigation(st)
        return
    try:
        value = calc(text, st)
    except CalcError as exc:
        st.error = str(exc)
        st.last_raw = text
        st.last_result = ""
        st.last_ok = False
        return
    st.ans = value
    st.last_raw = text
    st.last_result = fmt_number(value)
    st.last_ok = True
    st.history.append((text, st.last_result))
    del st.history[:-100]
    st.buffer = ""
    st.cursor = 0
    reset_navigation(st)


def handle_key(key: str, st: State) -> None:
    if key == "ctrl+c":
        raise SystemExit
    if key == "ctrl+d":
        if not st.buffer:
            raise SystemExit
        delete_forward(st)
        return

    if key == "f1":
        st.help_open = not st.help_open
        st.error = ""
        return
    if key == "esc":
        if st.help_open:
            st.help_open = False
        elif st.buffer:
            st.buffer = ""
            st.cursor = 0
            st.error = ""
            reset_navigation(st)
        return
    if key == "f2":
        st.angle = "RAD" if st.angle == "DEG" else "DEG"
        st.error = ""
        return
    if key == "f3":
        value = current_value(st)
        if value is not None:
            st.memory = (st.memory or 0.0) + value
            st.notice = tf("已存入记忆 {value}", value=cut_text(fmt_number(st.memory), 24))
        else:
            st.error = t("没有可存入记忆的数值")
        return
    if key == "f4":
        if st.memory is not None:
            insert_text(st, fmt_plain(st.memory))
        else:
            st.error = t("记忆为空")
        return
    if key == "f5":
        copy_result(st)
        return
    if key == "f6":
        toggle_graph_mode(st)
        return
    if key in ("pageup", "pagedown") and st.mode == "graph":
        zoom_graph(st, 1.5 if key == "pageup" else 1.0 / 1.5)
        return
    if key == "ctrl+v":
        paste_clipboard(st)
        return
    if key == "ctrl+l":
        st.history.clear()
        st.last_raw = ""
        st.last_result = ""
        st.last_ok = False
        st.notice = ""
        return

    if key == "enter":
        text = st.buffer.strip()
        if st.mode == "graph" and text and not text.startswith(":"):
            commit_graph(st)
        else:
            submit(st)
        return
    if key == "tab":
        autocomplete(st)
        return
    if key == "up":
        recall_previous(st)
        return
    if key == "down":
        recall_next(st)
        return
    if key == "left":
        st.cursor = max(0, st.cursor - 1)
        return
    if key == "right":
        st.cursor = min(len(st.buffer), st.cursor + 1)
        return
    if key == "home" or key == "ctrl+a":
        st.cursor = 0
        return
    if key == "end" or key == "ctrl+e":
        st.cursor = len(st.buffer)
        return
    if key == "backspace":
        backspace(st)
        return
    if key == "delete":
        delete_forward(st)
        return
    if key == "ctrl+u":
        st.buffer = st.buffer[st.cursor :]
        st.cursor = 0
        st.error = ""
        reset_navigation(st)
        return
    if key == "ctrl+k":
        st.buffer = st.buffer[: st.cursor]
        st.error = ""
        reset_navigation(st)
        return
    if key == "ctrl+w":
        delete_word(st)
        return

    if len(key) == 1 and key.isprintable():
        insert_text(st, key)


# --------------------------------------------------------------------------
# entry points
# --------------------------------------------------------------------------


def demo_state() -> State:
    st = State(angle="DEG", memory=12.5)
    st.history = [
        ("1/3", fmt_number(1 / 3)),
        ("sin(pi/2)", "1"),
        ("2^10", "1,024"),
        ("(12+8)*3", "60"),
    ]
    st.ans = 60
    st.buffer = "sqrt(16)+sin(30)*2^3-1"
    st.cursor = len(st.buffer)
    return st


def print_demo(width: int, color: bool) -> None:
    st = demo_state()
    pal = Palette(color)
    cols = max(width, 54)
    lines = build_frame(st, pal, cols, 30, 0.0)
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def one_shot(expression: str, angle: str, color: bool) -> int:
    st = State(angle=angle)
    try:
        value = calc(expression, st)
    except CalcError as exc:
        print(tf("错误: {message}", message=exc), file=sys.stderr)
        return 1
    pal = Palette(color)
    if color:
        print(gradient(pretty(expression), pal) + pal.style(C["muted"]) + "  =  " + pal.reset + pal.style(C["green"], bold=True) + fmt_number(value) + pal.reset)
    else:
        print(f"{pretty(expression)}  =  {fmt_number(value)}")
    return 0


def print_help() -> None:
    if LANG == "en":
        print(
            f"""{APP_NAME} {VERSION} — a beautiful terminal calculator

Usage
  python calculator.py                  launch the interactive UI
  python calculator.py "2*(3+4)"        evaluate once
  python calculator.py --demo           print a static preview
  python calculator.py --rad "sin(30)"  evaluate in radians

Options
  --lang en|zh          UI language (default zh; or set $NEBULA_LANG)
  --no-color, --plain   disable ANSI colors
  --color               force ANSI colors
  --width N             preview width (default 100)
  --rad                 radians instead of degrees
  --no-save             do not persist history
  -h, --help            show this help
  -v, --version         show version

Keys
  Enter evaluate · ↑↓ history · Tab complete · F1 help · F2 angle
  F3 memory add · F4 memory recall · F5 copy result · ^V paste
  F6 toggle calc/graph · PgUp/PgDn zoom the plot
  ^L clear history · Esc clear input · ^C quit

Graph
  F6 opens the plot; type an expression in x, Enter locks f(x)
  :plot sin(x)   :range -10 10   :resetgraph   :calc

Convert
  :unit 10 km mi       units: length, mass, time, area, volume, speed,
                       data, angle, pressure, energy, power, temperature
  :unit 10 公里 英里   Chinese unit names work too
  :frac 0.75           decimal -> fraction      (3/4)
  :sci 1.23e10         scientific notation      (1.23 × 10^10)
"""
        )
        return
    print(
        f"""{APP_NAME} {VERSION} — a beautiful terminal calculator

用法 / Usage
  python calculator.py                启动交互界面
  python calculator.py "2*(3+4)"      直接计算
  python calculator.py --demo         预览界面
  python calculator.py --rad "sin(30)"  使用弧度

选项 / Options
  --lang en|zh          界面语言（默认 zh，可用环境变量 NEBULA_LANG 指定）
  --no-color, --plain   关闭颜色
  --color               强制颜色
  --width N             预览宽度（默认 100）
  --rad                 弧度模式
  --no-save             不读写历史会话
  -h, --help            显示帮助
  -v, --version         显示版本

交互 / Keys
  Enter 计算 · ↑↓ 历史 · Tab 补全 · F1 帮助 · F2 角度
  F3 记忆加 · F4 记忆取 · F5 复制结果 · ^V 粘贴
  F6 计算/绘图切换 · PgUp/PgDn 缩放图像
  ^L 清空 · Esc 清空输入 · ^C 退出

绘图 / Graph
  F6 打开函数图像，输入含 x 的表达式；Enter 固定当前 f(x)
  :plot sin(x)   :range -10 10   :resetgraph   :calc

换算 / Convert
  :unit 10 km mi        单位换算：长度、质量、时间、面积、体积、速度、
                        数据、角度、压力、能量、功率、温度
  :unit 10 公里 英里     也支持中文单位名
  :frac 0.75            小数化分数 → 3/4
  :sci 1.23e10          科学计数法 → 1.23 × 10^10
"""
    )


def main(argv=None) -> int:
    configure_stdout()
    args = list(sys.argv[1:] if argv is None else argv)

    demo = False
    width = 100
    angle = "DEG"
    persist = True
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    parts = []

    # Language comes first: --lang wins, then $NEBULA_LANG, then Chinese.
    requested_lang = os.environ.get("NEBULA_LANG", "")
    for position, item in enumerate(args):
        if item == "--lang" and position + 1 < len(args):
            requested_lang = args[position + 1]
        elif item.startswith("--lang="):
            requested_lang = item.split("=", 1)[1]
    if requested_lang and not set_lang(requested_lang):
        print(tf("不支持的语言: {arg}", arg=requested_lang), file=sys.stderr)
        return 2

    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--demo":
            demo = True
        elif arg == "--lang":
            i += 1
        elif arg.startswith("--lang="):
            pass
        elif arg in ("--no-color", "--plain"):
            color = False
        elif arg == "--color":
            color = True
        elif arg in ("--no-save", "--ephemeral"):
            persist = False
        elif arg == "--rad":
            angle = "RAD"
        elif arg == "--width" and i + 1 < len(args):
            i += 1
            width = int(args[i])
        elif arg.startswith("--width="):
            width = int(arg.split("=", 1)[1])
        elif arg in ("-h", "--help"):
            print_help()
            return 0
        elif arg in ("-v", "--version"):
            print(f"{APP_NAME} {VERSION}")
            return 0
        elif arg.startswith("-") and not re.fullmatch(r"-\d+(\.\d+)?", arg):
            print(tf("未知选项: {arg}", arg=arg), file=sys.stderr)
            return 2
        else:
            parts.append(arg)
        i += 1

    expression = " ".join(parts).strip()
    if expression:
        return one_shot(expression, angle, color)
    if demo:
        print_demo(width, color)
        return 0
    return run_app(color, persist)


def run_app(color: bool, persist: bool = True) -> int:
    enable_vt()
    if not sys.stdout.isatty() or not sys.stdin.isatty():
        print(t("请在交互式终端中运行，或使用 --demo 预览，例如："))
        print("  python calculator.py --demo")
        print("  python calculator.py \"2*(3+4)\"")
        return 0

    pal = Palette(color, backdrop=(9, 14, 26))
    st = State()
    if persist:
        load_session(st)
    # No DECAWM games: rows are clipped to cols-1 and addressed absolutely,
    # so the frame can never scroll on an embedded panel.
    reset_screen()
    sys.stdout.write("\x1b]0;NEBULA CALC\x07\x1b[?1049h\x1b[?25l")
    sys.stdout.flush()
    try:
        with RawInput() as reader:
            splash(st, pal)
            last_size = term_size()
            while True:
                key = reader.poll(0.20 if (st.moss or st.nasa) else (0.15 if st.cursed else 0.30))
                if st.moss:
                    if key == "ctrl+c":
                        raise SystemExit
                    # 密码错误后的红字展示阶段：不再响应输入，倒计时结束踢回计算器
                    if st.moss_deny_tick > 0:
                        st.moss_deny_tick -= 1
                        if st.moss_deny_tick == 0:
                            st.moss = False
                            st.error = ""
                        last_size = term_size()
                        draw(st, pal)
                        continue
                    moss_ai_pump(st)
                    if key is not None:
                        _handle_moss_key(key, st)
                    last_size = term_size()
                    draw(st, pal)
                    continue
                if st.nasa:
                    if key == "ctrl+c":
                        raise SystemExit
                    if key and key.startswith("mouse:"):
                        _handle_nasa_mouse(key, st)
                        last_size = term_size()
                        draw(st, pal)
                        continue
                    if key is not None and _handle_nasa_key(key, st):
                        disable_mouse()
                        deactivate_nasa(st, pal)
                        sys.stdout.write("\x1b]0;NEBULA CALC\x07")
                        sys.stdout.flush()
                        last_size = term_size()
                        draw(st, pal)
                        continue
                    last_size = term_size()
                    draw(st, pal)
                    continue
                if key is None:
                    size = term_size()
                    if st.cursed or size != last_size:
                        last_size = size
                        draw(st, pal)
                    continue
                if key == "enter" and is_stock_trigger(st.buffer):
                    st.buffer = ""
                    st.cursor = 0
                    stock_start(st, pal, reader)
                    last_size = term_size()
                    draw(st, pal)
                    continue
                if key == "enter" and is_nasa_trigger(st.buffer):
                    st.buffer = ""
                    st.cursor = 0
                    if nasa_start(st, pal, reader):
                        enable_mouse()
                    last_size = term_size()
                    draw(st, pal)
                    continue
                if key == "enter" and is_moss_trigger(st.buffer):
                    st.buffer = ""
                    st.cursor = 0
                    moss_start(st, pal, reader)
                    last_size = term_size()
                    draw(st, pal)
                    continue
                if key == "enter" and st.buffer.strip() == RITUAL_TRIGGER:
                    st.buffer = ""
                    st.cursor = 0
                    st.error = ""
                    st.help_open = False
                    st.shimmer = 0.0
                    reset_navigation(st)
                    ritual(st, pal, reader)
                    last_size = term_size()
                    draw(st, pal)
                    continue
                if key == "enter" and st.buffer.strip().lower() == GOLD_TRIGGER:
                    st.buffer = ""
                    st.cursor = 0
                    st.error = ""
                    st.help_open = False
                    st.shimmer = 0.0
                    reset_navigation(st)
                    holy_cross(st, pal, reader)
                    last_size = term_size()
                    draw(st, pal)
                    continue
                if key == "enter" and st.cursed and st.buffer.strip() == HELL_POEM_TRIGGER:
                    st.buffer = ""
                    st.cursor = 0
                    st.error = ""
                    st.help_open = False
                    st.shimmer = 0.0
                    reset_navigation(st)
                    hell_poem(st, pal, reader)
                    last_size = term_size()
                    draw(st, pal)
                    continue
                handle_key(key, st)
                if persist and key in ("enter", "f2", "f3", "f6", "pageup", "pagedown", "ctrl+l"):
                    save_session(st)
                last_size = term_size()
                draw(st, pal)
    except (KeyboardInterrupt, EOFError, SystemExit):
        pass
    finally:
        disable_mouse()
        if persist:
            save_session(st)
        sys.stdout.write(RESET + "\x1b]0;NEBULA CALC\x07\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



