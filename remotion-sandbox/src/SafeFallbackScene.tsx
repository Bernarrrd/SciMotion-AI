import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export type FallbackSceneItem = {
  heading: string;
  body: string;
  highlight?: string;
};

export type SafeFallbackProps = {
  title: string;
  subtitle: string;
  scenes: FallbackSceneItem[];
};

export const SafeFallbackScene: React.FC<SafeFallbackProps> = ({
  title,
  subtitle,
  scenes,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const safeScenes: FallbackSceneItem[] =
    scenes && scenes.length > 0
      ? scenes
      : [{ heading: title, body: subtitle }];

  const introDuration = Math.min(60, Math.floor(durationInFrames * 0.25));
  const bodyTotal = Math.max(1, durationInFrames - introDuration);
  const perScene = Math.max(1, Math.floor(bodyTotal / safeScenes.length));

  const isIntro = frame < introDuration;
  const bodyFrame = Math.max(0, frame - introDuration);
  const sceneIdx = Math.min(
    safeScenes.length - 1,
    Math.floor(bodyFrame / perScene)
  );
  const localFrame = bodyFrame - sceneIdx * perScene;

  const introOpacity = interpolate(
    frame,
    [0, 15, Math.max(16, introDuration - 10), Math.max(17, introDuration)],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const cardScale = spring({
    frame: localFrame,
    fps,
    config: { damping: 16, stiffness: 120 },
  });

  const cardOpacity = interpolate(localFrame, [0, 12], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const progress = interpolate(
    frame,
    [0, Math.max(1, durationInFrames - 1)],
    [0, 100],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const current = safeScenes[sceneIdx];

  return (
    <AbsoluteFill
      style={{
        background:
          "radial-gradient(circle at 50% 35%, #1c1610 0%, #09090b 75%)",
        color: "#f4f4f5",
        fontFamily: "'Microsoft YaHei', 'PingFang SC', sans-serif",
        padding: 72,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          fontSize: 20,
          color: "#a1a1aa",
          borderBottom: "1px solid rgba(255,255,255,0.1)",
          paddingBottom: 16,
        }}
      >
        <span style={{ color: "#f59e0b", fontWeight: 700 }}>{title}</span>
        <span>
          {isIntro ? "INTRO" : `SCENE 0${sceneIdx + 1} / 0${safeScenes.length}`}
        </span>
      </div>

      {isIntro ? (
        <div
          style={{
            opacity: introOpacity,
            textAlign: "center",
            margin: "auto 0",
          }}
        >
          <div style={{ fontSize: 64, fontWeight: 800, letterSpacing: 2 }}>
            {title}
          </div>
          <div
            style={{
              fontSize: 28,
              color: "#fbbf24",
              marginTop: 24,
              fontWeight: 400,
            }}
          >
            {subtitle}
          </div>
        </div>
      ) : (
        <div
          style={{
            opacity: cardOpacity,
            transform: `scale(${0.96 + 0.04 * cardScale})`,
            background: "rgba(255,255,255,0.04)",
            border: "1px solid rgba(245,158,11,0.35)",
            borderRadius: 20,
            padding: "48px 56px",
            margin: "auto 0",
          }}
        >
          <div
            style={{
              fontSize: 42,
              fontWeight: 700,
              color: "#fbbf24",
              marginBottom: 24,
            }}
          >
            {current.heading}
          </div>
          <div style={{ fontSize: 30, lineHeight: 1.65, color: "#e4e4e7" }}>
            {current.body}
          </div>
          {current.highlight && (
            <div
              style={{
                marginTop: 32,
                display: "inline-block",
                padding: "10px 22px",
                borderRadius: 999,
                background: "rgba(245,158,11,0.16)",
                color: "#fcd34d",
                fontSize: 22,
                fontWeight: 600,
              }}
            >
              {current.highlight}
            </div>
          )}
        </div>
      )}

      <div
        style={{
          width: "100%",
          height: 6,
          background: "rgba(255,255,255,0.1)",
          borderRadius: 3,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${progress}%`,
            height: "100%",
            background: "#f59e0b",
          }}
        />
      </div>
    </AbsoluteFill>
  );
};