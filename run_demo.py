from src.healer import SelfHealingPipeline

if __name__ == "__main__":
    pipe = SelfHealingPipeline("remotion-sandbox")
    topic = "一千万年前祖先的ADH4乙醇脱氢酶基因突变如何让人类学会喝酒"
    print(f"开始运行分层自愈管线，主题：{topic}\n")

    res = pipe.run(topic=topic, mode="layered_heal", max_retries=3, render_video=True, output_name="adh4_demo.mp4")

    print("=== 运行轨迹 ===")
    for log in res.logs:
        print(f"第{log.round_idx}轮 | {log.status} | 层级:{log.error_level} | 策略:{log.strategy_used}")
        if log.error_summary:
            print(f"   摘要: {log.error_summary[:140]}")

    print("\n=== 量化指标 ===")
    print(f"编译通过: {res.compile_success} | 触发降级: {res.used_fallback} | 总轮次: {res.rounds_used}")
    print(f"Token与耗时: {res.metrics}")
    print(f"成片路径: {res.video_path}")