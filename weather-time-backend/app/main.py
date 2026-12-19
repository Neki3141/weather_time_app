import time
from fastapi import FastAPI, Path, Query, Response, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import FileResponse
from app.schemas import DisplayPayload, Place, PlaceIn, SettingsUpdate, DeviceIn, DeviceOut, DeviceCreated 
from typing import Annotated
from sqlmodel import Session, select
from contextlib import asynccontextmanager
from app.db import create_db_and_tables, SessionDep
from app.models import DisplaySettings, Place as PlaceRow, Device
from app.weather import geocode, get_weather
from app.models import User
from app.security import DUMMY_HASH, get_current_user, verify_password, create_access_token, CurrentUser, generate_device_key, hash_device_key, CurrentDevice
from pathlib import Path as FilePath      # ⚠ you already import fastapi's Path — why does this need a new name?

STATIC_DIR = FilePath(__file__).parent / "static"

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield
    # nothing to clean up yet (shutdown)

app = FastAPI(lifespan=lifespan)

@app.get("/", include_in_schema=False)   # include_in_schema=False → it doesn't clutter /docs
def admin_page():
    # TODO: return a FileResponse for STATIC_DIR / "index.html"
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health")
def read_health():
    return {"ok": True}


def get_settings(session: Session) -> DisplaySettings:
    return session.get(DisplaySettings, 1)

@app.get("/api/settings")
def read_settings(session: SessionDep,
                  current_user: CurrentUser):
    # Spec §5: the settings row + the configured places, so the admin page needs one call
    rows = session.exec(select(PlaceRow).order_by(PlaceRow.position)).all()
    return {**get_settings(session=session).model_dump(), "places": rows}

@app.patch("/api/settings")
def update_settings(body: SettingsUpdate, 
                    session: SessionDep, 
                    current_user: CurrentUser):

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
    current_user: CurrentUser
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


@app.get("/api/places/search")
async def search_places(q: Annotated[str, Query(min_length=1)],
                        current_user: CurrentUser):
    return await geocode(q)


@app.delete("/api/places/{position}", status_code=204)
def delete_place(
    position: Annotated[int, Path(ge=0, le=1)],
    session: SessionDep,
    current_user: CurrentUser
):
    row = session.exec(select(PlaceRow).filter(PlaceRow.position == position)).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Place not found")
    count = len(session.exec(select(PlaceRow)).all())
    if count == 1:
        raise HTTPException(status_code=409, detail="Cannot delete the last place")
    session.delete(row)
    session.commit()


@app.get("/api/display", response_model=DisplayPayload)
async def get_display(session: SessionDep, current_device: CurrentDevice):          # <- now async: it awaits the network

    settings = get_settings(session=session)
    rows = session.exec(select(PlaceRow).order_by(PlaceRow.position)).all()
    if not rows:
        raise HTTPException(status_code=503, detail="no places configured")
    places = [Place(city=row.label, **(await get_weather(row.lat, row.lon))) for row in rows]
    payload = DisplayPayload(
        v=1,
        layout=settings.layout,
        rotate=settings.rotate,
        poll=settings.poll,
        utc=int(time.time()),
        places=places
    )
    return Response(content=payload.model_dump_json(), media_type="application/json")


@app.post("/api/auth/token")
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],   # reads username + password from the form
    session: SessionDep,
):
    user = session.exec(select(User).where(User.username == form.username)).first()
    if user is None:
        verify_password(form.password, DUMMY_HASH)  # dummy verify to make timing attacks harder
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"access_token": create_access_token(user.username), "token_type": "bearer"}

@app.get("/api/me")
def read_me(user: CurrentUser):
    # TODO: return only {"username": ..., "created_at": ...}
    #       NOT the whole user — why not? (look at the columns of User)
    return {"username": user.username, "created_at": user.created_at}  

@app.post("/api/devices", response_model=DeviceCreated, status_code=201)
def create_device(body: DeviceIn, session: SessionDep, current_user: CurrentUser):
    # TODO 1: key = generate_device_key()
    # TODO 2: row = Device(name=body.name, key_hash=hash_device_key(key))
    # TODO 3: add, commit, refresh
    # TODO 4: return DeviceCreated(**row.model_dump(), key=key)
    #         ← the ONLY place the plain key ever leaves the server
    
    # First get key and hash it 
    key = generate_device_key()
    row = Device(name=body.name, key_hash=hash_device_key(key))
    session.add(row)
    session.commit()
    session.refresh(row)
    return DeviceCreated(**row.model_dump(), key=key)
    ...


@app.get("/api/devices", response_model=list[DeviceOut])
def list_devices(session: SessionDep, current_user: CurrentUser):
    # TODO: return all Device rows
    #   (response_model drops key_hash for you — try removing it later and see!)
    return session.exec(select(Device)).all()
    ...


@app.delete("/api/devices/{device_id}", status_code=204)
def revoke_device(device_id: int, session: SessionDep, current_user: CurrentUser):
    # TODO 1: row = session.get(Device, device_id)
    # TODO 2: None → 404 "Device not found"
    # TODO 3: row.revoked = True, then add + commit   (soft delete, no session.delete!)
    row = session.get(Device, device_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    row.revoked = True
    session.add(row)
    session.commit()