"""Compare the same read path on isolated development data."""
import logging
import os
import sys
from statistics import median
from time import perf_counter
from uuid import uuid4

from sqlalchemy import delete, insert
from sqlalchemy.engine import make_url


def main():
    url = make_url(os.environ["DB_URL"]).set(database="auth_migration_test")
    os.environ["DB_URL"] = url.render_as_string(hide_password=False)
    from database import engine
    from models.product_model import Product
    from routers.products import KEY, read_list
    from utils.sessions import redis_client

    if engine.url.database != "auth_migration_test":
        raise RuntimeError("Expected the test database")
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    client = redis_client()
    client.ping()
    prefix = uuid4().hex
    items = [dict(sku=f"{prefix}-{i}", slug=f"{prefix}-{i}", name=f"Milk {i}",
                  price=32000, stock=50, status="active") for i in range(1000)]
    with engine.begin() as conn:
        conn.execute(insert(Product), items)
    try:
        expected, _ = read_list(False)
        print(f"rows={len(expected)}")
        results = {}
        for mode in ("OFF", "MISS", "HIT"):
            samples = []
            for i in range(105):
                if mode == "MISS":
                    client.delete(KEY)
                start = perf_counter()
                data, actual = read_list(mode != "OFF")
                elapsed = (perf_counter() - start) * 1000
                if data != expected or actual != mode:
                    raise RuntimeError(f"Unexpected {actual} or changed products during {mode}")
                if i >= 5:
                    samples.append(elapsed)
            results[mode] = median(samples)
            print(f"{mode} n=100 median_ms={results[mode]:.3f} p95_ms={sorted(samples)[94]:.3f}")
        print(f"median_reduction={(1 - results['HIT']/results['OFF'])*100:.2f}%")
    finally:
        with engine.begin() as conn:
            conn.execute(delete(Product).where(Product.sku.like(prefix + "-%")))
        client.delete(KEY)


if __name__ == "__main__":
    main()
