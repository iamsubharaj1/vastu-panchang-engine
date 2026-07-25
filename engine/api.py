"""
HTTP boundary for the panchang engine.

main app --HTTP--> this service. That network boundary keeps the AGPL
obligation contained to THIS repo and off the main app.
"""

from fastapi import FastAPI, Query
from engine.panchang import compute

app = FastAPI(title="vastu-panchang-engine", version="0.2.0")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/panchang")
def panchang(
    year: int = Query(...),
    month: int = Query(...),
    day: int = Query(...),
    lat: float = Query(...),
    lon: float = Query(...),
    tz: float = Query(5.5),
    elev: float = Query(0.0),
    reckoning: str = Query("drik", pattern="^(drik|surya_siddhanta|vakya)$"),
):
    return compute(year, month, day, lat, lon, tz, elev, reckoning=reckoning)
