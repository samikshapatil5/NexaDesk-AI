# Verified development checks

This report separates actual checks from features awaiting the student's local Gemini/Windows run.

## Results
- Django system check: passed.
- Initial migrations: successfully applied to a fresh SQLite database.
- Local demo seeding: successful.
- Django integration tests: 7 passed (login/roles, automatic routing, customer isolation, private notes and approved replies, rating, attachment isolation, admin and CSV reports).
- AI tests: 4 passed (actual model prediction, input validation, BM25 and FAISS index/search with deterministic **mock embeddings**, duplicate replacement and deletion, explicitly labelled retrieval-only answer).
- React Vite production build: passed.
- Browser smoke test using local Chromium: admin login and populated dashboard, selecting and posting a reply in an existing ticket, model evaluation screen, logout/customer login, customer ticket creation and actual Django-to-FastAPI ML inference with billing prediction. No page-level JavaScript errors observed on that flow.

## Classification experiment (actual local training)
1,296 synthetic samples; 972 train, 324 test, 54 training groups and 18 held-out groups. Seed 42. Models fitted/evaluated locally with scikit-learn 1.8.0 and Python 3.12. Metrics are not real-world accuracy estimates.

| Task | Logistic regression | Multinomial Naive Bayes | Linear SVM |
|---|---:|---:|---:|
| Category | 55.56% | 54.01% | 55.56% |
| Priority | 100% | 100% | 100% |
| Sentiment | 100% | 100% | 100% |

The training script calculates fresh metrics at setup. Priority/sentiment results are optimistic because phrase templates repeat. The deliberately lower category results show lack of diverse training data. No metric has been inserted as fake output in the frontend.

## Must verify on your computer
- Python 3.14 dependencies and PowerShell setup scripts (not executed on Windows here).
- Actual sentence-transformer model download and embeddings, Gemini calls with your own key/model/quota, full live RAG and 12-case retrieval benchmark.
- PostgreSQL connection if selected; actual SMTP delivery if configured.
- Additional browser coverage of all non-smoke-tested pages. The source is an academic prototype; no production security or load certification.

## V4 extension validation
- Django: migration 0002 generated and applied; system check passed.
- 12 Django integration tests passed, covering the 7 earlier core workflows and 5 additional operational suites: product isolation and ticket linkage, appointment confirmation/cancellation/conflict detection, staff task access and status updates, draft/published article isolation, incident/template permissions.
- React production build completed successfully.
- Browser checks completed for customer product registration, appointment request, help center article visibility, service status notices, admin appointment confirmation, task creation/movement across stages, and saved reply insertion in the ticket composer. No page-level JavaScript errors occurred in this flow. The five operational tests passed again after write-permission tightening. The previous V3 AI test results above are retained; AI code is unchanged in V4 and was not retrained or retested against a live Gemini connection during this extension.
- Limitations: no external conferencing provider, independent outage monitor, or third-party warranty verification; notices and meeting details are managed inside the application. Windows and PostgreSQL deployment still require local verification.

## V5 separate-portals validation
- Django system check passed and fresh SQLite migrations plus both demo seed commands completed.
- 19 Django integration tests passed: the 12 existing workflows (adapted to the stronger scopes) and seven dedicated role-isolation tests. Tested company vs personal analytics, administrator-only roster/CSV/ML evaluation, ticket access/assignment/reassignment, task isolation and self-assignment, appointment access/confirmation, read-only knowledge, draft isolation, customer access, and stale notification filtering.
- React Vite production build passed.
- Browser smoke test against the actual local React and Django application: administrator, agent and customer logins; different headings and navigation; administrator assignment control; narrower agent ticket list; no agent assignment select; no CSV export in personal performance; assigned-only task and appointment visibility; customer product registry. No browser page errors were recorded. This did not invoke live FastAPI/Gemini generation.
- ML/RAG code and training scripts are retained from V4. Metrics previously reported were computed on synthetic data; live Gemini quota, actual embedding download, Windows Python 3.14 dependency resolution and PostgreSQL connection still need verification in the student's own environment.
- The current project is a local academic demonstration, not a production security certification. Personal performance reports reflect current assigned tickets, not immutable historical ownership. The previous V4 hosted website is a separate browser-only preview and is not the V5 full-stack application.

## V6 NexaDesk frontend validation
- Vite production build: passed after the redesign and rebrand.
- Django test suite: all 19 tests passed; fresh SQLite migrations and demo seeding succeeded with the renamed demo password.
- Chromium smoke test against the live local Django API and React frontend: signed in as administrator, support agent and customer; verified the distinctive dashboard headings and admin-only navigation; opened the agent ticket inbox; signed out of each; tested customer mobile layout at 390 × 844 and expanded its navigation. No JavaScript page errors observed.
- Screenshots in `docs/screenshots/` are from the local demo seeded database, not a live company. The AI example on the login page is labelled as an example. V6 does not change the underlying AI pipeline. Live Gemini, PostgreSQL and Windows setup remain unverified for this release.
