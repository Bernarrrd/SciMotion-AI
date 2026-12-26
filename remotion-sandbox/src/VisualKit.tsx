import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const CLAMP = {
  extrapolateLeft: "clamp" as const,
  extrapolateRight: "clamp" as const,
};

/** 1. 动态暗黑科技背景（呼吸光晕 + 细密网格 + 扫描光束 + 悬浮微粒） */
export const CyberGridBg: React.FC<{
  accentColor?: string;
  secondaryColor?: string;
}> = ({ accentColor = "#f59e0b", secondaryColor = "#38bdf8" }) => {
  const frame = useCurrentFrame();
  const orb1X = 24 + Math.sin(frame / 45) * 6;
  const orb1Y = 26 + Math.cos(frame / 55) * 6;
  const orb2X = 76 + Math.cos(frame / 50) * 6;
  const orb2Y = 72 + Math.sin(frame / 40) * 6;
  const scanY = (frame * 2.8) % 720;

  const particles = Array.from({ length: 14 }, (_, i) => {
    const baseX = ((i * 97 + 60) % 1180) + 50;
    const baseY = ((i * 67 + 40) % 620) + 50;
    const x = baseX + Math.sin(frame / (28 + (i % 5) * 7) + i) * 18;
    const y = baseY + Math.cos(frame / (32 + (i % 4) * 6) + i * 1.3) * 14;
    const r = 1.6 + (i % 3) * 0.9;
    const op = 0.16 + 0.16 * Math.sin(frame / 18 + i * 0.9);
    return { x, y, r, op };
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#06080e",
        backgroundImage: `radial-gradient(circle at ${orb1X}% ${orb1Y}%, ${accentColor}26 0%, transparent 45%), radial-gradient(circle at ${orb2X}% ${orb2Y}%, ${secondaryColor}22 0%, transparent 48%)`,
        overflow: "hidden",
        pointerEvents: "none",
      }}
    >
      <svg
        width="1280"
        height="720"
        viewBox="0 0 1280 720"
        style={{ position: "absolute", inset: 0 }}
      >
        <defs>
          <pattern
            id="vk-grid"
            width="48"
            height="48"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 48 0 L 0 0 0 48"
              fill="none"
              stroke="rgba(255,255,255,0.045)"
              strokeWidth="1"
            />
          </pattern>
          <linearGradient id="vk-scan" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor={secondaryColor} stopOpacity="0" />
            <stop offset="50%" stopColor={secondaryColor} stopOpacity="0.22" />
            <stop offset="100%" stopColor={secondaryColor} stopOpacity="0" />
          </linearGradient>
        </defs>
        <rect width="1280" height="720" fill="url(#vk-grid)" />
        <rect x="0" y={scanY} width="1280" height="2" fill="url(#vk-scan)" />
        {particles.map((p, idx) => (
          <circle
            key={idx}
            cx={p.x}
            cy={p.y}
            r={p.r}
            fill={idx % 2 === 0 ? accentColor : secondaryColor}
            fillOpacity={p.op}
          />
        ))}
      </svg>
    </AbsoluteFill>
  );
};

/** 2. 霓虹毛玻璃容器卡片（带弹簧入场与微光顶边） */
export const GlassCard: React.FC<{
  children: React.ReactNode;
  title?: string;
  accentColor?: string;
  startFrame?: number;
  width?: number | string;
  height?: number | string;
  style?: React.CSSProperties;
}> = ({
  children,
  title,
  accentColor = "#f59e0b",
  startFrame = 0,
  width = "auto",
  height = "auto",
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({
    frame: Math.max(0, frame - startFrame),
    fps,
    config: { damping: 16, stiffness: 120 },
  });
  const opacity = interpolate(frame, [startFrame, startFrame + 12], [0, 1], CLAMP);
  const floatY = Math.sin((frame - startFrame) / 30) * 2.5;

  return (
    <div
      style={{
        width,
        height,
        opacity,
        transform: `translateY(${(1 - s) * 18 + floatY}px) scale(${0.95 + 0.05 * s})`,
        background:
          "linear-gradient(155deg, rgba(24,27,38,0.86) 0%, rgba(12,14,22,0.92) 100%)",
        border: `1px solid ${accentColor}55`,
        borderTop: `2px solid ${accentColor}`,
        borderRadius: 18,
        padding: "18px 22px",
        boxShadow: `0 12px 32px rgba(0,0,0,0.45), 0 0 22px ${accentColor}1c`,
        boxSizing: "border-box",
        ...style,
      }}
    >
      {title && (
        <div
          style={{
            fontSize: 18,
            fontWeight: 700,
            color: accentColor,
            letterSpacing: 1,
            marginBottom: 10,
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              backgroundColor: accentColor,
              boxShadow: `0 0 10px ${accentColor}`,
              display: "inline-block",
            }}
          />
          {title}
        </div>
      )}
      {children}
    </div>
  );
};

/** 3. 带持续水波纹脉动的核心科学概念节点（HTML Flex 组件） */
export const PulseNode: React.FC<{
  label: string;
  sublabel?: string;
  iconText?: string;
  color?: string;
  size?: number;
  startFrame?: number;
}> = ({
  label,
  sublabel,
  iconText = "●",
  color = "#38bdf8",
  size = 104,
  startFrame = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({
    frame: Math.max(0, frame - startFrame),
    fps,
    config: { damping: 14, stiffness: 130 },
  });
  const opacity = interpolate(frame, [startFrame, startFrame + 10], [0, 1], CLAMP);
  const active = frame >= startFrame;
  const r1 = ((frame - startFrame + 600) % 60) / 60;
  const r2 = ((frame - startFrame + 630) % 60) / 60;

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        opacity,
        transform: `scale(${0.75 + 0.25 * enter})`,
      }}
    >
      <div
        style={{
          position: "relative",
          width: size,
          height: size,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {active && (
          <>
            <div
              style={{
                position: "absolute",
                inset: 0,
                borderRadius: "50%",
                border: `2px solid ${color}`,
                transform: `scale(${1 + r1 * 0.55})`,
                opacity: (1 - r1) * 0.55,
              }}
            />
            <div
              style={{
                position: "absolute",
                inset: 0,
                borderRadius: "50%",
                border: `1.5px solid ${color}`,
                transform: `scale(${1 + r2 * 0.55})`,
                opacity: (1 - r2) * 0.4,
              }}
            />
          </>
        )}
        <div
          style={{
            width: size,
            height: size,
            borderRadius: "50%",
            background: `radial-gradient(circle at 35% 30%, ${color}44 0%, rgba(12,15,24,0.95) 75%)`,
            border: `2.5px solid ${color}`,
            boxShadow: `0 0 24px ${color}44, inset 0 0 18px ${color}33`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: Math.max(18, Math.round(size * 0.24)),
            fontWeight: 800,
            color: "#f8fafc",
            textAlign: "center",
            padding: 8,
            boxSizing: "border-box",
          }}
        >
          {iconText}
        </div>
      </div>
      <div
        style={{
          marginTop: 12,
          fontSize: 20,
          fontWeight: 700,
          color: "#f4f4f5",
          textAlign: "center",
        }}
      >
        {label}
      </div>
      {sublabel && (
        <div
          style={{
            marginTop: 4,
            fontSize: 15,
            color: "#a1a1aa",
            textAlign: "center",
          }}
        >
          {sublabel}
        </div>
      )}
    </div>
  );
};

/** 4. 大字号滚动计数器（核心数据可视化） */
export const AnimatedNumber: React.FC<{
  from?: number;
  to: number;
  startFrame?: number;
  duration?: number;
  decimals?: number;
  prefix?: string;
  suffix?: string;
  color?: string;
  fontSize?: number;
  label?: string;
}> = ({
  from = 0,
  to,
  startFrame = 0,
  duration = 28,
  decimals = 0,
  prefix = "",
  suffix = "",
  color = "#fbbf24",
  fontSize = 54,
  label,
}) => {
  const frame = useCurrentFrame();
  const p = interpolate(
    frame,
    [startFrame, startFrame + Math.max(1, duration)],
    [0, 1],
    CLAMP
  );
  const eased = 1 - Math.pow(1 - p, 3);
  const val = from + (to - from) * eased;
  const formatted =
    decimals > 0 ? val.toFixed(decimals) : Math.round(val).toLocaleString("en-US");

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div
        style={{
          fontSize,
          fontWeight: 900,
          color,
          fontVariantNumeric: "tabular-nums",
          textShadow: `0 0 24px ${color}55`,
          lineHeight: 1.1,
        }}
      >
        {prefix}
        {formatted}
        {suffix}
      </div>
      {label && (
        <div style={{ marginTop: 6, fontSize: 16, color: "#cbd5e1", fontWeight: 500 }}>
          {label}
        </div>
      )}
    </div>
  );
};

/** 5. 带发光拖尾的动态对比/能量条（HTML Flex 组件） */
export const EnergyBar: React.FC<{
  label: string;
  value: number;
  max?: number;
  unit?: string;
  color?: string;
  startFrame?: number;
  duration?: number;
  width?: number | string;
}> = ({
  label,
  value,
  max = 100,
  unit = "%",
  color = "#f59e0b",
  startFrame = 0,
  duration = 30,
  width = "100%",
}) => {
  const frame = useCurrentFrame();
  const p = interpolate(
    frame,
    [startFrame, startFrame + Math.max(1, duration)],
    [0, 1],
    CLAMP
  );
  const eased = 1 - Math.pow(1 - p, 3);
  const ratio = Math.max(0, Math.min(1, value / Math.max(0.0001, max)));
  const pct = ratio * 100 * eased;
  const displayVal = Math.round(value * eased);

  return (
    <div style={{ width, marginBottom: 14 }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          fontSize: 17,
          marginBottom: 6,
        }}
      >
        <span style={{ color: "#e4e4e7", fontWeight: 600 }}>{label}</span>
        <span style={{ color, fontWeight: 800, fontVariantNumeric: "tabular-nums" }}>
          {displayVal}
          {unit}
        </span>
      </div>
      <div
        style={{
          width: "100%",
          height: 14,
          borderRadius: 999,
          backgroundColor: "rgba(255,255,255,0.08)",
          overflow: "hidden",
          position: "relative",
        }}
      >
        <div
          style={{
            width: `${pct}%`,
            height: "100%",
            borderRadius: 999,
            background: `linear-gradient(90deg, ${color}88 0%, ${color} 100%)`,
            boxShadow: `0 0 14px ${color}aa`,
          }}
        />
      </div>
    </div>
  );
};

/** 6. SVG 内部专用：生长动画箭头 + 持续流动能量光点（必须放在 <svg> 内部使用） */
export const SvgDrawArrow: React.FC<{
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  startFrame?: number;
  duration?: number;
  color?: string;
  label?: string;
  strokeWidth?: number;
  curved?: boolean;
}> = ({
  x1,
  y1,
  x2,
  y2,
  startFrame = 0,
  duration = 22,
  color = "#f59e0b",
  label,
  strokeWidth = 3,
  curved = false,
}) => {
  const frame = useCurrentFrame();
  const p = interpolate(
    frame,
    [startFrame, startFrame + Math.max(1, duration)],
    [0, 1],
    CLAMP
  );

  const dx = x2 - x1;
  const dy = y2 - y1;
  const dist = Math.max(1, Math.hypot(dx, dy));
  const cx = (x1 + x2) / 2;
  const cy = (y1 + y2) / 2 - 42;

  const d = curved ? `M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}` : `M ${x1} ${y1} L ${x2} ${y2}`;
  const pathLen = curved ? dist * 1.25 : dist;

  const angle = curved ? Math.atan2(y2 - cy, x2 - cx) : Math.atan2(dy, dx);
  const headLen = 13;
  const hx1 = x2 - headLen * Math.cos(angle - Math.PI / 6);
  const hy1 = y2 - headLen * Math.sin(angle - Math.PI / 6);
  const hx2 = x2 - headLen * Math.cos(angle + Math.PI / 6);
  const hy2 = y2 - headLen * Math.sin(angle + Math.PI / 6);
  const headOpacity = interpolate(p, [0.75, 1], [0, 1], CLAMP);

  // 箭头画完后，持续有一颗流光粒子沿路径移动
  const flowT = ((frame - startFrame + 600) % 42) / 42;
  const dotX = curved
    ? (1 - flowT) * (1 - flowT) * x1 + 2 * (1 - flowT) * flowT * cx + flowT * flowT * x2
    : x1 + dx * flowT;
  const dotY = curved
    ? (1 - flowT) * (1 - flowT) * y1 + 2 * (1 - flowT) * flowT * cy + flowT * flowT * y2
    : y1 + dy * flowT;

  const midX = curved ? 0.25 * x1 + 0.5 * cx + 0.25 * x2 : (x1 + x2) / 2;
  const midY = curved ? 0.25 * y1 + 0.5 * cy + 0.25 * y2 - 12 : (y1 + y2) / 2 - 12;

  return (
    <g>
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={pathLen}
        strokeDashoffset={pathLen * (1 - p)}
      />
      <polygon
        points={`${x2},${y2} ${hx1},${hy1} ${hx2},${hy2}`}
        fill={color}
        opacity={headOpacity}
      />
      {p >= 0.95 && (
        <circle cx={dotX} cy={dotY} r={4.2} fill="#ffffff" opacity={0.9} />
      )}
      {label && p > 0.35 && (
        <text
          x={midX}
          y={midY}
          textAnchor="middle"
          fill="#e2e8f0"
          fontSize="16"
          fontWeight="600"
          opacity={interpolate(p, [0.35, 0.75], [0, 1], CLAMP)}
        >
          {label}
        </text>
      )}
    </g>
  );
};
/** 7. SVG 内部专用：带波浪液面、上升气泡与颜色渐变的动态容器/反应器 */
export const SvgLiquidTank: React.FC<{
  x: number;
  y: number;
  width: number;
  height: number;
  fillRatio?: number;
  startColor?: string;
  endColor?: string;
  startFrame?: number;
  duration?: number;
  rx?: number;
  strokeColor?: string;
  label?: string;
  bubbles?: boolean;
}> = ({
  x,
  y,
  width,
  height,
  fillRatio = 0.65,
  startColor = "#38bdf8",
  endColor,
  startFrame = 0,
  duration = 60,
  rx = 20,
  strokeColor = "#f59e0b",
  label,
  bubbles = true,
}) => {
  const frame = useCurrentFrame();
  const p = interpolate(
    frame,
    [startFrame, startFrame + Math.max(1, duration)],
    [0, 1],
    CLAMP
  );
  const clipId = `tank-clip-${Math.abs(Math.round(x))}-${Math.abs(Math.round(y))}-${Math.round(width)}`;
  const clampedFill = Math.max(0.05, Math.min(0.95, fillRatio));
  const liquidH = height * clampedFill;
  const surfaceY = y + height - liquidH;

  const steps = 16;
  const pts: string[] = [];
  for (let i = 0; i <= steps; i++) {
    const px = x + (width * i) / steps;
    const py = surfaceY + Math.sin(frame / 10 + i * 0.65) * 4.5;
    pts.push(`${i === 0 ? "M" : "L"} ${px.toFixed(1)} ${py.toFixed(1)}`);
  }
  const wavePath = `${pts.join(" ")} L ${x + width} ${y + height} L ${x} ${y + height} Z`;

  const bubbleList = Array.from({ length: 7 }, (_, i) => {
    const prog = ((frame * (1.2 + (i % 3) * 0.45) + i * 19) % 100) / 100;
    const bx = x + width * (0.18 + ((i * 23) % 65) / 100);
    const by = y + height - 8 - prog * Math.max(16, liquidH - 14);
    const br = 2.5 + (i % 3) * 1.4;
    return { bx, by, br, op: (1 - prog) * 0.65 };
  });

  return (
    <g>
      <defs>
        <clipPath id={clipId}>
          <rect
            x={x + 2}
            y={y + 2}
            width={Math.max(1, width - 4)}
            height={Math.max(1, height - 4)}
            rx={Math.max(0, rx - 2)}
          />
        </clipPath>
      </defs>
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        rx={rx}
        fill="rgba(15,23,42,0.72)"
        stroke={strokeColor}
        strokeWidth={2.5}
      />
      <g clipPath={`url(#${clipId})`}>
        <path d={wavePath} fill={startColor} fillOpacity={0.78} />
        {endColor && (
          <path d={wavePath} fill={endColor} fillOpacity={0.88 * p} />
        )}
        {bubbles &&
          bubbleList.map((b, idx) => (
            <circle
              key={idx}
              cx={b.bx}
              cy={b.by}
              r={b.br}
              fill="#ffffff"
              fillOpacity={b.op}
            />
          ))}
      </g>
      {label && (
        <text
          x={x + width / 2}
          y={y + height + 26}
          textAnchor="middle"
          fill="#cbd5e1"
          fontSize="16"
          fontWeight="600"
        >
          {label}
        </text>
      )}
    </g>
  );
};

/** 8. SVG 内部专用：沿任意折线路径持续流动的粒子束（蒸汽、分子、电流、离子、能量流） */
export const SvgParticleStream: React.FC<{
  points: Array<[number, number]>;
  color?: string;
  count?: number;
  speed?: number;
  radius?: number;
  showTrack?: boolean;
  trackWidth?: number;
}> = ({
  points,
  color = "#38bdf8",
  count = 6,
  speed = 0.018,
  radius = 4.5,
  showTrack = true,
  trackWidth = 3,
}) => {
  const frame = useCurrentFrame();
  if (!points || points.length < 2) return null;

  const segs: Array<{ x1: number; y1: number; x2: number; y2: number; len: number }> = [];
  let totalLen = 0;
  for (let i = 0; i < points.length - 1; i++) {
    const [x1, y1] = points[i];
    const [x2, y2] = points[i + 1];
    const len = Math.max(0.001, Math.hypot(x2 - x1, y2 - y1));
    segs.push({ x1, y1, x2, y2, len });
    totalLen += len;
  }

  const pathD = points
    .map(([px, py], i) => `${i === 0 ? "M" : "L"} ${px} ${py}`)
    .join(" ");

  const samplePoint = (t: number) => {
    const normT = ((t % 1) + 1) % 1;
    let target = normT * totalLen;
    for (const s of segs) {
      if (target <= s.len) {
        const r = target / s.len;
        return { x: s.x1 + (s.x2 - s.x1) * r, y: s.y1 + (s.y2 - s.y1) * r };
      }
      target -= s.len;
    }
    const last = points[points.length - 1];
    return { x: last[0], y: last[1] };
  };

  return (
    <g>
      {showTrack && (
        <path
          d={pathD}
          fill="none"
          stroke={color}
          strokeOpacity={0.32}
          strokeWidth={trackWidth}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      )}
      {Array.from({ length: count }, (_, i) => {
        const t = frame * speed + i / count;
        const pos = samplePoint(t);
        return (
          <g key={i}>
            <circle cx={pos.x} cy={pos.y} r={radius * 1.9} fill={color} fillOpacity={0.22} />
            <circle cx={pos.x} cy={pos.y} r={radius} fill="#ffffff" fillOpacity={0.95} />
          </g>
        );
      })}
    </g>
  );
};