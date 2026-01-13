"""音声入力キャプチャモジュール"""
import asyncio
import logging
from typing import AsyncGenerator, Optional, Callable
import numpy as np
import sounddevice as sd

from src.core.config import get_settings

logger = logging.getLogger(__name__)


class AudioCapture:
    """マイクからの音声入力をキャプチャするクラス"""
    
    def __init__(
        self,
        device: Optional[str] = None,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_duration: float = 0.1,
    ):
        """
        Args:
            device: 入力デバイス名（Noneでデフォルト）
            sample_rate: サンプリングレート
            channels: チャンネル数
            chunk_duration: 1チャンクの長さ（秒）
        """
        self.device = device
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_duration = chunk_duration
        self.chunk_size = int(sample_rate * chunk_duration)
        
        self._running = False
        self._audio_queue: asyncio.Queue[np.ndarray] = asyncio.Queue()
        self._stream: Optional[sd.InputStream] = None
    
    def _audio_callback(self, indata: np.ndarray, frames: int, time_info, status):
        """sounddeviceのコールバック"""
        if status:
            logger.warning(f"Audio callback status: {status}")
        
        # キューに音声データを追加
        audio_data = indata.copy().flatten()
        try:
            self._audio_queue.put_nowait(audio_data)
        except asyncio.QueueFull:
            logger.warning("Audio queue is full, dropping frame")
    
    def start(self):
        """キャプチャを開始"""
        if self._running:
            return
        
        device_id = self._find_device_id(self.device)
        
        self._stream = sd.InputStream(
            device=device_id,
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=np.float32,
            blocksize=self.chunk_size,
            callback=self._audio_callback,
        )
        self._stream.start()
        self._running = True
        logger.info(f"Audio capture started (device: {self.device or 'default'})")
    
    def stop(self):
        """キャプチャを停止"""
        if not self._running:
            return
        
        self._running = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        logger.info("Audio capture stopped")
    
    async def get_chunk(self, timeout: float = 1.0) -> Optional[np.ndarray]:
        """音声チャンクを取得"""
        try:
            return await asyncio.wait_for(
                self._audio_queue.get(),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            return None
    
    async def stream(self) -> AsyncGenerator[np.ndarray, None]:
        """音声データをストリーミング"""
        while self._running:
            chunk = await self.get_chunk()
            if chunk is not None:
                yield chunk
    
    def _find_device_id(self, device_name: Optional[str]) -> Optional[int]:
        """デバイス名からデバイスIDを検索"""
        if device_name is None:
            return None
        
        devices = sd.query_devices()
        for i, dev in enumerate(devices):
            if device_name.lower() in dev["name"].lower():
                if dev["max_input_channels"] > 0:
                    logger.info(f"Found input device: {dev['name']} (id={i})")
                    return i
        
        logger.warning(f"Device '{device_name}' not found, using default")
        return None
    
    @staticmethod
    def list_devices():
        """利用可能なオーディオデバイス一覧を表示"""
        print("\n=== 利用可能なオーディオデバイス ===\n")
        devices = sd.query_devices()
        
        print("【入力デバイス】")
        for i, dev in enumerate(devices):
            if dev["max_input_channels"] > 0:
                default = " (default)" if i == sd.default.device[0] else ""
                print(f"  [{i}] {dev['name']}{default}")
        
        print("\n【出力デバイス】")
        for i, dev in enumerate(devices):
            if dev["max_output_channels"] > 0:
                default = " (default)" if i == sd.default.device[1] else ""
                print(f"  [{i}] {dev['name']}{default}")
        print()


def create_audio_capture() -> AudioCapture:
    """設定からAudioCaptureインスタンスを作成"""
    settings = get_settings()
    return AudioCapture(
        device=settings.audio.input_device,
        sample_rate=settings.audio.sample_rate,
        chunk_duration=settings.audio.chunk_duration,
    )


# テスト用
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--list":
        AudioCapture.list_devices()
    else:
        async def test_capture():
            capture = AudioCapture()
            capture.start()
            
            print("Recording for 5 seconds... Speak something!")
            count = 0
            max_chunks = 50  # 5秒分（0.1秒 x 50）
            
            async for chunk in capture.stream():
                rms = np.sqrt(np.mean(chunk**2))
                bar = "█" * int(rms * 100)
                print(f"\rLevel: {bar:<50} ({rms:.4f})", end="")
                
                count += 1
                if count >= max_chunks:
                    break
            
            capture.stop()
            print("\nDone!")
        
        asyncio.run(test_capture())

