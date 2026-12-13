import time
from fastapi import FastAPI, Path, Query, Response, HTTPException
from app.schemas import DisplayPayload, Place, PlaceIn, SettingsUpdate
from typing import Annotated
from sqlmodel import Session, select
from contextlib import asynccontextmanager
from app.db import create_db_and_tables, SessionDep
from app.models import DisplaySettings, Place as PlaceRow

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield
    # nothing to clean up yet (shutdown)

app = FastAPI(lifespan=lifespan)

@app.get("/")
def read_root():
    return {"Hello": "world"}

@app.get("/health")
def read_health():
    return {"ok": True}


def get_settings(session: Session) -> DisplaySettings:
    return session.get(DisplaySettings, 1)

@app.get("/api/settings")
def read_settings(session: SessionDep):
    # TODO: return the settings row (FastAPI turns a SQLModel object into JSON for you)
    return get_settings(session=session)

@app.patch("/api/settings")
def update_settings(body: SettingsUpdate, session: SessionDep):
    # TODO 1: get the row  (your get_settings helper)
    # TODO 2: data = body.model_dump(exclude_unset=True)   → only fields the client sent
    # TODO 3: row.sqlmodel_update(data)                    → copy them onto the row
    # TODO 4: session.add(row), session.commit(), session.refresh(row)
    # TODO 5: return row 

    row = get_settings(session=session)
    # Model dump to transform the Pydantic model into a dictionary, excluding unset fields and None values
    data = body.model_dump(exclude_unset=True, exclude_none=True)
    row.sqlmodel_update(data)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row

# This position parameter is an int, and FastAPI will validate that it's between 0 and 1 (inclusive) before calling this function.
@app.put("/api/places/{position}")
def put_place(
    position: Annotated[int, Path(ge=0, le=1)],
    body: PlaceIn,
    session: SessionDep,
):
    # TODO 1: find the row with this position (select ... where ... .first())
    # TODO 2: data = body.model_dump()
    #         then make data["label"] uppercase      (spec: "stored uppercase")
    # TODO 3: if row is None → row = PlaceRow(position=position, **data)
    #         else           → row.sqlmodel_update(data)
    #         (** = "unpack the dict into keyword arguments": label=..., query=..., ...)
    # TODO 4: add, commit, refresh, return row
    row = session.exec(select(PlaceRow).filter(PlaceRow.position == position)).first()
    data = body.model_dump()
    data["label"] = data["label"].upper()
    if row is None:
        row = PlaceRow(position=position, **data)
    else:
        row.sqlmodel_update(data)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@app.delete("/api/places/{position}", status_code=204)
def delete_place(
    position: Annotated[int, Path(ge=0, le=1)],
    session: SessionDep,
):
    # TODO 1: find the row with this position (same query as in put_place)
    # TODO 2: if it's None → raise HTTPException 404
    # TODO 3: count all places
    #         hint: len(session.exec(select(PlaceRow)).all())
    #         (fine here: there are at most 2 rows)
    # TODO 4: if the count is 1 → raise HTTPException 409
    # TODO 5: session.delete(row), session.commit()
    # TODO 6: return nothing   (204 = no body)

    row = session.exec(select(PlaceRow).filter(PlaceRow.position == position)).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Place not found")
    count = len(session.exec(select(PlaceRow)).all())
    if count == 1:
        raise HTTPException(status_code=409, detail="Cannot delete the last place")
    session.delete(row)
    session.commit()



def fake_weather() -> dict:
    """Placeholder until Lesson 3. Same numbers as the fake server's city 1."""
    # TODO: return a dict with tz, temp, hi, lo, hum, icon, status
    #       (copy AMSTERDAM's values from the old code: 3600, 7, 9, 3, 82, "04d", "CLOUDY")
    return {
        "tz": 3600,
        "temp": 7,
        "hi": 9,
        "lo": 3,
        "hum": 82,
        "icon": "04d",
        "status": "CLOUDY"
    }
    ...


@app.get("/api/display", response_model=DisplayPayload)
def get_display(session: SessionDep):
    # TODO 1: settings = get_settings(session)            (you already have it)
    # TODO 2: rows = all places, ordered by position
    #         hint: session.exec(select(PlaceRow).order_by(PlaceRow.position)).all()
    # TODO 3: if there are no rows → raise HTTPException 503, detail "no places configured"
    # TODO 4: places = one schemas.Place per row:
    #         Place(city=row.label, **fake_weather())
    #         (a list comprehension is nice here:  [ ... for row in rows ])
    # TODO 5: build the DisplayPayload like before, but with
    #         layout/rotate/poll from settings, and your new places list
    # TODO 6: return it the same way as before (compact JSON Response), don't change this part
    settings = get_settings(session=session)
    rows = session.exec(select(PlaceRow).order_by(PlaceRow.position)).all()
    if not rows:
        raise HTTPException(status_code=503, detail="no places configured")
    places = [Place(city=row.label, **fake_weather()) for row in rows]
    payload = DisplayPayload(
        v=1,
        layout=settings.layout,
        rotate=settings.rotate,
        poll=settings.poll,
        utc=int(time.time()),
        places=places
    )
    return Response(content=payload.model_dump_json(), media_type="application/json")



# # TODO: GET /api/display, with response_model=DisplayPayload
# #   - build 2 Place objects, copied from tools/fake_server.py build_payload():
# #       AMSTERDAM  tz 3600   temp 7   hi 9 lo 3   hum 82 icon "04d" status "CLOUDY"
# #       NEW YORK   tz -18000 temp -2  hi 1 lo -5  hum 60 icon "01d" status "SUNNY"
# #   - return a DisplayPayload with v=1, layout=2, rotate=8, poll=15, places=[...]
# #   - utc: the current time as an int   (hint: time.time() returns a float)
# @app.get("/api/display", response_model=DisplayPayload)
# def get_display():
#     places = [
#         Place(city="AMSTERDAM", tz=3600, temp=7, hi=9, lo=3, hum=82, icon="04d", status="CLOUDY"),
#         Place(city="NEW YORK", tz=-18000, temp=-2, hi=1, lo=-5, hum=60, icon="01d", status="SUNNY"),
#     ]
#     payload = DisplayPayload(
#         v=1,
#         layout=2,
#         rotate=8,
#         poll=15,
#         utc=int(time.time()),
#         places=places
#     )
#     # content = payload.model_dump(mode="json") #turn the payload into a dict for JSON serialization
#     return Response(content=payload.model_dump_json(), media_type="application/json")