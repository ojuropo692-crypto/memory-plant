"""Day 5：记忆碎片 + 让它替我说（代言）+ 20 岁的“终于听懂”（终局）。
运行：.venv\\Scripts\\python.exe -m streamlit run app.py
"""
import streamlit as st

from llm_client import chat_with_plant, finale_with_plant, recall_with_plant
from plant_state import (
    apply_result,
    draw_fragment,
    get_stats,
    list_memories,
    load_pet,
    mark_recalled,
    pick_memory_for_recall,
    recent_interactions,
    record_finale,
    reset_demo,
    set_mood,
    update_memory,
)

STAGE_INFO = {
    "young": ("🐱", "幼年"),
    "grown": ("🐈", "成年"),
    "elder": ("🐈‍⬛", "年迈"),
    "tree": ("🌳", "成树·代言"),
}


def stage_name(stage: str) -> str:
    return STAGE_INFO.get(stage, ("❓", stage))[1]


st.set_page_config(page_title="记忆盆栽", page_icon="🪴")

if st.session_state.pop("_clear_after_reset", False):
    for k in list(st.session_state.keys()):
        if k.startswith("mem_") or k == "mood_slider":
            st.session_state.pop(k, None)

pet = load_pet()
if pet is None:
    # 新机器 / 云端首次启动：数据库还不存在 → 自动建库 + 塞初始数据（幂等）
    from init_db import init_db, seed_demo

    init_db()
    seed_demo()
    pet = load_pet()
if pet is None:
    st.error("数据库初始化失败：请检查 data 目录是否可写。")
    st.stop()

emoji, sname = STAGE_INFO.get(pet["stage"], ("❓", pet["stage"]))

st.title(f"🪴 记忆盆栽 · {pet['name']}")
st.subheader(f"{emoji} {pet['name']}（{sname}）· {pet['age_years']} / 20 岁")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("💛 心情", f"{pet['mood']} / 100")
    st.progress(pet["mood"] / 100)
with col2:
    st.metric("⚡ 能量", f"{pet['energy']} / 100")
    st.progress(pet["energy"] / 100)
with col3:
    st.metric("🌱 成长", f"{pet['age_years']} / 20 岁")
    st.progress(min(pet["age_years"] / 20, 1.0))

st.caption(f"经验 growth_exp = {pet['growth_exp']} · 最近互动 {pet['last_interaction_at']}")
st.divider()

# ---------- 和团子说句话 ----------
st.subheader("和团子说句话")
user_msg = st.text_input("你想对团子说什么？", placeholder="例如：今天加班好累，来看看你。")

if st.button("说给团子听", type="primary"):
    if not user_msg.strip():
        st.warning("先说点什么吧。")
    else:
        with st.spinner("团子在听……（最长可能等 8 秒）"):
            result = chat_with_plant(user_msg.strip())
        change = apply_result(user_msg.strip(), result)
        if change["advanced"] and (change["new_mood"] >= 90 or change["new_mood"] <= 20):
            change["fragment"] = draw_fragment()
        st.session_state["last_result"] = result
        st.session_state["last_user_msg"] = user_msg.strip()
        st.session_state["last_change"] = change

        # 第 20 年：长成树 → 触发终局“终于听懂”
        if change.get("became_tree"):
            with st.spinner("……它好像有话要说。"):
                fin = finale_with_plant(pet["name"])
            record_finale(fin["reply"], fin["is_fallback"])
            st.session_state["finale"] = fin
            st.session_state["finale_fresh"] = True
        st.rerun()

result = st.session_state.get("last_result")
if result:
    st.caption(f"你刚才说：{st.session_state.get('last_user_msg', '')}")
    if result["is_fallback"]:
        st.warning("（这次没连上模型，团子用的是兜底回复；已记一笔流水账，状态没变）")
    st.success(result["reply"])

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("心情变化", f"{result['mood_delta']:+d}")
    c2.metric("经验变化", f"{result['exp_delta']:+d}")
    c3.metric("事件标签", result["event_tag"])
    c4.metric("置信度", f"{result['confidence']:.2f}")

    change = st.session_state.get("last_change")
    if change:
        if change["advanced"]:
            st.caption(
                f"已写库：心情 {change['old_mood']} → {change['new_mood']} · "
                f"经验 {change['old_exp']} → {change['new_exp']} · "
                f"年龄 {change['old_age']} → {change['new_age']} 岁 · "
                f"阶段 {stage_name(change['old_stage'])} → {stage_name(change['new_stage'])}"
                + (" · 记忆便签 +1" if change["memory_added"] else "")
            )
        else:
            st.caption("这次是兜底：只记了流水账，宠物状态一动不动。")

    if result["memory_summary"] and result["event_tag"] != "recall":
        st.caption(f"它的记忆便签：{result['memory_summary']}")

    frag = change.get("fragment") if change else None
    if frag:
        mood_word = "极好" if change["new_mood"] >= 90 else "极差"
        st.info(f"🍂 状态{mood_word} —— 盆栽晃了晃，一片记忆碎片飘了出来：\n\n**{frag['summary']}**")

# ---------- 第 20 年：终于听懂（终局） ----------
fin = st.session_state.get("finale")
if fin:
    st.divider()
    st.header("🌳 第 20 年 · 终于听懂")
    st.markdown(f"**{fin['reply']}**")
    st.caption("这句话已记进流水账（event_tag=finale）和记忆便签（重要度 5）。")
    if st.session_state.pop("finale_fresh", False):
        st.balloons()

# ---------- 让它替我说（代言） ----------
st.subheader("让它替我说（代言）")
st.caption("树会挑一条最久没被想起的记忆，用第一人称照实讲回给你听。")

if st.button("让它替我说"):
    mem = pick_memory_for_recall()
    if mem is None:
        st.warning("还没有任何记忆可以讲。")
    else:
        with st.spinner("它在翻找一段很久没被提起的事……"):
            result = recall_with_plant(mem["summary"])
        change = apply_result("（让它替我说）", result)
        if not result["is_fallback"]:
            mark_recalled(mem["id"])
        st.session_state["last_result"] = result
        st.session_state["last_user_msg"] = "（让它替我说）"
        st.session_state["last_change"] = change
        st.rerun()

st.divider()

# ---------- 最近 5 条互动 ----------
st.subheader("最近的互动")
rows = recent_interactions(5)
if not rows:
    st.caption("还没有互动记录。")
for r in rows:
    when = (r["created_at"] or "")[:16].replace("T", " ")
    mark = " · 兜底" if r["is_fallback"] else ""
    md = r["mood_delta"] or 0
    ed = r["exp_delta"] or 0
    with st.container(border=True):
        st.caption(f"{when}（UTC）{mark}")
        st.markdown(f"**你：** {r['user_msg'] or '—'}")
        st.markdown(f"**团子：** {r['ai_reply'] or '—'}")
        st.caption(f"心情 {md:+d} · 经验 {ed:+d} · 标签 {r['event_tag']}")

st.divider()

# ---------- 记忆便签：可修改 ----------
st.subheader("它的记忆便签（可修改）")
st.caption("记忆是它对你的理解；记错了，你可以直接改——最终解释权在你手里。")

memories = list_memories()
if not memories:
    st.caption("还没有记忆。")

for m in memories:
    with st.container(border=True):
        with st.form(key=f"mem_form_{m['id']}"):
            new_summary = st.text_input(
                f"记忆 #{m['id']} 内容", value=m["summary"] or "", key=f"mem_sum_{m['id']}"
            )
            new_importance = st.slider(
                "重要程度（1-5）", 1, 5, int(m["importance"] or 3), key=f"mem_imp_{m['id']}"
            )
            if st.form_submit_button("保存这条"):
                update_memory(m["id"], new_summary, new_importance)
                st.success(f"记忆 #{m['id']} 已保存")

# ---------- 人工纠偏：修正心情 ----------
with st.expander("人工纠偏：修正团子的心情"):
    st.caption("AI 也可能把心情带偏；这里可以手动把它调到你认可的值。")
    manual_mood = st.slider("把心情设为", 0, 100, int(pet["mood"]), key="mood_slider")
    if st.button("保存心情"):
        set_mood(manual_mood)
        st.rerun()

st.divider()

# ---------- 统计 ----------
st.subheader("互动统计")
s = get_stats()
s1, s2, s3, s4 = st.columns(4)
s1.metric("总互动", s["total"])
s2.metric("成功率", f"{s['success_rate']:.0f}%")
s3.metric("兜底次数", s["fallback"])
s4.metric("今日互动", s["today"])
st.caption("成功率 = 非兜底次数 / 总互动次数（分母包含兜底，账才不撒谎）· 今日按 UTC 日期")

# ---------- 重置 ----------
st.divider()
with st.expander("危险区：重置演示数据"):
    st.caption("清空三张表并重建初始状态（团子 0 岁、心情 60、两条旧盆栽记忆）。不可恢复。")
    if st.button("重置演示数据"):
        reset_demo()
        for k in ("last_result", "last_user_msg", "last_change", "finale", "finale_fresh"):
            st.session_state.pop(k, None)
        st.session_state["_clear_after_reset"] = True
        st.rerun()