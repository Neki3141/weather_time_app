import time
from fastapi import FastAPI, Path, Query, Response
from app.schemas import DisplayPayload, Place
from typing import Annotated

app = FastAPI()

@app.get("/")
def read_root():
    return {"Hello": "world"}

@app.get("/health")
def read_health():
    return {"ok": True}

# TODO: GET /api/display, with response_model=DisplayPayload
#   - build 2 Place objects, copied from tools/fake_server.py build_payload():
#       AMSTERDAM  tz 3600   temp 7   hi 9 lo 3   hum 82 icon "04d" status "CLOUDY"
#       NEW YORK   tz -18000 temp -2  hi 1 lo -5  hum 60 icon "01d" status "SUNNY"
#   - return a DisplayPayload with v=1, layout=2, rotate=8, poll=15, places=[...]
#   - utc: the current time as an int   (hint: time.time() returns a float)

@app.get("/api/display", response_model=DisplayPayload)
def get_display():
    places = [
        Place(city="AMSTERDAM", tz=3600, temp=7, hi=9, lo=3, hum=82, icon="04d", status="CLOUDY"),
        Place(city="NEW YORK", tz=-18000, temp=-2, hi=1, lo=-5, hum=60, icon="01d", status="SUNNY"),
    ]
    payload = DisplayPayload(
        v=1,
        layout=2,
        rotate=8,
        poll=15,
        utc=int(time.time()),
        places=places
    )
    # content = payload.model_dump(mode="json") #turn the payload into a dict for JSON serialization
    return Response(content=payload.model_dump_json(), media_type="application/json")
    