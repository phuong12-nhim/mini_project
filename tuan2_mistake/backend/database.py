import os

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from pymongo import MongoClient
from redis import Redis

#Sử dụng URL.create() thay vì tự nối chuỗi MySQL URL để tránh lỗi khi mật khẩu chứa ký tự đặc biệt.
mysql_url = URL.create(
    drivername="mysql+pymysql",
    username=os.environ["MYSQL_USER"],
    password=os.environ["MYSQL_PASSWORD"],
    host=os.getenv("MYSQL_HOST", "mysql"),
    port=3306,
    database=os.environ["MYSQL_DATABASE"]
)

mysql_engine = create_engine(
    mysql_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 3}
)

mongo_client = MongoClient(
    host=os.getenv("MONGO_HOST", "mongodb"),
    port=27017,
    username=os.environ["MONGO_INITDB_ROOT_USERNAME"],
    password=os.environ["MONGO_INITDB_ROOT_PASSWORD"],
    authSource="admin",
    serverSelectionTimeoutMS=3000
)

redis_client = Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=6379,
    password=os.environ["REDIS_PASSWORD"],
    decode_responses=True,
    socket_connect_timeout=3,
    socket_timeout=3
)

def check_mysql():
    with mysql_engine.connect() as connection:
        connection.execute(text("SELECT 1"))

def check_mongodb():
    mongo_client.admin.command("ping")

def check_redis():
    redis_client.ping()