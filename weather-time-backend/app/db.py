from sqlmodel import SQLModel, create_engine
from app.config import settings
from app.models import DisplaySettings
from typing import Annotated
from fastapi import Depends
from sqlmodel import Session
import app.models  # noqa: F401  (we need to import it so SQLModel knows about the tables)
import pathlib


# TODO: create ONE engine from settings.database_url
#   hint: create_engine(url, connect_args={"check_same_thread": False})
#   (SQLite normally refuses to be used from more than one thread; FastAPI
#    may use several threads, so we switch that check off)
engine = create_engine(url=settings.database_url, connect_args={"check_same_thread": False})


def create_db_and_tables() -> None:
    # This pathlib will create the "data" folder if it doesn't exist, and then create the database tables.
    pathlib.Path("data").mkdir(exist_ok=True)
    SQLModel.metadata.create_all(engine)
    # This code ensures that there is always a row in the DisplaySettings table with id=1. If it doesn't exist, it creates one with default values.
    session = Session(engine)
    if session.get(DisplaySettings, 1) is None:
        session.add(DisplaySettings(id=1))
        session.commit()
    session.close()

def get_session():
    # This code helps FastAPI inject a database session into a route function. 
    # It creates a session, yields it to the route, and then closes it after the route is done.
    with Session(engine) as session:
        yield session
    

# short form for the type of a route parameter that is a database session type
SessionDep = Annotated[Session, Depends(get_session)]
