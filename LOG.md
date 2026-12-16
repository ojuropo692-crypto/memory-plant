# 开发日志

## Day 2（2026-12-16）
- 今天跑通了：openai SDK + python-dotenv 装进 D 盘 .venv；.env 存 key 并用 git check-ignore 验证对 Git 隐身；第一次真实 LLM 调用（团子人设）；JSON 契约一次通过，六字段齐全、类型正确
- 卡在哪：无（pip 直接成功，未用镜像）
- 下一步最小动作：Day 3 加字段校验 + 兜底 + 重试 + 日志，并故意弄坏一次看真实报错

## Day 1（2026-12-16）
- 今天跑通了：Python 3.12 + D 盘 .venv + pip 缓存钉 D 盘；.gitignore 三不进库；init_db.py 建三张表 + 猫「团子」+ 旧盆栽两条记忆，重复运行幂等
- 卡在哪：Windows 的 python 是假入口（Microsoft Store 占位）→ winget 装真 Python 解决；终端 type 中文乱码 → 是 GBK 解码问题，文件本身 UTF-8 没坏
- 下一步最小动作：Day 2 装 openai SDK，用 DeepSeek API 跑通一次真实对话，拿到 JSON