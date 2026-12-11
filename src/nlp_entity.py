import re
from difflib import SequenceMatcher

CANONICAL_PRODUCTS = {
       "PRD-001": {"canonical_name": "Wireless Earbuds Pro", "category": "Audio & Wearable"},
       "PRD-002": {"canonical_name": "Mechanical Keyboard TKL", "category": "Computer Peripherals"},
       "PRD-003": {"canonical_name": "Smart Air Purifier", "category": "Home & Appliances"},
       "PRD-004": {"canonical_name": "Ergonomic Office Chair", "category": "Office Furniture"},
   }

POS_LEXICON = {"bagus", "mantap", "cepat", "awet", "memuaskan", "recommended", "good", "fast", "great", "solid"}
NEG_LEXICON = {"rusak", "lambat", "mahal", "kecewa", "pecah", "buruk", "broken", "slow", "delay", "bad", "refund"}

def match_product_entity(raw_name: str, threshold: float = 0.60) -> dict:
       cleaned = re.sub(r"[^a-z0-9\s]", " ", str(raw_name).lower()).strip()
       best_id, best_score = "PRD-UNKNOWN", 0.0
       for pid, meta in CANONICAL_PRODUCTS.items():
           target = meta["canonical_name"].lower()
           score = SequenceMatcher(None, cleaned, target).ratio()
           if any(tok in cleaned for tok in target.split()):
               score = max(score, 0.75)
           if score > best_score:
               best_id, best_score = pid, score
       if best_score >= threshold:
           return {"product_id": best_id, **CANONICAL_PRODUCTS[best_id]}
       return {"product_id": "PRD-UNKNOWN", "canonical_name": raw_name.strip(), "category": "Uncategorized"}

def analyze_review_nlp(text: str) -> dict:
       tokens = re.findall(r"[a-z]+", str(text).lower())
       pos = [t for t in tokens if t in POS_LEXICON]
       neg = [t for t in tokens if t in NEG_LEXICON]
       score = len(pos) - len(neg)
       sentiment = "POSITIVE" if score > 0 else ("NEGATIVE" if score < 0 else "NEUTRAL")
       keywords = list(dict.fromkeys(pos + neg))[:5]
       return {"sentiment": sentiment, "keywords": keywords}