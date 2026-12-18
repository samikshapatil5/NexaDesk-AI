# NexaDesk AI
### Intelligent Customer Support Platform

NexaDesk AI is an AI-powered full-stack customer support platform
that automates ticket classification, priority prediction, sentiment
analysis and knowledge-based response generation using Machine
Learning and Retrieval-Augmented Generation (RAG).

## Key Features

### Customer Portal
- Create and track support tickets
- Communicate with support agents
- Register products and request appointments
- AI-powered knowledge assistant
- Submit feedback and ratings

### Support Agent Portal
- Manage assigned tickets
- AI-generated response suggestions
- Manage tasks and appointments
- Knowledge base search
- Personal performance analytics

### Administrator Portal
- Manage customers and support agents
- Monitor and assign tickets
- Company-wide analytics and reports
- Knowledge base management
- AI and ML model evaluation

## AI and Machine Learning

- Automatic ticket classification
- Priority prediction
- Sentiment analysis
- Intelligent ticket routing
- RAG-based response generation using Gemini
- Human-reviewed AI responses

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js, Vite, CSS |
| Backend | Django REST Framework |
| AI Service | FastAPI |
| Database | SQLite / PostgreSQL |
| Machine Learning | Scikit-learn, TF-IDF, Logistic Regression |
| Embeddings | Sentence Transformers |
| Vector Database | FAISS |
| Generative AI | Google Gemini |
| Authentication | Token Authentication |

## Project Workflow

1. Customer submits a support ticket.
2. ML models predict category, priority and sentiment.
3. The system assigns the ticket to an appropriate agent.
4. RAG retrieves relevant knowledge documents.
5. Gemini generates a suggested response.
6. The agent reviews and sends the response.
7. The customer tracks the resolution and provides feedback.

## Application Screenshots

### Login Page
![Login](docs/screenshots/01_Login.png)

### Administrator Dashboard
![Administrator](docs/screenshots/02_Administrator.png)

### Support Agent Dashboard
![Support Agent](docs/screenshots/03_Support_Agent.png)

### Customer Dashboard
![Customer](docs/screenshots/04_Customer.png)

### Mobile Interface
<img src="docs/screenshots/06_Mobile_Login.png" width="280"
alt="Mobile Login">

## Project Structure

NexaDesk_AI/
├── ai_service/       # FastAPI, ML and RAG
├── backend/          # Django REST API
├── frontend/         # React application
├── data/             # Dataset and knowledge documents
├── docs/             # Documentation and screenshots
├── scripts/          # Utility scripts
├── tests/            # Automated tests
├── .env.example
├── setup.ps1
├── start.ps1
└── README.md

## Installation and Setup

Clone the repository:

```bash
git clone https://github.com/samikshapatil5/NexaDesk-AI.git
cd NexaDesk-AI
```

Run the setup script in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Configure your Gemini API key in the private `.env` file.

Start the application:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

## Application URLs

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| Django Backend | http://127.0.0.1:8000 |
| FastAPI Documentation | http://127.0.0.1:8001/docs |

## Demo Login Credentials

| Role | Username | Password |
|---|---|---|
| Administrator | demo_admin | NexaDesk!2026 |
| Support Agent | demo_agent | NexaDesk!2026 |
| Billing Agent | demo_billing | NexaDesk!2026 |
| Technical Agent | demo_tech | NexaDesk!2026 |
| Customer | demo_customer | NexaDesk!2026 |

These credentials are intended for local demonstration only.

## Author

**Samiksha Patil**

AI & ML | Python | Full-Stack Development
