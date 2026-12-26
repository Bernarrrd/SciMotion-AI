import "./index.css";
import React from "react";
import { Composition } from "remotion";
import { GeneratedScene } from "./GeneratedScene";
import { SafeFallbackScene, SafeFallbackProps } from "./SafeFallbackScene";

const defaultFallbackProps: SafeFallbackProps = {
  title: "科普动画保底演示",
  subtitle: "L4 安全降级模板 · 确定性渲染兜底",
  scenes: [
    {
      heading: "核心概念拆解",
      body: "当大模型生成复杂动效连续报错达到重试上限时，系统自动切换至确定性 2D 模板。",
      highlight: "保障 100% 稳定出片",
    },
    {
      heading: "分层自愈闭环",
      body: "通过静态编译拦截、API 规范纠偏与运行时抽帧校验，平衡视觉表现与工程可用性。",
      highlight: "Pass@K 与降级率可量化评估",
    },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="GeneratedScene"
        component={GeneratedScene}
        durationInFrames={300}
        fps={30}
        width={1280}
        height={720}
      />
      <Composition
        id="SafeFallback"
        component={SafeFallbackScene}
        durationInFrames={300}
        fps={30}
        width={1280}
        height={720}
        defaultProps={defaultFallbackProps}
      />
    </>
  );
};
