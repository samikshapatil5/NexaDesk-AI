# Architecture & database design

## Architecture
```mermaid
flowchart TB
    C[Customer portal] --> R[React application]
    A[Agent workspace] --> R
    AD[Administrator] --> R
    R -->|REST + token| D[Django REST Framework]
    D --> DB[(SQLite or PostgreSQL)]
    D --> F[FastAPI private AI service]
    D --> FS[Private attachment storage]
    D --> E[Optional SMTP or console email]
    F --> ML[TF-IDF / Logistic Regression]
    F --> RAG[Hybrid retrieval]
    RAG --> V[(FAISS)]
    RAG --> BM[BM25 lexical ranking]
    RAG --> L[Gemini text generation]
    F --> EV[Evaluation reports]
```
## Entity relationship diagram
```mermaid
erDiagram
    USER ||--o| PROFILE : has
    USER ||--o{ TICKET : creates
    USER o|--o{ TICKET : assigned
    TICKET ||--o{ MESSAGE : contains
    USER o|--o{ MESSAGE : authors
    TICKET ||--o{ ATTACHMENT : contains
    TICKET ||--o{ EVENT : records
    USER o|--o{ EVENT : acts
    USER ||--o{ NOTIFICATION : receives
    TICKET o|--o{ NOTIFICATION : relates
    TICKET {
      bigint id PK
      string subject
      string category
      string priority
      string sentiment
      string status
      datetime due
      datetime resolved_at
      int rating
    }
```
## Functional requirements
- A customer can create and view only their own ticket; send messages, attach files, and rate a resolved ticket.
- Admins can view every ticket; assigned staff can view and update their own tickets, review AI suggestions, publish messages and add private notes.
- Admin can create agents, edit department and availability, assess workload, export reports and view customers.
- A newly classified ticket is assigned to an available agent in its predicted department, or suitable general agent; lowest active workload wins. If none is available, it stays unassigned.
- Ticket controls implement open, in progress, waiting customer, escalated, resolved. Replying to a resolved or waiting ticket as its customer reopens it.
- SLA due is calculated as 4h high, 24h medium and 72h low; changing priority recalculates deadline.
- Internal notes, draft suggestions and AI evidence are hidden from customer ticket details.
- The support assistant only retrieves uploaded approved policies. Human agents can generate drafts without posting them publicly.

## Nonfunctional requirements
Role access is checked on the server; files are downloaded by authenticated ticket access. HTTP requests to the AI microservice are bounded by timeouts. AI generation failure returns explicitly labelled evidence, rather than fabricated answers. Index replacement handles files with the same filename. Source storage is local; run a single FastAPI process to avoid concurrent writers across processes.

## V4 operational entities
```mermaid
erDiagram
    USER ||--o{ CUSTOMER_ASSET : registers
    CUSTOMER_ASSET o|--o{ TICKET : relates
    USER ||--o{ SUPPORT_APPOINTMENT : requests
    USER o|--o{ SUPPORT_APPOINTMENT : confirms
    TICKET o|--o{ SUPPORT_APPOINTMENT : contextualizes
    USER o|--o{ STAFF_TASK : owns
    USER o|--o{ STAFF_TASK : creates
    TICKET o|--o{ STAFF_TASK : contextualizes
    HELP_ARTICLE {
      bigint id PK
      string title
      string category
      text body
      boolean published
    }
    SERVICE_INCIDENT {
      bigint id PK
      string service
      string title
      text message
      string status
    }
    REPLY_TEMPLATE {
      bigint id PK
      string title
      string category
      text body
    }
```

The operations module remains usable without FastAPI. PostgreSQL row locking serializes appointment confirmation attempts for the same staff member; SQLite is a local single-user demonstration database and is not a concurrency certification. Product reference ownership is self-reported. The customer-facing help center is deliberately separate from the approved RAG index. Use Django admin or React admin pages for moderation.

## V5 authorization architecture
React chooses the navigation and dashboard using the authenticated role. Django controls the data independently using authenticated tokens and scoped querysets. The administrator's metrics and roster are separate from personal agent metrics. Agent changes to assignments are explicitly denied. Customers may only see their own ticket conversation. The AI microservice remains private to Django and uses customer-approved policies; it does not authorize ticket access.
