# REST API reference
Base: http://127.0.0.1:8000/api/
Except register/login, all routes need Authorization: Token YOUR_TOKEN.

| Method | Path | Role / purpose |
|---|---|---|
| POST | register/ | Customer account (username/password/email) |
| POST | login/ | Login, token, role |
| POST | logout/ | Remove token |
| GET/POST | me/ | View / update profile |
| GET/POST | tickets/ | List permitted tickets / customer creates |
| GET | tickets/{id}/ | Detail + conversation |
| POST | tickets/{id}/reply/ | Public message or staff private note (body/internal) |
| POST | tickets/{id}/manage/ | Admin assignment; assigned agent/admin labels and status |
| POST | tickets/{id}/suggest/ | Staff draft only |
| POST | tickets/{id}/feedback/ | Owner of resolved ticket (rating/feedback) |
| POST | tickets/{id}/attach/ | Multipart file field |
| GET | tickets/{id}/files/{attachment_id}/ | Permission-protected download |
| GET | tickets/{id}/similar/ | Staff related tickets |
| GET/POST | agents/ | Administrator only: view and create agents |
| POST | agents/{id}/ | Superuser changes department/availability |
| GET | customers/ | Superuser customer directory |
| GET/POST | notifications/ | View alerts / mark all read |
| GET | analytics/ | Admin company-wide; agent own assigned tickets only |
| GET | report/ | Administrator CSV only |
| GET/POST/DELETE | documents/ | Staff read; admin uploads / deletes by ?source= |
| POST | knowledge-search/ | Staff retrieval playground (text/strategy) |
| GET | evaluation/ | Administrator classification comparison |
| POST | rag-evaluation/ | Administrator source retrieval benchmark |
| POST | assistant/ | Authenticated knowledge assistant |
FastAPI Swagger: http://127.0.0.1:8001/docs

## PowerShell examples
```powershell
$login = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/login/ -ContentType application/json -Body '{"username":"demo_customer","password":"NexaDesk!2026"}'
$headers = @{Authorization="Token $($login.token)"}
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/tickets/ -Headers $headers
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/tickets/ -Headers $headers -ContentType application/json -Body '{"subject":"Duplicate invoice","description":"Payment was charged twice. Please investigate."}'
```
AI service independent example:
```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/predict -ContentType application/json -Body '{"text":"My mobile application crashes. Please help."}'
```

## V4 service operations
All operations use Django token authentication. Use ISO-8601 timestamps with timezone offsets for appointment and task due dates.

| Method | Path | Role / purpose |
|---|---|---|
| GET/POST | assets/ | Customer's own product registry (product/reference/purchased_on/notes) |
| GET/PATCH/DELETE | assets/{id}/ | Own record only |
| POST | tickets/ | Optional asset ID must belong to requesting customer |
| GET/POST | appointments/ | Customer own / agent assigned / admin all schedules; customer requests (topic/starts_at/ticket) |
| POST | appointments/{id}/update_status/ | Owner cancels; staff confirms with meeting_details, cancels or completes |
| GET/POST | tasks/ | Admin all tasks; agents own tasks (title/description/assignee/ticket/due/status) |
| GET/PATCH | tasks/{id}/ | Admin all; agent assigned task only |
| GET/POST | articles/ | Published articles for customers; draft access admin only; admin creates |
| GET/PATCH/DELETE | articles/{id}/ | Read according to visibility; admin modifies/deletes |
| GET/POST | incidents/ | Authenticated read; admin creates manual service notice |
| GET/PATCH/DELETE | incidents/{id}/ | Authenticated read; admin modifies/deletes |
| GET/POST | templates/ | Staff read; admin creates |
| GET/PATCH/DELETE | templates/{id}/ | Staff read; admin modifies/deletes |

Example (authenticated customer):
```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/assets/ -Headers $headers -ContentType application/json -Body '{"product":"Business plan","reference":"DEMO-501","notes":"Sample product"}'
$next = (Get-Date).AddDays(2).ToUniversalTime().ToString("o")
$body = @{topic="Account setup"; starts_at=$next} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/appointments/ -Headers $headers -ContentType application/json -Body $body
```

Appointment status transitions: requested → confirmed or cancelled; confirmed → completed (at or after start) or cancelled; completed/cancelled terminal. Only the assigned agent or administrator completes a reservation. Administrators see the company schedule; agents see only assigned appointments. Meeting instructions are manually supplied; no external meeting API is called.

## V5 authorization matrix

| API resource | Administrator | Agent | Customer |
|---|---|---|---|
| tickets and nested actions | All | Assigned only | Own only; no private actions |
| analytics | Company incl. team metrics | Own aggregate metrics | Forbidden |
| agents/customers/report/evaluation | All authorized | Forbidden | Forbidden |
| documents | Read/upload/delete | Read/search | No document admin |
| tasks | All | Own assigned; self-assign only | Forbidden |
| appointments | All; confirm assigned agent | Assigned only | Own; request/cancel |
| articles | Draft + published; write | Published, read | Published, read |
| incidents | Read/write | Read | Read |
| templates | Read/write | Read | Forbidden |

An inaccessible object returns 404; admin-only operations return 403 for an authenticated agent. Notification ticket links are filtered to the current scope. An assignment change takes effect for subsequent requests. A linked appointment/task hides the ticket ID if the agent lacks access to that ticket. Metrics report current assignment, not historical per-agent attribution.
