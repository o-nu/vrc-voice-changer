"""MiniMax TTS WebSocketクライアント"""
import asyncio
import json
import logging
import ssl
from typing import AsyncGenerator, Optional

import numpy as np
import websockets

from src.core.config import get_settings

logger = logging.getLogger(__name__)


class MiniMaxTTS:
    """MiniMax TTSのWebSocketクライアント"""
    
    WEBSOCKET_URL = "wss://api.minimax.io/ws/v1/t2a_v2"
    
    def __init__(
        self,
        api_key: str,
        model: str = "speech-2.6-turbo",
        voice_id: str = "Japanese_ColdQueen",
        speed: float = 1.0,
        volume: float = 1.0,
        pitch: int = -1,
        sample_rate: int = 32000,
        audio_format: str = "pcm",
    ):
        """
        Args:
            api_key: MiniMax APIキー
            model: TTSモデル名
            voice_id: 声ID
            speed: 速度（0.5-2.0）
            volume: 音量（0.1-10.0）
            pitch: ピッチ（-12 ~ 12）
            sample_rate: サンプリングレート
            audio_format: 出力形式（pcm, mp3）
        """
        self.api_key = api_key
        self.model = model
        self.voice_id = voice_id
        self.speed = speed
        self.volume = volume
        self.pitch = pitch
        self.sample_rate = sample_rate
        self.audio_format = audio_format
        
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._connected = False
    
    async def connect(self):
        """WebSocket接続を確立"""
        if self._connected:
            return
        
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        # SSL設定
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        try:
            self._ws = await websockets.connect(
                self.WEBSOCKET_URL,
                additional_headers=headers,
                ssl=ssl_context,
            )
            
            # 接続確認
            response = json.loads(await self._ws.recv())
            if response.get("event") == "connected_success":
                logger.info("MiniMax WebSocket connected")
                self._connected = True
            else:
                raise ConnectionError(f"Connection failed: {response}")
                
        except Exception as e:
            logger.error(f"Failed to connect to MiniMax: {e}")
            raise
    
    async def disconnect(self):
        """WebSocket接続を切断"""
        if self._ws:
            try:
                await self._ws.send(json.dumps({"event": "task_finish"}))
                await self._ws.close()
            except Exception:
                pass
            finally:
                self._ws = None
                self._connected = False
                logger.info("MiniMax WebSocket disconnected")
    
    async def _start_task(self):
        """タスクを開始"""
        if not self._ws:
            raise ConnectionError("Not connected")
        
        start_msg = {
            "event": "task_start",
            "model": self.model,
            "voice_setting": {
                "voice_id": self.voice_id,
                "speed": self.speed,
                "vol": self.volume,
                "pitch": self.pitch,
                "english_normalization": False,
            },
            "audio_setting": {
                "sample_rate": self.sample_rate,
                "bitrate": 128000,
                "format": self.audio_format,
                "channel": 1,
            },
        }
        
        await self._ws.send(json.dumps(start_msg))
        response = json.loads(await self._ws.recv())
        
        if response.get("event") != "task_started":
            raise RuntimeError(f"Failed to start task: {response}")
        
        logger.debug("TTS task started")
    
    async def synthesize_stream(self, text: str) -> AsyncGenerator[np.ndarray, None]:
        """
        テキストを音声に変換（ストリーミング）
        
        Args:
            text: 変換するテキスト
        
        Yields:
            音声データ（float32 numpy array）
        """
        # 毎回新しい接続を確立（MiniMaxは1タスク完了後に接続を閉じるため）
        if self._connected:
            await self.disconnect()
        await self.connect()
        
        # タスク開始
        await self._start_task()
        
        # テキスト送信
        await self._ws.send(json.dumps({
            "event": "task_continue",
            "text": text,
        }))
        
        logger.debug(f"Synthesizing: {text}")
        
        # 音声データを受信
        while True:
            try:
                response = json.loads(await self._ws.recv())
                
                if "data" in response and "audio" in response["data"]:
                    audio_hex = response["data"]["audio"]
                    if audio_hex:
                        # hex文字列 → bytes → numpy array
                        audio_bytes = bytes.fromhex(audio_hex)
                        
                        if self.audio_format == "pcm":
                            # PCM int16 → float32
                            audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
                            audio_float = audio_int16.astype(np.float32) / 32768.0
                            yield audio_float
                        else:
                            # MP3などはそのまま返す（後続処理が必要）
                            yield np.frombuffer(audio_bytes, dtype=np.uint8)
                
                if response.get("is_final"):
                    logger.debug("TTS synthesis completed")
                    break
                    
            except Exception as e:
                logger.error(f"Error receiving audio: {e}")
                break
    
    async def synthesize(self, text: str) -> np.ndarray:
        """
        テキストを音声に変換（全データを取得）
        
        Args:
            text: 変換するテキスト
        
        Returns:
            音声データ（float32 numpy array）
        """
        chunks = []
        async for chunk in self.synthesize_stream(text):
            chunks.append(chunk)
        
        if chunks:
            return np.concatenate(chunks)
        return np.array([], dtype=np.float32)


def create_tts_client() -> MiniMaxTTS:
    """設定からMiniMaxTTSインスタンスを作成"""
    settings = get_settings()
    
    if not settings.minimax_api_key:
        raise ValueError(
            "MINIMAX_API_KEY が設定されていません。\n"
            ".env ファイルに MINIMAX_API_KEY=your_key を追加してください。"
        )
    
    return MiniMaxTTS(
        api_key=settings.minimax_api_key,
        model=settings.tts.model,
        voice_id=settings.tts.voice_id,
        speed=settings.tts.speed,
        volume=settings.tts.volume,
        pitch=settings.tts.pitch,
        sample_rate=settings.tts.sample_rate,
        audio_format=settings.tts.format,
    )


# テスト用
if __name__ == "__main__":
    async def test_tts():
        """TTSテスト"""
        tts = create_tts_client()
        
        print("\n=== MiniMax TTS Test ===\n")
        
        test_text = "こんにちは、これはテストです。"
        print(f"Text: {test_text}")
        
        try:
            await tts.connect()
            
            # ストリーミングで音声を取得
            audio_chunks = []
            async for chunk in tts.synthesize_stream(test_text):
                audio_chunks.append(chunk)
                print(f"Received chunk: {len(chunk)} samples")
            
            if audio_chunks:
                full_audio = np.concatenate(audio_chunks)
                print(f"\nTotal audio: {len(full_audio)} samples")
                print(f"Duration: {len(full_audio) / 32000:.2f} seconds")
                
                # WAVファイルに保存（テスト用）
                import wave
                with wave.open("test_output.wav", "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(32000)
                    audio_int16 = (full_audio * 32767).astype(np.int16)
                    wf.writeframes(audio_int16.tobytes())
                print("Saved to test_output.wav")
            
        finally:
            await tts.disconnect()
    
    asyncio.run(test_tts())

