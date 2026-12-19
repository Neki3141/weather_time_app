"""The FastAPI app: startup, and every HTTP route of the display server (spec §5).

Routes, by group:

* ``/`` (admin web page), ``/health``
* ``/api/display`` — contract v1 for the Arduino (device key or admin JWT)
* ``/api/auth/token``, ``/api/me`` — admin login
* ``/api/settings``, ``/api/places/...`` — what the display shows (admin JWT)
* ``/api/devices`` — device keys (admin JWT)

Run: ``uv run fastapi dev app/main.py --port 8080``; interactive docs at ``/docs``.
"""
import asyncio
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
from pathlib import Path as FilePath      # renamed: fastapi's Path (path-parameter rules) is imported above

# Folder of the admin page, found next to this file (not relative to the working directory).
STATIC_DIR = FilePath(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run code at server start (before ``yield``) and at shutdown (after it).

    Args:
        app: The FastAPI app being started.

    Yields:
        Nothing; the server handles requests while this is suspended at ``yield``.

    Note:
        Startup creates the data folder, missing tables and the settings row. Nothing
        is cleaned up at shutdown yet.
    """
    create_db_and_tables()
    yield
    # nothing to clean up yet (shutdown)


app = FastAPI(lifespan=lifespan)


@app.get("/", include_in_schema=False)   # include_in_schema=False → it doesn't clutter /docs
def admin_page():
    """Serve the admin web page (app/static/index.html).

    Returns:
        The HTML file. The page itself then calls the /api routes with fetch().
    """
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def read_health():
    """Report that the server is running. No login needed.

    Returns:
        ``{"ok": true}``.
    """
    return {"ok": True}


def get_settings(session: Session) -> DisplaySettings:
    """Return the single DisplaySettings row (id=1).

    Args:
        session: Database session to read with.

    Returns:
        The settings row. It exists because ``create_db_and_tables`` creates it at
        startup (the type hint doesn't show it, but ``session.get`` would return None
        if the row were missing).
    """
    return session.get(DisplaySettings, 1)


@app.get("/api/settings")
def read_settings(session: SessionDep,
                  current_user: CurrentUser):
    """Get the display settings and the configured places. Requires an admin JWT.

    Returns:
        ``id``, ``layout``, ``rotate``, ``poll``, and ``places``: the Place rows sorted
        by ``position`` (each with ``id``, ``position``, ``label``, ``query``, ``lat``,
        ``lon``, ``country``). Spec §5; one call gives the admin page everything.

    Raises:
        HTTPException: 401 without a valid admin token.
    """
    # Spec §5: the settings row + the configured places, so the admin page needs one call
    rows = session.exec(select(PlaceRow).order_by(PlaceRow.position)).all()
    return {**get_settings(session=session).model_dump(), "places": rows}


@app.patch("/api/settings")
def update_settings(body: SettingsUpdate,
                    session: SessionDep,
                    current_user: CurrentUser):
    """Change some display settings (partial update). Requires an admin JWT.

    Args:
        body: Any of ``layout`` (1|2), ``rotate`` (2..60 s), ``poll`` (5..300 s).
            Fields left out or null keep their current value.

    Returns:
        The full settings row after the change (``id``, ``layout``, ``rotate``, ``poll``).

    Raises:
        HTTPException: 401 without a valid admin token; 422 if a value is out of range
            or the wrong type (e.g. ``"2"`` instead of ``2``).
    """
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
    """Set the city in one slot, replacing what was there. Requires an admin JWT.

    Args:
        position: Slot 0 or 1 (anything else: 422).
        body: ``label`` (1..16 chars, stored uppercase), ``query``, ``lat``, ``lon``,
            ``country`` — usually one result of GET /api/places/search.

    Returns:
        The saved Place row: ``id``, ``position``, ``label``, ``query``, ``lat``,
        ``lon``, ``country``. Putting the same slot twice keeps the same ``id``
        (upsert: update if it exists, insert if not).

    Raises:
        HTTPException: 401 without a valid admin token; 422 if position or body is invalid.
    """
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
    """Look up a city name with OpenWeatherMap geocoding. Requires an admin JWT.

    Args:
        q: City name as typed, e.g. "ho chi minh"; at least 1 character.

    Returns:
        Up to 5 candidates, each ``{"name", "country", "lat", "lon"}``. An empty list
        if nothing matched.

    Raises:
        HTTPException: 401 without a valid admin token; 422 if ``q`` is empty;
            502 if OpenWeatherMap fails or can't be reached.
    """
    return await geocode(q)


@app.delete("/api/places/{position}", status_code=204)
def delete_place(
    position: Annotated[int, Path(ge=0, le=1)],
    session: SessionDep,
    current_user: CurrentUser
):
    """Remove the city in one slot. Requires an admin JWT.

    Args:
        position: Slot to clear, 0 or 1.

    Returns:
        Nothing (204 No Content).

    Raises:
        HTTPException: 401 without a valid admin token; 404 if the slot is empty;
            409 if it is the last place (the display always needs at least one).
    """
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
    """Everything the Arduino draws: contract v1 (spec §2). Needs ``X-Device-Key`` or an admin JWT.

    Returns:
        Compact JSON: ``v`` (1), ``layout``, ``rotate``, ``poll``, ``utc`` (server time,
        Unix seconds), and ``places`` (1–2, in slot order) with ``city``, ``tz``,
        ``temp``, ``hi``, ``lo``, ``hum``, ``icon``, ``status``.

    Raises:
        HTTPException: 401 if the device key is missing, unknown or revoked (unless
            migration mode is on); 503 if no places are configured, or if one place
            has no weather at all (OpenWeatherMap down and nothing cached).

    \f
    Async because it awaits the network (OpenWeatherMap). Places are fetched at the
    same time (``asyncio.gather``), each through the weather cache, so the total wait is
    one ``OWM_TIMEOUT_SECONDS``, not one per place. The response is serialised by hand with
    ``model_dump_json`` for compact JSON; changing its fields breaks the firmware.
    """
    settings = get_settings(session=session)
    rows = session.exec(select(PlaceRow).order_by(PlaceRow.position)).all()
    if not rows:
        raise HTTPException(status_code=503, detail="no places configured")
    # Fetch all places at the same time: the waits overlap instead of adding up, so even
    # with OWM hanging the reply fits the Arduino's 3 s. gather keeps the order of `rows`.
    weathers = await asyncio.gather(*(get_weather(row.lat, row.lon) for row in rows))
    places = [Place(city=row.label, **weather) for row, weather in zip(rows, weathers)]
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
    """Log in with username + password (OAuth2 password flow) and get a JWT.

    Args:
        form: Form body (``application/x-www-form-urlencoded``, not JSON) with
            ``username`` and ``password``. The "Authorize" button in /docs sends this.

    Returns:
        ``{"access_token": "eyJ...", "token_type": "bearer"}``. Send it back as
        ``Authorization: Bearer <access_token>``; it expires after JWT_EXPIRE_MINUTES.

    Raises:
        HTTPException: 401 "Incorrect username or password" for an unknown user or a
            wrong password (same message for both); 422 if a form field is missing.

    \f
    For an unknown username the password is still checked against DUMMY_HASH, so both
    failures take the same time and the response time doesn't reveal which usernames
    exist (timing attack).
    """
    # One error for both failures, so the reply never reveals whether the username exists.
    bad_login = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username or password",
        headers={"WWW-Authenticate": "Bearer"},
    )
    user = session.exec(select(User).where(User.username == form.username)).first()
    if user is None:
        verify_password(form.password, DUMMY_HASH)  # dummy verify to make timing attacks harder
        raise bad_login
    if not verify_password(form.password, user.password_hash):
        raise bad_login
    return {"access_token": create_access_token(user.username), "token_type": "bearer"}


@app.get("/api/me")
def read_me(user: CurrentUser):
    """Show who the token belongs to. Requires an admin JWT.

    Returns:
        ``{"username", "created_at"}`` only — never the whole User row, which would
        include the password hash.

    Raises:
        HTTPException: 401 without a valid admin token.
    """
    return {"username": user.username, "created_at": user.created_at}


@app.post("/api/devices", response_model=DeviceCreated, status_code=201)
def create_device(body: DeviceIn, session: SessionDep, current_user: CurrentUser):
    """Create a device and its key. Requires an admin JWT.

    Args:
        body: ``name`` for the device, 1..32 chars, e.g. "desk-clock".

    Returns:
        201 with ``id``, ``name``, ``created_at``, ``last_seen_at`` (null), ``revoked``
        (false) and ``key``. Copy the key into the firmware now: it is shown only this
        once, and the server stores only its SHA-256 hash.

    Raises:
        HTTPException: 401 without a valid admin token; 422 if the name is invalid.
    """
    # First get key and hash it
    key = generate_device_key()
    row = Device(name=body.name, key_hash=hash_device_key(key))
    session.add(row)
    session.commit()
    session.refresh(row)
    return DeviceCreated(**row.model_dump(), key=key)


@app.get("/api/devices", response_model=list[DeviceOut])
def list_devices(session: SessionDep, current_user: CurrentUser):
    """List all devices, revoked ones included. Requires an admin JWT.

    Returns:
        A list of ``{id, name, created_at, last_seen_at, revoked}``. Keys and key
        hashes are never included (``response_model=DeviceOut`` drops ``key_hash``).

    Raises:
        HTTPException: 401 without a valid admin token.
    """
    return session.exec(select(Device)).all()


@app.delete("/api/devices/{device_id}", status_code=204)
def revoke_device(device_id: int, session: SessionDep, current_user: CurrentUser):
    """Revoke a device: its key stops working. Requires an admin JWT.

    Args:
        device_id: The device's ``id`` from GET /api/devices.

    Returns:
        Nothing (204 No Content).

    Raises:
        HTTPException: 401 without a valid admin token; 404 if no device has this id.

    \f
    Soft delete: the row stays with ``revoked=True`` (so it still shows in the list);
    it is not removed with ``session.delete``. Revoking twice is allowed (204 again).
    """
    row = session.get(Device, device_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    row.revoked = True
    session.add(row)
    session.commit()
