from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from server.care import crud
from server.care.schemas import FactCheckCreate, FactCheckRead
from pydantic import BaseModel, Field
from datetime import datetime
from pathlib import Path
import json

# ✅ prefix 수정 (프론트엔드 호출 경로와 일치)
router = APIRouter(prefix="/factchecks")


# -----------------------------
# 🧠 규제 분석 결과 저장
# -----------------------------
@router.post("/", response_model=FactCheckRead)
def create_factcheck(data: FactCheckCreate):
    """
    상담 중 AI가 분석한 규제 감지 내용을 저장
    (예: '상품 정보 오안내', '시간압박성 권유' 등)
    """
    print("📥 규제 분석 저장 요청:", data.dict())
    try:
        result = crud.create_factcheck(data)
        return result
    except Exception as e:
        print("❌ create_factcheck 오류:", e)
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------------
# 📄 상담별 규제 내역 조회
# -----------------------------
@router.get("/", response_model=List[FactCheckRead])
def get_factchecks(consultation_no: Optional[int] = Query(None, description="상담 번호")):
    """
    상담 번호별 규제 감지 내역 조회
    """
    try:
        result = crud.get_factchecks_by_consultation(consultation_no)
        print(f"📤 Supabase factchecks 조회 완료 ({consultation_no}): {len(result)}건")
        return result or []   # ✅ None 방지
    except Exception as e:
        print("❌ get_factchecks 오류:", e)
        raise HTTPException(status_code=500, detail=str(e))


# ==== (신규) 리포트 저장용 모델 ====
class FactItem(BaseModel):
    type: str                      # 'high' | 'medium' | 'low'
    category: str
    description: str
    regulation: str
    suggestion: str
    originalText: Optional[str] = None
    timestamp: Optional[str] = None


class FactReport(BaseModel):
    customerName: str
    phoneNumber: str
    sessionId: Optional[str] = None
    items: List[FactItem] = Field(default_factory=list)


# -----------------------------
# 🧾 (신규) 파일 기반 리포트 저장
# -----------------------------
@router.post("/report")
def save_fact_report(report: FactReport):
    """
    상담 종료 시 규제 분석 리포트를
    1) JSON 파일로 저장하고
    2) Supabase 'factchecks' 테이블에 함께 저장합니다.
    """
    try:
        # ① JSON 파일 저장
        base = Path("reports")
        base.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = report.customerName.replace("/", "_").replace("\\", "_")
        filename = base / f"factreport_{safe_name}_{ts}.json"

        payload = {
            "savedAt": datetime.now().isoformat(),
            "customerName": report.customerName,
            "phoneNumber": report.phoneNumber,
            "sessionId": report.sessionId,
            "items": [item.dict() for item in report.items],
        }

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        print(f"✅ 리포트 파일 저장 완료: {filename}")

        # ② Supabase 저장
        db_saved = 0
        for item in report.items:
            try:
                fc_data = FactCheckCreate(
                    consultation_no=int(str(report.sessionId).replace("A", "").replace("B", "").strip() or 0),
                    type=item.type,
                    category=item.category,
                    description=item.description,
                    regulation=item.regulation,
                    suggestion=item.suggestion,
                    original_text=item.originalText or "",
                    timestamp=item.timestamp or datetime.now().isoformat(),
                )
                crud.create_factcheck(fc_data)
                db_saved += 1
            except Exception as e:
                print(f"⚠️ FactCheck DB 저장 실패 ({item.category}): {e}")

        print(f"✅ Supabase 저장 완료: {db_saved}건 반영됨")

        return {"success": True, "path": str(filename), "db_saved": db_saved}

    except Exception as e:
        print(f"❌ 리포트 저장 실패: {e}")
        raise HTTPException(status_code=500, detail=f"리포트 저장 실패: {e}")
