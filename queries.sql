-- 记忆盆栽 · 统计查询集（8 条）
-- 跑法：.venv\Scripts\python.exe run_queries.py
-- 口径：成功率 = 非兜底次数 / 总互动次数（分母包含兜底——账才不撒谎）

-- 1) 总互动次数
SELECT COUNT(*) AS total_interactions
FROM interactions;

-- 2) 成功率与兜底率（分子分母都摆出来，口径可核对）
SELECT
  COUNT(*)                                                   AS total,
  SUM(is_fallback)                                           AS fallback_count,
  COUNT(*) - SUM(is_fallback)                                AS success_count,
  ROUND((COUNT(*) - SUM(is_fallback)) * 100.0 / COUNT(*), 1) AS success_rate_pct,
  ROUND(SUM(is_fallback) * 100.0 / COUNT(*), 1)              AS fallback_rate_pct
FROM interactions;

-- 3) 按 event_tag 统计互动类型
SELECT event_tag, COUNT(*) AS n
FROM interactions
GROUP BY event_tag
ORDER BY n DESC;

-- 4) 心情变化趋势（按天）：互动次数、心情总变化、平均变化
SELECT
  substr(created_at, 1, 10) AS day,
  COUNT(*)                  AS n,
  SUM(mood_delta)           AS mood_delta_sum,
  ROUND(AVG(mood_delta), 1) AS mood_delta_avg
FROM interactions
GROUP BY day
ORDER BY day;

-- 5) 日均互动次数（口径：按“有互动的自然日”平均）
SELECT
  COUNT(*)                                  AS total,
  COUNT(DISTINCT substr(created_at, 1, 10)) AS active_days,
  ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT substr(created_at, 1, 10)), 2) AS avg_per_active_day
FROM interactions;

-- 6) 成长阶段分布（本 MVP 只有 1 只宠物 → 1 行；多宠时同样适用）
SELECT stage, COUNT(*) AS pets, ROUND(AVG(age_years), 1) AS avg_age
FROM pets
GROUP BY stage;

-- 7) 最近 5 条互动 JOIN 宠物当前状态
SELECT
  i.id,
  substr(i.created_at, 1, 16) AS created_at_utc,
  i.event_tag, i.mood_delta, i.exp_delta, i.is_fallback,
  i.user_msg, i.ai_reply,
  p.name, p.stage, p.age_years, p.mood AS current_mood
FROM interactions i
JOIN pets p ON p.id = i.pet_id
ORDER BY i.id DESC
LIMIT 5;

-- 8) 记忆摘要列表（按重要度从高到低；同分新的在前）
SELECT id, importance, last_recalled_at, summary
FROM memories
ORDER BY importance DESC, id DESC;