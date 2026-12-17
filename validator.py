"""Day 3 第 1 步：契约校验器（纯本地、不联网、不读数据库，喂假数据秒测）。
运行：.venv\\Scripts\\python.exe validator.py

契约（模型必须交出的 6 个字段）：
  reply           str, 非空
  mood_delta      int, -10..10
  exp_delta       int, 0..10
  event_tag       str, 必须是 ALLOWED_TAGS 之一
  memory_summary  str, 非空, 不超过 60 字
  confidence      数字, 0..1
"""

# 模型能从 user 的话里判出来的 5 个标签。
# （finale 是 20 岁那一次由程序自己写入的，不由模型产出，所以不在这里）
ALLOWED_TAGS = {"comfort", "water", "play", "recall", "neglect"}


def validate(raw, allowed_tags: set[str] | None = ALLOWED_TAGS) -> tuple[dict | None, list[str]]:
    """校验模型交出的 JSON 是否符合契约。

    返回 (clean, errors)：
      - errors 为空 → 合格，clean 是整理好的干净字典
      - errors 非空 → 不合格，clean 是 None
    """
    errors: list[str] = []

    if not isinstance(raw, dict):
        return None, [f"顶层不是 dict，而是 {type(raw).__name__}"]

    # ① reply：非空字符串
    reply = raw.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        errors.append("reply 缺失，或不是非空字符串")

    # ② mood_delta：整数，-10..10
    mood_delta = raw.get("mood_delta")
    if isinstance(mood_delta, bool) or not isinstance(mood_delta, int):
        errors.append(f"mood_delta 应为 int，实际 {type(mood_delta).__name__}（值 {mood_delta!r}）")
    elif not (-10 <= mood_delta <= 10):
        errors.append(f"mood_delta 越界：{mood_delta}，应在 -10..10")

    # ③ exp_delta：整数，0..10
    exp_delta = raw.get("exp_delta")
    if isinstance(exp_delta, bool) or not isinstance(exp_delta, int):
        errors.append(f"exp_delta 应为 int，实际 {type(exp_delta).__name__}（值 {exp_delta!r}）")
    elif not (0 <= exp_delta <= 10):
        errors.append(f"exp_delta 越界：{exp_delta}，应在 0..10")

    # ④ event_tag：白名单；allowed_tags=None 表示跳过这一项（终局的 event_tag 由程序强制写 finale）
    event_tag = raw.get("event_tag")
    if allowed_tags is not None:
        if not isinstance(event_tag, str) or event_tag not in allowed_tags:
            errors.append(f"event_tag 不在白名单：{event_tag!r}")

    # ⑤ memory_summary：非空字符串，<= 60 字
    summary = raw.get("memory_summary")
    if not isinstance(summary, str) or not summary.strip():
        errors.append("memory_summary 缺失，或不是非空字符串")
    elif len(summary) > 60:
        errors.append(f"memory_summary 太长：{len(summary)} 字（上限 60）")

    # ⑥ confidence：数字，0..1
    conf = raw.get("confidence")
    if isinstance(conf, bool) or not isinstance(conf, (int, float)):
        errors.append(f"confidence 应为数字，实际 {type(conf).__name__}")
    elif not (0 <= conf <= 1):
        errors.append(f"confidence 越界：{conf}，应在 0..1")

    if errors:
        return None, errors

    # 走到这里说明全部合格：顺手做"清洗"（去空白、统一成 float）
    clean = {
        "reply": reply.strip(),
        "mood_delta": mood_delta,
        "exp_delta": exp_delta,
        "event_tag": event_tag,
        "memory_summary": summary.strip(),
        "confidence": float(conf),
    }
    return clean, []


if __name__ == "__main__":
    # 用 Day 2 那次真实返回当"好样本"
    good = {
        "reply": "主人你终于来了，团子一直趴在这里等你呢，快摸摸我的头吧。",
        "mood_delta": 8,
        "exp_delta": 5,
        "event_tag": "comfort",
        "memory_summary": "主人说加班累了来看我",
        "confidence": 0.95,
    }

    cases = [
        ("① 好样本（Day 2 的真实输出）", good),
        ("② 缺字段：没有 exp_delta", {k: v for k, v in good.items() if k != "exp_delta"}),
        ("③ 越界：mood_delta=99", {**good, "mood_delta": 99}),
        ("④ 不在白名单：event_tag='love'", {**good, "event_tag": "love"}),
        ("⑤ 类型错：mood_delta='8'（字符串）", {**good, "mood_delta": "8"}),
    ]

    for name, case in cases:
        clean, errors = validate(case)
        if clean is not None:
            print(f"✅ {name} → 通过")
        else:
            print(f"❌ {name}")
            for e in errors:
                print(f"     - {e}")