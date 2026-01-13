"""VRC Voice Changer - メインエントリーポイント"""
import asyncio
import argparse
import logging
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.config import get_settings
from src.core.pipeline import create_pipeline
from src.audio.capture import AudioCapture


def setup_logging():
    """ロギングを設定"""
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.logging.level),
        format=settings.logging.format,
    )


def print_banner():
    """バナーを表示"""
    banner = """
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║   ██╗   ██╗██████╗  ██████╗    ██╗   ██╗ ██████╗         ║
║   ██║   ██║██╔══██╗██╔════╝    ██║   ██║██╔════╝         ║
║   ██║   ██║██████╔╝██║         ██║   ██║██║              ║
║   ╚██╗ ██╔╝██╔══██╗██║         ╚██╗ ██╔╝██║              ║
║    ╚████╔╝ ██║  ██║╚██████╗     ╚████╔╝ ╚██████╗         ║
║     ╚═══╝  ╚═╝  ╚═╝ ╚═════╝      ╚═══╝   ╚═════╝         ║
║                                                          ║
║             Voice Changer for VRChat                     ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
"""
    print(banner)


def list_devices():
    """オーディオデバイス一覧を表示"""
    AudioCapture.list_devices()


async def run_voice_changer():
    """ボイスチェンジャーを実行"""
    print_banner()
    
    settings = get_settings()
    
    print(f"[Settings]")
    print(f"  Input Device: {settings.audio.input_device or 'Default'}")
    print(f"  Output Device: {settings.audio.output_device}")
    print(f"  Monitor Device: {settings.audio.monitor_device or 'None'}")
    print(f"  STT Model: {settings.stt.model_path}")
    print(f"  TTS Model: {settings.tts.model}")
    print(f"  Voice: {settings.tts.voice_id}")
    print()
    
    pipeline = create_pipeline()
    
    print("=" * 60)
    print("  話しかけてください。音声が変換されて出力されます。")
    print("  終了するには Ctrl+C を押してください。")
    print("=" * 60)
    print()
    
    try:
        await pipeline.run()
    except KeyboardInterrupt:
        print("\n\n終了中...")


def main():
    """メイン関数"""
    parser = argparse.ArgumentParser(
        description="VRC Voice Changer - VRChat用ボイスチェンジャー"
    )
    parser.add_argument(
        "--list-devices",
        action="store_true",
        help="利用可能なオーディオデバイスを一覧表示",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="デバッグモードで実行",
    )
    
    args = parser.parse_args()
    
    if args.debug:
        logging.basicConfig(level=logging.DEBUG)
    else:
        setup_logging()
    
    if args.list_devices:
        list_devices()
        return
    
    # メイン処理
    try:
        asyncio.run(run_voice_changer())
    except Exception as e:
        logging.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

