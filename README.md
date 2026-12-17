# 🪴 记忆盆栽 · Memory Plant

> 你浇灌它，它替你记住；你忘了的，它替你说。

一个用 3–7 天做出的 AI 陪伴养成最小 MVP：**Python + SQLite + LLM API + Streamlit**。
单用户、单宠物、一局几分钟——一只叫「团子」的猫，陪你走 20 年，然后变成一株新生的盆栽。

- **在线体验**：（Day 7 部署后填链接）
- **演示 GIF**：（Day 7 录 30 秒）

---

## 1. 这个项目在做什么

灵感有两个来源：

- **养成感**（QQ 农场）：照看它、看它一点点长大；
- **《死亡代言人》**（《安德的游戏》续作）：死亡不是终点，是换一种形态活下去；真正的死亡是被遗忘；代言人要照实讲出不在场者的一生。

于是这株植物的设定是：

> 旧盆栽 → 猫「团子」 →（每次互动过 1 年）→ 20 岁 → 你突然听懂了它一直说的那句话——「变成新生的盆栽」→ 成树。

| 设定 | 机制 | 代码位置 |
|---|---|---|
| 养成感 | 每次互动：心情 ±、经验 +、年龄 +1、阶段推进（幼年/成年/年迈/成树·代言） | `plant_state.apply_result()` |
| 记忆会褪色，也会被想起 | 心情 ≥90 或 ≤20 时，从 `memories` 随机飘出一条记忆碎片 | `plant_state.draw_fragment()` |
| 代言（照实讲） | 挑**最久没被想起**的记忆，第一人称照实讲回，并盖 `last_recalled_at` | `llm_client.recall_with_plant()` |
| 死亡 = 换一种形态 | 第 20 年触发终局「终于听懂」：`event_tag=finale`、记忆重要度 5 | `llm_client.finale_with_plant()` |
| 最终解释权在人 | 记忆可编辑、心情可手动校准 | 页面「记忆便签」「人工纠偏」 |

## 2. 怎么玩（一局几分钟）

1. 页面顶部：团子的名字、阶段（🌰→🐱→🐈→🐈‍⬛→🌳）、年龄 X/20、心情、能量、成长条；
2. 「和团子说句话」→ 模型按 JSON 契约回话 → 状态写回数据库 → 顺手记一条记忆便签；
3. 心情 ≥90 或 ≤20 → 一片旧记忆从盆栽里飘出来；
4. 「让它替我说（代言）」→ 树挑一条很久没被提起的事，照实讲回给你听；
5. 年龄到 20 → 「🌳 第 20 年 · 终于听懂」，成树；
6. 记忆写错了可以改，心情被带偏了可以校准；「危险区 → 重置演示数据」开新一局。

## 3. 技术栈

| 层 | 选型 |
|---|---|
| 语言 | Python 3.12 |
| 存储 | SQLite（标准库 `sqlite3`，单文件 `data/plant.db`） |
| LLM | DeepSeek `deepseek-chat`（OpenAI 兼容协议 + `openai` SDK） |
| 页面 | Streamlit |
| 配置 | `python-dotenv` + `.env`（Key 不进 Git） |
| 日志 | 标准库 `logging` → `logs/app.log`（文件 + 终端双写） |

## 4. 架构与文件角色

| 文件 | 角色 |
|---|---|
| `app.py` | Streamlit 页面；**每次交互整体重跑**，画面只是数据库此刻的投影 |
| `llm_client.py` | 和模型打交道的唯一管道；返回统一形状的 7 键字典 |
| `validator.py` | 契约校验（纯本地、不联网）：类型 / 范围 / 白名单 / 长度 |
| `plant_state.py` | 状态规则（clamp、阶段阈值）+ 三张表的读写 |
| `init_db.py` | 建表 + 塞初始数据（幂等，可反复跑） |
| `queries.sql` | 8 条统计查询（审计底稿，口径写在注释里） |
| `run_queries.py` | 把 `queries.sql` 跑一遍并打印 |
| `BAD_CASES.md` | 6 条真实 BadCase（现象/发现/修复/验证/下一步） |
| `LOG.md` | 开发日志（每日划分组块） |

## 5. 数据模型

- `event_tag`：`comfort / water / play / recall / neglect`（模型产出的白名单）+ `fallback`（代码专用）+ `finale`（程序写入）；
- `stage`：`young → grown → elder → tree`（由 `age_years` 阈值唯一决定：0-5 / 6-13 / 14-19 / 20）；
- `last_recalled_at`：这条记忆最近一次被想起（讲出）的时间——「遗忘」就是按它排序。

## 6. 模型输出契约与三层防线

模型只允许返回这个 JSON 形状（6 字段：reply / mood_delta / exp_delta / event_tag / memory_summary / confidence）。

| 防线 | 拦什么 | 手段 |
|---|---|---|
| 语法关 | 不是合法 JSON | `response_format=json_object` + `json.loads` |
| 契约关 | 字段缺 / 类型错 / 越界 / 白名单外 | `validator.validate()`（纯本地，可离线测） |
| 环境关 | 超时 / 断网 / 限流 / 401 | 错误分类重试（连接错误 + 429/5xx 重试 2 次，退避 1s/2s；401/402/400/404 不重试） |

**兜底三原则**：① 团子的口吻不出戏；② 状态一动不动（delta 全 0 —— 宁可不动，不可乱动）；③ 留 mark（`is_fallback=1`，统计/追查靠它）。
**终局特例**：高潮不能缺页——API 失败时用写死的 `FALLBACK_FINALE` 接住；且终局的 `event_tag` 由程序强制写 `finale`（`allowed_tags=None`，不拿会被覆盖的字段否决整条回复）。

日志 `logs/app.log`：每次调用的时间、级别、耗时、token、错误类型、重试次数——`grep WARNING` 就能复盘所有事故。

## 7. 快速开始（本地跑起来）

```powershell
# 1) 装依赖（都在项目虚拟环境里，绝不装串）
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2) 配置密钥（唯一需要手动的一步）
#    新建 .env，写一行：DEEPSEEK_API_KEY=sk-你的key

# 3) 建库 + 初始数据
.venv\Scripts\python.exe init_db.py

# 4) 起页面（浏览器打开 http://localhost:8501）
.venv\Scripts\python.exe -m streamlit run app.py

# 5) 统计查询（可选）
.venv\Scripts\python.exe run_queries.py