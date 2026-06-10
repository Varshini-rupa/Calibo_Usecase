# HDFC ERGO: 4-Role AI Insurance Claims Portal

An internal and external review ecosystem for health insurance claims, powered by FastAPI, modern CSS/JS dashboard UI, and a Gemini-based Retrieval-Augmented Generation (RAG) pre-assessment engine.

---

## 🌟 Key Features

### 1. Multi-Role Secured Portals
The application exposes a unified, responsive interface that serves four distinct business entities based on authentication mapping:
*   **Customer Portal:** Restricts entry strictly to **Reimbursement** pathways. Supports dynamic policy plan selections, checklist document generation, and status tracking (Submitted, Escalated, Approved, etc.).
*   **Network Hospital Portal:** Restricts entry to **Cashless** pathways. Pre-fills and locks the hospital identity to the logged-in hospital and requests a patient ID to tie the claim.
*   **Reviewer Portal:** Features a comprehensive pending claims worklist. Invokes the AI pre-assessment engine to output coverage, fraud, and clinical findings with a human-in-the-loop **Decision Board** (Approve, Reject, Escalate).
*   **Admin Console:** Allows system managers to update policy guidelines. Uploading new Policy PDF files automatically triggers real-time text chunking and re-indexes them into a ChromaDB vector database.

### 2. Intelligent AI Pre-Assessment Engine
*   **OCR & Extraction:** Automatically parses uploaded PDF/image document checklists (Pre-Auth letters, clinical notes, discharge summaries, etc.).
*   **Coverage & COPAY Validation:** Evaluates requested bill amounts against HDFC plan policies.
*   **Gemini RAG (Retrieval-Augmented Generation):** Queries contextually related sections of policy rule guidelines stored in ChromaDB to justify findings with clickable policy segment references.

---

## 📂 Project Architecture

```
d3insuranceclaimpreassessmentagent/
├── app/
│   ├── backend/
│   │   ├── models/          # Data schemas (Claim, Customer, Employee)
│   │   ├── routes/          # API Handlers (auth, admin, claims, portal)
│   │   ├── services/        # AI & Core logical services (RAG, assessment, OCR)
│   │   └── utils/           # Shared helpers (auth_utils, csv_loader, logging)
│   ├── static/              # Frontend Assets
│   │   ├── css/             # Custom responsive styling and theme tokens
│   │   ├── js/              # Modular frontend script architecture
│   │   └── index.html       # Gateway Single Page Application
│   └── main.py              # FastAPI application bootstrap
├── data/                    # CSVs, rules, checklist templates & ChromaDB database
├── scripts/                 # Maintenance scripts (e.g. database seeders)
├── Dockerfile               # Build configuration
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites
*   Python 3.11.x
*   A Gemini API Key (set via the dashboard UI settings screen or inside `.env`)

### Setup & Run Locally

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Seed Passwords (Required once):**
   Seeds secure hashed passwords for employee accounts and the 50 registered network hospitals:
   ```bash
   python scripts/seed_passwords.py
   ```

3. **Start the FastAPI Application:**
   Run the development server on the configured port `4040`:
   ```bash
   uvicorn app.main:app --reload --port 4040
   ```

4. **Access the Portal:**
   Open your browser and navigate to **[http://127.0.0.1:4040](http://127.0.0.1:4040)**.

---

## 🔑 Demo Login Credentials

The password for all demo credentials is **`hdfc@1234`**.

| Portal / Role | Username | Notes |
| :--- | :--- | :--- |
| **Customer** | `CUST00001` | Locked to Reimbursement Claim submissions |
| **Hospital Staff** | `HOSP001` | Locked to Cashless Claims, pre-fills hospital name |
| **Reviewer** | `EMP001` | Evaluates claims and submits final status updates |
| **Admin** | `EMP010` | Listed as "Senior Approver", manages Policy RAG uploads |

---

## 🔒 Security & Policy Context
*   Token-based JWT Authentication (`Authorization: Bearer <JWT>`) secures all transaction endpoints.
*   All customer data is loaded and written dynamically to structured CSV databases located in the `/data` folder.
