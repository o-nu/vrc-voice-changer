"""設定管理モジュール"""
import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# .envファイルを読み込み
load_dotenv()


class AudioConfig(BaseModel):
    """音声入出力設定"""
    input_device: Optional[str] = None
    output_device: str = "CABLE Input (VB-Audio Virtual Cable)"
    monitor_device: Optional[str] = None  # 自分で聞くためのモニター出力
    sample_rate: int = 16000
    chunk_duration: float = 0.5


class STTConfig(BaseModel):
    """Vosk STT設定"""
    model_path: str = "models/vosk-model-ja-0.22"
    sample_rate: int = 16000


class TTSConfig(BaseModel):
    """MiniMax TTS設定"""
    model: str = "speech-2.6-turbo"
    voice_id: str = "male-qn-qingse"
    speed: float = 1.0
    volume: float = 1.0
    pitch: int = 0
    format: str = "pcm"
    sample_rate: int = 32000


class PipelineConfig(BaseModel):
    """パイプライン設定"""
    silence_threshold: float = 0.01
    silence_duration: float = 0.5
    min_speech_duration: float = 0.3
    max_speech_duration: float = 10.0


class LoggingConfig(BaseModel):
    """ログ設定"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


class Settings(BaseSettings):
    """アプリケーション設定"""
    audio: AudioConfig = AudioConfig()
    stt: STTConfig = STTConfig()
    tts: TTSConfig = TTSConfig()
    pipeline: PipelineConfig = PipelineConfig()
    logging: LoggingConfig = LoggingConfig()
    
    # 環境変数から読み込み
    minimax_api_key: str = ""
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


def load_settings(config_path: Optional[Path] = None) -> Settings:
    """設定をYAMLファイルと環境変数から読み込む"""
    if config_path is None:
        config_path = Path(__file__).parent.parent.parent / "config" / "settings.yaml"
    
    settings_dict = {}
    
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            settings_dict = yaml.safe_load(f) or {}
    
    # 環境変数からAPIキーを取得
    settings_dict["minimax_api_key"] = os.getenv("MINIMAX_API_KEY", "")
    
    return Settings(**settings_dict)


# グローバル設定インスタンス
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """設定を取得（シングルトン）"""
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings

