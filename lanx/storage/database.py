import os
from sqlalchemy import URL, Engine, create_engine


def create_db_engine() -> Engine:
    password = os.getenv('LANX_DB_PASSWORD')
    if not password:
        raise RuntimeError('Set LANX_DB_PASSWORD')
    url = URL.create('postgresql+psycopg', username='lanx', password=password, host='127.0.0.1', port=5432, database='lanx')
    return create_engine(url)
