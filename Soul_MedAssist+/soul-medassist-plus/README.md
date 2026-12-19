# Soul MedAssist+ 🩺⚡
### Autonomous Emergency Room Triage, Clinical Intelligence & Specialist Routing Copilot

[![Gemini API](https://img.shields.io/badge/Google%20GenAI-Gemini%20Flash-4285F4?style=flat&logo=google)](https://ai.google.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat&logo=python)](https://python.org)
[![Google Cloud Run](https://img.shields.io/badge/Deploy-Cloud%20Run-4285F4?style=flat&logo=google-cloud)](https://cloud.google.com/run)
[![Multilingual](https://img.shields.io/badge/Languages-EN%20%7C%20%E0%A4%B9%E0%A4%BF%E0%A4%82%E0%A4%A6%E0%A4%80%20%7C%20%E0%A4%AE%E0%A4%B0%E0%A4%BE%E0%A4%A0%E0%A5%80-teal)]()

---

## 🚨 The Problem: Emergency Department Triage Under Pressure

Emergency Rooms (ERs) operate in high-stress, time-critical environments where minutes dictate patient outcomes:
1. **The "Golden Hour" Delay:** Triage nurses must simultaneously assess incoming vitals, estimate urgency, and mentally cross-reference which on-duty specialists are currently reachable.
2. **Hidden Red Flags vs. Superficial Symptoms:** Subtle, life-threatening symptoms (e.g., delayed vomiting after a minor bike crash signaling intracranial pressure, or sudden neck soreness following an insect bite) are frequently overshadowed by visible abrasions or loud complaints.
3. **Multilingual Intake Friction:** In high-volume hospitals across India and multilingual regions, distressed patients or attendants often report symptoms in Hindi, Marathi, or vernacular dialects, leading to translation bottlenecks and lost clinical nuances.
4. **Specialist Availability Blindspots:** ER staff waste critical time dialing extensions of doctors who are currently scrubbed into surgery or detained in another ward.
5. **Verbal Handoff Errors:** Unstandardized verbal handoffs during emergency paging lead to omitted history and delayed bedside interventions.

---

## 💡 The Solution: Soul MedAssist+

**Soul MedAssist+** is an autonomous clinical triage copilot designed for hospital ER staff. Powered by the **Gemini API** and **FastAPI**, it turns unstructured patient intakes (voice, text, or multimodal scans) into instant, structured clinical assessments, matches the best available on-duty doctor from a live hospital roster, and delivers actionable bedside protocols before the specialist arrives.

```
       PATIENT INTAKE                         CLINICAL REASONING                        DISPATCH & AUDIT
 ┌─────────────────────────┐               ┌─────────────────────────┐               ┌───────────────────────┐
 │ 🎙️ Voice (EN / HI / MR) │               │   Gemini Vision & LLM   │               │ 🚨 Urgency Tier       │
 │ 📝 Clinical Narrative   │ ────────────► │ ─────────────────────── │ ────────────► │ 🚩 Hidden Red Flags   │
 │ 📷 Scan: Prescriptions, │               │ • Multimodal Reasoning  │               │ 🩹 Bedside First Steps│
 │    Vitals, or Injuries  │               │ • Live Roster Matching  │               │ 🚫 Contraindications  │
 └─────────────────────────┘               │ • Strict JSON Schema    │               │ 👨‍⚕️ Available Specialist│
                                           └─────────────────────────┘               │ 📋 SBAR Handoff Brief │
                                                        ▲                            │ 🕒 Handoff Audit Log  │
                                                        │                            └───────────────────────┘
                                           ┌─────────────────────────┐
                                           │  Live Hospital Roster   │
                                           │  (Availability Status)  │
                                           └─────────────────────────┘
```

---

## ✨ Key Capabilities

### 1. 🎙️ Multilingual Voice Intake (Hindi, Marathi, English)
* Integrated with browser **Web Speech API** for rapid bedside dictation in **Hindi (`hi-IN`)**, **Marathi (`mr-IN`)**, and **English (`en-IN`)**.
* Gemini processes regional terminology, extracts clinical context, and translates output into standardized emergency English for physician handoff.

### 2. 📷 Multimodal Prescription & Vitals Scanner
* Instant camera/file intake for **handwritten prescriptions**, **BP/vital monitor screens**, and **injury photos**.
* Base64-encoded images are analyzed alongside narrative text via Gemini's multimodal vision capabilities to detect clinical anomalies (e.g., severe hypotension, polypharmacy interactions, trauma severity).

### 3. 🩺 Real-Time Live Doctor Roster & Dynamic Specialist Routing
* Dynamically monitors hospital staff availability across departments (Cardiology, Neurology, Orthopedics, Trauma Surgery, OB/GYN, Pediatrics, etc.).
* **Status-Aware Assignment:** Automatically avoids doctors marked as `"In Surgery"` or `"In Another Ward"`, intelligently assigning the best `"Available"` specialist while designating secondary backup specialists.
* Staff statuses can be updated in real time via interactive dropdowns, and new hospital workers can be added on the fly.

### 4. ⚠️ Hidden Clinical Red Flags & Contraindications ("Do Not Do")
* Highlights critical physiological risks that may not be immediately obvious to junior triage staff.
* Provides **Immediate Bedside First Steps** (stabilization actions before the physician arrives) and crucial **Do Not Do** warnings (e.g., "Do NOT administer NSAIDs/aspirin if intracranial bleed is suspected", "Do NOT apply a tourniquet").

### 5. 📋 Standardized SBAR Clinical Handoff & Audit Log
* Automatically generates a structured **SBAR** (*Situation, Background, Assessment, Recommendation*) handoff note ready for instant paging.
* One-click telephone paging modal connects staff directly to the doctor's hospital extension.
* Each dispatched handoff is immutably appended to a **Recent Triage & Handoff Log** (`/api/logs`) with timestamps for clinical auditing and shift transitions.

---

## 🏛️ System Architecture

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Frontend UI** | HTML5, Tailwind CSS, Vanilla JS | Ultra-fast single-page web console with responsive layout, zero compilation overhead, dark/light clinical theme. |
| **Multilingual Voice** | Web Speech API | Client-side speech-to-text supporting `en-IN`, `hi-IN`, and `mr-IN`. |
| **Backend API** | FastAPI, Uvicorn (ASGI) | High-throughput asynchronous REST API serving endpoints for triage, live roster management, and log tracking. |
| **Intelligence Engine**| Google Gemini API (`google-genai` SDK) | Low-latency multimodal reasoning model (`gemini-3.5-flash-lite` / `gemini-2.5-flash`) utilizing `Structured Outputs` via Pydantic schemas. |
| **Roster State** | In-Memory / JSON (`roster.json`) | Live status and specialty registry representing doctors, locations, and duty statuses. |
| **Containerization** | Docker, Google Cloud Run | Linux `python:3.11-slim` container configured to bind dynamically to `${PORT:-8080}` with graceful process management. |

---

## 🧪 Judge Demo: 4 Golden-Hour Test Scenarios

Try the built-in quick test buttons directly on the UI:

| Preset | Narrative Preview | Clinical Red Flag Detected | Primary Specialist Assigned |
| :--- | :--- | :--- | :--- |
| 🏍️ **Bike Crash + Vomiting** | *"Fell from bike 20m ago, small shoulder scratch, puked once, dizzy, scared..."* | Delayed vomiting + dizziness indicates **concussion / traumatic brain injury**, outranking minor abrasions. | **Neurologist / Trauma Specialist** |
| ❤️ **Chest Pressure + Arm Pain** | *"Crushing retrosternal chest pain radiating to left arm, cold diaphoresis..."* | Possible **Acute Myocardial Infarction / ACS** requiring immediate cath lab prep. | **Cardiologist** |
| 🐍 **Snakebite on Ankle** | *"Bitten by snake in field 40m ago, puncture marks, swelling, eyelid drooping..."* | Ptosis indicates **systemic neurotoxic envenomation** requiring immediate ASV administration. | **Emergency Medicine / Toxicologist** |
| 🤰 **8-Mo Pregnant + Headache** | *"34 weeks pregnant, severe throbbing headache, blurred vision, swollen ankles..."* | Visual disturbance + headache in 3rd trimester indicates **Severe Preeclampsia / Eclampsia**. | **Obstetrician & Gynecologist** |

---

## 🚀 Getting Started

### Prerequisites
* **Python 3.11+**
* **Google Gemini API Key** ([Get one from Google AI Studio](https://aistudio.google.com/))

### 1. Local Setup

```bash
# Clone the repository
git clone https://github.com/your-username/soul-medassist-plus.git
cd soul-medassist-plus

# Create and activate a virtual environment
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure your environment variable
# Create a .env file:
echo GEMINI_API_KEY="your-gemini-api-key-here" > .env
```

### 2. Run the Application

```bash
# Start FastAPI with Uvicorn
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

Open your browser at **`http://localhost:8080`**.

---

## 🐳 Docker & Cloud Deployment

### Run with Docker

```bash
# Build the container
docker build -t soul-medassist-plus .

# Run the container
docker run -p 8080:8080 -e GEMINI_API_KEY="your-gemini-api-key-here" soul-medassist-plus
```

### Deploy to Google Cloud Run

Soul MedAssist+ is fully containerized and verified to adhere to the Cloud Run container runtime contract (binds to `0.0.0.0:${PORT:-8080}`, handles `SIGTERM`, and excludes local secrets via `.dockerignore`).

```bash
gcloud run deploy soul-medassist-plus \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY="your-gemini-api-key-here"
```

*(For enterprise production deployments, configure `GEMINI_API_KEY` via Google Cloud Secret Manager).*

---

## 🔒 Security & Privacy Notice
* **Zero Hardcoded Secrets:** All credentials are dynamically resolved via environment variables.
* **Build Isolation:** Local environment secrets (`.env`) and cache files are strictly isolated using `.dockerignore`.
* **Clinical Boundary:** Soul MedAssist+ is an assistive clinical decision-support copilot for trained healthcare personnel and should be utilized in accordance with institutional emergency protocols.

---

## 👥 Contributors & Acknowledgements
Built with passion for emergency medicine and AI-driven clinical workflow optimization.
Powered by **Google Gemini API** & **Google Cloud Run**.
