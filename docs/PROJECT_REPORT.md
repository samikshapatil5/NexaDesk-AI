# NexaDesk AI — Final-year project synopsis and viva guide

## Abstract
NexaDesk AI is a customer support and resolution platform integrating conventional service-desk workflows with machine learning and retrieval-augmented generation. Customers can create support requests, attach evidence, communicate with agents, receive updates and evaluate completed service. Staff can route work, track status, maintain approved support policies, generate evidence-backed reply drafts and publish reviewed responses. Administrators can manage agents and measure operational performance. A separate FastAPI service provides ticket classification, semantic similarity, hybrid document retrieval and Gemini generation. The modular architecture supports independent evaluation of AI and business components.

## Problem definition
Manual support teams may struggle with repeated complaints, ambiguous urgency, lost conversations, inconsistent replies and poor visibility into workload. AI-only chatbots may answer beyond company policy and cannot replace a complete ticket workflow.

## Objectives
1. Centralize customer requests and conversations with role-controlled access.
2. Prioritize, categorize and route requests to a suitable department.
3. Preserve the agent's control of responses and escalation decisions.
4. Use company-approved knowledge to support accurate reply drafting.
5. Provide notification, attachment, feedback and audit facilities.
6. Evaluate several classification approaches and retrieval strategies.
7. Generate practical workload and resolution reports.

## Methodology
Use incremental development: authentication and database → ticket lifecycle → role dashboards → attachment and messaging → assignment and service monitoring → ML → RAG → testing and documentation. Compare algorithms under a consistent issue-group-based split. Evaluate retrieval on labelled question-to-source associations. Keep evidence separate from generated replies.

## Tools and technologies
React/Vite, Django/DRF, Python, FastAPI, SQLite or PostgreSQL, scikit-learn, Sentence Transformers, FAISS, Gemini, pytest. Plain responsive CSS and Lucide icons are used to keep frontend setup manageable.

## Scope
The application supports the helpdesk workflow for billing, technical, account, delivery, subscription and security requests. It does not execute actual refunds, account modifications in external systems or shipping changes. Demo emails are console-only by default.

## Viva questions and suggested answers
**Why use Django and FastAPI separately?** Django owns user access, relational records and transactional workflows. FastAPI serves specialized AI functionality independently so model processing can change without rewriting the business backend.

**Why does the application need a knowledge base?** A general-purpose model cannot be trusted to know specific company rules. RAG searches indexed policy text and sends relevant evidence with the question. It does not fine-tune Gemini.

**How are predictions generated?** TF-IDF converts labelled text into numerical features. Logistic regression predicts category, priority and sentiment. The dashboard exposes model probabilities and positively contributing features. Naive Bayes and Linear SVM serve as comparison baselines.

**Why is a 100% accuracy score on synthetic data not proof of production readiness?** Templates repeat and the corpus is fictional. Grouped splits reduce issue-level leakage, but reused urgency/sentiment phrases still make the tasks easier. A representative unseen real-world dataset is needed.

**Why hybrid retrieval?** BM25 captures exact words and identifiers. Semantic embeddings capture meaning. Reciprocal rank fusion combines rankings. Recall@4 and MRR measure source retrieval; neither proves answer correctness.

**How does human approval work?** The AI draft is stored separately from public messages. Only when a staff member explicitly sends a reviewed reply is it visible to the customer.

**What is the business value besides AI?** Ticket tracking, staff workload assignment, escalation, file evidence, conversations, audit trails, customer ratings, notifications and CSV reporting.

**What would you improve for production?** Secure deployments, internal/public document separation, background jobs, email ingestion, multi-tenant access, monitoring, password recovery and real-world evaluation.

## Resume description
After running and validating your own demonstration: Developed a role-based customer support platform with ticket lifecycle management, department-based routing, SLA tracking, conversations, attachments, customer satisfaction, notifications and analytics. Integrated a FastAPI service for NLP classification and hybrid retrieval with Gemini-assisted human-reviewed drafts. Evaluated three classifier approaches on a grouped synthetic benchmark. Avoid claiming production deployment or real-world accuracy unless separately validated.

## Extended service operations (V4)
The system also has conventional full-stack business modules beyond AIML:
1. Customer product and subscription reference registry, linked to support tickets.
2. Appointment booking, approval, conflict detection and status lifecycle with notification.
3. Staff follow-up tasks with assignment, deadline and board-based progress.
4. Searchable customer help center, governed by an administrator's publication workflow.
5. Service incident and maintenance notices with status management and customer visibility.
6. Reusable manual reply templates, complementing AI-generated responses.

**Viva:** What if the AI service is unavailable? These six modules use Django and its relational database only, so they remain useful. AI predictions and generated answers are optional to the actual service workflow. Explain the distinction between manually registered references and verified external product information, as well as curated articles versus retrieval evidence.

## V5 role separation
For the final demonstration, show administrator and agent dashboards side by side: the company overview includes customers, team workload and all service requests, while the agent overview includes only assigned requests, urgent cases, personal tasks, appointments and personal performance. Explain why hiding a navigation menu is not authorization: the backend filters querysets and explicitly denies privileged writes. A changed assignment takes effect on each new API request.
