# BadCase 记录

> 每条格式：现象 / 发现方式 / 修复 / 验证 / 下一步
> 环境：DeepSeek deepseek-chat，OpenAI SDK 3.70.0，Windows + .venv

## BC-01 模型返回非 JSON 文本（语法关）
- 现象：模型返回「抱歉，我现在不想按格式回答。」→ `json.loads` 抛 `JSONDecodeError: Expecting value: line 1 column 1 (char 0)`
- 发现方式：本地模拟 `interpret("抱歉，我现在不想按格式回答。")`；线上同类可看 `logs\app.log` 的 `WARNING | JSON parse failed`
- 修复：① system prompt 明写"只返回 json 对象、不要 markdown 围栏"；② 请求加 `response_format={"type": "json_object"}`；③ `interpret()` 用 `try/except (JSONDecodeError, TypeError)` 接住 → 返回兜底套餐（`is_fallback=1`，delta 全 0），记 WARNING
- 验证：`interpret("抱歉…")` → `is_fallback=1`，reply 为团子兜底句
- 下一步：线上跑过多次未复发；若复发，保留原始返回文本再分析

## BC-02 模型返回越界数值（契约关）
- 现象：`mood_delta=99`（契约要求 -10..10）
- 发现方式：本地模拟；线上由 `validator.validate()` 抓，日志 `WARNING | contract invalid | mood_delta 越界：99，应在 -10..10`
- 修复：validator 六字段逐一校验（类型/范围/白名单/长度）；不合格**整条拒绝**走兜底，不"自动压成 10"（拒绝 ≠ 修改，保证可溯源）
- 验证：`interpret(bad)` → `⚠️ 契约校验不合格: ['mood_delta 越界：99，应在 -10..10']` → `is_fallback=1`
- 下一步：后续新增字段照此加校验规则

## BC-03 网络不可达（连接层，可重试）
- 现象：`base_url` 指向 `https://api.deepseek.invalid` → `APIConnectionError: Connection error.`（无 HTTP 状态码：DNS 就失败了，请求没到服务器）
- 发现方式：本地模拟 + `logs\app.log`：`attempt=1/3 (3.70s)` → `retry in 1s` → `attempt=2/3 (1.82s)` → `retry in 2s` → `attempt=3/3 (0.30s)` → `ERROR | API gave up -> fallback | total=8.82s`
- 修复：`_is_retryable()` 判 `APIConnectionError` 为可重试；最多重试 2 次、退避 1s/2s；用尽后兜底 `is_fallback=1`
- 验证：3 次尝试 + 2 次退避，`3.70+1+1.82+2+0.30=8.82s` 与日志 total 一致
- 下一步：保持；如遇 429/5xx 也走同一分支

## BC-04 Key 错误（鉴权层，不可重试）
- 现象：假 Key → `AuthenticationError: Error code: 401 - Authentication Fails`（SDK 自动把 key 打码为 `****test`）
- 发现方式：本地模拟（临时 `OpenAI(api_key='sk-wrong-key-for-test', max_retries=0)`）
- 修复：`_is_retryable()` 对 401 返回 False → 不重试；`max_retries=0` 关掉 SDK 自带重试，重试权收归自己，日志才数得清
- 验证：只有 `attempt=1/3`、无 `retry in` 行、`retryable=False`、`total=0.39s`、`is_fallback=1`（对比 BC-03 的 8.82s，差约 22 倍）
- 下一步：402 余额不足 / 404 模型名错同理：不重试，直接兜底


## BC-05 终局 prompt 把数字写成了带引号的“固定写 0” → 模型照抄成字符串
- 现象：第 20 年触发终局，API 一次成功（`prompt=239 completion=93 total=332`），但 validator 判不合格：`mood_delta 应为 int，实际 str（值 '0'）；exp_delta 应为 int，实际 str（值 '0'）` → 整条走兜底（`is_fallback=1`），屏幕上出现的是写死的 `FALLBACK_FINALE`
- 发现方式：`logs\app.log` 的 `WARNING | contract invalid`；页面最近互动里 finale 卡片上的 `· 兜底` 标记
- 修复：终局模板里 `"mood_delta": "固定写 0"` → 示例式写法 `"mood_delta": 0`（裸数字），并加一句“是 JSON 数字（不要加引号）”。教训：**示例即规范**——想要的类型要写进示例，别用带引号的散文描述
- 验证：`finale_with_plant('团子')` → `is_fallback=0`；日志 `contract invalid` 消失
- 下一步：所有 prompt 模板统一“示例即规范”；兜底台词保住高潮这一点已验证有效


## BC-06 终局模型自造 event_tag='farewell' → 被白名单拦下 → 好回复被误杀
- 现象：BC-05 修复后重跑 `finale_with_plant('团子')`，数字类型已正常，但日志 `WARNING | contract invalid | event_tag 不在白名单：'farewell'` → `is_fallback=1`，又落回 FALLBACK_FINALE
- 发现方式：验证命令 + `logs\app.log`
- 根因：告别的剧情语境诱导模型自造标签；而终局的 event_tag 本来就会被程序强制改写成 'finale' —— **一个不会被消费的字段，成了整条回复的否决票**
- 修复：`validate(raw, allowed_tags=ALLOWED_TAGS)` 支持传 `None` 跳过 event_tag 白名单；`interpret` / `chat_with_plant` 透传 `allowed_tags`；`finale_with_plant` 传 `allowed_tags=None`，其余字段照旧严校
- 验证：`finale_with_plant('团子')` → `is_fallback=0`、`event_tag='finale'`、reply 为模型真正写出的终局句；日志无 `contract invalid`
- 下一步：原则沉淀——**只校验会被消费的字段；程序会覆盖的字段不当否决票**。prompt 白名单枚举只是降低概率，不是保证