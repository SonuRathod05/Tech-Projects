import base64
import json
import os
import time
from typing import Literal, Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()


def get_hospital_doctors() -> list[dict]:
    """Fetches the real-time list of all hospital doctors, specialties, locations, and live duty statuses."""
    with open("roster.json", "r", encoding="utf-8") as f:
        return json.load(f)


class AssignedDoctor(BaseModel):
    doctor_id: str
    name: str
    specialty: str
    status: str
    current_location: str
    extension: str
    assignment_reason: str = Field(
        description="Why this specific doctor is the best available clinical match right now."
    )


class TriageDecision(BaseModel):
    urgency_tier: Literal[
        "CRITICAL (Immediate)",
        "EMERGENT (<15 mins)",
        "URGENT (<30 mins)",
        "STANDARD (OPD)",
    ]
    clinical_red_flags: list[str] = Field(
        description="Critical hidden risks identified from the patient's narrative."
    )
    immediate_first_steps: list[str] = Field(
        description="Step-by-step stabilization actions the nurse/staff should perform right now before the doctor arrives."
    )
    do_not_do: list[str] = Field(
        description="Crucial contraindications or actions staff must avoid."
    )
    primary_assigned_doctor: AssignedDoctor
    backup_doctor: Optional[AssignedDoctor] = Field(
        description="Next-best specialist on duty if the primary doctor gets delayed."
    )
    sbar_handoff: str = Field(
        description="Concise Situation-Background-Assessment-Recommendation summary for the assigned doctor."
    )


SYSTEM_INSTRUCTION = """
You are Soul MedAssist+, an autonomous clinical triage and doctor-assignment copilot for hospital staff.
Rules:
1. Inspect the provided live hospital roster and every doctor's real-time status carefully.
2. Identify hidden clinical red flags (e.g., post-trauma vomiting and dizziness signal possible concussion/intracranial injury, outranking minor abrasions; insect bite with fever/neck soreness signals possible envenomation or systemic infection).
3. Independently assign the SINGLE best available doctor (`status == "Available"`). Do NOT assign a doctor whose status is "In Surgery" or "In Another Ward" as primary if a qualified "Available" specialist can stabilize/manage the patient immediately; list an unavailable specialist only as backup if clinically relevant.
4. Provide actionable, safe bedside stabilization first steps for hospital staff and explicit "Do Not Do" contraindications.
5. Generate a crisp SBAR clinical handoff note.
"""


def run_triage_agent(
    narrative: str, image_b64: str | None = None, image_mime: str | None = None
):
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key, http_options={"timeout": 30000})

    # Fetch live hospital roster dynamically on every request
    live_roster = get_hospital_doctors()

    prompt = (
        f"LIVE HOSPITAL ROSTER (JSON):\n{json.dumps(live_roster, indent=2)}\n\n"
        f"HOSPITAL STAFF INTAKE REPORT:\n{narrative}"
    )

    contents = [prompt]
    if image_b64 and image_mime:
        img_bytes = base64.b64decode(image_b64)
        contents.append(types.Part.from_bytes(data=img_bytes, mime_type=image_mime))

    response = None
    last_err = None

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=TriageDecision,
                ),
            )
            break
        except Exception as e:
            last_err = e
            if "503" in str(e) or "UNAVAILABLE" in str(e):
                time.sleep(2 * (attempt + 1))
                continue
            raise

    if response is None:
        raise last_err

    raw = response.text.strip()
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()
    return TriageDecision.model_validate_json(raw)