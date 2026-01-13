"""
PCテスト用スクリプト

VRChatなしで、PCのスピーカーから音声が出るかをテストします。
段階的にテストできるようにしています。

使い方:
  python test_pc.py --step 1   # ステップ1: スピーカーから音が出るか
  python test_pc.py --step 2   # ステップ2: マイクが動くか
  python test_pc.py --step 3   # ステップ3: Voskで文字起こしできるか
  python test_pc.py --step 4   # ステップ4: MiniMax TTSで音声合成できるか
  python test_pc.py --step 5   # ステップ5: 全部つなげて動かす
"""
import argparse
import asyncio
import sys
import os
import time
from pathlib import Path

import numpy as np
import sounddevice as sd

# プロジェクトをパスに追加
sys.path.insert(0, str(Path(__file__).parent))


def find_speaker_device():
    """PCスピーカーのデバイスIDを探す"""
    devices = sd.query_devices()
    # Realtekスピーカーを優先
    for i, dev in enumerate(devices):
        name = dev["name"].lower()
        if dev["max_output_channels"] > 0:
            if "realtek" in name and ("speaker" in name or "スピーカー" in name):
                return i, dev["name"]
    # 見つからなければデフォルト
    return None, "デフォルト出力"


def find_microphone_device():
    """マイクのデバイスIDを探す"""
    devices = sd.query_devices()
    # Webcamマイクを優先
    for i, dev in enumerate(devices):
        name = dev["name"].lower()
        if dev["max_input_channels"] > 0:
            if "webcam" in name or "c920" in name:
                return i, dev["name"]
    # 見つからなければデフォルト
    return sd.default.device[0], "デフォルト入力"


# ========== ステップ1: スピーカーテスト ==========
def test_speaker():
    """スピーカーから「ピー」という音が出るかテスト"""
    print("\n" + "=" * 50)
    print("  ステップ1: スピーカーテスト")
    print("=" * 50)
    
    device_id, device_name = find_speaker_device()
    print(f"\n出力デバイス: {device_name}")
    print("440Hzの音を1秒間鳴らします...")
    
    # 440Hzのサイン波（1秒）
    sample_rate = 48000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration), dtype=np.float32)
    audio = 0.3 * np.sin(2 * np.pi * 440 * t)
    
    sd.play(audio, sample_rate, device=device_id)
    sd.wait()
    
    print("\n音は聞こえましたか？ (聞こえたらステップ2へ進んでください)")


# ========== ステップ2: マイクテスト ==========
def test_microphone():
    """マイクが動作するかテスト"""
    print("\n" + "=" * 50)
    print("  ステップ2: マイクテスト")
    print("=" * 50)
    
    device_id, device_name = find_microphone_device()
    print(f"\n入力デバイス: {device_name}")
    print("5秒間、マイクの音量レベルを表示します。何か話してみてください。\n")
    
    sample_rate = 16000
    
    def callback(indata, frames, time_info, status):
        rms = np.sqrt(np.mean(indata**2))
        bar_len = int(rms * 200)
        bar = "█" * min(bar_len, 50)
        print(f"\r音量: {bar:<50} ({rms:.4f})", end="", flush=True)
    
    with sd.InputStream(device=device_id, samplerate=sample_rate, 
                        channels=1, callback=callback):
        time.sleep(5)
    
    print("\n\nマイクは動作していますか？ (バーが動いたらステップ3へ)")


# ========== ステップ3: Voskテスト ==========
def test_vosk():
    """Voskで文字起こしできるかテスト"""
    print("\n" + "=" * 50)
    print("  ステップ3: Vosk 文字起こしテスト")
    print("=" * 50)
    
    # モデルの存在確認
    model_path = Path("models/vosk-model-ja-0.22")
    if not model_path.exists():
        print(f"\n❌ エラー: Voskモデルが見つかりません")
        print(f"   パス: {model_path.absolute()}")
        print("\n以下からダウンロードして、modelsフォルダに展開してください:")
        print("https://alphacephei.com/vosk/models")
        print("→ vosk-model-ja-0.22.zip をダウンロード")
        return
    
    from vosk import Model, KaldiRecognizer
    import json
    
    print(f"\nモデル読み込み中... ({model_path})")
    model = Model(str(model_path))
    recognizer = KaldiRecognizer(model, 16000)
    print("モデル読み込み完了！")
    
    device_id, device_name = find_microphone_device()
    print(f"\n入力デバイス: {device_name}")
    print("10秒間、話した内容を文字起こしします。何か話してください。\n")
    
    audio_buffer = []
    
    def callback(indata, frames, time_info, status):
        audio_buffer.append(indata.copy())
    
    with sd.InputStream(device=device_id, samplerate=16000, 
                        channels=1, dtype=np.float32, callback=callback):
        for i in range(10, 0, -1):
            print(f"\r残り {i} 秒...", end="", flush=True)
            time.sleep(1)
    
    print("\n\n処理中...")
    
    # バッファを結合してVoskに渡す
    if audio_buffer:
        full_audio = np.concatenate(audio_buffer).flatten()
        audio_int16 = (full_audio * 32767).astype(np.int16)
        
        recognizer.AcceptWaveform(audio_int16.tobytes())
        result = json.loads(recognizer.FinalResult())
        text = result.get("text", "")
        
        if text:
            print(f"\n✅ 認識結果: 「{text}」")
            print("\n文字起こし成功！ステップ4へ進んでください。")
        else:
            print("\n⚠️ 何も認識されませんでした。もう少し大きな声で試してください。")


# ========== ステップ4: MiniMax TTSテスト ==========
def test_tts():
    """MiniMax TTSで音声合成できるかテスト"""
    print("\n" + "=" * 50)
    print("  ステップ4: MiniMax TTS テスト")
    print("=" * 50)
    
    # APIキー確認
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("MINIMAX_API_KEY", "")
    if not api_key:
        print("\n❌ エラー: MINIMAX_API_KEY が設定されていません")
        print("\n.env ファイルを作成して、以下を追加してください:")
        print("MINIMAX_API_KEY=あなたのAPIキー")
        return
    
    print("\nAPIキー: 設定済み ✅")
    print("「こんにちは、これはテストです」を合成します...\n")
    
    async def run_tts():
        from src.tts.minimax_client import MiniMaxTTS
        
        tts = MiniMaxTTS(
            api_key=api_key,
            model="speech-2.6-turbo",
            voice_id="Japanese_ColdQueen",
            pitch=-1,
            sample_rate=32000,
        )
        
        try:
            await tts.connect()
            print("MiniMax接続成功 ✅")
            
            text = "こんにちは、これはテストです。音声が聞こえていますか？"
            print(f"合成中: 「{text}」")
            
            audio_chunks = []
            async for chunk in tts.synthesize_stream(text):
                audio_chunks.append(chunk)
                print(".", end="", flush=True)
            
            if audio_chunks:
                full_audio = np.concatenate(audio_chunks)
                print(f"\n\n合成完了！ ({len(full_audio)} サンプル)")
                
                # スピーカーで再生
                device_id, device_name = find_speaker_device()
                print(f"再生デバイス: {device_name}")
                print("再生中...")
                
                sd.play(full_audio, 32000, device=device_id)
                sd.wait()
                
                print("\n✅ 音声が聞こえたら成功です！ステップ5へ進んでください。")
        finally:
            await tts.disconnect()
    
    asyncio.run(run_tts())


# ========== ステップ5: 全体テスト ==========
def test_full():
    """全部つなげてテスト（PCスピーカー出力）"""
    print("\n" + "=" * 50)
    print("  ステップ5: 全体テスト")
    print("=" * 50)
    print("\nマイクに話しかけると、別の声でスピーカーから出力されます。")
    print("終了するには Ctrl+C を押してください。\n")
    
    from dotenv import load_dotenv
    load_dotenv()
    
    # 設定
    api_key = os.getenv("MINIMAX_API_KEY", "")
    model_path = Path("models/vosk-model-ja-0.22")
    
    if not api_key:
        print("❌ MINIMAX_API_KEY が未設定です")
        return
    if not model_path.exists():
        print("❌ Voskモデルが見つかりません")
        return
    
    async def run_pipeline():
        from vosk import Model, KaldiRecognizer
        from src.tts.minimax_client import MiniMaxTTS
        import json
        
        # 初期化
        print("Voskモデル読み込み中...")
        model = Model(str(model_path))
        recognizer = KaldiRecognizer(model, 16000)
        
        print("MiniMax接続中...")
        tts = MiniMaxTTS(
            api_key=api_key,
            model="speech-2.6-turbo",
            voice_id="Japanese_ColdQueen",
            pitch=-1,
            sample_rate=32000,
        )
        await tts.connect()
        
        mic_id, mic_name = find_microphone_device()
        speaker_id, speaker_name = find_speaker_device()
        
        print(f"\n入力: {mic_name}")
        print(f"出力: {speaker_name}")
        print("\n準備完了！話しかけてください。\n")
        
        audio_buffer = []
        silence_count = 0
        is_speaking = False
        
        def callback(indata, frames, time_info, status):
            nonlocal audio_buffer, silence_count, is_speaking
            
            chunk = indata.copy().flatten()
            rms = np.sqrt(np.mean(chunk**2))
            
            if rms > 0.01:  # 音声あり
                silence_count = 0
                audio_buffer.append(chunk)
                if not is_speaking:
                    is_speaking = True
                    print("🎤 録音中...", end="", flush=True)
            else:
                if is_speaking:
                    silence_count += 1
                    if silence_count > 5:  # 0.5秒無音
                        is_speaking = False
        
        try:
            with sd.InputStream(device=mic_id, samplerate=16000, 
                                channels=1, dtype=np.float32,
                                blocksize=1600, callback=callback):
                while True:
                    await asyncio.sleep(0.1)
                    
                    if not is_speaking and audio_buffer and silence_count > 5:
                        # 発話終了 → 処理
                        print(" 処理中...")
                        
                        full_audio = np.concatenate(audio_buffer)
                        audio_int16 = (full_audio * 32767).astype(np.int16)
                        
                        recognizer.AcceptWaveform(audio_int16.tobytes())
                        result = json.loads(recognizer.FinalResult())
                        text = result.get("text", "").strip()
                        
                        if text:
                            print(f"📝 認識: 「{text}」")
                            print("🔊 音声合成中...", end="", flush=True)
                            
                            # TTS
                            audio_chunks = []
                            async for chunk in tts.synthesize_stream(text):
                                audio_chunks.append(chunk)
                            
                            if audio_chunks:
                                tts_audio = np.concatenate(audio_chunks)
                                print(f" 再生中...")
                                sd.play(tts_audio, 32000, device=speaker_id)
                                sd.wait()
                            
                            print("✅ 完了\n")
                        else:
                            print("（認識できませんでした）\n")
                        
                        # リセット
                        audio_buffer = []
                        silence_count = 0
                        recognizer = KaldiRecognizer(model, 16000)
        
        except KeyboardInterrupt:
            print("\n\n終了します...")
        finally:
            await tts.disconnect()
    
    asyncio.run(run_pipeline())


def main():
    parser = argparse.ArgumentParser(description="PCテスト用スクリプト")
    parser.add_argument("--step", type=int, choices=[1, 2, 3, 4, 5], default=1,
                        help="テストステップ (1-5)")
    args = parser.parse_args()
    
    print("\n" + "=" * 50)
    print("  VRC Voice Changer - PCテスト")
    print("=" * 50)
    
    if args.step == 1:
        test_speaker()
    elif args.step == 2:
        test_microphone()
    elif args.step == 3:
        test_vosk()
    elif args.step == 4:
        test_tts()
    elif args.step == 5:
        test_full()


if __name__ == "__main__":
    main()

