# ✨ SciMotion AI — 一句话生成科普动画工作台

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Remotion](https://img.shields.io/badge/Remotion-React%20Video-0B84F3?logo=react&logoColor=white)
![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek--Flash-4D6BFE)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)

> **核心定位**：面向科普视频生产的自动化代码动画工作台。通过 **“预制视觉组件降维（拉上限）+ 确定性 Agentic Workflow 四层自愈（托下限）”** 双引擎架构，在国产轻量模型底座上实现 **10 秒灵感小样** 与 **3 分钟（18 幕）深度科普长片** 的高稳定、低成本全自动出片。

---

## 🎬 成片与界面演示

> **操作提示（粘贴后删除本行）**：在 GitHub 编辑框里，直接把电脑中最好的 **10 秒专业版 MP4（10MB 以内）** 和 **2 张网页截图** 用鼠标拖到下方对应位置，GitHub 会自动生成内嵌视频播放器和图片链接。

### 1. 专业模式自动生成成片（10 秒样片 · 含 AI 配音与 BGM 自动混音）
<!-- 把你的 10 秒专业版 MP4 直接拖到这里替换本行 -->

### 2. 产品双态界面（纯净创作主页 vs 底部技术透视面板）
<!-- 把你的 1 张主界面截图 + 1 张展开“技术透视模式”的截图直接拖到这里替换本行 -->

---

## 💡 解决的核心痛点

1. **海外旗舰模型高成本与合规瓶颈**：常规代码生成视频高度依赖海外主力/旗舰编程模型（Claude / GPT），生成一条 3 分钟长片算力成本约 ¥18–¥56+，且存在跨境网络延迟与国内商用合规门槛。
2. **轻量模型裸写画质粗糙**：纯堆 Prompt 驱动轻量模型手写 SVG，极易退化为枯燥数据看板、叠字或空洞图形。
3. **长视频级联崩溃**：单幕 80% 成功率在 18 幕（3 分钟）长片中全量一次通过的概率仅约 **1.8%**，极易出现缺幕、断片与渲染报错。

---

## 🏗️ 系统架构（Agentic Workflow + 沙箱自愈闭环）

刻意摒弃 Token 易失控的自由对话式 Multi-Agent，采用 **Python 确定性状态机编排 + 渲染沙箱反馈反思闭环**：

```mermaid
flowchart LR
    A["用户输入一句话主题"] --> B["编剧分镜规划<br/>3幕小样 / 18幕长片 + 4版式防重调度"]
    B --> C["动效代码生成<br/>调用 VisualKit 8类预制组件"]
    C --> D{"沙箱三级前置校验<br/>L1 TS编译 / L2 API规范 / L3 关键帧抽检"}
    D -- "校验通过" --> E["Remotion 渲染<br/>+ Edge-TTS 配音 + FFmpeg 混音/拼接"]
    D -- "首次异常" --> F["错误分类路由<br/>+ 规范文档注入 + 跨轮次指纹记忆"]
    F --> C
    D -- "重复指纹 / 耗尽预算" --> G["L4 确定性 2D 模板安全降级"]
    G --> E
    E --> H["输出可交付 MP4 成片"]
```

### 核心工程模块
- **VisualKit 动效组件库（拉上限）**：沉淀 8 类可复用 React/SVG 原语（动态扫描网格背景、波浪气泡与变色反应罐 `SvgLiquidTank`、管道粒子流 `SvgParticleStream`、流光生长箭头 `SvgDrawArrow`、脉动节点、滚动计数器等），将模型从底层像素绘制降维至高阶编排。
- **4 套多变版式池**：编剧强制为相邻分镜分配互不重复的构图（`full_callout` 全幅引线、`split_infographic` 左右图解、`top_stage_bottom_strip` 上图下文、`dual_compare` 双核对比），达成 **55% 动态装置 + 45% 结构化注释** 的图文平衡。
- **L1–L4 分层自愈引擎（托下限）**：用秒级 `tsc` 编译、Remotion 静态规范扫描与单帧 `still` 抽检替代高耗时全片试渲染；命中跨轮次相同报错指纹时及时熔断并走 **L4 安全模板降级**，保住 100% 交付底线。
- **18 幕长片隔离生产与音画管线**：3 分钟长片拆分为 18 个独立 10 秒章节逐一自愈渲染，单章精准对齐 10s 语音轨，末尾通过 `FFmpeg` 无损拼接并一次性铺设连贯 BGM（人声避让 Ducking + 首尾淡出）。
- **双态交互与成本可观测**：主界面彻底去技术化（普通/专业、10秒/3分钟）；开启右上角「🔬 技术透视模式」可原地展开分层自愈轨迹与实时 Token/成本监控流水。

---

## 📊 离线评测与跨级降本对比

### 1. 45 组跨学科 A/B/C 基准评测（15 题 × 3 策略 · DeepSeek-Flash）

| 策略组 | 代码编译率 | 最终可交付率 | L2 规范隐患拦截 | L4 保底降级率 | 平均端到端耗时 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **A 组 · 单次生成（One-shot）** | 80.0% | 80.0% | 未开启 | 0.0% | 17.5s |
| **B 组 · 普通报错直传重试** | 100.0%* | 100.0%* | 未开启 | 0.0% | 24.87s |
| **C 组 · 分层自愈引擎（本方案）** | 93.3% | **100.0%** | **额外拦截 26.7%（4/15）** | 6.7% | **22.78s（提速 8.4%）** |

*\*注：A/B 组未开启 L2 Remotion 确定性规范扫描，放行了部分渲染隐患代码；C 组在质检标准更严的前提下，凭借前置止损与错误指纹熔断反而比普通重试提速 8.4%。*

### 2. 3 分钟（18 幕）深度科普单条算力成本测算（2026 年 12 月官方 API 口径）

| 模型方案 | 3 分钟长片预估算力成本 | 相对成本与合规优势 |
| :--- | :---: | :--- |
| **本方案（DeepSeek-Flash 闲时 / 忙时）** | **¥1.7 ~ ¥3.4** | 基准（100% 国内直连合规，10 秒小样约 ¥0.02） |
| 海外主力编程模型（Claude Sonnet 5.6 / GPT-6.2 Sol） | ¥18.2 ~ ¥28.1 | 跨级降本 **88% ~ 94%** |
| 海外旗舰编程模型（Claude Opus 5.6 / GPT-5.5） | ¥36.5 ~ ¥83.3 | 跨级降本 **95%+** |

---

## 📁 项目结构

```text
SciMotion-AI/
├── app.py                   # Streamlit 双态产品工作台（10s/3min 生产 + 实时 Token 监控）
├── benchmark.py             # 15 题跨学科 A/B/C 自动化评测脚本
├── benchmark_results.csv    # 45 组对照组实测原始数据
├── run_demo.py              # 命令行快速验证入口
├── .env.example             # 环境变量配置模板
├── src/
│   ├── healer.py            # Agentic Workflow 核心状态机、4 版式编排与 L1-L4 自愈闭环
│   ├── sandbox.py           # Remotion 沙箱调度器（tsc / L2 静态扫描 / 抽帧 / 渲染）
│   ├── classifier.py        # 分层错误分类与跨轮次指纹生成器
│   ├── remotion_docs.py     # L2 违规定向规范文档注入库
│   ├── llm_client.py        # DeepSeek API 客户端与 Token/耗时埋点统计
│   └── tts_helper.py        # Edge-TTS 配音、FFmpeg 人声避让混音与 18 幕无损拼接
└── remotion-sandbox/
    └── src/
        ├── VisualKit.tsx    # 8 类预制物理/数据动效组件库
        ├── GeneratedScene.tsx
        └── SafeFallbackScene.tsx # L4 确定性保底渲染模板
```

---

## 🚀 本地快速启动

### 1. 环境准备
- Python 3.11+、Node.js 18+

### 2. 安装依赖
```bash
# 安装 Python 依赖
pip install streamlit pandas openai python-dotenv edge-tts imageio-ffmpeg

# 安装 Remotion 沙箱依赖
cd remotion-sandbox
npm install
cd ..
```

### 3. 配置密钥与可选配乐
1. 复制 `.env.example` 为 `.env`，填入你的 `DEEPSEEK_API_KEY`。
2. （可选）如需开启背景音乐，将任意无版权 `.mp3` 音频放入 `assets/bgm/` 目录（系统会自动识别并完成人声避让混音）。

### 4. 启动工作台
```bash
streamlit run app.py
```
