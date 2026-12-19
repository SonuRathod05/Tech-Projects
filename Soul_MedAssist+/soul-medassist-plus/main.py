import json
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from agent import run_triage_agent

app = FastAPI(title="Soul MedAssist+ API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
ROSTER_PATH = BASE_DIR / "roster.json"
LOGS_PATH = BASE_DIR / "triage_logs.json"
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)


class TriageRequest(BaseModel):
    narrative: str
    language: str = "en-IN"
    image_b64: Optional[str] = None
    image_mime: Optional[str] = None


class StatusUpdateRequest(BaseModel):
    status: Literal["Available", "In Surgery", "In Another Ward"]


class StaffCreateRequest(BaseModel):
    name: str
    role: Literal["Doctor", "Specialist", "Hospital Worker"] = "Doctor"
    specialty: str
    sub_specialty: str = ""
    conditions_handled: list[str] = []
    experience_years: int = 0
    shift: str = "Day Rotation"
    status: Literal["Available", "In Surgery", "In Another Ward"] = "Available"
    current_location: str
    extension: str


class LogCreateRequest(BaseModel):
    urgency_tier: str
    doctor_name: str
    doctor_specialty: str
    extension: str
    location: str
    sbar_handoff: str
    narrative: str


@app.get("/")
def serve_frontend():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/roster")
def get_roster():
    if not ROSTER_PATH.exists():
        raise HTTPException(status_code=404, detail="roster.json not found")
    with open(ROSTER_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@app.patch("/api/roster/{doctor_id}")
def update_doctor_status(doctor_id: str, payload: StatusUpdateRequest):
    with open(ROSTER_PATH, "r", encoding="utf-8") as f:
        doctors = json.load(f)

    updated = False
    for doc in doctors:
        if doc["doctor_id"] == doctor_id:
            doc["status"] = payload.status
            updated = True
            break

    if not updated:
        raise HTTPException(status_code=404, detail="Doctor ID not found")

    with open(ROSTER_PATH, "w", encoding="utf-8") as f:
        json.dump(doctors, f, indent=2)

    return {"message": f"Updated {doctor_id} to {payload.status}", "doctors": doctors}


@app.post("/api/roster", status_code=201)
def add_staff_member(payload: StaffCreateRequest):
    if not ROSTER_PATH.exists():
        doctors = []
    else:
        with open(ROSTER_PATH, "r", encoding="utf-8") as f:
            doctors = json.load(f)

    prefix = "STF" if payload.role == "Hospital Worker" else "DOC"
    existing_nums = [
        int(d["doctor_id"].split("-")[1])
        for d in doctors
        if "-" in d.get("doctor_id", "") and d["doctor_id"].split("-")[1].isdigit()
    ]
    next_num = max(existing_nums, default=100) + 1
    new_id = f"{prefix}-{next_num}"

    new_entry = {
        "doctor_id": new_id,
        "name": payload.name.strip(),
        "role": payload.role,
        "specialty": payload.specialty.strip(),
        "sub_specialty": payload.sub_specialty.strip() or payload.specialty.strip(),
        "conditions_handled": [c.strip() for c in payload.conditions_handled if c.strip()],
        "experience_years": payload.experience_years,
        "shift": payload.shift.strip(),
        "status": payload.status,
        "current_location": payload.current_location.strip(),
        "extension": payload.extension.strip(),
    }

    doctors.append(new_entry)
    with open(ROSTER_PATH, "w", encoding="utf-8") as f:
        json.dump(doctors, f, indent=2)

    return {"message": f"Added {new_entry['name']} ({new_id})", "member": new_entry, "doctors": doctors}


@app.delete("/api/roster/{doctor_id}")
def delete_staff_member(doctor_id: str):
    if not ROSTER_PATH.exists():
        raise HTTPException(status_code=404, detail="roster.json not found")

    with open(ROSTER_PATH, "r", encoding="utf-8") as f:
        doctors = json.load(f)

    filtered = [d for d in doctors if d["doctor_id"] != doctor_id]
    if len(filtered) == len(doctors):
        raise HTTPException(status_code=404, detail="ID not found")

    with open(ROSTER_PATH, "w", encoding="utf-8") as f:
        json.dump(filtered, f, indent=2)

    return {"message": f"Removed {doctor_id}", "doctors": filtered}


@app.get("/api/logs")
def get_logs():
    if not LOGS_PATH.exists():
        return []
    with open(LOGS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/logs", status_code=201)
def create_log(payload: LogCreateRequest):
    logs = []
    if LOGS_PATH.exists():
        with open(LOGS_PATH, "r", encoding="utf-8") as f:
            logs = json.load(f)

    entry = {
        "id": f"LOG-{len(logs) + 1:03d}",
        "timestamp": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "urgency_tier": payload.urgency_tier,
        "doctor_name": payload.doctor_name,
        "doctor_specialty": payload.doctor_specialty,
        "extension": payload.extension,
        "location": payload.location,
        "sbar_handoff": payload.sbar_handoff,
        "narrative": payload.narrative,
    }
    logs.insert(0, entry)
    with open(LOGS_PATH, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2)

    return {"message": "Handoff logged", "log": entry, "logs": logs}


@app.post("/api/triage")
def triage_patient(payload: TriageRequest):
    narrative_clean = payload.narrative.strip()
    if not narrative_clean and not payload.image_b64:
        raise HTTPException(status_code=400, detail="Patient description or image is required")
    try:
        lang_label = {"en-IN": "English", "hi-IN": "Hindi", "mr-IN": "Marathi"}.get(payload.language, "English")
        if not narrative_clean and payload.image_b64:
            narrative_clean = (
                "[Medical Image Scan uploaded (prescription, laboratory report, vital monitor, or physical injury). "
                "Carefully inspect the image, perform OCR on any handwritten or printed text/prescriptions, "
                "detect abnormal vitals/medications or clinical trauma signs, and generate a complete emergency triage and doctor assignment.]"
            )

        enriched = (
            f"[Input Language: {lang_label}. Translate/understand if non-English, "
            f"and always output the clinical red flags, first steps, and SBAR handoff in English.]\n"
            f"{narrative_clean}"
        )
        decision = run_triage_agent(
            enriched,
            image_b64=payload.image_b64,
            image_mime=payload.image_mime,
        )
        return decision.model_dump()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


app.mount("/static", StaticFiles(directory="static"), name="static")


if __name__ == "__main__":
    import os
    import uvicorn

    port = int(os.environ.get("PORT", 8080))
    uvicorn.run("main:app", host="0.0.0.0", port=port)
