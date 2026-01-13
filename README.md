# VRC Voice Changer

[English](#english) | [日本語](#japanese)

---

<a id="english"></a>

## 🎤 VRC Voice Changer

A real-time voice changer for VRChat that transforms your voice into a different voice using STT and TTS.

### Overview

This application converts your voice in real-time while playing VRChat using Speech-to-Text (STT) and Text-to-Speech (TTS) technology.

```
Your Voice → Speech Recognition (STT) → Text → Speech Synthesis (TTS) → Different Voice → VRChat
```

### Features

- 🎤 Real-time audio input
- 📝 Ultra-low latency speech recognition (Vosk)
- 🔊 High-quality speech synthesis (MiniMax TTS)
- 🎮 Seamless VRChat integration

### Requirements

#### Hardware
- Windows PC
- Quest 3 (via Air Link / Link Cable)
- No GPU required (runs on CPU)

#### Software
- Python 3.11+
- [VB-Audio Virtual Cable](https://vb-audio.com/Cable/)
- MiniMax API Key

### Installation

#### 1. Clone the repository

```bash
git clone https://github.com/o-nu/vrc-voice-changer.git
cd vrc-voice-changer
```

#### 2. Install dependencies

```bash
pip install -r requirements.txt
```

#### 3. Download Vosk Model

```bash
# Create models directory
mkdir models
cd models

# Download Japanese model (~1GB)
# Download vosk-model-ja-0.22.zip from https://alphacephei.com/vosk/models
# Extract to models/vosk-model-ja-0.22
```

#### 4. Install VB-Audio Virtual Cable

Download and install from [VB-Audio Virtual Cable](https://vb-audio.com/Cable/)

#### 5. Configure Environment Variables

```bash
# Create .env file
MINIMAX_API_KEY=your_api_key_here
```

#### 6. Configure Settings

```bash
# Copy example config
cp config/settings.yaml.example config/settings.yaml

# Edit settings.yaml for your environment
```

#### 7. VRChat Settings

1. Launch VRChat
2. Go to Settings → Audio → Microphone Device
3. Select "CABLE Output (VB-Audio Virtual Cable)"

### Usage

```bash
python src/main.py
```

#### Options

```bash
# List available audio devices
python src/main.py --list-devices

# Debug mode
python src/main.py --debug
```

### Configuration

Edit `config/settings.yaml` to customize:

- Audio input/output devices
- STT model settings
- TTS voice and parameters
- Pipeline settings

### Project Structure

```
vrc-voice-changer/
├── src/
│   ├── audio/          # Audio I/O
│   ├── stt/            # Speech recognition
│   ├── tts/            # Speech synthesis
│   ├── core/           # Core logic
│   └── main.py
├── config/
│   └── settings.yaml
├── models/             # Vosk models (gitignored)
└── README.md
```

### License

MIT License - See [LICENSE](LICENSE) for details.

---

<a id="japanese"></a>

## 🎤 VRC Voice Changer (日本語)

VRChat内で自分の声を別の声色に変換するリアルタイムボイスチェンジャー

### 概要

このアプリケーションは、VRChatでプレイ中に自分の声をTTS（Text-to-Speech）を使って別の声に変換します。

```
あなたの声 → 文字起こし(STT) → テキスト → 音声合成(TTS) → 別の声 → VRChat
```

### 機能

- 🎤 リアルタイム音声入力
- 📝 超低遅延の音声認識（Vosk）
- 🔊 高品質な音声合成（MiniMax TTS）
- 🎮 VRChatとのシームレスな連携

### 必要環境

#### ハードウェア
- Windows PC

#### ソフトウェア
- Python 3.11+
- [VB-Audio Virtual Cable](https://vb-audio.com/Cable/)
- MiniMax APIキー

### セットアップ

#### 1. リポジトリをクローン

```bash
git clone https://github.com/o-nu/vrc-voice-changer.git
cd vrc-voice-changer
```

#### 2. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

#### 3. Voskモデルのダウンロード

```bash
# modelsフォルダを作成
mkdir models
cd models

# 日本語モデルをダウンロード（約1GB）
# https://alphacephei.com/vosk/models から vosk-model-ja-0.22.zip をダウンロード
# 解凍して models/vosk-model-ja-0.22 に配置
```

#### 4. VB-Audio Virtual Cableのインストール

[VB-Audio Virtual Cable](https://vb-audio.com/Cable/) からダウンロードしてインストール

#### 5. 環境変数の設定

```bash
# .env ファイルを作成
MINIMAX_API_KEY=your_api_key_here
```

#### 6. 設定ファイルの準備

```bash
# サンプル設定をコピー
cp config/settings.yaml.example config/settings.yaml

# settings.yaml を環境に合わせて編集
```

#### 7. VRChatの設定

1. VRChatを起動
2. 設定 → オーディオ → マイクデバイス
3. "CABLE Output (VB-Audio Virtual Cable)" を選択

### 使い方

```bash
python src/main.py
```

#### オプション

```bash
# 利用可能なオーディオデバイス一覧
python src/main.py --list-devices

# デバッグモード
python src/main.py --debug
```

### 設定

`config/settings.yaml` で各種設定を変更できます：

- オーディオ入出力デバイス
- STTモデル設定
- TTS音声・パラメータ
- パイプライン設定

### ディレクトリ構成

```
vrc-voice-changer/
├── src/
│   ├── audio/          # 音声入出力
│   ├── stt/            # 音声認識
│   ├── tts/            # 音声合成
│   ├── core/           # コアロジック
│   └── main.py
├── config/
│   └── settings.yaml
├── models/             # Voskモデル（gitignore対象）
└── README.md
```

### ライセンス

MIT License - 詳細は [LICENSE](LICENSE) をご覧ください。

---

## Contributing

Pull requests are welcome! Feel free to open an issue for bug reports or feature requests.

## Author

Created with ❤️ for VRChat community
