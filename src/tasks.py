import os
import json
import pandas as pd
from collections import Counter
from celery import chord
from celery_config import app
from nlp_entity import match_product_entity, analyze_review_nlp
from db_schema import SessionLocal, DimProduct, FactSalesMonthly, FactReviewInsight, init_db

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

@app.task(name="tasks.extract_sales")
def extract_sales(period_month: str):
       df = pd.read_csv(os.path.join(DATA_DIR, "sales_2025_2026.csv"))
       subset = df[df["period_month"] == period_month]
       return {"modality": "sales", "period": period_month, "records": subset.to_dict(orient="records")}

@app.task(name="tasks.extract_catalog")
def extract_catalog(period_month: str):
       with open(os.path.join(DATA_DIR, "catalog_2025_2026.json"), "r", encoding="utf-8") as f:
           catalog = json.load(f)
       return {"modality": "catalog", "period": period_month, "records": catalog}

@app.task(name="tasks.extract_reviews")
def extract_reviews(period_month: str):
       records = []
       with open(os.path.join(DATA_DIR, "reviews_2025_2026.jsonl"), "r", encoding="utf-8") as f:
           for line in f:
               item = json.loads(line)
               if item["period_month"] == period_month:
                   records.append(item)
       return {"modality": "reviews", "period": period_month, "records": records}

@app.task(name="tasks.transform_period_bundle")
def transform_period_bundle(extracted_results):
       period_month = extracted_results[0]["period"]
       sales_raw, catalog_raw, reviews_raw = [], [], []
       for res in extracted_results:
           if res["modality"] == "sales":
               sales_raw = res["records"]
           elif res["modality"] == "catalog":
               catalog_raw = res["records"]
           elif res["modality"] == "reviews":
               reviews_raw = res["records"]

       # 1. Transform Catalog (Entity Matching)
       products_clean = {}
       for item in catalog_raw:
           matched = match_product_entity(item["raw_product_name"])
           pid = matched["product_id"]
           products_clean[pid] = {
               "product_id": pid,
               "canonical_name": matched["canonical_name"],
               "standard_category": matched["category"],
               "specs_summary": json.dumps(item.get("specs", {}))
           }

       # 2. Transform Sales (Grouping & Standardization)
       sales_agg = {}
       for row in sales_raw:
           pid = match_product_entity(row["raw_product_name"])["product_id"]
           if pid not in sales_agg:
               sales_agg[pid] = {"units": 0, "revenue": 0.0, "ratings": []}
           sales_agg[pid]["units"] += int(row["units_sold"])
           sales_agg[pid]["revenue"] += float(row["units_sold"]) * float(row["unit_price"])
           sales_agg[pid]["ratings"].append(float(row["rating"]))

       sales_final = []
       for pid, val in sales_agg.items():
           sales_final.append({
               "period_month": period_month,
               "product_id": pid,
               "total_units": val["units"],
               "gross_revenue": round(val["revenue"], 2),
               "avg_rating": round(sum(val["ratings"]) / len(val["ratings"]), 2)
           })

       # 3. Transform Reviews (NLP Sentiment & Keyword Extraction)
       rev_agg = {}
       for rev in reviews_raw:
           pid = match_product_entity(rev["raw_product_name"])["product_id"]
           nlp_res = analyze_review_nlp(rev["review_text"])
           if pid not in rev_agg:
               rev_agg[pid] = {"total": 0, "pos": 0, "neg": 0, "kw": Counter()}
           rev_agg[pid]["total"] += 1
           if nlp_res["sentiment"] == "POSITIVE":
               rev_agg[pid]["pos"] += 1
           elif nlp_res["sentiment"] == "NEGATIVE":
               rev_agg[pid]["neg"] += 1
           rev_agg[pid]["kw"].update(nlp_res["keywords"])

       reviews_final = []
       for pid, val in rev_agg.items():
           top_kw = ", ".join([k for k, _ in val["kw"].most_common(3)]) or "general"
           reviews_final.append({
               "period_month": period_month,
               "product_id": pid,
               "total_reviews": val["total"],
               "positive_count": val["pos"],
               "negative_count": val["neg"],
               "dominant_keywords": top_kw
           })

       return {"period": period_month, "products": list(products_clean.values()), "sales": sales_final, "reviews": reviews_final}

@app.task(name="tasks.load_period_to_db")
def load_period_to_db(transformed_data):
       init_db()
       session = SessionLocal()
       try:
           for p in transformed_data["products"]:
               session.merge(DimProduct(**p))
           for s in transformed_data["sales"]:
               session.add(FactSalesMonthly(**s))
           for r in transformed_data["reviews"]:
               session.add(FactReviewInsight(**r))
           session.commit()
           return f"Loaded period {transformed_data['period']} successfully."
       finally:
           session.close()

def run_etl_for_period(period_month: str):
       header = [
           extract_sales.s(period_month),
           extract_catalog.s(period_month),
           extract_reviews.s(period_month),
       ]
       workflow = chord(header)(transform_period_bundle.s() | load_period_to_db.s())
       return workflow