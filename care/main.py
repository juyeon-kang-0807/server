from fastapi import FastAPI, HTTPException, UploadFile, File, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from server.care.routers import customer, consultation, factcheck
from server.backend.stt.stt_nlp import run_stt_nlp
import threading
import asyncio
import json

app = FastAPI(title="C.A.R.E API")

# -----------------------------
# 라우터 등록
# -----------------------------
app.include_router(customer.router, tags=["Customers"])
app.include_router(consultation.router, tags=["Consultations"])
app.include_router(factcheck.router, tags=["FactChecks"])

# -----------------------------
# CORS 설정
# -----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # React dev 서버
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# STT 제어 (스레드 방식)
# -----------------------------
stt_thread = None
stop_flag = False

@app.get("/")
def root():
    return {"message": "FastAPI + STT_NLP 서버 연결 성공 ✅"}


@app.post("/api/stt_stream/start")
def start_stt():
    """STT 스레드 시작"""
    global stt_thread, stop_flag
    import threading

    if stt_thread and stt_thread.is_alive():
        return {"status": "already_running"}

    stop_flag = False
    stt_thread = threading.Thread(target=run_stt_nlp, daemon=True)
    stt_thread.start()
    return {"status": "started"}


@app.post("/api/stt_stream/stop")
def stop_stt():
    """STT 중지"""
    global stop_flag
    stop_flag = True
    return {"status": "stopped"}


@app.get("/api/stt_stream/status")
def status():
    """상태 확인"""
    if stt_thread and stt_thread.is_alive():
        return {"running": True}
    return {"running": False}


# -----------------------------
# 🎧 WebSocket (React 실시간 전송)
# -----------------------------
clients = set()

@app.websocket("/ws/stt")
async def websocket_stt(websocket: WebSocket):
    await websocket.accept()
    clients.add(websocket)
    print("💬 WebSocket 연결됨:", websocket.client)
    try:
        while True:
            await asyncio.sleep(1)
    except Exception as e:
        print("❌ WebSocket 종료:", e)
    finally:
        clients.discard(websocket)


# -----------------------------
# 실시간 전송 함수 (STT 결과 → React)
# -----------------------------
async def broadcast_text(text: str):
    """
    (하위호환) text만 보내는 경우.
    지금은 객체 전송을 권장하지만, 기존 호출도 안전하게 처리.
    """
    await broadcast_json({"text": text})

async def broadcast_json(payload: dict):
    """STT/분석 결과 '객체'를 모든 클라이언트로 전송"""
    if not clients:
        return
    living = []
    for ws in list(clients):
        try:
            await ws.send_json(payload)
            living.append(ws)
        except Exception as e:
            print(f"⚠️ WebSocket 전송 오류: {e}")
    clients.clear()
    clients.update(living)
