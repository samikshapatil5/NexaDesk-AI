# NexaDesk AI V6 — Modern role-based experience
## Intelligent Customer Support & Resolution Platform
A final-year Computer Engineering portfolio project combining a functional helpdesk and research-oriented AI services. **React · Django REST Framework · FastAPI · PostgreSQL/SQLite · Scikit-learn · Sentence Transformers · FAISS · Gemini**

### New in V6 — NexaDesk AI
- New product identity, refined login experience, a consistent design system and responsive mobile layout.
- Individual portal colors: violet for administrators, teal for support agents and rose for customers. Navigation, typography, metrics, status badges, ticket inbox, forms and analytics have been redesigned. Light and dark modes remain available.
- This release retains all V5 workflows, API endpoints and permission rules; no Docker is required.

### Distinct dashboards and real role-based authorization
- **Administrator dashboard:** company-wide customer and staff counts, active and overdue tickets, unassigned work, satisfaction, department-wide agent workload, service trends, full ticket inbox and reporting. Admin controls reassignment, agents, knowledge uploads/removal, articles, announcements, templates, evaluation and company CSV export.
- **Agent workspace:** different teal dashboard, personal assigned-ticket inbox, urgent requests, upcoming appointments, personal follow-ups and own performance. An agent can reply, draft AI responses, escalate and resolve assigned tickets, read approved documents and templates, and create or complete their own tasks. They cannot access other agents' records, change ticket assignment, modify knowledge, administer people or export company data.
- **Customer portal:** separate customer home, registration, own ticket tracking, product references, support assistant, appointments, ratings and help center.
- **Backend enforcement:** Django's `support/access.py` owns ticket scoping. Viewsets apply scopes on details and actions (not only list filtering). Personal metrics and notifications are scoped; staff-only routes use server-side authorization. Appointment requests are routed to the linked ticket's active agent or an available department/general agent; unassigned requests are admin-only. Admin confirms for the assigned agent or can confirm an unassigned appointment themselves. Only admin sees draft articles.
- **V5 verification scenario:** sign in as demo_admin and note 16 company tickets; sign out, sign in as demo_agent and observe only their assigned tickets and teal personal workspace. Attempt another agent's ticket URL with the first agent token: Django returns 404. Attempt admin-only endpoint with an agent token: Django returns 403. No separate user models or fake frontend authorization.
- **Source files:** `frontend/src/main.jsx` contains AdminDashboard, AgentDashboard and customer Overview with role-specific menu groups; `backend/support/views.py`, `operations.py` and `access.py` implement access rules; `backend/support/test_roles.py` exercises them.

### Existing service operations
- **My products:** register, edit and remove product/service references and link a registered product to a support ticket. Customer records are scoped to the account.
- **Appointments:** request a 30-minute consultation linked to an optional ticket; staff confirm with meeting instructions, customers cancel, agents complete attended sessions. Conflicting confirmed slots for an agent are rejected. Appointment status updates produce in-app alerts.
- **Task board:** create team follow-ups, assign them to staff, set deadlines, link tickets, and move cards through To do → Doing → Done. Ticket-linked tasks create audit events.
- **Help center:** search curated articles; administrators write, edit, publish and remove articles. Unpublished drafts remain administrator-only. These articles are separate from the RAG document index.
- **Service status:** publish, update and resolve incident and maintenance notices. Customers can check reported service disruptions (manual notices, not an uptime probe).
- **Reply templates:** admin-managed response library; staff select a saved reply in the ticket composer and edit it before publishing.
- **Database:** six new relational models and migration 0002. No external calendar, video-call, ownership/warranty verification or external product integration is assumed.

### What is implemented?
- **Customer portal:** registration/login, request creation and history, status tracking, conversations, downloadable attachments, notifications, resolved-ticket ratings, profile editing and a multi-turn knowledge assistant.
- **Agent workspace:** personal inbox containing only assigned tickets, staff-only notes, ticket status and priority changes, escalation, SLA due times, AI category/priority/sentiment predictions, confidence and contributing terms, similar-ticket search; AI drafts with evidence, explicit agent approval/publish action.
- **Admin:** create agents, configure department and routing availability, customer directory, workload statistics, reports, Django admin, model evaluation, knowledge management.
- **Operations:** deterministic department-based least-open-ticket assignment, audit events, in-app alerts, optional email delivery, CSV reports, resolution time and CSAT statistics.
- **AI:** TF-IDF and supervised classifiers; grouped benchmark of Logistic Regression, Multinomial Naive Bayes, Linear SVM; FAISS semantic search and BM25 hybrid ranking; Gemini generation with transparent retrieval-only fallback, sources and latency.
- **Design:** responsive SaaS dashboard, Lucide icons, dark/light theme, real database-derived counts (not hardcoded dashboard metrics).

**Visual preview:** open `docs/screenshots/NexaDesk_AI_Preview.jpg` for the four primary screens, or the individual screenshots for desktop and mobile.

## 1. Windows quick start
**Use a fresh folder. Do not overwrite a working earlier installation or copy its SQLite database into V6.** Setup applies database migrations and seeds fresh role-specific records.
You already tested Python 3.14 and Gemini 3.1 Flash Lite in V2; use that same installed Python version. Node.js and npm are required. Python 3.12 was used for the automated tests here; Python 3.14 compatibility with the exact resolved V6 dependencies must be verified on your system.

1. Extract this ZIP and open the inner `NexaDesk_AI` folder in VS Code. It contains `setup.ps1`, `start.ps1`, and `.env.example`.
2. Stop the old servers (Ctrl+C) to free ports 8000, 8001, 5173.
3. In PowerShell, at the project root:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\setup.ps1 -PythonVersion 3.14
   ```
   This creates two virtual environments, installs dependencies, applies migrations, seeds the demo, trains the classifiers and builds React. It creates .env only if missing. Installation can take a while (especially PyTorch/Sentence Transformers). Internet is needed for installation, the first embedding model download, and Gemini.
4. Open the newly created **.env**, NOT .env.example. Copy your existing working Gemini key locally:
   ```ini
   GEMINI_API_KEY=your_actual_key
   LLM_MODEL=gemini-3.1-flash-lite
   ```
   Model availability and quota depend on your account. Keep your previously working model if different. Never commit .env.
5. Start all services:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\start.ps1
   ```
   Wait for the three windows to start. Open **http://127.0.0.1:5173**.
6. Sign in using a seeded account (all have **NexaDesk!2026**, for local demonstration only):
   | Username | Role |
   |---|---|
   | demo_admin | Administrator |
   | demo_agent | General support agent |
   | demo_billing | Billing agent |
   | demo_tech | Technical agent |
   | demo_customer | Customer |
7. With FastAPI running, import the six sample policies once from the project root:
   ```powershell
   py -3.14 scripts\index_demo_knowledge.py
   ```
   The first upload downloads the pretrained embedding model. Alternatively, log in as demo_admin and upload each TXT in `data/knowledge/` on Knowledge base. They are fictional example policies.

### Manual setup (if the PowerShell scripts are inconvenient)
Create .env by copying .env.example, add your Gemini key, and use a random DJANGO_SECRET_KEY.
Terminal 1 (Django):
```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py seed_demo
.\.venv\Scripts\python manage.py seed_operations
.\.venv\Scripts\python manage.py runserver 8000
```
Terminal 2 (FastAPI, from root):
```powershell
cd ai_service
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python train.py
.\.venv\Scripts\python -m uvicorn main:app --port 8001
```
Terminal 3 (React, from root):
```powershell
cd frontend
npm ci
npm run dev
```

Regular subsequent runs: use start.ps1 only. Stop the three servers when done. For your own fresh accounts without sample data, pass -NoDemo to setup.ps1 and run createsuperuser in backend. Do not use demo credentials on public deployments.

## 2. Demonstration flow (8 minutes)
1. Sign in as demo_customer. Show dashboard, profile and existing tickets.
2. Create a new request: "Duplicate invoice charge" / "Invoice shows an unexpected fee. Urgent: I cannot continue my work. I am very frustrated with this situation." Inspect the actual predicted labels, assignment and deadline (predictions may vary).
3. Attach a sample TXT error log or screenshot without personal data. Sign out.
4. Sign in as demo_admin or the assigned agent; open the ticket inbox. Search the subject and review conversation, AI insights, attachment and activity.
5. Generate AI draft. Review evidence. Click **Use draft in reply**, edit as necessary, and **Send reply**. A draft is not automatically published. Set status to resolved and save ticket.
6. Sign back in as demo_customer. Read the approved reply, view notification, and submit a satisfaction rating.
7. As admin, explore Team, Customers, Analytics; export CSV. Open the AI Lab and compare classifiers. Run retrieval benchmark after all six sample documents are indexed.
8. Open My products, register a sample service, then choose it while creating a ticket. In Appointments request a consultation. As an agent, confirm the requested consultation with fictional meeting details; inspect the customer notification and confirmation.
9. On Task board add a follow-up linked to a ticket, move it from To do to Doing to Done. On Reply templates create a quick response as admin, then insert it into the ticket composer and edit it before sending.
10. As admin create a published Help center article and a Service status incident. Sign in as a customer and show that the article and status update are visible. Draft articles are not visible to customers.
11. As customer, ask the Knowledge Assistant about refunds then ask a follow-up question. If LLM credentials/quota are unavailable, retrieval-only output is visibly labelled.

## 3. Database and server configuration
SQLite is the default for quick local use. To use PostgreSQL, create a fresh PostgreSQL database and user in pgAdmin, update POSTGRES_DB/USER/PASSWORD/HOST/PORT in .env, set USE_POSTGRES=1, then migrate and seed on that database. PostgreSQL configuration is included, but actual PostgreSQL runtime was not tested here. For demonstration use a fresh V5 database. Use a database migration plan for previous records.
- React: http://127.0.0.1:5173
- Django API: http://127.0.0.1:8000/api/ (401 is expected without a token)
- Django Admin: http://127.0.0.1:8000/admin/
- FastAPI Swagger: http://127.0.0.1:8001/docs
- Send Authorization: Token <token> on Django protected endpoints. The browser handles it.
- Keep FastAPI bound to localhost, never publish it directly.

### Optional email notifications
In-app notifications work without configuration. To demonstrate external email integration safely, set EMAIL_NOTIFICATIONS=1 and retain console EMAIL_BACKEND: Django prints notification emails, without sending them. For real SMTP on your own approved account, set EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend, SMTP host/port/user/password and TLS in .env. Delivery is not guaranteed and no real messages were sent in testing. Restart Django. Use non-demo recipients only with their permission. Private ticket text is never included in these email notices.

## 4. Testing and evidence
```powershell
# backend directory
.\.venv\Scripts\python manage.py check
.\.venv\Scripts\python manage.py test
# ai_service directory
.\.venv\Scripts\python -m pytest ../tests/test_ai.py -q
# frontend directory
npm ci
npm run build
```
See docs/TEST_REPORT.md for the actual verified outcomes, not hypothetical metrics.

## 5. Data and research limitations
`data/tickets.csv` contains 1,296 **synthetic** labelled examples from 72 issue groups. The same issue group never appears in both training and testing. Intent/priority/sentiment phrase templates are still reused, so especially high priority/sentiment evaluation scores are optimistic. Use appropriately licensed, anonymized, real-world tickets before making generalization claims. The published benchmark uses labelled fictional source documents and measures retrieval recall@4 and mean reciprocal rank, not LLM answer correctness. Logistic regression is deployed for its probability and feature interpretation; probabilities are not calibrated. Agent corrections are captured in the ticket activity; they do not silently retrain the model.

## 6. Deployment limitations
This is a local academic project, not a hardened commercial helpdesk. All knowledge documents are visible to the authenticated customer assistant through retrieval, so upload **customer-approved public support policies only**, no private/internal material. The application can transmit ticket questions and retrieved text to Gemini. Use fictional or anonymized data. Administrators can access all tickets; agents can access only tickets assigned to them; customers can access only their own. The same scope applies to reply, attachment and AI actions. File downloads require authentication; uploaded files should be treated as untrusted (no malware scanner included). Configure HTTPS, protected secrets, per-tenant isolation if needed, network/firewall, data retention, backups, background queues, monitoring, real identity verification, malware scanning and security review before any production use. Auth uses DRF tokens, not JWT. No Docker/Compose. No actual payment/refund, shipping or subscription transaction is executed; this is the support workflow around those requests. SLA policy uses elapsed clock hours, not business-calendar hours. No real-time WebSocket chat or enterprise email ingestion; use refresh to retrieve changes.
