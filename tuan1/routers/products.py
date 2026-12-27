import json
import logging
from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException, Response
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import engine, get_db, SessionLocal
from dependencies.auth_dependency import require_permission
from models.product_model import Product
from schemas.product_schema import ProductCreate, ProductRead, ProductUpdate
from utils.sessions import redis_client

router = APIRouter(prefix="/products", tags=["Products"])
KEY = f"products:{engine.url.database}:active:v1"
VERSION = KEY + ":version"
# A concurrent commit invalidates both an existing list and any in-flight read.
STORE_IF_CURRENT = """
if (redis.call('GET', KEYS[2]) or '0') == ARGV[1] then
    return redis.call('SET', KEYS[1], ARGV[2], 'EX', 30, 'NX')
end
return 0
"""
logger = logging.getLogger("uvicorn.error")


def read_list(use_cache=True):
    start = perf_counter()
    client = redis_client() if use_cache else None
    mode = "OFF"
    sql_ms = 0
    data = None
    if client:
        try:
            raw, version = client.mget(KEY, VERSION)
            if raw is not None:
                data = json.loads(raw)
            mode = "HIT" if data is not None else "MISS"
        except (RedisError, ValueError):
            logger.warning("Product cache unavailable")
    if data is None:
        before = perf_counter()
        # Authentication may have opened a MySQL snapshot before the cache lookup.
        with SessionLocal() as db:
            rows = db.scalars(select(Product).where(
                Product.status == "active"
            ).order_by(Product.id)).all()
        sql_ms = (perf_counter() - before) * 1000
        data = [ProductRead.model_validate(row).model_dump(mode="json") for row in rows]
        if mode == "MISS":
            try:
                client.eval(STORE_IF_CURRENT, 2, KEY, VERSION, version or "0", json.dumps(data))
            except RedisError:
                logger.warning("Product cache write failed")
    elapsed = (perf_counter() - start) * 1000
    logger.info("products mode=%s rows=%s sql_ms=%.3f duration_ms=%.3f",
                mode, len(data), sql_ms, elapsed)
    return data, mode


def commit_change(db):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if exc.orig.args[0] == 1452:
            raise HTTPException(422, "Unknown category") from exc
        raise HTTPException(409, "Duplicate SKU or slug") from exc
    client = redis_client()
    if client:
        try:
            with client.pipeline() as pipe:
                pipe.incr(VERSION).delete(KEY).execute()
        except RedisError:
            logger.warning("Product cache invalidation failed")


def find_product(db, product_id):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(404, "Product not found")
    return product


@router.get("", response_model=list[ProductRead],
            dependencies=[Depends(require_permission("product:read"))])
def list_products(response: Response):
    data, mode = read_list()
    response.headers["X-Cache"] = mode
    return data


@router.get("/{product_id}", response_model=ProductRead,
            dependencies=[Depends(require_permission("product:read"))])
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = find_product(db, product_id)
    if product.status != "active":
        raise HTTPException(404, "Product not found")
    return product


@router.post("", status_code=201, response_model=ProductRead,
             dependencies=[Depends(require_permission("product:create"))])
def create_product(data: ProductCreate, db: Session = Depends(get_db)):
    product = Product(**data.model_dump())
    db.add(product)
    commit_change(db)
    return product


@router.patch("/{product_id}", response_model=ProductRead,
              dependencies=[Depends(require_permission("product:update"))])
def update_product(product_id: int, data: ProductUpdate, db: Session = Depends(get_db)):
    product = find_product(db, product_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    commit_change(db)
    return product


@router.delete("/{product_id}", status_code=204,
               dependencies=[Depends(require_permission("product:delete"))])
def delete_product(product_id: int, db: Session = Depends(get_db)):
    db.delete(find_product(db, product_id))
    commit_change(db)
