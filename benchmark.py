import argparse
import csv
import time
from pathlib import Path

import pandas as pd

from src.healer import RunMode, SelfHealingPipeline

OUTPUT_CSV = Path("benchmark_results.csv")
MODES: list[RunMode] = ["one_shot", "naive_retry", "layered_heal"]

# 15 个分层科普测试集（涵盖生物、物理、CS、数学、天文），刻意提升视觉与逻辑复杂度以压力测试自愈引擎
TEST_CASES: list[tuple[str, str]] = [
    # Easy (5)
    ("easy", "一千万年前祖先的ADH4乙醇脱氢酶基因突变如何让人类学会喝酒"),
    ("easy", "为什么天空是蓝色的而日落却是红色的（瑞利散射波长对比）"),
    ("easy", "人体免疫系统遇到病毒时的三道防线与抗体锁定机制"),
    ("easy", "锂离子电池充放电过程中正负极锂离子的迁移路径"),
    ("easy", "海陆风在白天和夜晚因比热容差异形成相反环流的原理"),
    # Medium (5)
    ("medium", "Transformer自注意力机制中QKV矩阵点积与权重分配的可视化流程"),
    ("medium", "CRISPR-Cas9基因剪刀引导RNA定位并精准切割双链DNA的三步过程"),
    ("medium", "黑洞事件视界附近引力红移与时间膨胀效应的对比演示"),
    ("medium", "TCP三次握手建立连接与序号确认号递增的时序交互图"),
    ("medium", "单摆小角度摆动周期公式推导及重力势能与动能的实时能量条转化"),
    # Hard (5)
    ("hard", "傅里叶变换如何将方波拆解为多个不同频率正弦波叠加的动态频谱对比"),
    ("hard", "RSA非对称加密中大素数乘积、公钥加密与私钥模幂解密的数值推演"),
    ("hard", "双缝干涉实验中光子波动性干涉条纹分布与加装探测器后坍缩的对比"),
    ("hard", "梯度下降算法在非凸损失函数曲面上的步长过大震荡与学习率衰减收敛对比"),
    ("hard", "引力弹弓效应中探测器借用行星公转速度矢量叠加实现加速的矢量分解图"),
]

FIELDNAMES = [
    "difficulty",
    "topic",
    "mode",
    "compile_success",
    "used_fallback",
    "deliverable",
    "rounds_used",
    "repeat_error_count",
    "first_error_level",
    "llm_calls",
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "llm_time_sec",
    "wall_time_sec",
]


def load_done_keys(csv_path: Path) -> set[tuple[str, str]]:
    if not csv_path.exists():
        return set()
    done: set[tuple[str, str]] = set()
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            done.add((row["topic"], row["mode"]))
    return done


def append_row(csv_path: Path, row: dict) -> None:
    file_exists = csv_path.exists()
    with csv_path.open("a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def run_benchmark(limit: int, max_retries: int) -> None:
    cases = TEST_CASES[:limit]
    done_keys = load_done_keys(OUTPUT_CSV)
    pipe = SelfHealingPipeline("remotion-sandbox")

    total_tasks = len(cases) * len(MODES)
    idx = 0

    for diff, topic in cases:
        for mode in MODES:
            idx += 1
            if (topic, mode) in done_keys:
                print(f"[{idx}/{total_tasks}] 跳过已完成: {mode} | {topic[:20]}...")
                continue

            print(f"[{idx}/{total_tasks}] 运行中 [{diff}/{mode}]: {topic[:24]}...")
            t0 = time.perf_counter()
            try:
                res = pipe.run(
                    topic=topic,
                    mode=mode,
                    max_retries=max_retries,
                    render_video=False,
                )
                wall_sec = round(time.perf_counter() - t0, 2)
                first_err = next((lg.error_level for lg in res.logs if lg.error_level), "NONE")
                row = {
                    "difficulty": diff,
                    "topic": topic,
                    "mode": mode,
                    "compile_success": int(res.compile_success),
                    "used_fallback": int(res.used_fallback),
                    "deliverable": int(res.compile_success or res.used_fallback),
                    "rounds_used": res.rounds_used,
                    "repeat_error_count": res.repeat_error_count,
                    "first_error_level": first_err,
                    "llm_calls": res.metrics.get("llm_calls", 0),
                    "prompt_tokens": res.metrics.get("prompt_tokens", 0),
                    "completion_tokens": res.metrics.get("completion_tokens", 0),
                    "total_tokens": res.metrics.get("total_tokens", 0),
                    "llm_time_sec": res.metrics.get("llm_time_sec", 0.0),
                    "wall_time_sec": wall_sec,
                }
                append_row(OUTPUT_CSV, row)
                print(
                    f"   -> 编译:{bool(row['compile_success'])} | 降级:{bool(row['used_fallback'])} "
                    f"| 轮次:{row['rounds_used']} | 首错:{first_err} | Token:{row['total_tokens']} | {wall_sec}s"
                )
            except Exception as e:
                print(f"   -> [异常跳过] {type(e).__name__}: {e}")

    if OUTPUT_CSV.exists():
        df = pd.read_csv(OUTPUT_CSV)
        summary = (
            df.groupby("mode", as_index=False)
            .agg(
                cases=("topic", "count"),
                compile_rate=("compile_success", lambda s: round(s.mean() * 100, 1)),
                deliverable_rate=("deliverable", lambda s: round(s.mean() * 100, 1)),
                fallback_rate=("used_fallback", lambda s: round(s.mean() * 100, 1)),
                avg_rounds=("rounds_used", lambda s: round(s.mean(), 2)),
                avg_tokens=("total_tokens", lambda s: int(s.mean())),
            )
        )
        print("\n================ A/B/C 实验汇总 ================")
        print(summary.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=15, help="运行前 N 个测试主题（默认 15）")
    parser.add_argument("--retries", type=int, default=3, help="最大修复重试次数 K（默认 3）")
    args = parser.parse_args()
    run_benchmark(limit=args.limit, max_retries=args.retries)