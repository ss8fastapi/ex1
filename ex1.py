from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from enum import Enum
from typing import Optional

class StatusEnum(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

class ShiftEnum(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class CarrierCreate(BaseModel):
    code: str = Field(..., min_length=1)
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: StatusEnum

    @field_validator("code", "name")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be empty or blank")
        return v.strip()

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str = Field(..., min_length=1)
    total_weight: int = Field(..., gt=0)
    dispatch_date: str = Field(..., min_length=1)
    shift: ShiftEnum

    @field_validator("order_reference", "dispatch_date")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be empty or blank")
        return v.strip()

app = FastAPI(title="Logistics Management API")

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

@app.post("/carriers", status_code=201)
def create_carrier(carrier_data: CarrierCreate):
    if any(c["code"] == carrier_data.code for c in carriers):
        raise HTTPException(status_code=400, detail="Carrier code already exists")
    
    new_id = max(c["id"] for c in carriers) + 1 if carriers else 1
    
    new_carrier = {
        "id": new_id,
        "code": carrier_data.code,
        "name": carrier_data.name,
        "max_weight_capacity": carrier_data.max_weight_capacity,
        "status": carrier_data.status.value
    }
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[StatusEnum] = Query(None),
    min_weight: Optional[int] = Query(None)
):
    filtered = carriers
    if keyword:
        k_lower = keyword.lower()
        filtered = [
            c for c in filtered
            if k_lower in c["name"].lower() or k_lower in c["code"].lower()
        ]
    if status:
        filtered = [c for c in filtered if c["status"] == status.value]
    if min_weight is not None:
        filtered = [c for c in filtered if c["max_weight_capacity"] >= min_weight]
    return filtered

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier_data: CarrierCreate):
    target = None
    for c in carriers:
        if c["id"] == carrier_id:
            target = c
            break
    if not target:
        raise HTTPException(status_code=404, detail="Carrier not found")
    
    if any(c["code"] == carrier_data.code and c["id"] != carrier_id for c in carriers):
        raise HTTPException(status_code=400, detail="Carrier code already exists")
    
    target["code"] = carrier_data.code
    target["name"] = carrier_data.name
    target["max_weight_capacity"] = carrier_data.max_weight_capacity
    target["status"] = carrier_data.status.value
    return target

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for idx, c in enumerate(carriers):
        if c["id"] == carrier_id:
            deleted = carriers.pop(idx)
            return {"message": "Carrier deleted successfully", "carrier": deleted}
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.post("/shipments", status_code=201)
def create_shipment(shipment_data: ShipmentCreate):
    carrier = next((c for c in carriers if c["id"] == shipment_data.carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=400, detail="Carrier not found")
    
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier is not ACTIVE")
    
    if shipment_data.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Total weight exceeds carrier's max capacity")
    
    conflict = any(
        s["carrier_id"] == shipment_data.carrier_id and
        s["dispatch_date"] == shipment_data.dispatch_date and
        s["shift"] == shipment_data.shift.value
        for s in shipments
    )
    if conflict:
        raise HTTPException(status_code=400, detail="Carrier already scheduled for this date and shift")
    
    new_id = max(s["id"] for s in shipments) + 1 if shipments else 1
    
    new_shipment = {
        "id": new_id,
        "carrier_id": shipment_data.carrier_id,
        "order_reference": shipment_data.order_reference,
        "total_weight": shipment_data.total_weight,
        "dispatch_date": shipment_data.dispatch_date,
        "shift": shipment_data.shift.value
    }
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments")
def get_shipments():
    return shipments
