"""
SearchPipeline — staged orchestration for AI venue search.

Extracted from the run_ai_search Celery task to separate orchestration
logic from the task entry point.
"""

import json
import logging

import openai
from django.db.models import Q
from pgvector.django import CosineDistance

from .models import Venue, SearchJob
from .prompts import RERANK_SYSTEM_PROMPT, build_rerank_tools
from .serializers import VenueSerializer

logger = logging.getLogger(__name__)

TOP_K = 8  
CHAT_MODEL = "gpt-4o"


class SearchPipeline:
    """
    Executes the AI venue search pipeline in discrete stages:

    1. Parse query  — LLM extracts structured filters from natural language
    2. SQL filter   — Django ORM narrows the candidate set
    3. Vector search — pgvector cosine-distance ranking
    4. LLM rerank   — second LLM call to rerank/filter candidates

    Usage::

        pipeline = SearchPipeline(job)
        pipeline.execute()
    """

    def __init__(self, job: SearchJob, *, openai_client=None):
        self.job = job
        if openai_client is None:
            from .tasks import openai_client as _default_client
            self.openai_client = _default_client
        else:
            self.openai_client = openai_client


    def execute(self):
        """Run the full search pipeline, updating the job in place."""
        from .tasks import parse_query_filters

        filters, semantic_query, is_venue_search, error_message = parse_query_filters(
            self.job.query, self.job.filters
        )

        if error_message:
            return self._fail_job(error_message)

        if not is_venue_search:
            return self._fail_job(
                "That doesn't look like a venue search. "
                "Please describe the type of event space you are looking for."
            )

        if filters != self.job.filters:
            self.job.filters = filters
            self.job.save(update_fields=["filters", "updated_at"])

        qs = self._apply_sql_filters(filters)
        if qs is None:
            return  

        sort_by = filters.get("sort_by")
        if sort_by:
            candidates = list(qs[:TOP_K])
            if not candidates:
                return self._fail_job("No venue embeddings found. Run: python manage.py embed_venues")
        else:
            candidates = self._vector_search(qs, semantic_query)
            if candidates is None:
                return 

        self._rerank(candidates)

    def _apply_sql_filters(self, filters: dict):
        """
        Build a Django ORM queryset from the merged filters.

        Returns the queryset, or None if no venues match (job is updated).
        """
        base_qs = Venue.objects.exclude(embedding=None)
        if not base_qs.exists():
            self._fail_job("No venue embeddings found. Run: python manage.py embed_venues")
            return None

        qs = base_qs
        if filters.get("name"):
            qs = qs.filter(name__icontains=filters["name"])

        city_filter = filters.get("cities") or (
            [filters["city"]] if filters.get("city") else None
        )
        if city_filter:
            city_q = Q()
            for c in city_filter:
                city_q |= Q(city__iexact=c)
            qs = qs.filter(city_q)
        if filters.get("min_capacity"):
            qs = qs.filter(capacity__gte=filters["min_capacity"])
        if filters.get("max_capacity"):
            qs = qs.filter(capacity__lte=filters["max_capacity"])
        if filters.get("min_price"):
            qs = qs.filter(price_per_day__gte=filters["min_price"])
        if filters.get("max_price"):
            qs = qs.filter(price_per_day__lte=filters["max_price"])

        if not qs.exists():
            self.job.status = SearchJob.Status.COMPLETE
            self.job.results = []
            self.job.error = "No venues match your query."
            self.job.save(update_fields=["status", "results", "error", "updated_at"])
            return None

        _sort_map = {
            "capacity_desc": "-capacity",
            "capacity_asc": "capacity",
            "price_desc": "-price_per_day",
            "price_asc": "price_per_day",
        }
        sort_by = filters.get("sort_by")
        if sort_by and sort_by in _sort_map:
            qs = qs.order_by(_sort_map[sort_by])

        return qs

    def _vector_search(self, qs, semantic_query: str):
        """
        Embed the semantic query and retrieve top-K candidates by cosine distance.

        Returns the list of candidate Venue objects, or None on failure.
        """
        from .tasks import get_embedding

        try:
            query_embedding = get_embedding(semantic_query)
        except openai.APITimeoutError:
            self._fail_job("AI search timed out while processing your query. Please try again.")
            return None
        except openai.RateLimitError:
            self._fail_job("AI service is currently busy. Please try again in a moment.")
            return None
        except openai.APIConnectionError:
            self._fail_job("Could not reach the AI service. Please check your connection and try again.")
            return None

        candidates = list(
            qs.annotate(distance=CosineDistance("embedding", query_embedding))
            .order_by("distance")[:TOP_K]
        )


        if not candidates:
            self._fail_job("No venue embeddings found. Run: python manage.py embed_venues")
            return None

        return candidates


    def _rerank(self, candidates: list):
        """
        Use a second LLM tool-call to rerank candidates and assemble final results.
        """
        valid_ids = [v.id for v in candidates]

        candidate_descriptions = "\n".join(
            f"ID:{v.id} | {v.name} | {v.city} | capacity:{v.capacity} "
            f"| ${v.price_per_day}/day | amenities:{','.join(v.amenities)}"
            for v in candidates
        )

        tools = build_rerank_tools(valid_ids)

        try:
            response = self.openai_client.chat.completions.create(
                model=CHAT_MODEL,
                messages=[
                    {"role": "system", "content": RERANK_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            f"Query: {self.job.query}\n\n"
                            f"Candidate venues:\n{candidate_descriptions}"
                        ),
                    },
                ],
                tools=tools,
                tool_choice={
                    "type": "function",
                    "function": {"name": "return_venue_matches"},
                },
                temperature=0.1,
                timeout=30,
            )
        except openai.APITimeoutError:
            self._fail_job("AI search timed out while ranking results. Please try again.")
            return
        except openai.RateLimitError:
            self._fail_job("AI service is currently busy. Please try again in a moment.")
            return
        except openai.APIConnectionError:
            self._fail_job("Could not reach the AI service. Please try again.")
            return

        tool_call = response.choices[0].message.tool_calls[0]
        args = json.loads(tool_call.function.arguments)
        matches = args.get("matches", [])

        venue_map = {v.id: v for v in candidates}
        results = []
        for match in matches:
            vid = match.get("venue_id")
            if vid not in venue_map:
                logger.warning("Unexpected venue_id %s in function call result — skipping", vid)
                continue
            results.append({
                "venue": VenueSerializer(venue_map[vid]).data,
                "explanation": match.get("explanation", ""),
            })

        filters = self.job.filters or {}

        sort_by = filters.get("sort_by")

        if not sort_by:
            has_max_price = bool(filters.get("max_price"))
            has_min_price = bool(filters.get("min_price"))
            has_min_cap   = bool(filters.get("min_capacity"))
            has_max_cap   = bool(filters.get("max_capacity"))

            if has_max_price and not has_min_price:
                sort_by = "price_asc"
            elif has_min_price and not has_max_price:
                sort_by = "price_desc"
            elif has_min_cap and not has_max_cap:
                sort_by = "capacity_desc"
            elif has_max_cap and not has_min_cap:
                sort_by = "capacity_asc" 

        logger.info(
            "[RERANK] job_filters=%r | resolved sort_by=%r | result_prices=%r",
            filters,
            sort_by,
            [r["venue"].get("price_per_day") for r in results],
        )

        if sort_by == "price_asc":
            results.sort(key=lambda r: float(r["venue"].get("price_per_day") or 0))
        elif sort_by == "price_desc":
            results.sort(key=lambda r: float(r["venue"].get("price_per_day") or 0), reverse=True)
        elif sort_by == "capacity_asc":
            results.sort(key=lambda r: int(r["venue"].get("capacity") or 0))
        elif sort_by == "capacity_desc":
            results.sort(key=lambda r: int(r["venue"].get("capacity") or 0), reverse=True)

        self.job.status = SearchJob.Status.COMPLETE
        self.job.results = results
        if not results:
            self.job.error = "No strong matches found for your query. Try different wording."
        self.job.save(update_fields=["status", "results", "error", "updated_at"])


    def _fail_job(self, error_message: str):
        """Mark the job as FAILED with the given error message."""
        self.job.status = SearchJob.Status.FAILED
        self.job.error = error_message
        self.job.save(update_fields=["status", "error", "updated_at"])
