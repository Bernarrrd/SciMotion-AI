import asyncio
import shutil
import subprocess
from pathlib import Path

VOICE_OPTIONS: dict[str, str] = {
    "沉稳科普男声（云希）": "zh-CN-YunxiNeural",
    "知性解说女声（晓晓）": "zh-CN-XiaoxiaoNeural",
    "纪录片旁白（云健）": "zh-CN-YunjianNeural",
}

BGM_DIR = Path("assets/bgm")
BGM_START_SEC: float = 0.0


def _find_ffmpeg(sandbox_dir: Path) -> str | None:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    candidates = list(sandbox_dir.glob("node_modules/@remotion/*/ffmpeg.exe"))
    if candidates:
        return str(candidates[0])
    return None


def _resolve_wenever_file() -> Path | None:
    BGM_DIR.mkdir(parents=True, exist_ok=True)
    for ext in (".mp3", ".wav", ".m4a", ".flac"):
        exact = BGM_DIR / f"wenever{ext}"
        if exact.exists():
            return exact
    for p in sorted(BGM_DIR.iterdir()):
        if p.is_file() and p.suffix.lower() in (".mp3", ".wav", ".m4a", ".flac"):
            return p
    return None


def build_narration_script(storyboard: dict) -> str:
    narration = (storyboard.get("narration") or "").strip()
    if narration:
        return narration
    title = (storyboard.get("title") or "").strip()
    subtitle = (storyboard.get("subtitle") or "").strip()
    scenes = storyboard.get("scenes") or []
    headings = [str(s.get("heading", "")).strip() for s in scenes if s.get("heading")]
    joined = "，".join(headings[:3])
    parts = [p for p in (title, joined, subtitle) if p]
    script = "。".join(parts)
    return script[:46] if len(script) > 46 else script


async def _generate_mp3(text: str, voice: str, rate: str, out_mp3: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(out_mp3))


def synthesize_and_mux(
    video_path: str | Path,
    storyboard: dict,
    voice: str = "zh-CN-YunxiNeural",
    rate: str = "+20%",
    sandbox_dir: str | Path = "remotion-sandbox",
    enable_tts: bool = True,
    enable_bgm: bool = True,
    bgm_start_sec: float = BGM_START_SEC,
    ensure_audio_track: bool = False,
) -> tuple[str, str, str | None]:
    """单段 10 秒视频音轨合轨（支持仅人声、人声+We Never、或补静音轨以供长视频无缝拼接）。"""
    v_path = Path(video_path)
    script = build_narration_script(storyboard) if enable_tts else ""

    if not v_path.exists():
        return str(v_path), script, "未找到源视频文件，已跳过音频处理。"

    if not enable_tts and not enable_bgm and not ensure_audio_track:
        return str(v_path), "", None

    ffmpeg_bin = _find_ffmpeg(Path(sandbox_dir).resolve())
    if not ffmpeg_bin:
        return str(v_path), script, "未检测到 ffmpeg，无法合轨音频（已保留无声视频）。"

    warnings: list[str] = []
    voice_mp3: Path | None = None
    bgm_file: Path | None = None

    if enable_bgm:
        bgm_file = _resolve_wenever_file()
        if not bgm_file:
            warnings.append("未找到配乐文件，请将 We Never 放到 assets/bgm/wenever.mp3")

    if enable_tts and script:
        try:
            import edge_tts  # noqa: F401

            tmp_mp3 = v_path.with_suffix(".mp3")
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(_generate_mp3(script, voice, rate, tmp_mp3))
            finally:
                loop.close()
            if tmp_mp3.exists():
                voice_mp3 = tmp_mp3
        except ImportError:
            warnings.append("未安装 edge-tts，已跳过人声配音")
        except Exception as e:
            warnings.append(f"人声配音失败（{type(e).__name__}）")

    out_path = v_path.with_name(f"{v_path.stem}_audio.mp4")

    if not voice_mp3 and not bgm_file:
        if not ensure_audio_track:
            return str(v_path), script, ("；".join(warnings) if warnings else None)
        # 为长视频章节补标准 10s 静音轨，保证 concat 音视频流严格一致
        cmd = [
            ffmpeg_bin, "-y",
            "-i", str(v_path),
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", "10",
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
            "-shortest", str(out_path),
        ]
    else:
        bgm_input_args: list[str] = []
        if bgm_file:
            if bgm_start_sec > 0:
                bgm_input_args = ["-ss", str(bgm_start_sec), "-i", str(bgm_file)]
            else:
                bgm_input_args = ["-stream_loop", "-1", "-i", str(bgm_file)]

        if voice_mp3 and bgm_file:
            filter_complex = (
                "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur=10,atrim=0:10,volume=1.15[v];"
                "[2:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:10,asetpts=PTS-STARTPTS,volume=0.18,"
                "afade=t=in:st=0:d=0.4,afade=t=out:st=8.4:d=1.6[b];"
                "[b][v]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
            )
            cmd = [
                ffmpeg_bin, "-y",
                "-i", str(v_path),
                "-i", str(voice_mp3),
                *bgm_input_args,
                "-filter_complex", filter_complex,
                "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                "-shortest", str(out_path),
            ]
        elif voice_mp3:
            # 补齐静音垫底到精确 10 秒，避免章节拼接时音画漂移
            filter_complex = "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur=10,atrim=0:10,volume=1.12[aout]"
            cmd = [
                ffmpeg_bin, "-y",
                "-i", str(v_path),
                "-i", str(voice_mp3),
                "-filter_complex", filter_complex,
                "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                "-shortest", str(out_path),
            ]
        else:
            filter_complex = (
                "[1:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:10,asetpts=PTS-STARTPTS,volume=0.35,"
                "afade=t=in:st=0:d=0.4,afade=t=out:st=8.4:d=1.6[aout]"
            )
            cmd = [
                ffmpeg_bin, "-y",
                "-i", str(v_path),
                *bgm_input_args,
                "-filter_complex", filter_complex,
                "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                "-shortest", str(out_path),
            ]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45)
        if proc.returncode == 0 and out_path.exists():
            return str(out_path), script, ("；".join(warnings) if warnings else None)
        return str(v_path), script, f"FFmpeg 混音失败：{proc.stderr[-160:]}"
    except Exception as e:
        return str(v_path), script, f"音频混音异常：{type(e).__name__}: {e}"


def concat_clips_and_mix_bgm(
    clip_paths: list[str],
    output_path: str | Path,
    sandbox_dir: str | Path = "remotion-sandbox",
    enable_bgm: bool = True,
    bgm_start_sec: float = BGM_START_SEC,
) -> tuple[str | None, str | None]:
    """将多个 10 秒章节视频无缝拼接为完整长视频，并一次性铺设连贯不断的 We Never 背景音乐。"""
    valid_clips = [Path(p).resolve() for p in clip_paths if p and Path(p).exists()]
    if not valid_clips:
        return None, "没有可供拼接的有效章节视频。"

    ffmpeg_bin = _find_ffmpeg(Path(sandbox_dir).resolve())
    if not ffmpeg_bin:
        return None, "未检测到 ffmpeg，无法完成长视频拼接。"

    out_file = Path(output_path).resolve()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    list_file = out_file.with_suffix(".concat.txt")
    stitched_raw = out_file.with_name(f"{out_file.stem}_stitched_raw.mp4")

    lines = []
    for cp in valid_clips:
        escaped = cp.as_posix().replace("'", "'\\''")
        lines.append(f"file '{escaped}'")
    list_file.write_text("\n".join(lines), encoding="utf-8")

    # 1) 无损高速拼接所有章节（每章自带精准对齐的 10s 语音轨）
    concat_cmd = [
        ffmpeg_bin, "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(list_file),
        "-c", "copy",
        str(stitched_raw),
    ]
    proc1 = subprocess.run(concat_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    if proc1.returncode != 0 or not stitched_raw.exists():
        return None, f"长视频拼接失败：{proc1.stderr[-180:]}"

    # 2) 若关闭 BGM 或未找到音频文件，直接输出拼接版
    bgm_file = _resolve_wenever_file() if enable_bgm else None
    if not bgm_file:
        shutil.move(str(stitched_raw), str(out_file))
        warn = "未找到 assets/bgm/wenever.mp3，已输出纯配音完整版。" if enable_bgm else None
        return str(out_file), warn

    # 3) 全程铺设连贯 We Never（循环覆盖全长，压低到 16% 避让人声，末尾 2.5s 淡出）
    total_sec = len(valid_clips) * 10.0
    fade_out_start = max(0.0, total_sec - 2.5)
    bgm_args = ["-stream_loop", "-1"]
    if bgm_start_sec > 0:
        bgm_args += ["-ss", str(bgm_start_sec)]
    bgm_args += ["-i", str(bgm_file)]

    filter_complex = (
        "[0:a]aresample=44100,aformat=channel_layouts=stereo,volume=1.15[v];"
        f"[1:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{total_sec:.1f},asetpts=PTS-STARTPTS,"
        f"volume=0.16,afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start:.1f}:d=2.5[b];"
        "[b][v]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
    )
    mix_cmd = [
        ffmpeg_bin, "-y",
        "-i", str(stitched_raw),
        *bgm_args,
        "-filter_complex", filter_complex,
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
        "-shortest", str(out_file),
    ]
    proc2 = subprocess.run(mix_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if proc2.returncode == 0 and out_file.exists():
        stitched_raw.unlink(missing_ok=True)
        return str(out_file), None

    # 混音异常则兜底保留纯语音拼接版
    shutil.move(str(stitched_raw), str(out_file))
    return str(out_file), f"全片 BGM 混音失败，已保留纯配音完整版：{proc2.stderr[-140:]}"