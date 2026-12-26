import os
import time
from dataclasses import dataclass
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


@dataclass
class LLMCallMetric:
    stage: str
    thinking: bool
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_sec: float


class LLMClient:
    def __init__(self) -> None:
        api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            raise ValueError("未在 .env 中找到 DEEPSEEK_API_KEY")
        self.base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip()
        self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-flash").strip()
        self.client = OpenAI(api_key=api_key, base_url=self.base_url)
        self.metrics: list[LLMCallMetric] = []

    def reset_metrics(self) -> None:
        self.metrics.clear()

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        stage: str = "general",
        temperature: float = 0.2,
        thinking: bool = False,
    ) -> str:
        t0 = time.perf_counter()
        kwargs: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "extra_body": {"thinking": {"type": "enabled" if thinking else "disabled"}},
        }
        # 开启思考模式时不传 temperature，避免部分推理接口参数冲突
        if not thinking:
            kwargs["temperature"] = temperature

        resp = self.client.chat.completions.create(**kwargs)
        elapsed = round(time.perf_counter() - t0, 2)
        usage = resp.usage
        self.metrics.append(
            LLMCallMetric(
                stage=stage,
                thinking=thinking,
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
                latency_sec=elapsed,
            )
        )
        return (resp.choices[0].message.content or "").strip()

    def summary(self) -> dict:
        return {
            "llm_calls": len(self.metrics),
            "prompt_tokens": sum(m.prompt_tokens for m in self.metrics),
            "completion_tokens": sum(m.completion_tokens for m in self.metrics),
            "total_tokens": sum(m.total_tokens for m in self.metrics),
            "llm_time_sec": round(sum(m.latency_sec for m in self.metrics), 2),
        }