import logging
import json
import datetime
from celery import shared_task
from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache

import openai

from .models import Venue, SearchJob, Shortlist
from .prompts import PARSE_TOOLS, PARSE_SYSTEM_PROMPT, build_parse_few_shot_examples

logger = logging.getLogger(__name__)

openai_client = openai.OpenAI(
    api_key=settings.OPENAI_API_KEY
    # base_url=settings.OPENAI_BASE_URL,
)

EMBEDDING_MODEL = "text-embedding-3-small"  
CHAT_MODEL = "gpt-4o"


def parse_query_filters(query: str, existing_filters: dict) -> tuple[dict, str, bool, str | None]:
    """
    Call the LLM to extract structured filters from a natural-language query.

    Returns:
        (merged_filters, semantic_query, is_venue_search, error_message)

    - merged_filters: LLM-parsed fields merged with existing_filters.
      existing_filters values ALWAYS win (UI-provided filters take precedence).
    - semantic_query: cleaned query with constraint phrases stripped, for use
      in the embedding step.
    - is_venue_search: True if the query appears to be searching for a venue.
    - error_message: A string containing an error message if the query cannot be fulfilled.

    On any error, falls back gracefully: returns (existing_filters, query, True, None)
    so the job continues unchanged.
    """
    try:
        messages = [
            {"role": "system", "content": PARSE_SYSTEM_PROMPT},
        ]
        messages.extend(build_parse_few_shot_examples())
        messages.append({"role": "user", "content": query})

        response = openai_client.chat.completions.create(
            model=CHAT_MODEL,
            messages=messages,
            tools=PARSE_TOOLS,
            tool_choice={"type": "function", "function": {"name": "extract_search_filters"}},
            temperature=0,
            timeout=15,
        )

        args = json.loads(response.choices[0].message.tool_calls[0].function.arguments)

        logger.info("Query parser: args=%s", args)


        llm_filters: dict = {}
        for field in ("name", "cities", "min_capacity", "max_capacity", "min_price", "max_price", "sort_by"):
            val = args.get(field)
            if val is not None:
                llm_filters[field] = val

        if "cities" in llm_filters and "cities" in existing_filters:
            llm_cities = llm_filters.pop("cities")
            ui_cities = existing_filters["cities"]
            seen = set()
            merged_cities = []
            for c in llm_cities + ui_cities:
                key = c.lower()
                if key not in seen:
                    seen.add(key)
                    merged_cities.append(c)
            existing_filters = {**existing_filters, "cities": merged_cities}

        for key in list(llm_filters.keys()):
            if key in existing_filters:
                llm_filters.pop(key)

        merged = {**llm_filters, **existing_filters}

        semantic_query = args.get("semantic_query", "").strip() or query
        is_venue_search = args.get("is_venue_search", True)
        error_message = args.get("error_message")

        logger.info(
            "Query parser: llm_filters=%s, merged=%s, semantic_query=%r, is_venue_search=%s, error_message=%r",
            llm_filters,
            merged,
            semantic_query,
            is_venue_search,
            error_message,
        )
        return merged, semantic_query, is_venue_search, error_message

    except (openai.OpenAIError, KeyError, json.JSONDecodeError, IndexError) as exc:
        logger.warning(
            "parse_query_filters failed (%s: %s) — falling back to original filters",
            type(exc).__name__,
            exc,
        )
        return existing_filters, query, True, None


def get_embedding(text: str) -> list[float]:
    """Call OpenAI embeddings API and return the vector."""
    response = openai_client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
    )
    return response.data[0].embedding


@shared_task(bind=True, max_retries=2, default_retry_delay=5)
def run_ai_search(self, job_id: str):
    """
    Celery entry point for the async AI venue search pipeline.

    Delegates all orchestration to SearchPipeline. This task only handles
    job lookup and unexpected-exception retries.
    """
    from .search_pipeline import SearchPipeline

    try:
        job = SearchJob.objects.get(id=job_id)
    except SearchJob.DoesNotExist:
        logger.error("SearchJob %s not found", job_id)
        return

    try:
        SearchPipeline(job).execute()
    except Exception as exc:
        logger.error("Unexpected error for job %s: %s", job_id, exc)
        job.status = SearchJob.Status.FAILED
        job.error = "Something went wrong. Please try again."
        job.save(update_fields=["status", "error", "updated_at"])
        raise self.retry(exc=exc)


@shared_task
def send_shortlist_summary(user_id: int):
    """
    Generates and logs a shortlist summary 'email'.
    Idempotent: fires at most once per calendar day per user via cache key.
    Swap logger.info() for send_mail() to enable real delivery.
    """
    cache_key = f"shortlist_summary_sent:{user_id}:{datetime.date.today().isoformat()}"

    if cache.get(cache_key):
        logger.info("Shortlist summary already sent today for user %s — skipping", user_id)
        return

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.error("User %s not found for shortlist summary", user_id)
        return

    shortlist = (
        Shortlist.objects.filter(user=user).select_related("venue").order_by("-created_at")
    )

    if shortlist.count() < 3:
        return

    lines = [f"Dear {user.username},", "", "Your shortlisted venues:", ""]
    for item in shortlist:
        v = item.venue
        lines.append(f"  • {v.name} — {v.city} — ${v.price_per_day}/day")

    lines += ["", "Log in to Venuefinder to manage your shortlist.", ""]
    email_body = "\n".join(lines)

    logger.info(
        "=== SHORTLIST SUMMARY EMAIL ===\nTo: %s\nSubject: Your Venuefinder Shortlist\n\n%s",
        user.email or user.username,
        email_body,
    )

    now = datetime.datetime.now()
    seconds_until_midnight = (
        datetime.datetime.combine(
            now.date() + datetime.timedelta(days=1), datetime.time()
        )
        - now
    ).seconds
    cache.set(cache_key, True, timeout=seconds_until_midnight)
