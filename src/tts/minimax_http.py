"""MiniMax TTS HTTP APIクライアント（安定版）"""
import asyncio
import logging
import os
from typing import Optional

import aiohttp
import numpy as np

logger = logging.getLogger(__name__)


class MiniMaxHTTP:
    """MiniMax TTSのHTTP APIクライアント"""
    
    # HTTP API エンドポイント
    API_URL = "https://api.minimax.chat/v1/t2a_v2"
    
    def __init__(
        self,
        api_key: str,
        model: str = "speech-02-turbo",
        voice_id: str = "male-qn-qingse",
        speed: float = 1.0,
        volume: float = 1.0,
        pitch: int = 0,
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
            audio_format: 出力形式（pcm, mp3, wav）
        """
        self.api_key = api_key
        self.model = model
        self.voice_id = voice_id
        self.speed = speed
        self.volume = volume
        self.pitch = pitch
        self.sample_rate = sample_rate
        self.audio_format = audio_format
    
    async def synthesize(self, text: str) -> Optional[np.ndarray]:
        """
        テキストを音声に変換
        
        Args:
            text: 変換するテキスト
        
        Returns:
            音声データ（float32 numpy array）またはNone
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.model,
            "text": text,
            "voice_setting": {
                "voice_id": self.voice_id,
                "speed": self.speed,
                "vol": self.volume,
                "pitch": self.pitch,
            },
            "audio_setting": {
                "sample_rate": self.sample_rate,
                "format": self.audio_format,
            },
        }
        
        logger.debug(f"Synthesizing: {text}")
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.API_URL,
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"API error {response.status}: {error_text}")
                        return None
                    
                    result = await response.json()
                    
                    # エラーチェック
                    if "base_resp" in result:
                        status_code = result["base_resp"].get("status_code", 0)
                        if status_code != 0:
                            logger.error(f"API error: {result['base_resp']}")
                            return None
                    
                    # 音声データを取得
                    audio_hex = result.get("data", {}).get("audio")
                    if not audio_hex:
                        # 別の形式を試す
                        audio_hex = result.get("audio_file")
                    
                    if not audio_hex:
                        logger.error(f"No audio in response: {result}")
                        return None
                    
                    # hex文字列 → bytes → numpy array
                    audio_bytes = bytes.fromhex(audio_hex)
                    
                    if self.audio_format == "pcm":
                        # PCM int16 → float32
                        audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
                        audio_float = audio_int16.astype(np.float32) / 32768.0
                        return audio_float
                    else:
                        # MP3などはデコードが必要（ここでは未対応）
                        logger.warning(f"Format {self.audio_format} may need decoding")
                        return np.frombuffer(audio_bytes, dtype=np.uint8)
        
        except asyncio.TimeoutError:
            logger.error("Request timed out")
            return None
        except Exception as e:
            logger.error(f"Error synthesizing speech: {e}")
            return None


def create_http_tts_client() -> MiniMaxHTTP:
    """環境変数からMiniMaxHTTPインスタンスを作成"""
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("MINIMAX_API_KEY", "")
    if not api_key:
        raise ValueError("MINIMAX_API_KEY が設定されていません")
    
    return MiniMaxHTTP(api_key=api_key)


# テスト用
if __name__ == "__main__":
    async def test():
        from dotenv import load_dotenv
        load_dotenv()
        
        api_key = os.getenv("MINIMAX_API_KEY", "")
        if not api_key:
            print("MINIMAX_API_KEY が設定されていません")
            return
        
        tts = MiniMaxHTTP(api_key=api_key)
        
        print("Testing MiniMax HTTP API...")
        audio = await tts.synthesize("こんにちは、これはテストです。")
        
        if audio is not None:
            print(f"Success! Audio length: {len(audio)} samples")
            print(f"Duration: {len(audio) / 32000:.2f} seconds")
        else:
            print("Failed to synthesize")
    
    asyncio.run(test())

