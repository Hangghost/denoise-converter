# denoise（CLI）

離線批次音訊去噪 CLI。MVP 採用頻譜閘門（Spectral Gating）。

## 專案架構

```
denoise/
├── data/                    # 音訊資料目錄
│   ├── input/              # 待處理的音訊檔案
│   └── output/
│       ├── processed/      # 去噪完成的檔案
│       └── temp/          # 處理過程暫存檔案
├── examples/               # 範例檔案和使用說明
├── src/denoise/           # 核心程式碼
└── README.md
```

## 安裝與設定

```bash
poetry install
```

## 使用方式

查看完整說明：
```bash
poetry run denoise --help
```

### 基本語法

```bash
poetry run denoise process [輸入路徑] [選項]
```

### 使用範例

#### 單檔去噪

```bash
# 基本用法（預設 medium 強度）
poetry run denoise process data/input/input.wav

# 指定輸出檔案到 processed 資料夾
poetry run denoise process data/input/input.wav -o data/output/processed/output.wav

# 調整去噪強度
poetry run denoise process data/input/input.wav --strength high -o data/output/processed/clean_audio.wav

# 保持立體聲處理
poetry run denoise process data/input/music.wav --stereo --strength low

# 自訂處理取樣率
poetry run denoise process data/input/recording.mp3 --sr 44100 -o data/output/processed/denoised.wav
```

#### 批次處理

```bash
# 處理 input 資料夾中的所有檔案
poetry run denoise process data/input

# 遞迴處理子資料夾
poetry run denoise process data/input --recursive

# 指定輸出到 processed 目錄
poetry run denoise process data/input -o data/output/processed

# 高強度批次去噪（適合嘈雜環境錄音）
poetry run denoise process data/input --recursive --strength high --overwrite
```

#### 支援的音檔格式

- 輸入：WAV, MP3, M4A, FLAC, OGG, AAC, AIFF, WMA
- 輸出：WAV 16-bit PCM

#### 參數說明

| 參數 | 說明 | 預設值 |
|------|------|--------|
| `--strength` | 去噪強度：`low`/`medium`/`high` | `medium` |
| `--sr` | 處理取樣率 (8000-96000) | `32000` |
| `--mono/--stereo` | 單聲道或立體聲處理 | `--mono` |
| `--recursive` | 遞迴處理子資料夾 | `False` |
| `--overwrite` | 覆蓋已存在檔案 | `False` |

#### 實際應用場景

```bash
# 語音通話錄音去噪
poetry run denoise process data/input/calls/*.wav --strength medium --mono

# 音樂錄音輕度去噪
poetry run denoise process data/input/studio_recordings --strength low --stereo --sr 44100

# 環境嘈雜的會議錄音
poetry run denoise process data/input/meeting.m4a --strength high -o data/output/processed/clean_meeting.wav

# 批次處理 Podcast 音檔
poetry run denoise process data/input/podcast_episodes --recursive --strength medium -o data/output/processed
```

## 快速開始

1. **放置音訊檔案**：將待處理的音訊檔案放入 `data/input/` 資料夾
2. **執行去噪**：使用 `poetry run denoise process data/input/` 
3. **查看結果**：去噪完成的檔案將出現在 `data/output/processed/` 資料夾
