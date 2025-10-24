from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from datetime import datetime

class FactCheck(Base):
    __tablename__ = "factchecks"

    id = Column(Integer, primary_key=True, index=True)
    consultation_no = Column(Integer, ForeignKey("consultations.no"), nullable=False)
    type = Column(String(50))          # high, medium, low
    category = Column(String(100))
    description = Column(Text)
    regulation = Column(Text)
    suggestion = Column(Text)
    original_text = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
