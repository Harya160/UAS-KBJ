from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

DB_URL = "postgresql://kbj_user:kbj_password@localhost:5432/ecommerce_dw"
engine = create_engine(DB_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class DimProduct(Base):
       __tablename__ = "dim_products"
       product_id = Column(String(30), primary_key=True)
       canonical_name = Column(String(150), nullable=False)
       standard_category = Column(String(100))
       specs_summary = Column(Text)
       updated_at = Column(DateTime, default=datetime.utcnow)

class FactSalesMonthly(Base):
       __tablename__ = "fact_sales_monthly"
       id = Column(Integer, primary_key=True, autoincrement=True)
       period_month = Column(String(10), index=True)
       product_id = Column(String(30), index=True)
       total_units = Column(Integer)
       gross_revenue = Column(Float)
       avg_rating = Column(Float)

class FactReviewInsight(Base):
       __tablename__ = "fact_review_insights"
       id = Column(Integer, primary_key=True, autoincrement=True)
       period_month = Column(String(10), index=True)
       product_id = Column(String(30), index=True)
       total_reviews = Column(Integer)
       positive_count = Column(Integer)
       negative_count = Column(Integer)
       dominant_keywords = Column(String(255))

def init_db():
       Base.metadata.create_all(bind=engine)