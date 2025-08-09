from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Iterable, List

import typer
from rich.console import Console
from tqdm import tqdm

from denoise.engine.io import AudioData, load_audio, save_audio
from denoise.engine.spectral_gate import denoise_spectral


console = Console()
app = typer.Typer(add_completion=False, no_args_is_help=True, help="離線批次音訊去噪 CLI（頻譜閘門 MVP）")


class StrengthEnum(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


SUPPORTED_EXTS = {
    ".wav",
    ".mp3",
    ".m4a",
    ".flac",
    ".ogg",
    ".aac",
    ".aiff",
    ".aif",
    ".aifc",
    ".oga",
    ".wma",
}


def iter_audio_files(root: Path, recursive: bool) -> Iterable[Path]:
    if root.is_file():
        yield root
        return
    if recursive:
        for p in root.rglob("*"):
            if p.suffix.lower() in SUPPORTED_EXTS and p.is_file():
                yield p
    else:
        for p in root.iterdir():
            if p.suffix.lower() in SUPPORTED_EXTS and p.is_file():
                yield p


def make_output_path(input_path: Path, output: Path | None, base_out_dir: Path | None) -> Path:
    if output is not None:
        return output
    if base_out_dir is not None:
        base_out_dir.mkdir(parents=True, exist_ok=True)
        return base_out_dir / f"{input_path.stem}_denoised.wav"
    # default next to input
    return input_path.with_name(f"{input_path.stem}_denoised.wav")


@app.command("process")
def process_command(
    input_path: Path = typer.Argument(..., exists=True, readable=True, help="輸入音檔或資料夾路徑"),
    output: Path | None = typer.Option(None, "-o", "--output", help="輸出檔案（單檔模式）或輸出目錄（批次模式）"),
    recursive: bool = typer.Option(False, "-r", "--recursive", help="資料夾模式時遞迴搜尋"),
    overwrite: bool = typer.Option(False, "--overwrite", help="允許覆蓋已存在的輸出檔案"),
    strength: StrengthEnum = typer.Option(StrengthEnum.medium, "--strength", case_sensitive=False, help="去噪強度：low/medium/high"),
    target_sr: int = typer.Option(32000, "--sr", min=8000, max=96000, help="內部處理取樣率（統一重取樣）"),
    mono: bool = typer.Option(True, "--mono/--stereo", help="是否轉單聲道處理（MVP 建議單聲道）"),
):
    """對單一音檔或整個資料夾進行去噪，輸出為 WAV 16-bit PCM。"""

    try:
        if input_path.is_file():
            # single file mode
            out_path = make_output_path(input_path, output, None)
            if out_path.exists() and not overwrite:
                console.print(f"[yellow]跳過：輸出已存在[/] {out_path}")
                return

            audio = load_audio(input_path, target_sr=target_sr, mono=mono)
            denoised = _denoise_audio(audio, strength)
            save_audio(out_path, denoised, subtype="PCM_16")
            console.print(f"[green]完成[/] → {out_path}")
            return

        # directory mode
        files: List[Path] = list(iter_audio_files(input_path, recursive=recursive))
        if len(files) == 0:
            console.print("[red]未找到可處理的音檔[/]")
            raise typer.Exit(code=1)

        out_dir = output if output is not None else input_path.with_name(f"{input_path.name}_denoised")
        out_dir.mkdir(parents=True, exist_ok=True)

        for f in tqdm(files, desc="去噪中", unit="file"):
            rel = f.relative_to(input_path) if f.is_relative_to(input_path) else Path(f.name)
            dest_dir = (out_dir / rel.parent) if recursive else out_dir
            dest_dir.mkdir(parents=True, exist_ok=True)
            out_path = make_output_path(f, None, dest_dir)

            if out_path.exists() and not overwrite:
                tqdm.write(f"跳過：輸出已存在 {out_path}")
                continue

            try:
                audio = load_audio(f, target_sr=target_sr, mono=mono)
                denoised = _denoise_audio(audio, strength)
                save_audio(out_path, denoised, subtype="PCM_16")
            except Exception as e:  # noqa: BLE001
                tqdm.write(f"[錯誤] {f}: {e}")

        console.print(f"[green]完成[/] → {out_dir}")

    except typer.Exit:
        raise
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]發生錯誤：{e}[/]")
        raise typer.Exit(code=1)


def _denoise_audio(audio: AudioData, strength: StrengthEnum) -> AudioData:
    y = denoise_spectral(audio.samples, sample_rate=audio.sample_rate, strength=str(strength))
    return AudioData(samples=y, sample_rate=audio.sample_rate, num_channels=1, original_sample_rate=audio.original_sample_rate)


def main() -> None:
    app()

if __name__ == "__main__":
    main()


