"""Vosk音声認識モジュール"""
import json
import logging
from pathlib import Path
from typing import Optional
import numpy as np

from vosk import Model, KaldiRecognizer

from src.core.config import get_settings

logger = logging.getLogger(__name__)


class VoskTranscriber:
    """Voskを使用したリアルタイム音声認識"""
    
    def __init__(
        self,
        model_path: str = "models/vosk-model-ja-0.22",
        sample_rate: int = 16000,
    ):
        """
        Args:
            model_path: Voskモデルのパス
            sample_rate: サンプリングレート
        """
        self.model_path = Path(model_path)
        self.sample_rate = sample_rate
        
        self._model: Optional[Model] = None
        self._recognizer: Optional[KaldiRecognizer] = None
        self._loaded = False
    
    def load(self):
        """モデルを読み込み"""
        if self._loaded:
            return
        
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Voskモデルが見つかりません: {self.model_path}\n"
                f"https://alphacephei.com/vosk/models から "
                f"vosk-model-ja-0.22 をダウンロードしてください。"
            )
        
        logger.info(f"Loading Vosk model from: {self.model_path}")
        self._model = Model(str(self.model_path))
        self._recognizer = KaldiRecognizer(self._model, self.sample_rate)
        self._recognizer.SetWords(True)
        self._loaded = True
        logger.info("Vosk model loaded successfully")
    
    def transcribe(self, audio_data: np.ndarray) -> Optional[str]:
        """
        音声データをテキストに変換（部分結果）
        
        Args:
            audio_data: float32の音声データ（-1.0 ~ 1.0）
        
        Returns:
            認識されたテキスト（部分結果）またはNone
        """
        if not self._loaded:
            self.load()
        
        # float32 -> int16に変換
        audio_int16 = (audio_data * 32767).astype(np.int16)
        
        # Voskに入力
        if self._recognizer.AcceptWaveform(audio_int16.tobytes()):
            # 完全な結果が得られた
            result = json.loads(self._recognizer.Result())
            text = result.get("text", "").strip()
            if text:
                logger.debug(f"Final result: {text}")
                return text
        else:
            # 部分的な結果
            partial = json.loads(self._recognizer.PartialResult())
            partial_text = partial.get("partial", "").strip()
            if partial_text:
                logger.debug(f"Partial: {partial_text}")
        
        return None
    
    def get_final_result(self) -> Optional[str]:
        """
        最終結果を取得（発話終了時に呼び出す）
        
        Returns:
            認識されたテキストまたはNone
        """
        if not self._loaded or self._recognizer is None:
            return None
        
        result = json.loads(self._recognizer.FinalResult())
        text = result.get("text", "").strip()
        
        if text:
            logger.info(f"Transcribed: {text}")
            return text
        
        return None
    
    def reset(self):
        """認識状態をリセット"""
        if self._recognizer:
            # 新しいRecognizerを作成してリセット
            self._recognizer = KaldiRecognizer(self._model, self.sample_rate)
            self._recognizer.SetWords(True)


class SpeechDetector:
    """発話の開始・終了を検知するクラス"""
    
    def __init__(
        self,
        silence_threshold: float = 0.01,
        silence_duration: float = 0.5,
        min_speech_duration: float = 0.3,
        sample_rate: int = 16000,
        chunk_duration: float = 0.1,
    ):
        """
        Args:
            silence_threshold: 無音判定の閾値
            silence_duration: この時間無音が続いたら発話終了とみなす（秒）
            min_speech_duration: 最小発話時間（秒）
            sample_rate: サンプリングレート
            chunk_duration: チャンクの長さ（秒）
        """
        self.silence_threshold = silence_threshold
        self.silence_duration = silence_duration
        self.min_speech_duration = min_speech_duration
        self.sample_rate = sample_rate
        self.chunk_duration = chunk_duration
        
        # 無音判定に必要なチャンク数
        self.silence_chunks = int(silence_duration / chunk_duration)
        self.min_speech_chunks = int(min_speech_duration / chunk_duration)
        
        # 状態
        self._speech_chunks = 0
        self._silence_count = 0
        self._is_speaking = False
    
    def process(self, audio_chunk: np.ndarray) -> tuple[bool, bool]:
        """
        音声チャンクを処理して発話状態を判定
        
        Args:
            audio_chunk: 音声データ
        
        Returns:
            (is_speech_active, is_speech_ended)
            - is_speech_active: 現在発話中かどうか
            - is_speech_ended: 発話が終了したかどうか
        """
        # RMS（音量）を計算
        rms = np.sqrt(np.mean(audio_chunk**2))
        is_sound = rms > self.silence_threshold
        
        if is_sound:
            self._silence_count = 0
            self._speech_chunks += 1
            
            if self._speech_chunks >= self.min_speech_chunks:
                self._is_speaking = True
        else:
            if self._is_speaking:
                self._silence_count += 1
                
                if self._silence_count >= self.silence_chunks:
                    # 発話終了
                    self._is_speaking = False
                    self._speech_chunks = 0
                    self._silence_count = 0
                    return False, True
        
        return self._is_speaking, False
    
    def reset(self):
        """状態をリセット"""
        self._speech_chunks = 0
        self._silence_count = 0
        self._is_speaking = False


def create_transcriber() -> VoskTranscriber:
    """設定からVoskTranscriberインスタンスを作成"""
    settings = get_settings()
    return VoskTranscriber(
        model_path=settings.stt.model_path,
        sample_rate=settings.stt.sample_rate,
    )


def create_speech_detector() -> SpeechDetector:
    """設定からSpeechDetectorインスタンスを作成"""
    settings = get_settings()
    return SpeechDetector(
        silence_threshold=settings.pipeline.silence_threshold,
        silence_duration=settings.pipeline.silence_duration,
        min_speech_duration=settings.pipeline.min_speech_duration,
        sample_rate=settings.audio.sample_rate,
        chunk_duration=settings.audio.chunk_duration,
    )


# テスト用
if __name__ == "__main__":
    import asyncio
    from src.audio.capture import create_audio_capture
    
    async def test_transcription():
        """マイク入力からのリアルタイム文字起こしテスト"""
        capture = create_audio_capture()
        transcriber = VoskTranscriber()
        detector = SpeechDetector()
        
        transcriber.load()
        capture.start()
        
        print("\n=== Vosk Transcription Test ===")
        print("Speak something... (Ctrl+C to stop)\n")
        
        audio_buffer = []
        
        try:
            async for chunk in capture.stream():
                is_speaking, speech_ended = detector.process(chunk)
                
                if is_speaking:
                    audio_buffer.append(chunk)
                    # 部分結果を表示
                    transcriber.transcribe(chunk)
                
                if speech_ended and audio_buffer:
                    # 発話終了 → 最終結果を取得
                    text = transcriber.get_final_result()
                    if text:
                        print(f"\n>>> {text}\n")
                    
                    audio_buffer = []
                    transcriber.reset()
                
        except KeyboardInterrupt:
            print("\nStopped.")
        finally:
            capture.stop()
    
    asyncio.run(test_transcription())

