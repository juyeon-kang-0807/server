from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

# -----------------------------
# 👤 Customer
# -----------------------------
class CustomerBase(BaseModel):
    customer_name: str
    phone: str
    account_no: str
    account_balance: float
    estimated_total_assets: float
    investment_personality: int
    grade: str


class CustomerCreate(CustomerBase):
    pass


class CustomerRead(CustomerBase):
    customer_no: int

    class Config:
        from_attributes = True  # ✅ Pydantic V2 설정


# -----------------------------
# 💬 Consultation
# -----------------------------
class ConsultationBase(BaseModel):
    customer_no: int
    branch_name: str
    topic: str
    summary: str
    consulted_at: datetime = Field(default_factory=datetime.now)


class ConsultationCreate(ConsultationBase):
    pass


class ConsultationRead(ConsultationBase):
    consultation_no: int

    class Config:
        from_attributes = True


# -----------------------------
# 🧠 FactCheck (규제 분석 결과)
# -----------------------------
class FactCheckBase(BaseModel):
    consultation_no: int
    type: str                      # 'high' | 'medium' | 'low'
    category: str
    description: str
    regulation: str
    suggestion: str
    original_text: Optional[str] = None
    timestamp: Optional[datetime] = Field(default_factory=datetime.now)


class FactCheckCreate(FactCheckBase):
    pass


class FactCheckRead(BaseModel):
    factcheck_id: int                      # ✅ DB 컬럼명과 일치시킴
    consultation_no: int
    type: str
    category: str
    description: str
    regulation: Optional[str] = None
    suggestion: Optional[str] = None
    original_text: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True  # ✅ 여기에 위치시켜야 함
