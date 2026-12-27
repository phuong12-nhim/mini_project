"""Test the mirror using a temporary MySQL table and isolated MongoDB collections."""
import os
from types import SimpleNamespace
from uuid import uuid4

from bson import Decimal128
from pymongo import MongoClient
from pymongo.errors import BulkWriteError
from sqlalchemy.schema import CreateTable

from database import engine
from models.product_model import Product
from scripts.sync_products import mirror


def main():
    prefix = "test_" + uuid4().hex
    with MongoClient(os.environ["MONGO_URL"]) as client, engine.connect() as conn:
        mongo = client.get_default_database()
        test = SimpleNamespace(products=mongo[prefix], sync_logs=mongo[prefix + "_logs"])
        try:
            ddl = CreateTable(Product.__table__, include_foreign_key_constraints=[])
            sql = str(ddl.compile(engine)).replace("CREATE TABLE", "CREATE TEMPORARY TABLE", 1)
            conn.exec_driver_sql(sql)
            conn.exec_driver_sql("""INSERT INTO products (id,sku,slug,name,price)
                                  VALUES (1,'a','a','Milk',32.50),(2,'b','b','Tea',15)""")
            def run():
                return mirror(conn, test, None)
            assert run()["written"] == 2
            run()
            assert test.products.count_documents({}) == 2
            conn.exec_driver_sql("UPDATE products SET price=42 WHERE id=1")
            conn.exec_driver_sql("DELETE FROM products WHERE id=2")
            assert run()["deleted"] == 1
            assert test.products.find_one({"_id": 1})["price"] == Decimal128("42.00")
            test.products.insert_one({"_id": 3, "source": "other"})
            conn.exec_driver_sql("INSERT INTO products (id,sku,slug,name,price) VALUES (3,'c','c','Juice',20)")
            try:
                run()
            except BulkWriteError:
                pass
            else:
                raise AssertionError("Expected a source conflict")
            assert test.sync_logs.count_documents({"status": "failed"}) == 1
            assert test.sync_logs.count_documents({"status": "success"}) == 3
            assert test.products.find_one({"_id": 3})["source"] == "other"
            print("PASS sync insert/update/delete, repeat run, source isolation and error log")
        finally:
            test.products.drop()
            test.sync_logs.drop()


if __name__ == "__main__":
    main()
