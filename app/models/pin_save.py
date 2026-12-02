from sqlalchemy import Column, Integer, DateTime, ForeignKey, func
from app.database import Base

class PinSave(Base):
    __tablename__ = "pin_saves"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    pin_id = Column(Integer, ForeignKey("pins.id", ondelete="CASCADE"), nullable=False, index=True)
    board_id = Column(Integer, ForeignKey("boards.id", ondelete="CASCADE"), nullable=True)  # None = profile
    created_at = Column(DateTime(timezone=True), server_default=func.now())