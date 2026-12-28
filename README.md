# 🌾 KrishiMitra AI — Vernacular Mandi & Supply-Chain Negotiator Agent

An Agentic AI & Voice-First AgriTech platform designed to help small Indian farmers maximize their net profit by comparing live mandi prices, calculating weather-based spoilage risks, and pooling transport with nearby farmers.

## 🚀 Key Features
- **Multi-Modal Vernacular Input:** Farmers can type, use Hindi speech-to-text dictation, send voice notes, or upload crop photos.
- **4-Agent Orchestration:**
  1. **Voice & Vision Agent:** Extracts crop type, quantity, location, and quality grade (A/B/C) using Gemini 2.5 Flash + Local NLP fallback.
  2. **Mandi Intelligence Agent:** Fetches nearby mandi prices, road distances, and travel times.
  3. **Spoilage & Logistics Risk Agent:** Calculates net profit after deducting transport cost and temperature-induced spoilage loss.
  4. **Transport Pooling & Negotiator Agent:** Matches farmers heading to the same mandi to split mini-truck costs by 50% and generates custom Hindi/English audio replies.
- **Crash-Proof Workflow Engine:** Persists every workflow step in SQLite (`WorkflowRun`) with automatic retries for low-network rural areas.
- **User Customization Panel:** Supports Hinglish, Shuddh Hindi (Devanagari), and English text formats, adjustable voice speed, and large font accessibility.

## 🛠️ Tech Stack
- **Backend:** Python, FastAPI, SQLAlchemy, SQLite
- **AI & Voice:** Google Gemini 2.5 Flash API, gTTS (Text-to-Speech), Web Speech API
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Mobile-First PWA Style)

## ⚙️ How to Run Locally
1. Double-click `start.bat` (Windows) OR run:
   ```bash
   venv\Scripts\activate
   uvicorn backend.main:app --reload --port 8001
   ```
2. Open `http://127.0.0.1:8001` in your browser.