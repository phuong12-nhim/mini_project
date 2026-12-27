"""One-shot MySQL mirror, or daily at 02:00 UTC+7 with --daily."""
import argparse
import logging
import os
import time
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from bson import Decimal128
from pymongo import MongoClient, ReplaceOne
from sqlalchemy import select

from database import engine
from models.product_model import Product

VN = timezone(timedelta(hours=7))
SOURCE = "mysql.products"


def sync(db, day=None):
    with engine.connect() as conn:
        lock = f"{engine.url.database}:products_sync"
        if not conn.exec_driver_sql("SELECT GET_LOCK(%s, 0)", (lock,)).scalar():
            logging.info("Sync already running")
            return
        try:
            if day and db.sync_logs.find_one({"day": day, "status": "success"}):
                return
            return mirror(conn, db, day)
        finally:
            conn.exec_driver_sql("SELECT RELEASE_LOCK(%s)", (lock,))


def mirror(conn, db, day):
    run = uuid4().hex
    start = time.monotonic()
    db.sync_logs.insert_one(dict(_id=run, run_id=run, started_at=datetime.now(UTC),
                                 status="running", day=day, source=SOURCE))
    result = dict(status="failed", rows=0, written=0, deleted=0)
    try:
        # One consistent SELECT. Only remove obsolete copies after every batch succeeds.
        rows = conn.execute(select(Product.__table__))
        for batch in rows.mappings().partitions(500):
            writes = []
            for row in batch:
                doc = {k: Decimal128(v) if isinstance(v, Decimal) else v
                       for k, v in row.items()}
                doc.update(_id=row["id"], source=SOURCE, run_id=run)
                writes.append(ReplaceOne({"_id": row["id"], "source": SOURCE}, doc, upsert=True))
            result["rows"] += len(batch)
            db.products.bulk_write(writes)
            result["written"] += len(batch)
        result["deleted"] = db.products.delete_many({
            "source": SOURCE, "run_id": {"$ne": run}
        }).deleted_count
        result["status"] = "success"
    except Exception as exc:
        result["error"] = type(exc).__name__
        raise
    finally:
        result.update(finished_at=datetime.now(UTC),
                      duration_ms=round((time.monotonic() - start) * 1000, 2))
        db.sync_logs.update_one({"_id": run}, {"$set": result})
        logging.info("run=%s %s", run, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--daily", action="store_true")
    daily = parser.parse_args().daily
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    with MongoClient(os.environ["MONGO_URL"], serverSelectionTimeoutMS=5000) as client:
        db = client.get_default_database()
        if not daily:
            sync(db)
            return
        logging.info("Daily product sync 02:00 UTC+7")
        while True:
            now = datetime.now(VN)
            try:
                if now.hour >= 2:
                    day = now.date().isoformat()
                    if not db.sync_logs.find_one({"day": day, "status": "success"}):
                        sync(db, day)
            except Exception as exc:
                logging.error("Sync failed (%s), retry in 5 minutes", type(exc).__name__)
                time.sleep(300)
                continue
            time.sleep(60)


if __name__ == "__main__":
    main()
