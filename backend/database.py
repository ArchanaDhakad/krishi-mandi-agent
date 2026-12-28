from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./krishi_mandi.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id = Column(Integer, primary_key=True, index=True)
    farmer_name = Column(String, default="Kisan")
    audio_path = Column(String, nullable=True)
    image_path = Column(String, nullable=True)
    status = Column(String, default="INIT")
    
    extracted_data = Column(Text, default="{}")
    mandi_rates = Column(Text, default="[]")
    spoilage_analysis = Column(Text, default="[]")
    pooling_result = Column(Text, default="{}")
    final_hindi_reply = Column(Text, default="")
    reply_audio_path = Column(String, default="")
    
    error_log = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class TransportPool(Base):
    __tablename__ = "transport_pools"

    id = Column(Integer, primary_key=True, index=True)
    farmer_name = Column(String)
    village_location = Column(String)
    target_mandi = Column(String)
    crop = Column(String)
    quantity_kg = Column(Float)
    status = Column(String, default="OPEN")
    created_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)