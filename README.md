# Legal Operations – Lease Agreement Review Assistant (TRACK_ID: PS05)

A complete, production-ready, evidence-grounded AI assistant for commercial and residential lease agreement compliance review, clause-by-clause policy auditing, missing protection detection, and human-in-the-loop adjudication.

---

## 🌟 Key Features

1. **Document Parsing**: Ingests PDF (`pypdf` / `pdfplumber`) and DOCX (`python-docx`) files with page numbers, line tracking, and section extraction.
2. **Clause Segmentation**: Automatically segments agreement text into discrete named sections (Rent, Security Deposit, Notice Period, Maintenance, Property Damage, Liability, Prohibited Activities).
3. **Evidence-First Grounding Verification (`EvidenceValidator`)**: Every AI finding is verified against verbatim document text. Ungrounded or hallucinated quotations are flagged and rejected.
4. **Configurable Company Standards Engine**:
   - **Security Deposit**: Acceptable range (1 to 3 months)
   - **Notice Period**: Acceptable range (30 to 90 days)
   - **Maintenance Responsibility**: Structural vs. routine allocation
   - **Deposit Return Timeline**: Required return window (within 30 days)
   - **Required Termination Conditions**: Minimum cure period (15 days)
   - **Property Damage & Liability**: Fault-based liability & mutual waiver of subrogation
   - **Prohibited Terms**: Flags unilateral rent hikes, broad liability waivers, unrestricted entry, and penalty clauses.
5. **Silence Treated as a Finding (Missing Clause Detection)**: When an agreement omits required protections (such as a deposit refund deadline), the system generates an explicit `MISSING FROM AGREEMENT` finding without inventing quotes.
6. **Signer-Friendly Key Takeaways**: Automatically summarizes the 3–4 most critical terms a signer must understand before signing.
7. **Human-in-the-Loop Workflow**:
   - Status is NEVER "APPROVED" — only `CLEAN`, `REVIEW REQUIRED`, or `HIGH PRIORITY REVIEW`.
   - Clear banner: *"AI REVIEW — HUMAN DECISION REQUIRED"*.
   - Reviewers can add legal notes, change adjudication status, and override findings (`DISMISSED`, `CONFIRMED`, `MODIFIED`).
8. **Export Options**: Download comprehensive audit reports as **PDF** (via ReportLab) and structured **JSON**.

---

## 🏗️ Architecture & Project Structure

```
lease-review-assistant/
├── backend/
│   ├── api/
│   │   ├── health.py             # Health & system status endpoint
│   │   ├── policies.py           # Company standards CRUD endpoints
│   │   ├── reviews.py            # Upload, analysis, adjudication, clauses
│   │   └── reports.py            # PDF and JSON export generators
│   ├── models/
│   │   └── database_models.py    # SQLAlchemy models (Review, Clause, Finding, PolicyRule)
│   ├── schemas/
│   │   ├── policy_schemas.py     # Pydantic policy models
│   │   ├── review_schemas.py     # Review, Finding, and Summary schemas
│   │   └── report_schemas.py     # Report generation schemas
│   ├── services/
│   │   ├── document_parser.py    # PDF and DOCX text & page extractor
│   │   ├── clause_splitter.py    # Section & clause segmenter
│   │   ├── evidence_validator.py # Grounding & hallucination detector
│   │   ├── policy_engine.py      # Rule engine & missing protection detector
│   │   ├── llm_service.py        # Gemini / OpenAI API integration + fallback
│   │   └── report_generator.py   # ReportLab PDF & JSON export service
│   ├── policies/
│   │   └── company_standards.json# Default corporate policy positions
│   ├── sample_data/
│   │   ├── Commercial_Lease_Agreement_PS05_Demo.docx
│   │   ├── Commercial_Lease_Agreement_PS05_Demo.pdf
│   │   └── Standard_Compliant_Lease_Agreement.pdf
│   ├── tests/                    # 10 comprehensive pytest test suites
│   ├── config.py                 # Pydantic settings & environment configuration
│   ├── database.py               # SQLite engine & session management
│   ├── main.py                   # FastAPI app entry point with CORS & Lifespan
│   ├── requirements.txt          # Python dependencies
│   └── .env.example              # Environment variables template
├── frontend/
│   ├── src/
│   │   ├── api/client.ts         # Axios API client
│   │   ├── components/           # Navbar, Badges, Cards, Modals, Disclaimers
│   │   ├── pages/                # Dashboard, NewReview, ReviewReport, ClauseViewer, CompanyStandards, History
│   │   ├── types/index.ts        # TypeScript interfaces
│   │   ├── App.tsx               # React router setup
│   │   ├── main.tsx              # React entry point
│   │   └── index.css             # Tailwind CSS styling
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
├── run_app.bat                   # 1-click startup script for Windows
├── run_backend.bat               # Backend startup script
├── run_frontend.bat              # Frontend startup script
└── README.md
```

---

## 🚀 How to Run in VS Code

### Step 1: Open the Project in VS Code
Open the directory:
`C:\Users\Asus\.gemini\antigravity\scratch\lease-review-assistant` in VS Code.

### Step 2: Backend Setup & Execution
1. Open a terminal in VS Code:
   ```powershell
   cd backend
   python -m pip install -r requirements.txt
   ```
2. (Optional) Set your Gemini API key in `backend/.env`:
   ```env
   GEMINI_API_KEY=your_google_gemini_api_key_here
   ```
   *(Note: If no API key is provided, the system utilizes its built-in deterministic Policy Engine with 100% evidence grounding)*.
3. Start the FastAPI backend server:
   ```powershell
   python main.py
   ```
   Backend will be running at `http://127.0.0.1:8000`.
   Swagger API docs available at `http://127.0.0.1:8000/docs`.

### Step 3: Frontend Setup & Execution
1. Open a second terminal in VS Code:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
2. Open your browser and navigate to `http://localhost:5173`.

---

## 🧪 Running Automated Tests

Run the full backend test suite with verbose output:
```powershell
cd backend
python -m pytest tests/ -v
```
All 10 tests verify:
- PDF and DOCX text & page extraction
- Clause boundary segmentation
- Verbatim evidence validation and hallucination rejection
- Excessive security deposit deviation detection
- Notice period deviation detection
- Missing deposit return timeline detection
- Prohibited term detection
- Clean compliant lease evaluation
- FastAPI endpoints (Upload, Policies, Clauses, Adjudication, PDF Export, JSON Export)

---

## 🎬 Hackathon Demo Flow (TRACK: PS05)

1. Click **"Run Hackathon Demo Lease"** on the Dashboard (or upload `sample_data/Commercial_Lease_Agreement_PS05_Demo.docx`).
2. Observe the automated analysis:
   - **MATCH**: Maintenance Responsibility allocated properly.
   - **DEVIATION**: Security deposit requires 5 months' rent (exceeds 3 months max).
   - **DEVIATION**: Notice period allows only 15 days (below 30 days min).
   - **MISSING**: Deposit return timeline is completely missing from the agreement.
   - **PROHIBITED TERM**: Unilateral rent increase at landlord's sole discretion flagged as CRITICAL.
3. Check the **Signer Summary** (4 key plain-language points).
4. Click **"Clause Viewer"** to inspect clauses side-by-side with quotes and findings.
5. Click **"Human Decision"** to enter reviewer notes and record an adjudication decision.
6. Click **"Export PDF"** to generate an audit-ready PDF report.
