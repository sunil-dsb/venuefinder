# Venuefinder

Find and shortlist event venues using keyword filters or AI natural-language search.

**Stack:** Django + DRF · PostgreSQL · Celery + Redis · OpenAI API · React + Tailwind

---

## Quick Start

```bash
git clone https://github.com/sunil-dsb/venue-finder
cd venue-selector
cp .env.example .env
# Add your OPENAI_API_KEY to .env
docker compose up --build
```

*(Note: The database is automatically migrated and seeded with 22 venues during `docker compose up` via `loaddata` and a custom `embed_venues` command).*

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/api/
- Django Admin: http://localhost:8000/admin/ (username: admin, password: admin)

---

## Features

| Feature | Detail |
|---|---|
| Venue listing | 22 seeded UK venues with pagination across both search and shortlist views |
| Keyword filters | Vertically stacked filters for city, min/max capacity, and max price/day |
| AI search | Natural-language query → **LLM query parser** (with strict intent validation) → SQL hard filters → vector search → gpt-4o rerank |
| Shortlist | Per-user shortlist with add/remove, persisted in PostgreSQL |
| Venue details | Modal component displaying rich venue information upon clicking a card |
| Auth | JWT via simplejwt — register + login in the UI |
| Summary email | Celery task logs a shortlist summary when ≥3 venues shortlisted (once/day per user) |

---

## API Reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/token/` | No | Obtain JWT tokens |
| POST | `/api/token/refresh/` | No | Refresh access token |
| POST | `/api/register/` | No | Create account |
| GET | `/api/venues/` | No | List venues (filterable) |
| GET | `/api/venues/{id}/` | No | Venue detail |
| POST | `/api/venues/{id}/shortlist/` | Yes | Add to shortlist |
| DELETE | `/api/venues/{id}/shortlist/` | Yes | Remove from shortlist |
| GET | `/api/shortlist/` | Yes | Get user shortlist |
| POST | `/api/venues/search/` | No | Start AI search job |
| GET | `/api/venues/search/{job_id}/` | No | Poll AI search job |

### Filter params for `GET /api/venues/`

- `city` — case-insensitive match
- `min_capacity`, `max_capacity`
- `max_price`

---

## Running Tests

```bash
docker compose exec backend python manage.py test venues
```

---

## Key Decisions and Tradeoffs

**Auth:** JWT via `djangorestframework-simplejwt`. It's a standard, quick-to-implement auth strategy that works well out-of-the-box for SPAs. In a production B2B setting, cookie-based session auth might be preferred to mitigate XSS risks, but JWT allows for rapid development and stateless API design.

**AI Architecture:** The AI search implements a four-stage pipeline:

1. **Query Pre-Processor (`parse_query_filters`):** Before any DB or embedding work, the raw natural-language query is sent to `gpt-4o` via strict function calling (`temperature=0`) to extract hard constraints into structured JSON — `city`, `min_capacity`, `max_capacity`, `max_price` — plus a *cleaned semantic query* with those constraint phrases stripped. The parser includes strict intent validation to prevent hallucinated numerical constraints (e.g. interpreting a "100km radius" as a capacity limit). This solves a fundamental weakness of pure vector search: a query like *"under $1000 for 50 people in London"* could return a $1200 venue because the embedding captures a *"cheap London large-group"* vibe rather than the actual price. By surfacing the constraint to the SQL layer, the price ceiling becomes a hard database guarantee.
   - Any filters already set via the UI take precedence over LLM-parsed values.
   - If the LLM call fails for any reason, the task logs a warning and continues with the original filters unchanged — the search job never fails because of this step alone.
   - The merged filters are persisted back to `SearchJob.filters` for full observability.

2. **SQL Pre-filter:** The LLM-extracted (and UI-merged) filters are applied as SQL `WHERE` clauses on the venue pool *before* the vector search runs. Only venues that genuinely satisfy the hard constraints enter the next stage.

3. **Vector Search:** The *cleaned semantic query* (e.g. `"conference room with AV"` after stripping `"under $1000 in London"`) is embedded via `text-embedding-3-small`. `pgvector` computes cosine distance on the already-filtered pool to retrieve the top 8 candidates. Using the cleaned query gives the embedding a purer semantic signal, free from numeric noise.

4. **LLM Rerank:** The candidates are passed to `gpt-4o` with a strict function-calling schema that enforces returning *only* valid venue IDs from the candidate pool, along with plain-English explanations. This eliminates hallucinations and surfaces the best 5 results with reasoning the user can read.

**Caching Strategy:** No caching is currently implemented for the AI search endpoint. While caching exact query strings or embeddings could save latency and API costs, the dynamic nature of potential hard constraints (and the risk of serving stale results if venue details update) meant the added complexity of cache invalidation wasn't justified for this scoped mini-project.

The `POST /api/venues/search/` endpoint is fully async — it creates a `SearchJob` record and immediately returns `202 Accepted` with a `job_id`. The frontend polls every 2 seconds until `status` is `complete` or `failed`.

**Idempotency Rule:** When a user shortlists their 3rd venue, `send_shortlist_summary` is queued. A Redis cache key (`shortlist_summary_sent:{user_id}:{date}`) ensures the summary email is only logged *once per calendar day per user*. This strikes a balance between notifying the user of their milestone and avoiding spam if they rapidly add/remove venues. The task currently uses `logger.info` to "send" the email — this can easily be swapped for `django.core.mail.send_mail` connected to SendGrid/SES for real delivery.

---

## What I'd add or change for production

- **Email Delivery Implementation:** To move from the current `logger.info` mock to actual email delivery in production, I would:
  1. **Integrate an ESP:** Install `django-anymail` and configure Django's `EMAIL_BACKEND` to use a transactional provider like SendGrid, Postmark, or Amazon SES using API keys stored in environment variables.
  2. **Template Rendering:** Instead of concatenating strings, I would use Django's `render_to_string` to compile a proper HTML email template (using MJML or a similar framework for responsive design) along with a plain-text fallback, injecting the shortlisted venue data into the context.
  3. **Async Dispatch:** Update the `send_shortlist_summary` Celery task to use `django.core.mail.EmailMultiAlternatives` to dispatch the rendered email. Since the task is already decoupled from the request/response cycle via Celery, this external network call will not impact user-facing API latency.
  4. **Failure Handling:** Configure the Celery task with exponential backoff (`autoretry_for=(Exception,), retry_backoff=True`) to handle transient ESP API timeouts or rate limits gracefully without permanently dropping the summary email.
- **Robust Auth:** Switch to HTTP-only cookies for session management to reduce XSS vulnerabilities, and add social SSO (Google/Microsoft).
- **Monitoring & APM:** Integrate Sentry to track backend exceptions and Celery task failures.
- **Redis Query Cache:** Cache normalized AI search queries, parsed filters, embeddings, or final rerank results in Redis with a short TTL. This would avoid repeated OpenAI API calls for identical or near-identical searches, reducing latency and API cost while keeping results fresh enough for venue updates.
- **Improved Vector Search:** Switch from exact nearest-neighbor search to an index (e.g. HNSW) in `pgvector` as the venue database grows, and refine the embedding chunking strategy.
- **CI/CD:** Add GitHub Actions for running tests, linting, and building/pushing Docker images.

---

## What I cut for time

- **Advanced UI Polish:** The frontend is clean but lacks complex transitions, empty states, skeleton loaders, and a responsive mobile-first navigation drawer.
- **Comprehensive Testing:** Only critical paths (like the AI search and shortlist logic) would ideally be tested; unit tests for every serializer, component, and edge case were omitted to focus on core functionality.
- **Granular Error Handling:** While critical paths (like AI parser failures) now provide clear, actionable feedback, more nuanced error handling across the entire frontend (e.g. specific toast notifications for all network edge cases) was skipped.
- **Complex Venue Data Model:** Amenities are currently a simple `ArrayField`. A robust relational `Amenity` model with M2M links would be better for complex querying but adds overhead.

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | Yes | Your OpenAI API key |
| `DJANGO_SECRET_KEY` | No | Django secret (has dev default) |
| `DEBUG` | No | `True` in dev, `False` in prod |
| `DATABASE_URL` | No | Set automatically by docker-compose |
| `REDIS_URL` | No | Set automatically by docker-compose |
