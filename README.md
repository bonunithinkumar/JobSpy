# JobSPY 🕵️‍♂️

> **Automated Job Search, Smart Matching & Tailored Resume Pipeline**

JobSPY eliminates the manual grind of searching multiple job boards, screening postings, and customizing resumes. It automatically discovers fresh opportunities across major platforms, scores them against your profile using AI, and generates tailored, ATS-friendly LaTeX resumes for top matches.

---

## 🚀 How It Works (The Pipeline Flow)

```mermaid
flowchart LR
    A[1. Discover] --> B[2. Analyze]
    B --> C[3. Match]
    C --> D[4. Tailor]
    D --> E[5. Track]
```

1. **Discover**: Scrapes fresh job listings across multiple platforms (LinkedIn, Naukri, Internshala, Fantastic Jobs) and direct company ATS portals based on your target roles and location preferences.
2. **Analyze**: Extracts structured requirements from raw job descriptions—required skills, experience level, domain, and core responsibilities.
3. **Match**: Compares the job requirements against your master profile using a two-stage evaluation (deterministic heuristics + LLM analysis) to assign a realistic match score (0–100%).
4. **Tailor**: Generates a tailored LaTeX resume emphasizing relevant skills and projects for high-match roles, backed by strict fact-checking to prevent AI hallucinations.
5. **Track**: Organizes opportunities in a visual tracker (Saved, Applied, Interviewing, Offered) with live PDF previews and quick application links.

---

## ✨ Key Features

- **Multi-Source Job Aggregation**: Centralized job discovery from LinkedIn, Naukri, Internshala, and ATS boards.
- **Smart 2-Stage Matching**: Fast heuristic filtering followed by deep LLM evaluation ensures only genuinely relevant jobs reach you.
- **Anti-Hallucination Resume Engine**: Resumes are generated strictly from verified items in your profile—guaranteeing 100% factual accuracy.
- **LaTeX Resume Compilation**: Clean, ATS-compliant resumes compiled to publication-quality PDFs.
- **Modern Minimal UI**: Built with React, Vite, and Tailwind CSS with instant filtering, search, and application tracking.

---

## 🛠️ Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy, SQLite, Pydantic
- **AI & Extraction**: Groq (Llama-3 models), Apify Actors
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS, Lucide Icons
- **Document Generation**: LaTeX (`pdflatex` / TeX Live), PyMuPDF

---

## ⚡ Quick Start

### 1. Prerequisites
- **Python 3.11+**
- **Node.js 18+** & `npm`
- *(Optional)* **LaTeX** (`pdflatex`) for local PDF compilation

### 2. Backend Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd JobSPY

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate    # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
```

Edit `.env` and add your API keys:
```env
GROQ_API_KEY=your_groq_api_key_here
APIFY_TOKEN=your_apify_token_here
```

Start the backend API server:
```bash
python run.py
# Backend runs at http://127.0.0.1:8000
# Interactive API docs available at http://127.0.0.1:8000/docs
```

### 3. Frontend Setup

Open a new terminal window:

```bash
cd frontend

# Install dependencies
npm install

# Start Vite dev server
npm run dev
# Frontend runs at http://localhost:5173
```

---

