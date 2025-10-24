from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import datetime
from server.care.database import supabase
from server.care.schemas import ConsultationRead  # ✅ Create 제거 (이제 저장 안 함)

router = APIRouter(prefix="/consultation", tags=["Consultations"])

# ✅ Supabase 테이블 객체
consultations = supabase.table("consultations")

# -----------------------------
# 🛑 상담 내역 저장 비활성화
# -----------------------------
@router.post("/", response_model=ConsultationRead)
def create_consultation_disabled():
    """
    🚫 상담 저장 기능은 현재 비활성화되었습니다.
    (이전: STT 세션 종료 시 자동 저장)
    """
    raise HTTPException(status_code=403, detail="상담 자동 저장 기능이 비활성화되어 있습니다.")


# -----------------------------
# 📄 상담 내역 목록 조회
# -----------------------------
@router.get("/", response_model=List[ConsultationRead])
def get_consultations(
    customer_no: Optional[int] = Query(None, description="고객 번호"),
    limit: int = Query(20, description="조회 개수"),
    offset: int = Query(0, description="시작 위치"),
):
    """
    전체 상담 내역 조회 (특정 고객으로 필터링 가능)
    """
    try:
        query = consultations.select("*").order("consulted_at", desc=True)

        if customer_no:
            query = query.eq("customer_no", customer_no)

        result = query.execute()
        rows = result.data or []
        print(f"📤 조회된 상담 수: {len(rows)}")

        return rows[offset : offset + limit]

    except Exception as e:
        print("❌ get_consultations 오류:", e)
        raise HTTPException(status_code=500, detail=f"상담 조회 실패: {e}")
