"""Day 2 第 5 步：让模型按 JSON 契约回话。
运行：.venv\\Scripts\\python.exe llm_client.py
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).parent / ".env")

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)

# 契约 + 人设，都写在 system 里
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

user_msg = "今天加班好累，来看看你。"

resp = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_msg},
    ],
    response_format={"type": "json_object"},   # 新开关：要求只输出合法 JSON
    timeout=30,
)

raw = resp.choices[0].message.content
print("模型原始返回:\n", raw)

data = json.loads(raw)              # 把 JSON 文本拆成 Python 字典
print("\n拆出来的字段:")
for k, v in data.items():
    print(f"  {k}: {v!r}   ({type(v).__name__})")