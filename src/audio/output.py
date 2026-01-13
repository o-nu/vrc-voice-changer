"""仮想オーディオ出力モジュール"""
import asyncio
import logging
from typing import Optional
import numpy as np
import sounddevice as sd
from scipy import signal

from src.core.config import get_settings

logger = logging.getLogger(__name__)


class AudioOutput:
    """仮想オーディオデバイスへの出力を管理するクラス"""
    
    def __init__(
        self,
        device: Optional[str] = None,
        monitor_device: Optional[str] = None,
        sample_rate: int = 32000,
        output_sample_rate: int = 48000,  # VB-Cable用
        channels: int = 1,
    ):
        """
        Args:
            device: 出力デバイス名（VB-Audio Virtual Cable等）
            monitor_device: モニター出力デバイス名（自分で聞くためのスピーカー等）
            sample_rate: 入力音声のサンプリングレート
            output_sample_rate: 出力デバイスのサンプリングレート
            channels: チャンネル数
        """
        self.device = device
        self.monitor_device = monitor_device
        self.sample_rate = sample_rate
        self.output_sample_rate = output_sample_rate
        self.channels = channels
        
        self._stream: Optional[sd.OutputStream] = None
        self._monitor_stream: Optional[sd.OutputStream] = None
        self._running = False
        self._needs_resample = sample_rate != output_sample_rate
    
    def start(self):
        """出力ストリームを開始"""
        if self._running:
            return
        
        # メイン出力デバイス（VB-Cable等）
        device_id = self._find_device_id(self.device)
        self._stream = sd.OutputStream(
            device=device_id,
            samplerate=self.output_sample_rate,
            channels=self.channels,
            dtype=np.float32,
        )
        self._stream.start()
        logger.info(f"Audio output started (device: {self.device or 'default'}, rate: {self.output_sample_rate}Hz)")
        
        # モニター出力デバイス（自分で聞くため）
        if self.monitor_device:
            monitor_id = self._find_device_id(self.monitor_device)
            self._monitor_stream = sd.OutputStream(
                device=monitor_id,
                samplerate=self.output_sample_rate,
                channels=self.channels,
                dtype=np.float32,
            )
            self._monitor_stream.start()
            logger.info(f"Monitor output started (device: {self.monitor_device or 'default'})")
        
        self._running = True
    
    def stop(self):
        """出力ストリームを停止"""
        if not self._running:
            return
        
        self._running = False
        
        # メイン出力を停止
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        
        # モニター出力を停止
        if self._monitor_stream:
            self._monitor_stream.stop()
            self._monitor_stream.close()
            self._monitor_stream = None
        
        logger.info("Audio output stopped")
    
    def write(self, audio_data: np.ndarray):
        """音声データを出力"""
        if not self._running or self._stream is None:
            logger.warning("Audio output not running")
            return
        
        # 1次元に変換
        if audio_data.ndim > 1:
            audio_data = audio_data.flatten()
        
        # float32に変換
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
        
        # リサンプリング（32000Hz → 48000Hz等）
        if self._needs_resample and len(audio_data) > 0:
            num_samples = int(len(audio_data) * self.output_sample_rate / self.sample_rate)
            audio_data = signal.resample(audio_data, num_samples).astype(np.float32)
        
        # 形状を整える（channels=1の場合は2D配列に）
        audio_data = audio_data.reshape(-1, 1)
        
        # 正規化（-1.0 ~ 1.0）
        max_val = np.max(np.abs(audio_data))
        if max_val > 1.0:
            audio_data = audio_data / max_val
        
        # メイン出力（VB-Cable等）
        self._stream.write(audio_data)
        
        # モニター出力（自分で聞くため）
        if self._monitor_stream:
            self._monitor_stream.write(audio_data)
    
    async def write_async(self, audio_data: np.ndarray):
        """非同期で音声データを出力"""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self.write, audio_data)
    
    def _find_device_id(self, device_name: Optional[str]) -> Optional[int]:
        """デバイス名からデバイスIDを検索"""
        if device_name is None:
            return None
        
        devices = sd.query_devices()
        for i, dev in enumerate(devices):
            # 両方向でチェック（デバイス名が短縮されている場合に対応）
            name_lower = device_name.lower()
            dev_name_lower = dev["name"].lower()
            if name_lower in dev_name_lower or dev_name_lower in name_lower:
                if dev["max_output_channels"] > 0:
                    logger.info(f"Found output device: {dev['name']} (id={i})")
                    return i
        
        logger.warning(f"Device '{device_name}' not found, using default")
        return None


def create_audio_output() -> AudioOutput:
    """設定からAudioOutputインスタンスを作成"""
    settings = get_settings()
    return AudioOutput(
        device=settings.audio.output_device,
        monitor_device=settings.audio.monitor_device,
        sample_rate=settings.tts.sample_rate,
    )


# テスト用
if __name__ == "__main__":
    import sys
    
    def test_output():
        """テスト：サイン波を出力"""
        settings = get_settings()
        output = AudioOutput(
            device=settings.audio.output_device,
            sample_rate=44100,
        )
        output.start()
        
        # 440Hzのサイン波を生成（1秒）
        duration = 1.0
        t = np.linspace(0, duration, int(44100 * duration), dtype=np.float32)
        audio = 0.3 * np.sin(2 * np.pi * 440 * t)
        
        print(f"Playing 440Hz tone to: {settings.audio.output_device}")
        output.write(audio)
        
        # 再生が終わるまで待機
        import time
        time.sleep(duration + 0.5)
        
        output.stop()
        print("Done!")
    
    test_output()

