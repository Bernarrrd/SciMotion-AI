import re

REMOTION_API_SNIPPETS: dict[str, str] = {
    "interpolate": """[Remotion API 规范 - interpolate]
- inputRange 必须严格单调递增（如 [0, 30, 60]），严禁出现相等或递减值（如 [30, 30] 会直接抛 RangeError）。
- inputRange 与 outputRange 长度必须完全一致。
- 强烈建议传入第 4 个参数：{ extrapolateLeft: "clamp", extrapolateRight: "clamp" } 防止数值溢出。""",
    "spring": """[Remotion API 规范 - spring]
- 必须传入 frame 与 fps（从 useVideoConfig() 获取），例如：spring({ frame: Math.max(0, frame - 20), fps, config: { damping: 14 } })。
- 不要传入负数的 frame 给依赖正值的几何尺寸计算。""",
    "css_animation": """[Remotion API 规范 - 禁止 CSS 过渡/动画]
- Remotion 按帧截图渲染，严禁使用 CSS `transition`、`animation`、`@keyframes` 或 Tailwind 的 `animate-*` / `transition-*` 类。
- 所有位移、透明度、缩放必须由 `useCurrentFrame()` 配合 `interpolate` 或 `spring` 驱动。""",
    "external_asset": """[Remotion API 规范 - 禁止外部网络资源]
- 沙箱渲染严禁引用外部 http/https 图片、字体或音频 URL（会导致网络超时渲染崩溃）。
- 请改用纯内联 SVG、CSS 渐变和系统字体（'Microsoft YaHei', sans-serif）绘制视觉元素。""",
    "sequence": """[Remotion API 规范 - Sequence 与布局]
- `<Sequence from={0} durationInFrames={90}>` 的 from 必须为非负整数，durationInFrames 必须为正整数。
- 根容器必须使用 `<AbsoluteFill>`，画布固定为 1280x720，总时长 300 帧（30fps，10秒）。""",
}


def static_api_scan(code: str) -> list[tuple[str, str]]:
    """L2 静态规范扫描：在启动无头浏览器前拦截高频 Remotion 反模式。"""
    issues: list[tuple[str, str]] = []

    if "export const GeneratedScene" not in code:
        issues.append(("sequence", "未找到规定导出名 `export const GeneratedScene`，Root.tsx 将无法引入。"))

    if re.search(r"https?://", code):
        issues.append(("external_asset", "检测到外部 http/https 链接，沙箱渲染禁止外链资源以防超时崩溃。"))

    if re.search(r"\b(transition|animation)\s*:", code) or re.search(r"\banimate-[a-z]+", code):
        issues.append(("css_animation", "检测到 CSS transition/animation，违反 Remotion 帧确定性渲染规范。"))

    if re.search(r"<(Img|Video|Audio)\b", code):
        issues.append(("external_asset", "检测到媒体标签 Img/Video/Audio，本沙箱无本地媒体文件，请改用纯 SVG/JSX 绘制。"))

    # 简单检测 interpolate 里明显重复的字面量数组，如 [0, 0] 或 [30, 20]
    for match in re.finditer(r"interpolate\s*\([^,]+,\s*\[([^\]]+)\]", code):
        nums = re.findall(r"-?\d+(?:\.\d+)?", match.group(1))
        if len(nums) >= 2:
            vals = [float(x) for x in nums]
            if any(vals[i] >= vals[i + 1] for i in range(len(vals) - 1)):
                issues.append(("interpolate", f"interpolate 的 inputRange [{match.group(1)}] 不是严格单调递增数组。"))

    return issues


def get_relevant_docs(error_text: str, rule_keys: list[str] | None = None) -> str:
    keys = set(rule_keys or [])
    lower = error_text.lower()
    if "interpolate" in lower or "monotonically" in lower or "inputrange" in lower:
        keys.add("interpolate")
    if "spring" in lower:
        keys.add("spring")
    if "sequence" in lower or "durationinframes" in lower:
        keys.add("sequence")
    if "network" in lower or "img" in lower or "timeout" in lower:
        keys.add("external_asset")
    if not keys:
        keys.update(["interpolate", "sequence"])
    return "\n\n".join(REMOTION_API_SNIPPETS[k] for k in keys if k in REMOTION_API_SNIPPETS)