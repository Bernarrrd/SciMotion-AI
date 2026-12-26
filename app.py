import json
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from src.healer import RunMode, SelfHealingPipeline
from src.tts_helper import VOICE_OPTIONS, concat_clips_and_mix_bgm, synthesize_and_mux

st.set_page_config(
    page_title="SciMotion AI · 一句话生成科普动画",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

SANDBOX_DIR = Path("remotion-sandbox")
HISTORY_FILE = SANDBOX_DIR / "out" / "run_history.json"

INSPIRATION_TOPICS = [
    ("🥃 威士忌酿造密码", "如何酿出好喝的威士忌：从大麦糖化、铜壶蒸馏到橡木桶陈年"),
    ("🧬 人类饮酒演化", "一千万年前祖先的ADH4乙醇脱氢酶基因突变如何让人类学会喝酒"),
    ("🕳️ 黑洞时间膨胀", "黑洞事件视界附近引力红移与时间膨胀效应的对比演示"),
    ("🤖 大模型注意力", "Transformer自注意力机制中QKV矩阵点积与权重分配的可视化流程"),
    ("🌊 傅里叶变换", "傅里叶变换如何将方波拆解为多个不同频率正弦波叠加的动态频谱对比"),
]

USER_MODE_OPTIONS = {
    "pro": {
        "label": "✨ 专业模式（精修推荐）",
        "desc": "多变版式导演 + 高阶物理动效库 + L1–L4 自动质检自愈",
        "engine_mode": "layered_heal",
    },
    "standard": {
        "label": "⚡ 普通模式（极速草稿）",
        "desc": "轻量单次直出，极简卡片构图，速度最快",
        "engine_mode": "one_shot",
    },
}

TECH_MODE_LABELS = {
    "layered_heal": "C组 · 分层自愈（L1编译 + L2规范 + L3抽帧 + L4降级）",
    "naive_retry": "B组 · 普通自愈（报错直传重试）",
    "one_shot": "A组 · 单次生成（One-shot）",
}

st.markdown(
    """
    <style>
    .hero-title {
        font-size: 2.3rem;
        font-weight: 800;
        background: linear-gradient(90deg, #f59e0b 0%, #fbbf24 45%, #38bdf8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.25rem;
    }
    .hero-sub {
        color: #a1a1aa;
        font-size: 1.02rem;
        margin-bottom: 1.2rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def load_history() -> list[dict]:
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def load_latest_mp4_fallback() -> dict | None:
    """若历史 JSON 为空，自动从输出目录捞出最新成片，防止刷新后画面变空。"""
    out_dir = SANDBOX_DIR / "out"
    if not out_dir.exists():
        return None
    mp4s = [
        p for p in out_dir.glob("*.mp4")
        if p.name != "smoke.mp4"
        and "_stitched_raw" not in p.name
        and not (p.name.startswith("long_") and "_ch" in p.name)
    ]
    if not mp4s:
        return None
    latest = max(mp4s, key=lambda p: p.stat().st_mtime)
    return {
        "is_long_video": latest.name.startswith("full3min_"),
        "duration_label": "本地历史成片",
        "topic": latest.stem,
        "mode": "layered_heal" if "layered_heal" in latest.name else "one_shot",
        "compile_success": True,
        "used_fallback": False,
        "rounds_used": 1,
        "repeat_error_count": 0,
        "video_path": str(latest),
        "storyboard": {"title": latest.stem, "subtitle": "从本地输出目录自动恢复"},
        "narration": "",
        "logs": [],
        "metrics": {},
        "created_at": datetime.fromtimestamp(latest.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "wall_time_sec": 0,
    }


def save_record(record: dict) -> None:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    history = load_history()
    history.insert(0, record)
    HISTORY_FILE.write_text(
        json.dumps(history[:30], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def estimate_cost_cny(prompt_tokens: int, completion_tokens: int) -> float:
    return round((prompt_tokens * 1.0 + completion_tokens * 4.0) / 1_000_000, 4)


def _set_topic(full_topic: str) -> None:
    st.session_state["topic_input"] = full_topic


def render_user_result(record: dict) -> None:
    video_path = record.get("video_path")
    storyboard = record.get("storyboard") or {}
    narration = record.get("narration") or storyboard.get("narration") or ""
    duration_tag = record.get("duration_label") or "10秒小样"
    mode_tag = "专业模式" if record.get("mode") == "layered_heal" else (
        "普通模式" if record.get("mode") == "one_shot" else "普通重试（实验）"
    )

    with st.container(border=True):
        top_l, top_r = st.columns([3, 1])
        with top_l:
            st.markdown(f"### 🎬 {storyboard.get('title') or record.get('topic', '')[:20]}")
            st.caption(
                f"规格：{duration_tag} · 模式：{mode_tag} · 主题：{record.get('topic', '')} · 生成时间：{record.get('created_at', '-')}"
            )
        with top_r:
            if video_path and Path(video_path).exists():
                video_bytes = Path(video_path).read_bytes()
                st.download_button(
                    label="⬇️ 下载成片 MP4",
                    data=video_bytes,
                    file_name=Path(video_path).name,
                    mime="video/mp4",
                    use_container_width=True,
                    key=f"dl_{Path(video_path).name}",
                )

        col_vid, col_info = st.columns([1.35, 1], gap="large")
        with col_vid:
            if video_path and Path(video_path).exists():
                st.video(video_path)
            else:
                st.error("本次生成未能产出可用成片。建议切换至「专业模式」重新生成。")

            if record.get("tts_warning"):
                st.info(f"音频提示：{record['tts_warning']}")

        with col_info:
            if record.get("is_long_video"):
                ok_cnt = record.get("chapters_ok", 0)
                fb_cnt = record.get("chapters_fallback", 0)
                total_ch = record.get("total_chapters", 18)
                st.success(f"完整版 3 分钟视频已拼接完成（共 {total_ch} 幕：编译直出 {ok_cnt} 幕，自动兜底 {fb_cnt} 幕）。")
                chapters = record.get("chapters_outline") or []
                if chapters:
                    with st.expander(f"📑 查看全片 {len(chapters)} 幕脚本与版式调度", expanded=True):
                        for ch in chapters:
                            st.markdown(
                                f"**{ch.get('badge')} {ch.get('heading')}** `{ch.get('layout')}`  \n"
                                f"{ch.get('narration', '')}"
                            )
            else:
                if record.get("compile_success"):
                    st.success("画面动效已自动通过质量校验，可直接发布或下载。")
                elif record.get("used_fallback"):
                    st.info("该主题复杂度较高，已自动切换至高稳定精选模板完成出片。")
                else:
                    st.warning("普通模式单次生成出现画面异常，请切换「专业模式」重试。")

                if narration:
                    st.markdown("**🎙️ 配套科普口播词**")
                    st.markdown(f"> {narration}")

                scenes = storyboard.get("scenes") or []
                if scenes:
                    st.markdown("**📑 分镜脚本与版式一览**")
                    for idx, sc in enumerate(scenes, start=1):
                        heading = sc.get("heading", f"片段 {idx}")
                        body = sc.get("body", "")
                        hl = sc.get("highlight", "")
                        ly = sc.get("layout", "")
                        tags = " ".join([f"`{t}`" for t in (hl, ly) if t])
                        st.markdown(f"**{idx}. {heading}** {tags}  \n{body}")


def render_token_monitor_view(current_record: dict | None) -> None:
    """动态运行时消耗监控：展示当前/最新视频精细账单 + 历史真实运行流水对比表。"""
    st.markdown("**📌 当前 / 最近一条视频消耗明细**")
    if current_record:
        m = current_record.get("metrics") or {}
        p_tk = int(m.get("prompt_tokens") or 0)
        c_tk = int(m.get("completion_tokens") or 0)
        t_tk = int(m.get("total_tokens") or 0)
        cost = estimate_cost_cny(p_tk, c_tk)
        cur_df = pd.DataFrame(
            [
                {
                    "主题": (current_record.get("storyboard") or {}).get("title") or current_record.get("topic", "")[:14],
                    "规格": current_record.get("duration_label") or "10秒小样",
                    "底层模式": current_record.get("mode", "-"),
                    "输入 Token": p_tk,
                    "输出 Token": c_tk,
                    "总 Token": t_tk,
                    "LLM 调用": int(m.get("llm_calls") or 0),
                    "迭代轮次": int(current_record.get("rounds_used") or 0),
                    "总耗时(s)": round(float(current_record.get("wall_time_sec") or 0), 2),
                    "预估成本(¥)": cost,
                }
            ]
        )
        st.dataframe(cur_df, use_container_width=True, hide_index=True)
    else:
        st.info("暂无当前生成记录。")

    st.markdown("**📊 历史生成 Token 与成本流水（按时间倒序，实时更新）**")
    history_list = load_history()
    if not history_list:
        st.caption("还没有历史运行记录，生成第一条视频后这里会自动开始统计。")
        return

    current_ts = (current_record or {}).get("created_at")
    rows = []
    for idx, h in enumerate(history_list):
        m = h.get("metrics") or {}
        p_tk = int(m.get("prompt_tokens") or 0)
        c_tk = int(m.get("completion_tokens") or 0)
        t_tk = int(m.get("total_tokens") or 0)
        status_label = (
            "✅ 编译直出"
            if h.get("compile_success")
            else ("🛡️ L4兜底" if h.get("used_fallback") else "❌ 失败")
        )
        title = str((h.get("storyboard") or {}).get("title") or h.get("topic", "")[:12])
        created_str = str(h.get("created_at") or "-")
        time_display = created_str[5:19] if len(created_str) >= 16 else created_str
        prefix = "🆕 " if (current_ts and h.get("created_at") == current_ts and idx == 0) else ""
        rows.append(
            {
                "生成时间": time_display,
                "作品": f"{prefix}{title}",
                "规格": h.get("duration_label") or ("3分钟完整版" if h.get("is_long_video") else "10秒小样"),
                "模式": h.get("mode", "-"),
                "状态": status_label,
                "轮次": int(h.get("rounds_used") or 0),
                "输入Token": p_tk,
                "输出Token": c_tk,
                "总Token": t_tk,
                "耗时(s)": round(float(h.get("wall_time_sec") or 0), 1),
                "成本(¥)": estimate_cost_cny(p_tk, c_tk),
            }
        )

    df = pd.DataFrame(rows)
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("累计生成次数", f"{len(df)} 次")
    s2.metric("单次平均 Token", f"{int(df['总Token'].mean()):,}")
    s3.metric("累计消耗 Token", f"{int(df['总Token'].sum()):,}")
    s4.metric("累计预估 API 费用", f"¥{df['成本(¥)'].sum():.4f}")

    st.dataframe(df, use_container_width=True, hide_index=True)

    recent = df.head(10).iloc[::-1].copy().reset_index(drop=True)
    recent["标签"] = [
        f"{i + 1}. {str(t).replace('🆕 ', '')[:6]} ({str(tm)[-8:]})"
        for i, (t, tm) in enumerate(zip(recent["作品"], recent["生成时间"]))
    ]
    st.markdown("**最近 10 次生成 Token 消耗对比**")
    st.bar_chart(recent.set_index("标签")[["输入Token", "输出Token"]])


def render_tech_panel(record: dict | None) -> None:
    """独立挂载在主舞台最下方，切换开关时不会破坏上方创作区和视频播放器的 DOM 状态。"""
    st.divider()
    st.markdown("### 🔬 技术透视面板（自愈诊断与实时 Token 监控）")
    tab_diag, tab_cost = st.tabs(["🧩 当前作品分层自愈轨迹", "💰 实时 Token 与成本监控"])

    with tab_diag:
        if not record:
            st.info("暂无可诊断作品，请先生成一条视频或从左侧历史库载入。")
        else:
            metrics = record.get("metrics") or {}
            p_tk = int(metrics.get("prompt_tokens") or 0)
            c_tk = int(metrics.get("completion_tokens") or 0)
            t_tk = int(metrics.get("total_tokens") or 0)
            est_cost = estimate_cost_cny(p_tk, c_tk)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("引擎模式", record.get("mode", "-"))
            m2.metric("总迭代轮次 / 重复指纹", f"{record.get('rounds_used', 0)} 轮", f"重复 {record.get('repeat_error_count', 0)} 次")
            m3.metric("Token / 预估费用", f"{t_tk:,}", f"约 ¥{est_cost:.4f}")
            m4.metric("LLM 调用 / 总耗时", f"{metrics.get('llm_calls', 0)} 次", f"{record.get('wall_time_sec', 0)} s")

            t_col1, t_col2 = st.columns(2)
            with t_col1:
                st.markdown("**分层错误拦截与修复轨迹**")
                logs = record.get("logs") or []
                if not logs:
                    st.caption("该记录无详细自愈日志（可能是从本地 MP4 目录恢复的旧成片）。")
                for item in logs:
                    r_idx = item.get("round_idx")
                    st_code = item.get("status")
                    level = item.get("error_level") or "NONE"
                    fp = item.get("error_fingerprint") or "-"
                    strategy = item.get("strategy_used") or ""
                    summary = (item.get("error_summary") or "")[:160]
                    if st_code == "PASS":
                        st.success(f"第 {r_idx} 轮 · PASS | {strategy}")
                    elif st_code == "TRIGGER_FALLBACK":
                        st.warning(f"第 {r_idx} 轮 · L4 降级 | `{level}` | 指纹 `{fp}` | {summary}")
                    else:
                        st.error(f"第 {r_idx} 轮 · {st_code} | `{level}` | 指纹 `{fp}` | {strategy}  \n`{summary}`")
            with t_col2:
                if record.get("final_code"):
                    with st.expander("查看最终 Remotion TSX 代码", expanded=False):
                        st.code(record.get("final_code", ""), language="tsx")
                with st.expander("查看原始分镜 JSON", expanded=False):
                    st.json(record.get("storyboard") or {})

    with tab_cost:
        render_token_monitor_view(record)


def run_short_sample(
    clean_topic: str,
    engine_mode: RunMode,
    max_retries: int,
    enable_tts: bool,
    voice_label: str,
    enable_bgm: bool,
    tech_mode: bool,
) -> None:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_name = f"sample10s_{engine_mode}_{ts}.mp4"
    status_title = "正在生成 10 秒科普小样..." if not tech_mode else f"正在运行 10s 管线 [{engine_mode}]..."
    with st.status(status_title, expanded=tech_mode) as status:
        t0 = time.perf_counter()
        pipe = SelfHealingPipeline(str(SANDBOX_DIR))
        st.write("✍️ 正在规划 3 套不同版式分镜并编写高阶动效...")
        res = pipe.run(
            topic=clean_topic,
            mode=engine_mode,
            max_retries=max_retries,
            render_video=True,
            output_name=out_name,
        )
        final_video_path = res.video_path
        narration_text = (res.storyboard or {}).get("narration", "")
        tts_warning = None

        if (enable_tts or enable_bgm) and final_video_path:
            st.write("🎙️ 正在合成配音与 We Never 配乐并自动混音...")
            final_video_path, narration_text, tts_warning = synthesize_and_mux(
                video_path=final_video_path,
                storyboard=res.storyboard,
                voice=VOICE_OPTIONS[voice_label],
                rate="+20%",
                sandbox_dir=SANDBOX_DIR,
                enable_tts=enable_tts,
                enable_bgm=enable_bgm,
            )

        total_wall = round(time.perf_counter() - t0, 2)
        record = asdict(res)
        record["is_long_video"] = False
        record["duration_label"] = "10秒小样"
        record["video_path"] = final_video_path
        record["narration"] = narration_text
        record["tts_warning"] = tts_warning
        record["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        record["wall_time_sec"] = total_wall
        save_record(record)
        st.session_state["current_record"] = record
        status.update(label=f"✅ 10 秒小样创作完成（耗时 {total_wall} 秒）", state="complete", expanded=False)


def run_full_3min_video(
    clean_topic: str,
    engine_mode: RunMode,
    max_retries: int,
    enable_tts: bool,
    voice_label: str,
    enable_bgm: bool,
) -> None:
    num_chapters = 18
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    t0 = time.perf_counter()
    pipe = SelfHealingPipeline(str(SANDBOX_DIR))

    progress_bar = st.progress(0, text="✍️ 正在由总编剧规划 3 分钟（18 幕）深度科普脚本...")
    log_box = st.status("🎬 正在分段生产 3 分钟完整科普视频（共 18 幕，每幕独立质检自愈；生成期间请勿切换页面开关）", expanded=True)

    with log_box:
        chapters, plan_metrics = pipe.plan_long_chapters(clean_topic, num_chapters=num_chapters)
        st.write(f"✅ 已完成 18 幕连贯剧本规划：《{chapters[0].get('title', clean_topic[:10])}》")

        agg_metrics = {
            "llm_calls": plan_metrics.get("llm_calls", 0),
            "prompt_tokens": plan_metrics.get("prompt_tokens", 0),
            "completion_tokens": plan_metrics.get("completion_tokens", 0),
            "total_tokens": plan_metrics.get("total_tokens", 0),
            "llm_time_sec": plan_metrics.get("llm_time_sec", 0.0),
        }
        clip_paths: list[str] = []
        chapters_outline: list[dict] = []
        agg_logs: list[dict] = []
        total_rounds = 0
        total_repeats = 0
        ok_cnt = 0
        fb_cnt = 0

        for idx, ch_sb in enumerate(chapters, start=1):
            heading = ch_sb["scenes"][0].get("heading", f"第{idx}幕")
            ly = ch_sb.get("primary_layout", "")
            progress_bar.progress(
                int(((idx - 1) / (num_chapters + 1)) * 100),
                text=f"🎨 正在渲染第 {idx}/{num_chapters} 幕：{heading}（版式：{ly}）...",
            )
            ch_out_name = f"long_{ts}_ch{idx:02d}.mp4"
            res = pipe.run(
                topic=clean_topic,
                mode=engine_mode,
                max_retries=max_retries,
                render_video=True,
                output_name=ch_out_name,
                preset_storyboard=ch_sb,
            )

            for k in ("llm_calls", "prompt_tokens", "completion_tokens", "total_tokens"):
                agg_metrics[k] += res.metrics.get(k, 0)
            agg_metrics["llm_time_sec"] = round(agg_metrics["llm_time_sec"] + res.metrics.get("llm_time_sec", 0.0), 2)
            total_rounds += res.rounds_used
            total_repeats += res.repeat_error_count
            if res.compile_success:
                ok_cnt += 1
            elif res.used_fallback:
                fb_cnt += 1

            for lg in res.logs:
                d = asdict(lg)
                d["strategy_used"] = f"[第{idx:02d}幕] {d.get('strategy_used', '')}"
                agg_logs.append(d)

            if res.video_path:
                voiced_clip, _, _ = synthesize_and_mux(
                    video_path=res.video_path,
                    storyboard=ch_sb,
                    voice=VOICE_OPTIONS[voice_label],
                    rate="+18%",
                    sandbox_dir=SANDBOX_DIR,
                    enable_tts=enable_tts,
                    enable_bgm=False,
                    ensure_audio_track=True,
                )
                clip_paths.append(voiced_clip)
                tag = "✅ 校验通过" if res.compile_success else "🛡️ L4 兜底"
                st.write(f"第 {idx:02d}/{num_chapters} 幕 [{ly}] · {heading} — {tag}（{res.rounds_used} 轮）")
            else:
                st.write(f"⚠️ 第 {idx:02d}/{num_chapters} 幕生成失败，已跳过")

            chapters_outline.append(
                {
                    "badge": ch_sb.get("chapter_badge"),
                    "heading": heading,
                    "layout": ly,
                    "narration": ch_sb.get("narration", ""),
                }
            )

        progress_bar.progress(95, text="🎵 正在无缝拼接 18 幕视频并铺设全片连贯 We Never 配乐...")
        final_out = SANDBOX_DIR / "out" / f"full3min_{engine_mode}_{ts}.mp4"
        stitched_path, stitch_warn = concat_clips_and_mix_bgm(
            clip_paths=clip_paths,
            output_path=final_out,
            sandbox_dir=SANDBOX_DIR,
            enable_bgm=enable_bgm,
        )

        total_wall = round(time.perf_counter() - t0, 2)
        progress_bar.progress(100, text=f"✅ 3 分钟完整科普视频生成完成（共 {len(clip_paths)} 幕，总耗时 {total_wall} 秒）")
        log_box.update(label=f"✅ 3 分钟完整视频制作完成（耗时 {round(total_wall / 60, 1)} 分钟）", state="complete", expanded=False)

    record = {
        "is_long_video": True,
        "duration_label": f"3分钟完整版（{len(clip_paths) * 10}秒）",
        "total_chapters": num_chapters,
        "chapters_ok": ok_cnt,
        "chapters_fallback": fb_cnt,
        "chapters_outline": chapters_outline,
        "topic": clean_topic,
        "mode": engine_mode,
        "compile_success": ok_cnt == num_chapters,
        "used_fallback": fb_cnt > 0,
        "rounds_used": total_rounds,
        "repeat_error_count": total_repeats,
        "video_path": stitched_path,
        "storyboard": {"title": chapters[0].get("title", clean_topic[:10]), "subtitle": chapters[0].get("subtitle", "")},
        "narration": "\n".join(c["narration"] for c in chapters_outline),
        "tts_warning": stitch_warn,
        "final_code": "",
        "logs": agg_logs,
        "metrics": agg_metrics,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "wall_time_sec": total_wall,
    }
    save_record(record)
    st.session_state["current_record"] = record


# ================= 初始化默认作品状态（防刷新丢失） =================
if "topic_input" not in st.session_state:
    st.session_state["topic_input"] = ""

if "current_record" not in st.session_state or not st.session_state["current_record"]:
    hist = load_history()
    valid_hist = [h for h in hist if h.get("video_path") and Path(h["video_path"]).exists()]
    if valid_hist:
        st.session_state["current_record"] = valid_hist[0]
    else:
        st.session_state["current_record"] = load_latest_mp4_fallback()


# ================= 顶部导航（永远固定位置） =================
head_left, head_right = st.columns([4.0, 1.4])
with head_left:
    st.markdown('<div class="hero-title">✨ SciMotion AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">输入一句话科普主题，支持 10 秒灵感小样极速预览，或一键生成 3 分钟完整科普纪录片</div>', unsafe_allow_html=True)
with head_right:
    st.write("")
    tech_mode = st.toggle(
        "🔬 技术透视模式",
        key="tech_mode_toggle",
        help="生成完成后开启，会在页面下方原地展开底层自愈日志与实时 Token 消耗监控（不会清空当前视频）",
    )


# ================= 侧边栏 =================
tech_override_mode: RunMode | None = None
max_retries = 3

with st.sidebar:
    st.subheader("🎞️ 历史作品库")
    history_list = load_history()
    if history_list:
        labels = [
            f"{'🎬3分' if h.get('is_long_video') else '⚡10秒'} | {(h.get('storyboard') or {}).get('title') or h.get('topic', '')[:10]} ({h.get('created_at', '')[5:16]})"
            for h in history_list
        ]
        chosen_idx = st.selectbox(
            "选择已生成作品秒开预览",
            list(range(len(labels))),
            format_func=lambda i: labels[i],
            key="history_select",
        )
        if st.button("载入该作品", use_container_width=True, key="load_hist_btn"):
            st.session_state["current_record"] = history_list[chosen_idx]
    else:
        st.caption("还没有历史作品，生成第一条后会自动保存在这里。")

    if tech_mode:
        st.divider()
        st.subheader("🧪 实验参数覆盖")
        override = st.selectbox(
            "底层引擎模式覆盖",
            options=["follow_ui", "layered_heal", "naive_retry", "one_shot"],
            format_func=lambda x: "跟随主界面模式开关" if x == "follow_ui" else TECH_MODE_LABELS[x],
            key="override_mode_select",
        )
        if override != "follow_ui":
            tech_override_mode = override  # type: ignore[assignment]
        max_retries = st.slider("最大修复重试预算 (K)", 1, 5, 3, key="max_retries_slider")


# ================= 核心创作区（DOM 位置永久固定，不随技术开关移位） =================
with st.container(border=True):
    topic = st.text_input(
        "你想把什么科学原理做成动画？",
        key="topic_input",
        placeholder="例如：解释量子隧穿效应为什么能让太阳在较低温度下发生核聚变...",
    )

    st.caption("热门科普灵感一键填入：")
    chip_cols = st.columns(len(INSPIRATION_TOPICS))
    for idx, (short_label, full_topic) in enumerate(INSPIRATION_TOPICS):
        chip_cols[idx].button(
            short_label,
            key=f"chip_{idx}",
            use_container_width=True,
            on_click=_set_topic,
            args=(full_topic,),
        )

    st.divider()

    opt_col1, opt_col2 = st.columns([1.4, 1.1], vertical_alignment="top")
    with opt_col1:
        user_mode_key = st.radio(
            "生成质量模式",
            options=["pro", "standard"],
            format_func=lambda k: USER_MODE_OPTIONS[k]["label"],
            horizontal=True,
            key="user_mode_radio",
        )
        st.caption(USER_MODE_OPTIONS[user_mode_key]["desc"])

    with opt_col2:
        enable_tts = st.toggle("🎙️ 自动生成 AI 科普配音", value=True, key="enable_tts_toggle")
        voice_label = st.selectbox(
            "配音音色",
            options=list(VOICE_OPTIONS.keys()),
            disabled=not enable_tts,
            label_visibility="collapsed",
            key="voice_select",
        )
        enable_bgm = st.toggle("🎵 开启背景配乐（We Never）", value=True, key="enable_bgm_toggle")

    st.write("")
    btn_col1, btn_col2 = st.columns(2, gap="medium")
    with btn_col1:
        sample_clicked = st.button("⚡ 生成 10 秒小样", type="primary", use_container_width=True, key="btn_sample_10s")
        st.caption("约 35–55 秒出片 · 3 幕多变版式快速验证画风与创意")
    with btn_col2:
        full_clicked = st.button("🎬 生成 3 分钟完整视频", type="secondary", use_container_width=True, key="btn_full_3min")
        st.caption("18 幕深度科普自动无缝拼接 · 预计耗时 12–16 分钟，全片连贯配乐")

if sample_clicked or full_clicked:
    clean_topic = (topic or "").strip()
    if not clean_topic:
        st.warning("先输入一句话科普主题，或点上面任意一个灵感标签试试。")
    else:
        engine_mode: RunMode = tech_override_mode or USER_MODE_OPTIONS[user_mode_key]["engine_mode"]
        if sample_clicked:
            run_short_sample(clean_topic, engine_mode, max_retries, enable_tts, voice_label, enable_bgm, tech_mode)
        else:
            run_full_3min_video(clean_topic, engine_mode, max_retries, enable_tts, voice_label, enable_bgm)


# ================= 作品预览区（永远固定在同一层级，切换开关绝不丢失） =================
current = st.session_state.get("current_record")
if current:
    render_user_result(current)


# ================= 技术透视区（仅在底部按需展开/收起） =================
if tech_mode:
    render_tech_panel(current)