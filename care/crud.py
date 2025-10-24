from server.care.database import supabase
from server.care.schemas import FactCheckCreate, ConsultationCreate

# -----------------------------
# 💬 상담 저장 (consultations)
# -----------------------------
def create_consultation(data: ConsultationCreate):
    try:
        res = supabase.table("consultations").insert(data.dict()).execute()
        return res.data[0]
    except Exception as e:
        print("❌ [crud] create_consultation 오류:", e)
        raise

def get_consultations(customer_no: int | None = None):
    try:
        query = supabase.table("consultations").select("*")
        if customer_no:
            query = query.eq("customer_no", customer_no)
        res = query.execute()
        return res.data
    except Exception as e:
        print("❌ [crud] get_consultations 오류:", e)
        raise


# -----------------------------
# 🧠 규제 감지 저장 (factchecks)
# -----------------------------

def create_factcheck(data):
    """FactCheckCreate → Supabase insert"""
    try:
        # ✅ dict 변환
        payload = data.dict()

        # ✅ datetime → 문자열 변환 (여기 추가!)
        for k, v in payload.items():
            if hasattr(v, "isoformat"):
                payload[k] = v.isoformat()

        print("📝 [crud] create_factcheck 저장 시도:", payload)

        res = supabase.table("factchecks").insert(payload).execute()
        print("✅ [crud] create_factcheck 완료:", res)
        return res
    except Exception as e:
        print("❌ [crud] create_factcheck 오류:", e)
        raise


def get_factchecks_by_consultation(consultation_no: int | None = None):
    """
    상담 번호별 factcheck 조회
    """
    try:
        query = supabase.table("factchecks").select("*")
        if consultation_no:
            query = query.eq("consultation_no", consultation_no)
        res = query.execute()
        return res.data
    except Exception as e:
        print("❌ [crud] get_factchecks_by_consultation 오류:", e)
        raise
