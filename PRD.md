# Product Requirements Document (PRD)
## AI-Based Accident Detection & Emergency Response System (VCD — Rescue 1122 & WhatsApp Alert Platform)

**Document Version:** 1.0  
**Last Updated:** December 19, 2026  
**Repository:** https://github.com/1uzairkhan99775-dotcom/accident-detection-rescue-app

---

## 1. Executive Summary & Problem Statement

Road traffic accidents require immediate detection and rapid coordination between monitoring operators and emergency services (Rescue 1122, Ambulance, Fire Brigade, and Police). Traditional CCTV monitoring relies on continuous human attention, which causes delays in identifying collisions, pinpointing exact GPS locations, and dispatching visual evidence to rescue teams.

This project solves that problem by combining:
1. **Deep Learning Computer Vision (YOLOv8)** to automatically detect vehicle collisions in uploaded video feeds, webcam streams, or CCTV footage (`i1-yolov8s.pt`).
2. **Automated Emergency Dispatch** that captures the accident frame, records location/coordinates + Google Maps link, assigns the primary helpline (**Rescue 1122**), and prepares/sends **WhatsApp** and **Email** alerts.
3. **Live Operations Dashboard** built with Next.js 14 that auto-syncs every 3 seconds to display new incidents, analytics, interactive maps, and one-click rescue actions.

---

## 2. Target Users & Personas

1. **Traffic Control / CCTV Operators**
   - Monitor camera streams and upload footage to verify collisions.
   - Receive live toast notifications on the dashboard and dispatch alerts to Rescue `1122`, Police (`15`), or Fire Brigade (`16`).
2. **Emergency Responders (Rescue 1122 / Ambulance / Police / Fire Brigade)**
   - Receive structured WhatsApp and Email alerts containing severity, timestamp, address, GPS coordinates, Google Maps link, and accident frame image.
3. **Public / Evaluators (Demo Testers)**
   - Upload crash videos or test the built-in sample crash video (`car-crash.mov`) directly from `/upload` or `/` without signing in.

---

## 3. Core Functional Requirements

### 3.1 Accident Detection & Video Processing
- **Web Video Upload (`/upload` and `/#model-test`):**
  - Users can upload a video file or run the built-in sample crash video (`car-crash.mov`), optionally attaching their browser GPS location (`navigator.geolocation`) or a manual address.
  - Flask streams annotated MJPEG frames (`/api/v1/public/show-video/static/videos/<path>`) powered by YOLOv8 (`i1-yolov8s.pt`).
  - Frontend polls `/api/v1/public/video-status/<path>` every 1 second for frame count, max confidence, detected accident ID, captured frame URL, and alert links.
- **Image Inference (`POST /api/v1/public/apply-model`):**
  - Runs `i1-yolov8s.pt` on uploaded images and returns bounding boxes and confidence scores.
- **Standalone CCTV / Desktop Runner (`model-implementor/app.py`):**
  - Processes video streams with YOLOv8 (`i1-yolov8s.pt`) + SORT Kalman tracker (`modules/sort.py`), reverse-geocodes coordinates via Nominatim, and posts new accident events to the backend API asynchronously.

### 3.2 Emergency Alerting (Rescue 1122, WhatsApp & Email)
- **Automatic Incident Recording & Alerting (`server/services/accident_recorder.py`):**
  - On first collision detection (`confidence >= 0.4`), captures and stores the annotated accident frame (via Cloudinary when configured, or local `server/static/uploads/` fallback).
  - Stores the incident with severity, confidence %, timestamp, coordinates, address, `rescueNumber` (`1122`), and `whatsappLink`.
- **Multi-Provider WhatsApp Service (`server/services/whatsapp.py` & `POST /api/v1/emails/send-whatsapp`):**
  - Formats complete incident metadata: severity, date & time, address, city, latitude/longitude, Google Maps link, rescue helplines (`1122`, `15`, `16`), accident picture URL, and dashboard link.
  - Automatically normalizes local Pakistani mobile numbers (e.g., `03198334084` -> `+923198334084`).
  - Supports **Twilio WhatsApp API** (with `MediaUrl` image attachment), **Meta WhatsApp Cloud API** (direct `/media` upload + image message), **CallMeBot**, and zero-config **`wa.me` click-to-chat** fallback.
- **Email Alerts:**
  - Backend `POST /api/v1/emails/send-email` (Flask-Mail) and Next.js Server Action `sendQuickMail` (Nodemailer) with local dev logging fallback when SMTP credentials are not configured.

### 3.3 Live Operations Dashboard & Authentication
- **JWT Authentication (`/auth/login`, `POST /api/v1/auth/login`, `POST /api/v1/auth/register`):**
  - Route protection via Next.js `middleware.ts` checking `token` cookie.
- **Live Auto-Sync Dashboard (`/dashboard`):**
  - Polls `/api/v1/accident/all` every 3 seconds (`refetchInterval: 3000`).
  - Displays monthly accident trend chart (`Recharts`), live toast alerts when new accidents appear, and incident cards with thumbnail picture, severity, timestamp, `Call 1122`, and `WhatsApp` buttons.
- **All Accidents Table (`/dashboard/all-datas`):**
  - Live-updating paginated TanStack Table displaying accident picture thumbnail, timestamp, address, severity %, rescue helpline badge (`1122`), and detail links.
- **Single Accident Details (`/dashboard/accident/[accidentId]`):**
  - Displays full metadata cards, interactive **Leaflet** map centered on the accident's coordinates, captured accident image, **`Call 1122`** (`tel:1122`), **Rescue Team** checklist (`Rescue 1122`, `Ambulance 1122`, `Fire Brigade 16`, `Police 15`), **`Quick Mail`**, **`WhatsApp Alert`**, and **`Copy Photo for WhatsApp`** / **`Download Photo`**.

---

## 4. Non-Functional Requirements & Reliability

- **Zero-Blocker Local Development Fallbacks:**
  - **Database (`server/db.py`):** Connects to MongoDB (`localhost:27017` or `MONGO_URI`); automatically falls back to thread-safe JSON persistence (`server/instance/local_db.json`) with seeded demo credentials and sample records when MongoDB is unavailable.
  - **Media Storage:** Uses Cloudinary (`secure_url`) when configured, or local static hosting (`/static/uploads/`) for local testing.
- **Performance:**
  - Caches the loaded YOLOv8 model in memory (`_get_accident_model`) to avoid reloading weights on every request.
  - Streams annotated video over MJPEG without duplicate client fetch requests.
- **Security:**
  - Credentials (`JWT_SECRET_KEY`, Cloudinary, SMTP, Twilio, Meta Cloud API) are isolated in `.env` files (`.env.example` provided for safe sharing).
  - Uploaded filenames sanitized via `werkzeug.utils.secure_filename`.

---

## 5. System Architecture & Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, TanStack React Query & React Table, Recharts, React Leaflet, React Hook Form + Zod, Nodemailer |
| **Backend API** | Python 3.14, Flask, Flask-CORS, Flask-JWT-Extended, Flask-Mail |
| **AI / Computer Vision** | Ultralytics YOLOv8 (`i1-yolov8s.pt`), PyTorch, OpenCV, cvzone, SORT Kalman Tracker (`filterpy`, `scipy`) |
| **Database & Storage** | MongoDB (`pymongo`) with `LocalJsonDatabase` fallback; Cloudinary with local static uploads fallback |
| **Alerts & Mapping** | Twilio WhatsApp API, Meta WhatsApp Cloud API, CallMeBot, `wa.me`, Gmail SMTP, OpenStreetMap / Leaflet / Nominatim |

---

## 6. Key Routes & API Endpoints

### Frontend Routes
- `/` — Landing page & overview
- `/upload` — Dedicated video upload, GPS selector, and live accident detection stream
- `/auth/login` — Operator login page
- `/dashboard` — Live auto-syncing analytics chart & latest accident cards
- `/dashboard/all-datas` — Live auto-syncing accidents table
- `/dashboard/accident/[accidentId]` — Single accident details, Leaflet map, Rescue `1122`, Email & WhatsApp controls

### Backend API Endpoints (`http://127.0.0.1:8080`)
- `POST /api/v1/auth/login`, `POST /api/v1/auth/register`
- `POST /api/v1/accident/create`, `GET /api/v1/accident/all`, `GET /api/v1/accident/<accidentId>`
- `POST /api/v1/emails/send-email`, `POST /api/v1/emails/send-whatsapp`
- `POST /api/v1/public/apply-model`, `POST /api/v1/public/upload-video`, `GET /api/v1/public/show-video/static/videos/<path>`, `GET /api/v1/public/video-status/<path>`, `GET /api/v1/public/webcam`

---

## 7. Deployment & Future Roadmap

- **Deployment:** Frontend (`client/`) deploys to **Vercel** (`NEXT_PUBLIC_BACKEND_URL` configured for the backend host); Backend (`server/`) deploys to **Render** or **Hugging Face Spaces (Docker)** with MongoDB Atlas, Cloudinary, and Twilio WhatsApp credentials configured via environment variables.
- **Future Scope:** Multi-camera RTSP CCTV ingestion, automated severity classification based on vehicle speed/impact area, and live rescue unit dispatch tracking on the map.
