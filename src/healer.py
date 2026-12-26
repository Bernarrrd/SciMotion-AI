import json
import re
from dataclasses import dataclass, field
from typing import Literal

from src.llm_client import LLMClient
from src.remotion_docs import get_relevant_docs
from src.sandbox import RemotionSandbox

RunMode = Literal["one_shot", "naive_retry", "layered_heal"]

LAYOUT_CYCLE = [
    "full_callout",
    "split_infographic",
    "top_stage_bottom_strip",
    "dual_compare",
]


@dataclass
class AttemptLog:
    round_idx: int
    status: str
    error_level: str | None = None
    error_fingerprint: str | None = None
    error_summary: str | None = None
    strategy_used: str = ""


@dataclass
class PipelineResult:
    topic: str
    mode: RunMode
    compile_success: bool
    used_fallback: bool
    rounds_used: int
    repeat_error_count: int
    video_path: str | None
    storyboard: dict
    final_code: str
    logs: list[AttemptLog] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)


PLANNER_SYSTEM = """你是顶级科普短视频分镜编剧。
将用户输入的科普主题拆解为 10 秒（300帧，30fps）的 3 段式高质感暗黑科普分镜，严格输出合法 JSON，不要输出任何额外说明文字。
必须为 3 个分镜分配【互不相同】的 layout 版式（从 "full_callout", "split_infographic", "top_stage_bottom_strip", "dual_compare" 中选 3 个不同值），避免视觉单调死板。

JSON 结构必须如下：
{
  "title": "主标题（8字以内）",
  "subtitle": "副标题（16字以内）",
  "narration": "一段严格控制在34到38字的连贯中文科普口播旁白，口语自然、确保8.5秒内完整念完",
  "scenes": [
    {
      "layout": "full_callout",
      "heading": "小节标题（10字以内）",
      "body": "精炼科普解说文案（26字以内）",
      "highlight": "核心关键词或关键数值（如 40倍 / 78℃ / 12年）",
      "steps": [
        "要点1（12字以内）",
        "要点2（12字以内）",
        "要点3（12字以内）"
      ],
      "visual_idea": "针对当前主题设计的具体动态物理图形与标注方案"
    }
  ]
}"""

LONG_PLANNER_SYSTEM = """你是顶级 B站/YouTube 科普纪录片总编剧。
将用户的科普主题规划为一部完整的 3 分钟（180秒）深度科普视频，精确拆解为 18 个连贯递进的 10 秒章节（涵盖：悬念引入 -> 基础概念 -> 核心原理解析 -> 微观/物理机制 -> 关键对比与数据 -> 现实应用与总结）。

硬性要求：
1. 严格输出合法 JSON 对象，格式为 {"title": "全片主标题（10字以内）", "subtitle": "全片副标题", "chapters": [ ...18个章节对象... ]}，严禁输出任何多余解释文字。
2. 每个章节的 narration 必须严格控制在 34 到 40 个汉字之间，上下章节口播要像纪录片一样自然衔接，不要每章都重新打招呼。
3. 每个章节必须指定一个 layout，从 "full_callout", "split_infographic", "top_stage_bottom_strip", "dual_compare" 中选择，且【相邻两个章节严禁使用相同的 layout】。
4. 每个章节对象结构如下：
{
  "chapter_index": 1,
  "heading": "本章节小标题（10字以内）",
  "narration": "本章节34到40字连贯口播旁白",
  "layout": "full_callout",
  "highlight": "核心数据或关键词",
  "body": "本章节一句话金句字幕（18字以内）",
  "steps": ["关键机制1（12字以内）", "关键机制2（12字以内）", "关键机制3（12字以内）"],
  "visual_idea": "本章节具体动态视觉画面描述"
}"""

VISUAL_KIT_GUIDE = """【本地预制高阶视觉组件库 `./VisualKit`（直接 import 使用）】
import { CyberGridBg, GlassCard, PulseNode, AnimatedNumber, EnergyBar, SvgDrawArrow, SvgLiquidTank, SvgParticleStream } from "./VisualKit";

SVG 内部专用组件（严禁放在 <svg> 外部）：
1. <SvgLiquidTank x={120} y={100} width={220} height={220} fillRatio={0.65} startColor="#38bdf8" endColor="#d97706" startFrame={8} duration={65} rx={30} strokeColor="#f59e0b" label="容器名" bubbles={true} />
2. <SvgParticleStream points={[[340, 150], [420, 150], [420, 260]]} color="#fbbf24" count={7} speed={0.02} radius={4} showTrack={true} />
3. <SvgDrawArrow x1={120} y1={200} x2={380} y2={200} startFrame={12} duration={20} color="#f59e0b" label="过程名" curved={false} />

HTML 布局专用组件（严禁放进 <svg> 内部）：
4. <CyberGridBg accentColor="#f59e0b" secondaryColor="#38bdf8" /> -> 放根 <AbsoluteFill> 最底层。
5. <AnimatedNumber from={0} to={70} suffix="%" startFrame={10} duration={28} color="#fbbf24" fontSize={54} label="指标名" />
6. <GlassCard title="标题" accentColor="#f59e0b" startFrame={10} width={420}>...</GlassCard>
7. <PulseNode label="节点" sublabel="副说明" iconText="核心词" color="#38bdf8" size={92} startFrame={8} />
8. <EnergyBar label="指标" value={85} max={100} unit="%" color="#38bdf8" startFrame={14} duration={26} />"""

CODER_SYSTEM_STANDARD = """你是 Remotion 与 TypeScript 工程师。
根据给定的科普分镜 JSON，快速编写一个简洁的 `GeneratedScene.tsx`（普通极速草稿版）。

硬性约束：
1. 必须精确导出：`export const GeneratedScene: React.FC = () => { ... }`。
2. 画布 1280x720，300帧（30fps），深色背景 + 简洁信息卡片，字体 `'Microsoft YaHei', sans-serif`。
3. 只能从 `react` 和 `remotion` 导入，严禁外部 URL、`<Img>`/`<Video>`/`<Audio>` 或 CSS transition/animation。
4. 所有 `interpolate` 的 `inputRange` 严格递增并带 `{ extrapolateLeft: "clamp", extrapolateRight: "clamp" }`。
5. 采用三段式纵向 Flex 布局：Header(80px) + Stage(flex:1, overflow:hidden) + Footer(96px)。顶部 Header 和底部 Footer 严禁包裹在 `<Sequence>` 内；`<Sequence layout="none">` 仅用于 Stage 内部。
6. 保持极简基础排版，代码控制在 160 行以内。只输出 ```tsx ... ``` 代码块。"""

CODER_SYSTEM_PRO = f"""你是顶级科普 Motion Graphics 动效导演（风格对标 Kurzgesagt 与 Vox 科普图解），精通 Remotion 与 TypeScript。
你的核心使命：【用多变且高级的电影级版式，把动态图形与精炼原理解析自然融合，绝不死板套同一个模板】。

{VISUAL_KIT_GUIDE}

硬性工程约束（违反必报错）：
1. 必须精确导出：`export const GeneratedScene: React.FC = () => {{ ... }}`。
2. 画布固定 1280x720，总时长 300 帧（30fps），字体 `'Microsoft YaHei', sans-serif`。
3. 只能从 `react`、`remotion` 和 `./VisualKit` 导入（严禁第三方包、外部 URL、`<Img>`/`<Video>`/`<Audio>`）。
4. 严禁 CSS `transition`、`animation`、`@keyframes` 或 `animate-*`，所有动效由 `useCurrentFrame()`、`interpolate()`（`inputRange` 严格递增且带 clamp）或 `spring()` 驱动。

三段式安全区框架（严禁任何文字重叠或出界）：
5. 根 `<AbsoluteFill>` 底层放 `<CyberGridBg />`，上层为纵向 Flex 主容器（`position: "relative", zIndex: 1, display: "flex", flexDirection: "column", height: "100%", padding: "24px 44px", boxSizing: "border-box"`）：
   - 顶部 Header（固定高度 `60px`）：左侧放主标题，右侧放章节进度胶囊（若 JSON 提供 `chapter_badge` 如 `03 / 18` 则显示它，否则显示 `01 / 03`）。
   - 中间 Stage 主舞台（`flex: 1, position: "relative", overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center"`）：核心动效与图文演绎区。
   - 底部 Footer（固定高度 `60px`）：居中放一行精炼科普金句字幕（≤20字）+ 细长底部进度条。
6. 防止 `<Sequence>` 破坏 Flex 布局：Header 和 Footer 严禁包裹在 `<Sequence>` 内（请直接用 `frame` 计算当前索引切换文字）；`<Sequence layout="none">` 仅允许在 Stage 内部使用。

【核心视觉铁律：4 种多变版式池（严格按分镜 JSON 的 `layout` 执行，严禁所有画面都塞进右侧大方块）】
7. 你必须严格根据分镜中指定的 `layout` 采用对应构图（若为 10 秒 3 幕小样，3 幕必须分别使用 3 种不同版式；若为长视频单个 10 秒章节 `video_type === "chapter"`，整 300 帧专注把该章节指定的 1 种版式做精做透、分 0-150 和 150-300 两拍渐进演化）：
   - **`full_callout`（全幅全景 + 悬浮引线标注）**：【严禁使用右侧大 GlassCard！】中间直接铺满宽画布 SVG（`viewBox="0 0 1160 470"`）展示完整物理装置、微观结构或粒子演化过程，用 SVG 细折线引线 + 小型半透明标签框在关键部件旁直接标出 8~14 字原理解释，视觉开阔大气。
   - **`split_infographic`（左右图解式）**：左 56% 动态 SVG 科学装置（`viewBox="0 0 640 460"`）+ 右 44% 精致 `<GlassCard>` 承载 1 个 `<AnimatedNumber>` 和 3 条带 ①②③ 序号的渐进原理解析。
   - **`top_stage_bottom_strip`（上图下文演化式）**：Stage 内部纵向分两层——上方 68% 宽屏 SVG（`viewBox="0 0 1160 320"`）演示核心动态变化（波形、轨迹、流体、能量流），下方 32% 横向并排 3 张极简轻量步骤胶囊卡片，随帧数依次发光高亮对应原理。
   - **`dual_compare`（双核对比 + 中心聚焦）**：左右两侧分别放置动态 SVG 机制对照（如变化前 vs 变化后、状态 A vs 状态 B），正中间用 `<AnimatedNumber>` 或发光箭头锚定核心量化差距与 2 行短评。
8. 所有图形与文字必须严格贴合当前输入 JSON 的真实科普主题，严禁出现与主题无关的元素；画面必须有持续微动效（流体、粒子、波浪、呼吸缩放），绝不死寂。
9. 代码结构清晰，建议 280~420 行。只输出完整 TSX 代码，包裹在 ```tsx ... ``` 中，不要输出解释。"""


def extract_code_block(text: str, lang: str = "tsx") -> str:
    pattern = rf"```(?:{lang}|typescript|ts|json)?\s*([\s\S]*?)```"
    m = re.search(pattern, text, re.IGNORECASE)
    return m.group(1).strip() if m else text.strip()


class SelfHealingPipeline:
    def __init__(self, sandbox_dir: str = "remotion-sandbox") -> None:
        self.llm = LLMClient()
        self.sandbox = RemotionSandbox(sandbox_dir)

    def _plan(self, topic: str) -> dict:
        raw = self.llm.chat(PLANNER_SYSTEM, f"科普主题：{topic}", stage="planner", temperature=0.45, thinking=False)
        cleaned = extract_code_block(raw, "json")
        try:
            data = json.loads(cleaned)
            if "scenes" in data and isinstance(data["scenes"], list) and len(data["scenes"]) >= 1:
                # 兜底确保 3 幕版式各不相同
                used: set[str] = set()
                for idx, sc in enumerate(data["scenes"]):
                    ly = sc.get("layout")
                    if ly not in LAYOUT_CYCLE or ly in used:
                        ly = next((x for x in LAYOUT_CYCLE if x not in used), LAYOUT_CYCLE[idx % len(LAYOUT_CYCLE)])
                        sc["layout"] = ly
                    used.add(ly)
                return data
        except json.JSONDecodeError:
            pass
        return {
            "title": topic[:10],
            "subtitle": "核心原理可视化科普",
            "narration": f"十秒带你拆解{topic[:12]}背后的核心机制与科学演化规律。",
            "scenes": [
                {
                    "layout": "full_callout",
                    "heading": "现象与起点",
                    "body": f"探索{topic[:16]}的底层物理或生物起点。",
                    "highlight": "核心机制",
                    "steps": ["初始状态建立", "关键触发条件", "核心变化启动"],
                    "visual_idea": "全幅动态原理装置与引线标注",
                },
                {
                    "layout": "top_stage_bottom_strip",
                    "heading": "动态演化过程",
                    "body": "观察关键变量如何驱动系统发生结构性跃迁。",
                    "highlight": "关键转化",
                    "steps": ["能量或物质流动", "临界条件突破", "新状态逐步成型"],
                    "visual_idea": "宽屏粒子与波形演化配下方三步高亮条",
                },
                {
                    "layout": "dual_compare",
                    "heading": "对比与结论",
                    "body": "这一规律最终塑造了我们所见的宏观结果。",
                    "highlight": "核心结论",
                    "steps": ["变化前后对照", "核心指标跃升", "现实世界影响"],
                    "visual_idea": "左右动态对照与居中大号核心指标",
                },
            ],
        }

    def plan_long_chapters(self, topic: str, num_chapters: int = 18) -> tuple[list[dict], dict]:
        """规划 3 分钟（18 个 10 秒章节）完整科普视频的连贯分镜，返回 (章节storyboard列表, planner指标)。"""
        self.llm.reset_metrics()
        prompt = f"科普主题：{topic}\n请严格规划 {num_chapters} 个连贯的 10 秒章节（总时长 {num_chapters * 10} 秒）。"
        raw = self.llm.chat(LONG_PLANNER_SYSTEM, prompt, stage="long_planner", temperature=0.45, thinking=False)
        cleaned = extract_code_block(raw, "json")

        main_title = topic[:10]
        main_subtitle = "深度科普完整解析"
        raw_chapters: list[dict] = []
        try:
            data = json.loads(cleaned)
            main_title = data.get("title") or main_title
            main_subtitle = data.get("subtitle") or main_subtitle
            if isinstance(data.get("chapters"), list):
                raw_chapters = data["chapters"]
        except json.JSONDecodeError:
            pass

        # 数量兜底：补足或截断到精确 num_chapters 幕，避免缺章
        while len(raw_chapters) < num_chapters:
            idx = len(raw_chapters) + 1
            raw_chapters.append(
                {
                    "chapter_index": idx,
                    "heading": f"核心机制拆解 {idx}",
                    "narration": f"接下来我们继续深入观察{topic[:10]}在这一关键阶段呈现出的规律与变化。",
                    "layout": LAYOUT_CYCLE[(idx - 1) % len(LAYOUT_CYCLE)],
                    "highlight": f"阶段 {idx}",
                    "body": f"深入解析第 {idx} 阶段的关键科学逻辑",
                    "steps": ["观察初始变量", "分析核心作用机制", "总结阶段结果"],
                    "visual_idea": "结合主题特征构建动态科学原理图解",
                }
            )
        raw_chapters = raw_chapters[:num_chapters]

        # 强制相邻章节不重复版式，并转为每个 10s 章节可直接送入 pipeline.run 的 storyboard
        chapter_storyboards: list[dict] = []
        prev_layout = ""
        for idx, ch in enumerate(raw_chapters, start=1):
            ly = ch.get("layout")
            if ly not in LAYOUT_CYCLE or ly == prev_layout:
                ly = next((x for x in LAYOUT_CYCLE if x != prev_layout), LAYOUT_CYCLE[idx % len(LAYOUT_CYCLE)])
            prev_layout = ly

            heading = str(ch.get("heading") or f"第 {idx} 幕")
            body = str(ch.get("body") or heading)
            highlight = str(ch.get("highlight") or f"第{idx}节")
            steps = ch.get("steps") if isinstance(ch.get("steps"), list) else ["核心原理拆解", "动态过程演化", "阶段性结论"]
            narration = str(ch.get("narration") or body)
            visual_idea = str(ch.get("visual_idea") or heading)

            # 保持 scenes 结构（供 L4 SafeFallbackScene 直接兼容复用）
            sb = {
                "video_type": "chapter",
                "chapter_index": idx,
                "total_chapters": num_chapters,
                "chapter_badge": f"{idx:02d} / {num_chapters:02d}",
                "primary_layout": ly,
                "title": main_title,
                "subtitle": main_subtitle,
                "narration": narration,
                "scenes": [
                    {
                        "layout": ly,
                        "heading": heading,
                        "body": body,
                        "highlight": highlight,
                        "steps": steps[:3],
                        "visual_idea": visual_idea,
                    }
                ],
            }
            chapter_storyboards.append(sb)

        return chapter_storyboards, self.llm.summary()

    def _generate_initial_code(self, storyboard: dict, mode: RunMode) -> str:
        use_pro = mode == "layered_heal"
        system_prompt = CODER_SYSTEM_PRO if use_pro else CODER_SYSTEM_STANDARD
        prompt = f"请根据以下分镜 JSON 编写完整的 GeneratedScene.tsx：\n{json.dumps(storyboard, ensure_ascii=False, indent=2)}"
        raw = self.llm.chat(
            system_prompt,
            prompt,
            stage="coder_init_pro" if use_pro else "coder_init_std",
            temperature=0.2,
            thinking=use_pro,
        )
        return extract_code_block(raw, "tsx")

    def _build_repair_prompt(
        self,
        mode: RunMode,
        code: str,
        error_level: str,
        error_log: str,
        rule_keys: list[str],
        memory_notes: list[str],
    ) -> tuple[str, str]:
        if mode == "naive_retry":
            strategy = "B组-普通报错直传重试"
            user_prompt = (
                f"以下代码执行失败，请根据报错重新输出完整正确的 GeneratedScene.tsx（用 ```tsx 包裹）：\n\n"
                f"【当前代码】\n```tsx\n{code}\n```\n\n【报错信息】\n{error_log}"
            )
            return strategy, user_prompt

        memory_block = ""
        if memory_notes:
            memory_block = "\n【跨轮次错误记忆（严禁重犯以下已失败路径）】\n" + "\n".join(memory_notes) + "\n"

        vk_hint = f"\n{VISUAL_KIT_GUIDE}\n" if ("VisualKit" in code or "VisualKit" in error_log) else ""

        if error_level == "L1_SYNTAX_TYPE":
            strategy = "C组-L1编译类型定向局部修复"
            directive = f"这是一次 TypeScript 静态语法/类型错误。请严格对照报错行号与 TS 错误码修正类型声明、导入或组件 Props，保留原有高阶视觉动效与版式不变。{vk_hint}"
        elif error_level == "L2_REMOTION_API":
            strategy = "C组-L2 Remotion API规范文档注入修复"
            docs = get_relevant_docs(error_log, rule_keys)
            directive = f"这是一次 Remotion API 规范误用。请严格遵守以下官方文档规范重写违规片段：\n{docs}{vk_hint}"
        else:
            strategy = "C组-L3无头浏览器运行时逻辑修复"
            directive = (
                "代码通过了编译，但在无头浏览器抽帧渲染时发生运行时异常。请检查数组越界、undefined 访问、"
                f"非递增 interpolate、非法 SVG 嵌套或非数值坐标，修复并保持高质感视觉呈现。{vk_hint}"
            )

        user_prompt = (
            f"{directive}\n{memory_block}\n"
            f"【当前代码】\n```tsx\n{code}\n```\n\n"
            f"【沙箱报错日志】\n{error_log}\n\n"
            "请输出修复后的完整 GeneratedScene.tsx，仅用 ```tsx ... ``` 包裹。"
        )
        return strategy, user_prompt

    def run(
        self,
        topic: str,
        mode: RunMode = "layered_heal",
        max_retries: int = 3,
        render_video: bool = True,
        output_name: str = "output.mp4",
        preset_storyboard: dict | None = None,
    ) -> PipelineResult:
        self.llm.reset_metrics()
        storyboard = preset_storyboard if preset_storyboard is not None else self._plan(topic)
        code = self._generate_initial_code(storyboard, mode)

        logs: list[AttemptLog] = []
        seen_fingerprints: dict[str, int] = {}
        memory_notes: list[str] = []
        repeat_error_count = 0
        used_fallback = False
        compile_success = False

        max_rounds = 1 if mode == "one_shot" else (1 + max_retries)
        coder_sys = CODER_SYSTEM_PRO if mode == "layered_heal" else CODER_SYSTEM_STANDARD

        for r in range(1, max_rounds + 1):
            enable_l2 = mode == "layered_heal"
            val = self.sandbox.validate(code, enable_l2_scan=enable_l2)

            if val.ok:
                compile_success = True
                logs.append(AttemptLog(round_idx=r, status="PASS", strategy_used="沙箱三级验证通过"))
                break

            err = val.error
            assert err is not None
            seen_fingerprints[err.fingerprint] = seen_fingerprints.get(err.fingerprint, 0) + 1
            is_repeat = seen_fingerprints[err.fingerprint] >= 2
            if is_repeat:
                repeat_error_count += 1

            if mode == "layered_heal" and is_repeat:
                logs.append(
                    AttemptLog(
                        round_idx=r,
                        status="TRIGGER_FALLBACK",
                        error_level=err.level,
                        error_fingerprint=err.fingerprint,
                        error_summary=err.summary,
                        strategy_used="C组-跨轮次重复错误触发L4安全降级",
                    )
                )
                used_fallback = True
                break

            if r == max_rounds:
                logs.append(
                    AttemptLog(
                        round_idx=r,
                        status="EXHAUSTED",
                        error_level=err.level,
                        error_fingerprint=err.fingerprint,
                        error_summary=err.summary,
                        strategy_used="达到最大重试预算",
                    )
                )
                if mode == "layered_heal":
                    used_fallback = True
                break

            strategy, repair_prompt = self._build_repair_prompt(
                mode=mode,
                code=code,
                error_level=err.level,
                error_log=err.raw_log,
                rule_keys=err.rule_keys,
                memory_notes=memory_notes,
            )
            logs.append(
                AttemptLog(
                    round_idx=r,
                    status="FAIL_REPAIRING",
                    error_level=err.level,
                    error_fingerprint=err.fingerprint,
                    error_summary=err.summary,
                    strategy_used=strategy,
                )
            )
            memory_notes.append(f"- 第{r}轮 [{err.level}] 报错：{err.summary[:120]}")
            use_thinking = (mode == "layered_heal") and (err.level != "L1_SYNTAX_TYPE")
            repaired = self.llm.chat(
                coder_sys,
                repair_prompt,
                stage=f"repair_r{r}",
                temperature=0.15,
                thinking=use_thinking,
            )
            code = extract_code_block(repaired, "tsx")

        video_path: str | None = None
        if render_video:
            if compile_success:
                ok, path, _ = self.sandbox.render_generated(output_name)
                if ok:
                    video_path = str(path)
            elif used_fallback:
                raw_scenes = storyboard.get("scenes", [])
                # SafeFallbackScene 按 3 段渲染，若单章节仅 1 个 scene 则自动铺成 3 段展示其 steps
                if len(raw_scenes) == 1:
                    s0 = raw_scenes[0]
                    steps = s0.get("steps") or [s0.get("body", "")]
                    fb_scenes = [
                        {
                            "heading": s0.get("heading", ""),
                            "body": str(steps[i]) if i < len(steps) else s0.get("body", ""),
                            "highlight": s0.get("highlight", ""),
                        }
                        for i in range(3)
                    ]
                else:
                    fb_scenes = [
                        {
                            "heading": s.get("heading", ""),
                            "body": s.get("body", ""),
                            "highlight": s.get("highlight", ""),
                        }
                        for s in raw_scenes
                    ]
                fallback_props = {
                    "title": storyboard.get("title", topic[:10]),
                    "subtitle": storyboard.get("subtitle", "科普动画保底演示"),
                    "scenes": fb_scenes,
                }
                ok, path, _ = self.sandbox.render_fallback(fallback_props, output_name)
                if ok:
                    video_path = str(path)

        return PipelineResult(
            topic=topic,
            mode=mode,
            compile_success=compile_success,
            used_fallback=used_fallback,
            rounds_used=len(logs),
            repeat_error_count=repeat_error_count,
            video_path=video_path,
            storyboard=storyboard,
            final_code=code,
            logs=logs,
            metrics=self.llm.summary(),
        )