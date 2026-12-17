# 开发日志

## Day 2-7（2026-12-17）
- 今天跑通了：GitHub Desktop 发布 public 仓库（12 文件/9 commits）；Streamlit Community Cloud 部署成功 → https://memory-plant-vyqm6rfid3gfbkdplov6ww.streamlit.app ；云端自举（空盘→建 data 目录+建表+seed）+ Secrets 桥（st.secrets→环境变量）；云端真实互动成功（「真好哇」→ +6/+2 comfort，库存 66/1岁/exp2，统计 2/100%/0/2）
- 卡在哪：① Secrets 值漏双引号 → OpenAIError（api_key 空）；② 云端 sqlite unable to open database file → data/ 目录不进仓库（git 不追空目录）→ _connect() 补 mkdir
- 下一步最小动作：项目归档（README 链接 + docs 截图 + tag v1.0），回到岗位识别/投递主线

## Day 2-6（2026-12-17）
- 今天跑通了：queries.sql 8 条统计查询（口径写进注释：成功率 24/25=96% 分母含兜底；event_tag 分布 recall 10 / comfort 9 / play 5 / finale 1；按天心情趋势；日均=有互动的自然日；JOIN 最近互动+宠物状态；记忆按重要度排序）；run_queries.py 跑通；README.md 完整门面（定位/玩法/架构/快速开始/BadCase 摘录/限制）；requirements.txt 钉死三个版本（openai==3.70.0 / python-dotenv==1.2.4 / streamlit==1.68.0）
- 卡在哪：requirements.txt 前两行漏了 `==`（写成 openai3.70.0 / python-dotenv1.2.4）→ pip 把整串当包名；改正后三条 already satisfied
- 下一步最小动作：Day 7 部署 Streamlit Community Cloud（GitHub 建仓 push；Cloud 里 Secrets 配 DEEPSEEK_API_KEY；卡 1.5 小时切备选）

## Day 2-5（2026-12-17）
- 今天跑通了：记忆碎片（心情 ≥90 或 ≤20 → 从 memories 随机飘一条，锚定数据库不靠模型现编）；代言 recall（“最久没被想起”排序挑记忆 → 注入 prompt → 第一人称照实讲 → mark_recalled 盖章，#1→#2→#3 顺序验证）；终局 finale（19→20 岁 became_tree → finale_with_plant → record_finale 记 event_tag=finale + importance=5）；实测终局因模板歧义（"固定写 0" 被照抄成字符串）被 validator 拦下、FALLBACK_FINALE 保住高潮 → BC-05
- 卡在哪：终局 JSON 契约 mood_delta/exp_delta 成了 str '0' → 改模板示例为裸数字（示例即规范）
- 下一步最小动作：Day 6 —— queries.sql（6-8 条统计查询）+ README（问题/架构/技术栈/踩坑/失败案例）
- 补（BC-06）：终局模型自造 event_tag='farewell' 被白名单拦下 → validator 加 allowed_tags=None（终局由程序强制写 finale，跳过该字段；其余字段仍严校）

## Day 1-4（2026-12-16）
- 今天跑通了：Streamlit 1.68.0（清华镜像解决 45kB/s 超时）；app.py 读 pets 投影状态卡；输入框→chat_with_plant→显示回复+变化卡；plant_state.py 写库（interactions 流水账恒记 / 兜底不动状态 / 成功则 clamp 心情 + exp + 年龄+1 + 阶段阈值）；最近 5 条互动、可编辑记忆、人工纠偏心情、统计、重置演示数据；验证"兜底进分母"（总 3 / 兜底 1 → 成功率 67%）
- 卡在哪：pip 装 streamlit 在 files.pythonhosted.org 只有 45kB/s 读超时 → 换清华源；plant_state.py 忘保存 → ImportError: cannot import name 'apply_result'
- 下一步最小动作：Day 5 记忆碎片（心情极好/极差时飘出）+ "让它替我说" recall + 20 岁 finale 终于听懂

## Day 1-3（2026-12-16）
- 今天跑通了：validator.py 纯本地六字段校验（1✅4❌）；llm_client 接上「API→json.loads→validate→兜底」；重试 2 次 + 1s/2s 退避；logging 双写 logs\app.log；实测 401 不重试（0.39s）vs 断网重试（8.82s）
- 卡在哪：无
- 下一步最小动作：Day 4 Streamlit 页面：读 pets 显示状态 + 输入框 → chat_with_plant → 写 interactions/memories

## Day 1-2（2026-12-16）
- 今天跑通了：openai SDK + python-dotenv 装进 D 盘 .venv；.env 存 key 并用 git check-ignore 验证对 Git 隐身；第一次真实 LLM 调用（团子人设）；JSON 契约一次通过，六字段齐全、类型正确
- 卡在哪：无（pip 直接成功，未用镜像）
- 下一步最小动作：Day 3 加字段校验 + 兜底 + 重试 + 日志，并故意弄坏一次看真实报错

## Day 1-1（2026-12-16）
- 今天跑通了：Python 3.12 + D 盘 .venv + pip 缓存钉 D 盘；.gitignore 三不进库；init_db.py 建三张表 + 猫「团子」+ 旧盆栽两条记忆，重复运行幂等
- 卡在哪：Windows 的 python 是假入口（Microsoft Store 占位）→ winget 装真 Python 解决；终端 type 中文乱码 → 是 GBK 解码问题，文件本身 UTF-8 没坏
- 下一步最小动作：Day 2 装 openai SDK，用 DeepSeek API 跑通一次真实对话，拿到 JSON