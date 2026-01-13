"""ボイスチェンジャーパイプライン"""
import asyncio
import logging
from typing import Optional

import numpy as np

from src.audio.capture import AudioCapture, create_audio_capture
from src.audio.output import AudioOutput, create_audio_output
from src.stt.transcriber import VoskTranscriber, SpeechDetector, create_transcriber, create_speech_detector
from src.tts.minimax_client import MiniMaxTTS, create_tts_client
from src.core.config import get_settings

logger = logging.getLogger(__name__)


class VoiceChangerPipeline:
    """音声変換パイプライン全体を管理するクラス"""
    
    def __init__(
        self,
        audio_capture: Optional[AudioCapture] = None,
        audio_output: Optional[AudioOutput] = None,
        transcriber: Optional[VoskTranscriber] = None,
        speech_detector: Optional[SpeechDetector] = None,
        tts_client: Optional[MiniMaxTTS] = None,
    ):
        """
        Args:
            audio_capture: 音声入力
            audio_output: 音声出力
            transcriber: 音声認識
            speech_detector: 発話検知
            tts_client: 音声合成
        """
        self.audio_capture = audio_capture or create_audio_capture()
        self.audio_output = audio_output or create_audio_output()
        self.transcriber = transcriber or create_transcriber()
        self.speech_detector = speech_detector or create_speech_detector()
        self.tts_client = tts_client or create_tts_client()
        
        self._running = False
        self._processing = False
    
    async def start(self):
        """パイプラインを開始"""
        logger.info("Starting voice changer pipeline...")
        
        # 初期化
        self.transcriber.load()
        await self.tts_client.connect()
        self.audio_capture.start()
        self.audio_output.start()
        
        self._running = True
        logger.info("Voice changer pipeline started")
    
    async def stop(self):
        """パイプラインを停止"""
        logger.info("Stopping voice changer pipeline...")
        
        self._running = False
        
        self.audio_capture.stop()
        self.audio_output.stop()
        await self.tts_client.disconnect()
        
        logger.info("Voice changer pipeline stopped")
    
    async def run(self):
        """パイプラインを実行"""
        await self.start()
        
        audio_buffer = []
        
        try:
            async for chunk in self.audio_capture.stream():
                if not self._running:
                    break
                
                # 発話検知
                is_speaking, speech_ended = self.speech_detector.process(chunk)
                
                if is_speaking:
                    # 発話中：バッファに追加 & リアルタイム認識
                    audio_buffer.append(chunk)
                    self.transcriber.transcribe(chunk)
                
                if speech_ended and audio_buffer:
                    # 発話終了：テキスト取得 → TTS → 出力
                    await self._process_speech(audio_buffer)
                    audio_buffer = []
                    self.transcriber.reset()
                    self.speech_detector.reset()
        
        except asyncio.CancelledError:
            logger.info("Pipeline cancelled")
        except Exception as e:
            logger.error(f"Pipeline error: {e}")
            raise
        finally:
            await self.stop()
    
    async def _process_speech(self, audio_buffer: list):
        """発話を処理（STT → TTS → 出力）"""
        if self._processing:
            logger.warning("Already processing, skipping")
            return
        
        self._processing = True
        
        try:
            # 最終テキストを取得
            text = self.transcriber.get_final_result()
            
            if not text:
                logger.debug("No text recognized")
                return
            
            logger.info(f"Recognized: {text}")
            
            # TTSで音声合成 → 仮想オーディオに出力
            logger.info("Starting TTS synthesis...")
            chunk_count = 0
            async for audio_chunk in self.tts_client.synthesize_stream(text):
                chunk_count += 1
                logger.info(f"Received audio chunk #{chunk_count}: {len(audio_chunk)} samples")
                self.audio_output.write(audio_chunk)
            
            logger.info(f"Speech output completed ({chunk_count} chunks)")
        
        except Exception as e:
            logger.error(f"Error processing speech: {e}")
        finally:
            self._processing = False


def create_pipeline() -> VoiceChangerPipeline:
    """設定からパイプラインを作成"""
    return VoiceChangerPipeline()


# テスト用
if __name__ == "__main__":
    import sys
    
    # ロギング設定
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    async def main():
        pipeline = create_pipeline()
        
        print("\n" + "=" * 50)
        print("  VRC Voice Changer - Pipeline Test")
        print("=" * 50)
        print("\n話しかけてください。認識された音声が変換されます。")
        print("終了するには Ctrl+C を押してください。\n")
        
        try:
            await pipeline.run()
        except KeyboardInterrupt:
            print("\n\nShutting down...")
    
    asyncio.run(main())

