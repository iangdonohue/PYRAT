from pydantic import BaseModel

class Case(BaseModel):
    id: int
    name: str
    status: str

class Vessel(BaseModel):
    name: str
    imo: int
    mmsi: int