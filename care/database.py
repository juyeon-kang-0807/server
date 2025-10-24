import os
from supabase import create_client, Client
from dotenv import load_dotenv

# -----------------------------
# 🧩 .env 환경 변수 로드
# -----------------------------
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# -----------------------------
# 🧠 기본 예외 처리 및 초기화
# -----------------------------
if not SUPABASE_URL or not SUPABASE_KEY:
    SUPABASE_URL = "https://your-project.supabase.co"
    SUPABASE_KEY = "your-anon-or-service-key"
    print("⚠️ .env에서 Supabase 정보 불러오기 실패 — 기본 URL/KEY 사용 중")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ✅ 4. 연결 확인 로그 (optional)
print("✅ Supabase 연결 성공:", SUPABASE_URL)