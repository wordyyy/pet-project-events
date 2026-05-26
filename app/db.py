from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base

DB_URL = 'sqlite:///events.db'

engine = create_engine(DB_URL, echo=False)
Session = sessionmaker(bind=engine, expire_on_commit=False)
def init_db():
    '''Создаём таблицы, если их еще нет'''
    Base.metadata.create_all(engine)

if __name__ == '__main__':
    init_db()
