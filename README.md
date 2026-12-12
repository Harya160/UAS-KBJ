**Distributed Multimodal ETL Pipeline: E-Commerce & Product Review Aggregator**

Tim Penyusun
(Harya Akbar Putra Ivansyah - 26051905033)

**Deskripsi & Arsitektur Sistem**

Sistem ini mengimplementasikan pipeline Extract–Transform–Load (ETL) terdistribusi untuk mengagregasi data e-commerce lintas struktur dalam rentang waktu 24 bulan (2025-01 s/d 2026-12):
1. Extract (Multimodal): Pembacaan paralel tiga struktur data berbeda menggunakan Topic Exchange (ecommerce_topic_exchange):
   - data/sales_2025_2026.csv — Data transaksi penjualan numerik (tabular).
   - data/catalog_2025_2026.json — Spesifikasi katalog produk bersarang (nested JSON).
   - data/reviews_2025_2026.jsonl — Ulasan teks bebas pelanggan (unstructured text).
2. Transform (Entity Matching & NLP Sederhana): Penyatuan variasi penulisan nama produk ke ID kanonik (PRD-001 s/d PRD-004) serta analisis sentimen dan ekstraksi kata kunci dominan menggunakan Direct Exchange (ecommerce_direct_exchange).
3. Load (RDBMS Archiving): Penyimpanan hasil agregasi ke basis data PostgreSQL (dim_products, fact_sales_monthly, dan fact_review_insights) melalui SQLAlchemy.

**Cara Menjalankan Sistem**
1. **Menyalakan Infrastruktur (Docker)**
   (docker compose up -d)
   - RabbitMQ Management: http://localhost:15672 (guest / guest)
   - PostgreSQL: localhost:5432 (Database: ecommerce_dw)

2. **Instalasi Dependensi & Menjalankan Celery Worker**
   (python -m venv venv)
   (venv\Scripts\activate)
   (pip install -r requirements.txt)
   (cd src)
   (celery -A tasks worker --loglevel=INFO -P threads -c 4 -E -Q q_sales,q_catalog,q_reviews,q_transform,q_load)

3. **Menjalankan Monitoring Flower (Opsional)**
   (celery --broker=amqp://guest:guest@localhost:5672// flower)
   - Akses dasbor pemantauan di http://localhost:5555.

4. **Eksekusi Pipeline & Benchmark**
   - Jalankan notebooks/01_generator_dataset_2tahun.ipynb untuk membangkitkan dataset 24 bulan.
   - Jalankan notebooks/02_eksekusi_etl_dan_benchmark.ipynb untuk simulasi periodik, verifikasi hasil tabel PostgreSQL, serta pengujian performance benchmark.
