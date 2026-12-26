import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from src.classifier import ClassifiedError, classify_error
from src.remotion_docs import static_api_scan


@dataclass
class ValidationResult:
    ok: bool
    error: ClassifiedError | None = None


class RemotionSandbox:
    def __init__(self, sandbox_dir: str | Path = "remotion-sandbox") -> None:
        self.sandbox_dir = Path(sandbox_dir).resolve()
        self.generated_file = self.sandbox_dir / "src" / "GeneratedScene.tsx"
        self.out_dir = self.sandbox_dir / "out"
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.npx_bin = shutil.which("npx.cmd") or shutil.which("npx") or "npx.cmd"

    def _run(self, args: list[str], timeout: int = 90) -> tuple[int, str]:
        try:
            proc = subprocess.run(
                [self.npx_bin, *args],
                cwd=str(self.sandbox_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
            combined = f"{proc.stdout}\n{proc.stderr}".strip()
            return proc.returncode, combined
        except subprocess.TimeoutExpired:
            return 124, f"Command timed out after {timeout}s: {' '.join(args)}"

    def write_scene(self, tsx_code: str) -> None:
        self.generated_file.write_text(tsx_code, encoding="utf-8")

    def validate(self, tsx_code: str, enable_l2_scan: bool = True) -> ValidationResult:
        """三级轻量验证：1) tsc 静态检查 -> 2) Remotion API 规范扫描 -> 3) 关键帧抽检"""
        self.write_scene(tsx_code)

        # 第 1 关：L1 TypeScript 编译检查（秒级）
        rc, out = self._run(["tsc", "--noEmit"], timeout=45)
        if rc != 0:
            return ValidationResult(ok=False, error=classify_error("tsc", out))

        # 第 2 关：L2 静态 API 规范检查（毫秒级）
        if enable_l2_scan:
            issues = static_api_scan(tsx_code)
            if issues:
                keys = [k for k, _ in issues]
                msg = "\n".join(f"- [{k}] {desc}" for k, desc in issues)
                return ValidationResult(ok=False, error=classify_error("api_scan", msg, keys))

        # 第 3 关：L3 无头浏览器抽检 2 个关键帧（第 15 帧与第 180 帧），避免全片渲染卡死
        for frame_idx in (15, 180):
            still_path = f"out/_probe_f{frame_idx}.png"
            rc, out = self._run(
                ["remotion", "still", "GeneratedScene", still_path, f"--frame={frame_idx}"],
                timeout=90,
            )
            if rc != 0:
                return ValidationResult(ok=False, error=classify_error("runtime", out))

        return ValidationResult(ok=True)

    def render_generated(self, output_filename: str = "final.mp4") -> tuple[bool, Path, str]:
        rel_out = f"out/{output_filename}"
        rc, out = self._run(
            ["remotion", "render", "GeneratedScene", rel_out],
            timeout=240,
        )
        return rc == 0, self.sandbox_dir / rel_out, out

    def render_fallback(self, fallback_props: dict, output_filename: str = "fallback.mp4") -> tuple[bool, Path, str]:
        props_file = self.sandbox_dir / "out" / "_fallback_props.json"
        props_file.write_text(json.dumps(fallback_props, ensure_ascii=False, indent=2), encoding="utf-8")
        rel_out = f"out/{output_filename}"
        rc, out = self._run(
            ["remotion", "render", "SafeFallback", rel_out, "--props=out/_fallback_props.json"],
            timeout=180,
        )
        return rc == 0, self.sandbox_dir / rel_out, out