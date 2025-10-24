from fastapi import APIRouter, HTTPException
from typing import List
from server.care import crud
from server.care.schemas import CustomerCreate, CustomerRead

router = APIRouter(prefix="/customer")


# -----------------------------
# 🧍 고객 등록
# -----------------------------
@router.post("/", response_model=CustomerRead)
def create_customer(data: CustomerCreate):
    """
    신규 고객 등록 (고객 정보 입력 화면에서 사용)
    """
    print("📥 고객 등록 요청:", data.dict())
    try:
        result = crud.create_customer(data)
        return result
    except Exception as e:
        print("❌ create_customer 오류:", e)
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------------
# 📋 전체 고객 목록 조회
# -----------------------------
@router.get("/", response_model=List[CustomerRead])
def get_customers():
    """
    전체 고객 리스트 조회
    """
    try:
        result = crud.get_customers()
        print(f"📤 조회된 고객 수: {len(result)}")
        return result
    except Exception as e:
        print("❌ get_customers 오류:", e)
        raise HTTPException(status_code=500, detail=str(e))


# -----------------------------
# 🔍 특정 고객 조회
# -----------------------------
@router.get("/{customer_no}", response_model=CustomerRead)
def get_customer(customer_no: int):
    """
    고객 번호로 단일 고객 조회
    """
    try:
        result = crud.get_customer(customer_no)
        return result
    except HTTPException:
        raise
    except Exception as e:
        print("❌ get_customer 오류:", e)
        raise HTTPException(status_code=500, detail=str(e))
