"""Day 3 第 3 步：超时重试（2 次）+ 正式日志。
运行：.venv\Scripts\python.exe llm_client.py

流水线：API 调用（失败可重试）→ json.loads → validate → 合格用模型的 / 不合格走兜底
所有事故都记账到 logs\app.log：时间、错误类型、耗时、token、重试次数。
"""
import json
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import APIConnectionError, OpenAI

from validator import ALLOWED_TAGS, validate

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")
# 云端（Streamlit Community Cloud）的 Secrets 不会自动进环境变量 —— 本地没 .env 时读它
try:
    import streamlit as _st

    if not os.getenv("DEEPSEEK_API_KEY"):
        os.environ["DEEPSEEK_API_KEY"] = _st.secrets["DEEPSEEK_API_KEY"]
except Exception:
    pass

# ---------- 日志：写给未来的自己 ----------
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

logger = logging.getLogger("memory-plant")
logger.setLevel(logging.INFO)
if not logger.handlers:                        # 防止重复挂 handler（重复打印）
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = logging.FileHandler(LOG_DIR / "app.log", encoding="utf-8")
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)            # 一份落盘：logs\app.log
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(fmt)
    logger.addHandler(console_handler)         # 一份同步打到终端，跑的时候能看见

# 注意 max_retries=0：SDK 自带重试默认 2 次，我们要自己管重试、自己记账，
# 否则会暗中变成 3×3=9 次，日志还对不上。把重试权收回来。
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    max_retries=0,
)

MODEL = "deepseek-chat"
TIMEOUT_SECONDS = 30
MAX_RETRIES = 2                                # 重试 2 次 = 最多打 3 次电话

SYSTEM_PROMPT = """你是一只名叫团子的小猫，住在窗台上的旧盆栽旁，用第一人称、1-2 句话回应主人。

你必须只返回一个 json 对象（不要任何多余文字、不要 markdown 围栏），格式严格如下：
{
  "reply": "你对主人说的话（字符串）",
  "mood_delta": "心情变化，整数，-10 到 10",
  "exp_delta": "经验变化，整数，0 到 10",
  "event_tag": "必须且只能是 comfort / water / play / recall / neglect 之一",
  "memory_summary": "用一句话记住主人这次说了什么（不超过 30 字）",
  "confidence": "你对自己这次回复的把握，0 到 1 之间的小数"
}"""

# 兜底套餐：原则 ① 团子的口吻不出戏 ② 状态一动不动（delta 全 0） ③ 留 mark（is_fallback=1）
FALLBACK = {
    "reply": "（团子歪了歪头，好像没太听清你的话，只是轻轻蹭了蹭你的手。）",
    "mood_delta": 0,
    "exp_delta": 0,
    "event_tag": "fallback",
    "memory_summary": "",
    "confidence": 0.0,
    "is_fallback": 1,
}


def _is_retryable(e: Exception) -> bool:
    """这个错误值不值得再打一次电话？"""
    if isinstance(e, APIConnectionError):       # 超时 / 断网 / DNS 失败（超时是它的子类）
        return True
    status = getattr(e, "status_code", None)    # HTTP 错误码（鉴权/余额/限流都带这个属性）
    return status in (429, 500, 502, 503, 504)  # 限流、服务器临时抽风 → 值得重试


def interpret(raw_text: str | None, allowed_tags: set[str] | None = ALLOWED_TAGS) -> dict: 
    """模型的原始返回文本 → 统一形状的 dict（纯本地、不联网）。"""
    try:
        raw = json.loads(raw_text)              # 语法关
    except (json.JSONDecodeError, TypeError) as e:
        logger.warning("JSON parse failed | %s: %s", type(e).__name__, e)
        return dict(FALLBACK)

    clean, errors = validate(raw, allowed_tags)  # 契约关
    if clean is None:
        logger.warning("contract invalid | %s", "; ".join(errors))
        return dict(FALLBACK)

    return {**clean, "is_fallback": 0}


def chat_with_plant(user_msg: str, system_prompt: str = SYSTEM_PROMPT, allowed_tags: set[str] | None = ALLOWED_TAGS) -> dict:
    """一次完整互动：失败自动重试 2 次，仍失败则兜底——永不抛异常。"""
    started = time.perf_counter()

    for attempt in range(1, MAX_RETRIES + 2):   # 1 次首试 + 2 次重试 = 最多 3 次
        t0 = time.perf_counter()
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_msg},
                ],
                response_format={"type": "json_object"},
                timeout=TIMEOUT_SECONDS,
            )
            call_seconds = time.perf_counter() - t0
            u = resp.usage
            logger.info(
                "API ok | attempt=%d/3 | %.2fs | tokens prompt=%s completion=%s total=%s",
                attempt, call_seconds, u.prompt_tokens, u.completion_tokens, u.total_tokens,
            )

            result = interpret(resp.choices[0].message.content, allowed_tags)
            logger.info(
                "result | is_fallback=%d | event_tag=%s | mood_delta=%s | exp_delta=%s | total=%.2fs",
                result["is_fallback"], result["event_tag"], result["mood_delta"],
                result["exp_delta"], time.perf_counter() - started,
            )
            return result

        except Exception as e:                  # 网络 / 超时 / 鉴权 / 限流……
            call_seconds = time.perf_counter() - t0
            retryable = _is_retryable(e)
            logger.warning(
                "API fail | attempt=%d/3 | %.2fs | %s: %s | retryable=%s",
                attempt, call_seconds, type(e).__name__, e, retryable,
            )
            if not retryable or attempt > MAX_RETRIES:
                break
            wait = 2 ** (attempt - 1)           # 退避：第 1 次失败等 1s，第 2 次等 2s
            logger.info("retry in %ds ...", wait)
            time.sleep(wait)

    logger.error("API gave up -> fallback | total=%.2fs", time.perf_counter() - started)
    return dict(FALLBACK)


if __name__ == "__main__":
    print("== ① 真实调用（走网络）==")
    result = chat_with_plant("今天加班好累，来看看你。")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    print("\n== ② 模拟：模型返回越界 JSON（本地，不花钱）==")
    bad = {
        "reply": "喵喵喵！",
        "mood_delta": 99,
        "exp_delta": 5,
        "event_tag": "comfort",
        "memory_summary": "主人来摸我了",
        "confidence": 0.9,
    }
    print(json.dumps(interpret(json.dumps(bad, ensure_ascii=False)), ensure_ascii=False, indent=2))

    print("\n== ③ 模拟：网络故障（错误地址）→ 自动重试 2 次 → 兜底 ==")
    good_client = client
    client = OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url="https://api.deepseek.invalid",   # .invalid 是保留域名，保证连不上
        max_retries=0,
    )
    try:
        result = chat_with_plant("测试重试")
    finally:
        client = good_client
    print(json.dumps(result, ensure_ascii=False, indent=2))

    

# ------------------------- Day 5 第 2 步：让它替我说（代言） -------------------------

RECALL_SYSTEM_TEMPLATE = """你是窗台上的那株盆栽／树（团子）。下面是一条真实发生过的记忆：

【记忆】<<MEMORY>>

请你用第一人称，把这条记忆照实讲回给主人听——像替那件旧事代言：不美化、不添油加醋、不编造细节，1-3 句话。

你必须只返回一个 json 对象（不要任何多余文字、不要 markdown 围栏），格式严格如下：
{
  "reply": "你讲出的那条记忆（第一人称，照实）",
  "mood_delta": "整数，0 到 5（被想起会开心一点）",
  "exp_delta": "整数，0 到 2",
  "event_tag": "固定写 recall",
  "memory_summary": "一句不超过 30 字的备注，例如：把旧盆栽的记忆讲给主人听",
  "confidence": "0 到 1 之间的小数"
}"""


def recall_with_plant(memory_summary: str) -> dict:
    """代言：把一条旧记忆交给模型，让它用第一人称照实讲回来。"""
    system_prompt = RECALL_SYSTEM_TEMPLATE.replace("<<MEMORY>>", memory_summary)
    return chat_with_plant("请把这条记忆讲回给我听。", system_prompt=system_prompt)



# ------------------------- Day 5 第 3 步：终局（终于听懂） -------------------------

FINALE_SYSTEM_TEMPLATE = """你是窗台上的那株盆栽——它曾经是一只叫<<NAME>>的猫，陪了主人二十年。

今天，二十年走到了尽头；它没有消失，它变成了一株新生的盆栽。
请你用第一人称，对主人说出那句它一直想说、而主人今天终于听懂了的话：关于「变成新生的盆栽」。

要求：1-3 句话；克制、平实、干净，不要堆感叹号；把这个意思说清楚。

你必须只返回一个 json 对象（不要任何多余文字、不要 markdown 围栏）。
注意：mood_delta、exp_delta、confidence 是 JSON 数字（不要加引号）；event_tag、reply、memory_summary 是字符串。
格式示例：
{
  "reply": "示例：我不是走了，我是变成了一株新生的盆栽。",
  "mood_delta": 0,
  "exp_delta": 0,
  "event_tag": "comfort",
  "memory_summary": "示例：终于把变成盆栽的事告诉了主人",
  "confidence": 0.9
}"""

# 终局这句话不能是“歪了歪头”——API 失败时，用写好的这一段顶上
FALLBACK_FINALE = "主人，我不是走了。我只是变成窗台上这株新生的盆栽——用叶子，继续听你说话。"


def finale_with_plant(pet_name: str) -> dict:
    """终局：让它在第 20 年说出那句“变成新生的盆栽”。返回的 event_tag 固定为 finale。"""
    prompt = FINALE_SYSTEM_TEMPLATE.replace("<<NAME>>", pet_name)
    result = chat_with_plant("（终于听懂了）", system_prompt=prompt, allowed_tags=None)
    if result["is_fallback"]:
        result = dict(result)
        result["reply"] = FALLBACK_FINALE
        result["memory_summary"] = "它变成了一株新生的盆栽"
    result["event_tag"] = "finale"   # 程序专用标签：模型产不出它
    return result    