from celery import Celery
from kombu import Exchange, Queue

app = Celery("ecommerce_etl")

topic_ex = Exchange("ecommerce_topic_exchange", type="topic", durable=True)
direct_ex = Exchange("ecommerce_direct_exchange", type="direct", durable=True)

app.conf.update(
    broker_url="amqp://guest:guest@localhost:5672//",
    result_backend="redis://localhost:6379/0",
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_create_missing_queues=True,
    task_queues=(
        Queue("q_sales", exchange=topic_ex, routing_key="extract.sales.#"),
        Queue("q_catalog", exchange=topic_ex, routing_key="extract.catalog.#"),
        Queue("q_reviews", exchange=topic_ex, routing_key="extract.reviews.#"),
        Queue("q_transform", exchange=direct_ex, routing_key="transform.process"),
        Queue("q_load", exchange=direct_ex, routing_key="load.rdbms"),
    ),
    task_routes={
        "tasks.extract_sales": {"exchange": "ecommerce_topic_exchange", "routing_key": "extract.sales.csv"},
        "tasks.extract_catalog": {"exchange": "ecommerce_topic_exchange", "routing_key": "extract.catalog.json"},
        "tasks.extract_reviews": {"exchange": "ecommerce_topic_exchange", "routing_key": "extract.reviews.text"},
        "tasks.transform_period_bundle": {"exchange": "ecommerce_direct_exchange", "routing_key": "transform.process"},
        "tasks.load_period_to_db": {"exchange": "ecommerce_direct_exchange", "routing_key": "load.rdbms"},
    },
)