# 🪴 记忆盆栽 · Memory Plant

> 你浇灌它，它替你记住；你忘了的，它替你说。

一个用 3–7 天做出的 AI 陪伴养成最小 MVP：**Python + SQLite + LLM API + Streamlit**。
单用户、单宠物、一局几分钟——一只叫「团子」的猫，陪你走 20 年，然后变成一株新生的盆栽。

- **在线体验**：<https://memory-plant-vyqm6rfid3gfbkdplov6ww.streamlit.app>（免费版闲置会休眠，首次打开可能要等 ~30 秒唤醒）
- **演示**：截图见 `docs/`

| 首屏 | 互动一次 | 统计与记忆 |
|---|---|---|
| ![首屏](docs/01-home.png) | ![互动](docs/02-chat.png) | ![统计](docs/03-stats.png) |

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

## 2. 已知限制（明确不做）

**这个项目是训练用的 MVP，边界特意锁死——写清“不做什么”，比多堆功能更诚实。**

| 不做 | 为什么 |
|---|---|
| 单用户、单宠物、单局循环（重置 = 开新一局） | 记忆盆栽讲的是“一个人和一株植物”的关系，多用户/多宠是范围外 |
| 不做登录、支付、多人、3D、复杂权限 | 与五项训练目标无关，纯增复杂度 |
| 不做向量数据库 / 复杂 RAG / 长记忆检索 | 记忆先用 `memories` 摘要表，够用就停 |
| 年龄每互动 +1 年是**演示压缩** | 真实时间流逝不在 MVP 里；一局几分钟走完 20 年 |
| 「今日互动」按 UTC 日期算 | 跨时区可改，但不为它加时区库 |
| 单机 SQLite，不做并发/长期运维 | 不是生产级服务，不追 7×24 |
| 云端容器是临时磁盘 | 应用重启/休眠后数据清空，下次访问从空盘自动重建（每次都是干净的第一局）；本地运行则持久化在 `data/plant.db` |
| 不做饥饿致死 / 枯萎倒计时 | `neglect` 只掉心情，不做“你再不来它就死”的内疚式设计 |

## 3. 怎么玩（一局几分钟）

1. 页面顶部：团子的名字、阶段（🐱→🐈→🐈‍⬛→🌳）、年龄 X/20、心情、能量、成长条；
2. 「和团子说句话」→ 模型按 JSON 契约回话 → 状态写回数据库 → 顺手记一条记忆便签；
3. 心情 ≥90 或 ≤20 → 一片旧记忆从盆栽里飘出来；
4. 「让它替我说（代言）」→ 树挑一条很久没被提起的事，照实讲回给你听；
5. 年龄到 20 → 「🌳 第 20 年 · 终于听懂」，成树；
6. 记忆写错了可以改，心情被带偏了可以校准；「危险区 → 重置演示数据」开新一局。

## 4. 技术栈

| 层 | 选型 |
|---|---|
| 语言 | Python 3.12 |
| 存储 | SQLite（标准库 `sqlite3`，单文件 `data/plant.db`） |
| LLM | DeepSeek `deepseek-chat`（OpenAI 兼容协议 + `openai` SDK） |
| 页面 | Streamlit |
| 配置 | `python-dotenv` + `.env`（Key 不进 Git） |
| 日志 | 标准库 `logging` → `logs/app.log`（文件 + 终端双写） |

## 5. 架构与文件角色

| 文件 | 角色 |
|---|---|
| `app.py` | Streamlit 页面；**每次交互整体重跑**，画面只是数据库此刻的投影 |
| `llm_client.py` | 和模型打交道的唯一管道；返回统一形状的 7 键字典 |
| `validator.py` | 契约校验（纯本地、不联网）：类型 / 范围 / 白名单 / 长度 |
| `plant_state.py` | 状态规则（clamp、阶段阈值）+ 三张表的读写 |
| `init_db.py` | 建表 + 塞初始数据（幂等，可反复跑） |
| `queries.sql` | 8 条统计查询（审计底稿，口径写在注释里） |
| `run_queries.py` | 把 `queries.sql` 跑一遍并打印 |
| `BAD_CASES.md` | 8 条真实 BadCase（现象/发现/修复/验证/下一步） |
| `LOG.md` | 开发日志（每天 3 行） |
| `docs/` | 演示截图 |

## 6. 数据模型

- `event_tag`：`comfort / water / play / recall / neglect`（模型产出的白名单）+ `fallback`（代码专用）+ `finale`（程序写入）；
- `stage`：`young → grown → elder → tree`（由 `age_years` 阈值唯一决定：0-5 / 6-13 / 14-19 / 20）；
- `last_recalled_at`：这条记忆最近一次被想起（讲出）的时间——「遗忘」就是按它排序。

## 7. 模型输出契约与三层防线

模型只允许返回这个 JSON 形状（6 字段：reply / mood_delta / exp_delta / event_tag / memory_summary / confidence）。

| 防线 | 拦什么 | 手段 |
|---|---|---|
| 语法关 | 不是合法 JSON | `response_format=json_object` + `json.loads` |
| 契约关 | 字段缺 / 类型错 / 越界 / 白名单外 | `validator.validate()`（纯本地，可离线测） |
| 环境关 | 超时 / 断网 / 限流 / 401 | 错误分类重试（连接错误 + 429/5xx 重试 2 次，退避 1s/2s；401/402/400/404 不重试） |

**兜底三原则**：① 团子的口吻不出戏；② 状态一动不动（delta 全 0 —— 宁可不动，不可乱动）；③ 留 mark（`is_fallback=1`，统计/追查靠它）。
**终局特例**：高潮不能缺页——API 失败时用写死的 `FALLBACK_FINALE` 接住；且终局的 `event_tag` 由程序强制写 `finale`（`allowed_tags=None`，不拿会被覆盖的字段否决整条回复）。

日志 `logs/app.log`：每次调用的时间、级别、耗时、token、错误类型、重试次数——`grep WARNING` 就能复盘所有事故。

## 8. 统计与指标（queries.sql）

八条查询，跑法 `.venv\Scripts\python.exe run_queries.py`：

| # | 查询 | 口径 / 说明 |
|---|---|---|
| 1 | 总互动次数 | `COUNT(*)` |
| 2 | 成功率 / 兜底率 | **成功率 = (总互动 − 兜底) ÷ 总互动；分母包含兜底**（账才不撒谎） |
| 3 | 互动类型分布 | 按 `event_tag` 分组计数（含 `fallback` / `finale`） |
| 4 | 心情变化趋势 | 按 UTC 日分组：次数、心情总变化、平均变化 |
| 5 | 日均互动 | 口径：按「有互动的自然日」平均（不是按首尾跨度） |
| 6 | 成长阶段分布 | 按 `stage` 分组（单宠物 → 1 行） |
| 7 | 最近 5 条互动 | `JOIN pets`：一行里同时看到互动与宠物当前状态 |
| 8 | 记忆摘要列表 | 按 `importance DESC, id DESC` 排（同分新的在前） |

口径写在 `queries.sql` 的注释里——**数字必须带口径，且谁都能复算**。

## 9. 快速开始（本地）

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
