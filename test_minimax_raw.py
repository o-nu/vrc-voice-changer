"""MiniMax WebSocket APIのテスト（公式ドキュメントのコードをほぼそのまま使用）"""
import asyncio
import websockets
import json
import ssl
import os
from dotenv import load_dotenv

load_dotenv()

print(f"websocketsバージョン: {websockets.__version__}")

async def test_minimax():
    API_KEY = os.getenv("MINIMAX_API_KEY")
    
    if not API_KEY:
        print("❌ MINIMAX_API_KEY が設定されていません")
        return
    
    print(f"APIキー: {API_KEY[:10]}...（先頭10文字）")
    
    url = "wss://api.minimax.io/ws/v1/t2a_v2"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    
    print(f"\n接続先: {url}")
    print("接続中...")
    
    try:
        ws = await websockets.connect(
            url, 
            additional_headers=headers,
            ssl=ssl_context
        )
        
        print("WebSocket接続成功！")
        
        # 接続確認メッセージを待つ
        response = await ws.recv()
        print(f"受信: {response}")
        
        connected = json.loads(response)
        if connected.get("event") == "connected_success":
            print("✅ 接続成功！")
        else:
            print(f"⚠️ 予期しないレスポンス: {connected}")
        
        await ws.close()
        
    except Exception as e:
        print(f"❌ エラー: {type(e).__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(test_minimax())

