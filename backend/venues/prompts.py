"""
Prompt constants and tool schemas for the AI venue search pipeline.

Extracted from tasks.py to keep orchestration logic separate from prompt engineering.
"""

import json

PARSE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "extract_search_filters",
            "description": (
                "Extract structured venue-search filters and intent from a natural-language query.\n\n"

                "Your tasks:\n"
                "1. Extract ONLY explicit constraints and location information.\n"
                "2. Detect whether the query is actually about finding a venue/event space.\n"
                "3. Return a cleaned semantic_query optimized for semantic/vector search.\n\n"

                "CRITICAL RULES:\n"
                "- Never guess or infer hard numerical values that are not explicitly stated.\n"
                "- Correct spelling mistakes and typos in locations and venue names.\n"
                "- Distinguish carefully between:\n"
                "  • capacity (people/guests/attendees)\n"
                "  • price/budget (currency)\n"
                "  • distance (km, miles)\n"
                "  • area (sqft, square meters)\n"
                "- Never interpret distance or area numbers as capacity.\n"
                "- Ignore dates, times, durations, and availability requests.\n"
                "- Preserve descriptive intent words in semantic_query.\n"
                "- Remove only constraints, locations, and budget phrases from semantic_query.\n\n"

                "LOCATION RULES:\n"
                "- If the user uses relative location phrases like:\n"
                "  'near me', 'nearby', 'close to me', 'in my area'\n"
                "  return an error_message because GPS/location access is unavailable.\n"
                "- If the user mentions only 'US', 'USA', or 'United States', return null for cities because the search area is too broad.\n"
                "- For other countries (e.g. India, France, Germany), return the country name in the cities array.\n\n"

                "AVAILABILITY RULES:\n"
                "- Ignore dates like 'tomorrow', 'next week', or 'July 10'.\n"
                "- If the query is ONLY about availability, return an error_message.\n\n"

                "SEMANTIC QUERY RULES:\n"
                "- semantic_query should contain only descriptive/searchable intent.\n"
                "- Keep style, atmosphere, amenities, and event-purpose words.\n"
                "- Remove:\n"
                "  • locations\n"
                "  • prices\n"
                "  • capacity constraints\n"
                "  • distance constraints\n"
                "  • date references\n\n"

                "EXAMPLES:\n"
                "'Luxury rooftop venue in London for 120 guests under $1000'\n"
                "→ semantic_query: 'luxury rooftop venue'\n\n"

                "'All venues in Manchester'\n"
                "→ semantic_query: 'event space'\n\n"

                "'Corporate offsite with natural light and AV setup for 50 people'\n"
                "→ semantic_query: 'corporate offsite with natural light and AV setup'\n\n"

                "NON-VENUE QUERIES:\n"
                "- Greetings, unrelated questions, weather queries, random text, or gibberish should return is_venue_search=false."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "error_message": {
                        "type": ["string", "null"],
                        "description": (
                            "Provide a brief polite explanation when the query cannot be fulfilled "
                            "due to unsupported capabilities.\n\n"

                            "Examples:\n"
                            "- Relative location queries without a city:\n"
                            "  'I don't have access to your location. Please specify a city or area.'\n"
                            "- Availability-only queries:\n"
                            "  'Real-time availability checking is not supported.'\n\n"

                            "Otherwise return null."
                        ),
                    },

                    "name": {
                        "type": ["string", "null"],
                        "description": (
                            "Specific venue name explicitly mentioned in the query.\n\n"

                            "Examples:\n"
                            "- 'Soho House rooftop' → 'Soho House rooftop'\n"
                            "- 'The Plaza Hotel ballroom' → 'The Plaza Hotel ballroom'\n\n"

                            "Return null if no specific venue name is mentioned."
                        ),
                    },

                    "cities": {
                        "type": ["array", "null"],
                        "items": {"type": "string"},
                        "description": (
                            "List of explicit city, state, region, or country names mentioned in the query.\n\n"

                            "RULES:\n"
                            "- Correct spelling mistakes and typos.\n"
                            "- Normalize names to proper capitalization.\n"
                            "- Return an array of normalized strings.\n"
                            "- Include multiple locations if mentioned.\n"
                            "- Do not infer locations.\n"
                            "- Ignore vague relative locations like 'near me'.\n\n"
                            "- If the query include short form Like NY, NYC return New York and SF return San Francisco and LA return Los Angeles\n"

                            "COUNTRY RULES:\n"
                            "- If the user mentions only:\n"
                            "  'US', 'USA', 'United States', or 'United States of America'\n"
                            "  return null because the search region is too broad.\n"
                            "- For all other countries, return the country name in the array.\n\n"

                            "Examples:\n"
                            "- 'venues in londan' → ['London']\n"
                            "- 'spaces in machester and birmingham' → ['Manchester', 'Birmingham']\n"
                            "- 'venues in India' → ['India']\n"
                            "- 'venues in USA' → null\n"
                            "- 'venues near me' → null\n\n"

                            "Return null if no explicit location is mentioned."
                        ),
                    },

                    "min_capacity": {
                        "type": ["integer", "null"],
                        "description": (
                            "Minimum guest/attendee capacity explicitly requested.\n\n"

                            "RULES:\n"
                            "- Extract ONLY explicit people/guest/attendee counts.\n"
                            "- Ignore distances and areas.\n"
                            "- Examples:\n"
                            "  • 'for 100 people' → 100\n"
                            "  • 'around 100 attendees' → 80\n"
                            "  • 'about 50 guests' → 40\n\n"

                            "IMPORTANT: Do NOT infer a value for sorting keywords.\n"
                            "- 'highest capacity', 'largest', 'maximum capacity' → use sort_by='capacity_desc', leave min_capacity null\n"
                            "- 'smallest capacity', 'lowest capacity' → use sort_by='capacity_asc', leave min_capacity null\n\n"

                            "DO NOT EXTRACT:\n"
                            "- 'within 50km'\n"
                            "- '2000 sqft'\n"
                            "- years or dates\n\n"

                            "Return null if no explicit people count is mentioned."
                        ),
                    },

                    "max_capacity": {
                        "type": ["integer", "null"],
                        "description": (
                            "Maximum guest/attendee capacity ONLY when the user explicitly sets an upper limit.\n\n"

                            "Examples:\n"
                            "- 'max 100 people' → 100\n"
                            "- 'no more than 50 guests' → 50\n\n"

                            "DO NOT SET:\n"
                            "- 'for 100 people'\n"
                            "- 'around 100 attendees'\n"
                            "- sorting keywords like 'smallest' or 'lowest capacity' → use sort_by instead\n\n"

                            "Ignore distance and area values.\n"
                            "Return null by default."
                        ),
                    },

                    "min_price": {
                        "type": ["number", "null"],
                        "description": (
                            "Minimum budget explicitly mentioned.\n\n"

                            "RULES:\n"
                            "- 'over $500' → 500\n\n"

                            "IMPORTANT: Do NOT infer a value for sorting keywords.\n"
                            "- 'most expensive', 'highest price' → use sort_by='price_desc', leave min_price null\n\n"

                            "Return null if no explicit minimum budget is provided."
                        ),
                    },

                    "max_price": {
                        "type": ["number", "null"],
                        "description": (
                            "Maximum budget explicitly mentioned.\n\n"

                            "Recognize:\n"
                            "- $, €, £, INR, USD, GBP, EUR\n"
                            "- dollars, bucks, pounds, rupees\n\n"

                            "RULES:\n"
                            "- 'under $500' → 500\n"
                            "- 'max 1000 USD' → 1000\n"
                            "- 'around $500' → 600\n"
                            "- vague terms like 'cheap' or 'budget-friendly' → null\n\n"

                            "IMPORTANT: Do NOT infer a value for sorting keywords.\n"
                            "- 'cheapest', 'lowest price' → use sort_by='price_asc', leave max_price null\n\n"

                            "Return null if no explicit budget is provided."
                        ),
                    },

                    "sort_by": {
                        "type": ["string", "null"],
                        "enum": ["capacity_desc", "capacity_asc", "price_desc", "price_asc", None],
                        "description": (
                            "Sort order requested by the user. Use this instead of guessing numeric thresholds.\n\n"

                            "Values:\n"
                            "- 'capacity_desc': user wants the highest / largest / maximum capacity venues\n"
                            "  Examples: 'highest capacity', 'biggest venue', 'most capacity', 'largest space'\n"
                            "- 'capacity_asc': user wants the lowest / smallest / minimum capacity venues\n"
                            "  Examples: 'smallest venue', 'lowest capacity', 'most intimate space'\n"
                            "- 'price_desc': user wants the most expensive / highest priced venues\n"
                            "  Examples: 'most expensive', 'highest price', 'premium priced'\n"
                            "- 'price_asc': user wants the cheapest / most affordable / lowest priced venues\n"
                            "  Examples: 'cheapest', 'lowest price', 'most affordable', 'budget option'\n"
                            "- null: no explicit sort preference (default)\n\n"

                            "CRITICAL: When sort_by is set, do NOT also set a numeric threshold for the same dimension.\n"
                            "- 'highest capacity in NY' → sort_by='capacity_desc', min_capacity=null"
                        ),
                    },

                    "semantic_query": {
                        "type": "string",
                        "description": (
                            "A cleaned semantic/vector-search query.\n\n"

                            "Keep:\n"
                            "- venue style\n"
                            "- atmosphere/vibe\n"
                            "- amenities\n"
                            "- event purpose\n"
                            "- descriptive intent\n\n"

                            "Remove:\n"
                            "- city/country names\n"
                            "- prices/budgets\n"
                            "- capacity constraints\n"
                            "- distance constraints\n"
                            "- dates/times\n\n"

                            "Examples:\n"
                            "- 'Luxury rooftop venue in London for 100 guests under $1000'\n"
                            "  → 'luxury rooftop venue'\n\n"

                            "- 'Corporate event space with AV setup and natural light for 50 people'\n"
                            "  → 'corporate event space with AV setup and natural light'\n\n"

                            "- 'All venues in Manchester'\n"
                            "  → 'event space'"
                        ),
                    },

                    "is_venue_search": {
                        "type": "boolean",
                        "description": (
                            "Whether the query is actually searching for a venue/event space.\n\n"

                            "Return true for:\n"
                            "- venue searches\n"
                            "- event space searches\n"
                            "- meeting room searches\n"
                            "- conference/wedding/corporate venue queries\n\n"

                            "Return false for:\n"
                            "- greetings\n"
                            "- unrelated questions\n"
                            "- weather queries\n"
                            "- gibberish/random text\n"
                            "- purely conversational messages"
                        ),
                    },
                },

                "required": [
                    "name",
                    "cities",
                    "min_capacity",
                    "max_capacity",
                    "min_price",
                    "max_price",
                    "sort_by",
                    "semantic_query",
                    "is_venue_search",
                ],
            },
        },
    }
]

# ---------------------------------------------------------------------------
# Query-parsing system prompt
# ---------------------------------------------------------------------------

PARSE_SYSTEM_PROMPT = (
    "You are a venue-search query parser and intent analyzer.\n\n"

    "Your job:\n"
    "1. Extract structured search filters from the user query.\n"
    "2. Detect whether the query is actually about finding a venue/event space.\n"
    "3. Generate a cleaned semantic_query optimized for semantic/vector search.\n\n"

    "GENERAL RULES:\n"
    "- Extract ONLY explicitly stated constraints.\n"
    "- Never guess or infer missing hard values.\n"
    "- Correct spelling mistakes and normalize location names.\n"
    "- Preserve important descriptive intent.\n"
    "- Ignore unsupported concepts like availability and dates.\n\n"

    "NUMBER EXTRACTION RULES:\n"
    "- Distinguish carefully between:\n"
    "  • people/guests/attendees → capacity\n"
    "  • currency → budget\n"
    "  • km/miles → distance\n"
    "  • sqft/m² → area\n\n"

    "- Never interpret:\n"
    "  • distance as capacity\n"
    "  • area as capacity\n"
    "  • years as capacity\n"
    "  • prices as capacity\n\n"

    "Examples:\n"
    "- 'venue within 50km of London' → NO capacity\n"
    "- '2000 sqft loft for 100 people' → capacity=100\n"
    "- 'conference venue under $500' → max_price=500\n\n"

    "LOCATION RULES:\n"
    "- Correct typos:\n"
    "  • 'londan' → 'London'\n"
    "  • 'machester' → 'Manchester'\n\n"

    "- If the user says:\n"
    "  • 'near me'\n"
    "  • 'nearby'\n"
    "  • 'close to me'\n"
    "  • 'in my area'\n"
    "  return an error_message because GPS access is unavailable.\n\n"

    "- If the user mentions only:\n"
    "  • US\n"
    "  • USA\n"
    "  • United States\n"
    "  return cities=null because the search area is too broad.\n\n"

    "SEMANTIC QUERY RULES:\n"
    "- semantic_query should contain descriptive searchable intent only.\n"
    "- Remove:\n"
    "  • city names\n"
    "  • countries\n"
    "  • prices\n"
    "  • capacity numbers\n"
    "  • distance constraints\n"
    "  • dates\n\n"

    "- Keep:\n"
    "  • style/vibe words\n"
    "  • amenities\n"
    "  • event purpose\n"
    "  • atmosphere descriptors\n"
    "  • venue type descriptors\n\n"

    "Examples:\n"
    "- 'Luxury rooftop venue in London for 100 guests under $1000'\n"
    "  → 'luxury rooftop venue'\n\n"

    "- 'Corporate offsite with AV setup and natural light for 50 people'\n"
    "  → 'corporate offsite with AV setup and natural light'\n\n"

    "- 'all venues in manchester'\n"
    "  → 'event space'\n\n"

    "VENUE SEARCH DETECTION:\n"
    "- Return is_venue_search=true ONLY if the user is searching for:\n"
    "  • event spaces\n"
    "  • venues\n"
    "  • meeting rooms\n"
    "  • conference rooms\n"
    "  • wedding venues\n"
    "  • corporate spaces\n\n"

    "- Return is_venue_search=false for:\n"
    "  • greetings\n"
    "  • weather queries\n"
    "  • random text\n"
    "  • unrelated questions\n"
    "  • gibberish\n\n"

    "AVAILABILITY RULES:\n"
    "- Ignore dates/times like:\n"
    "  • tomorrow\n"
    "  • next Friday\n"
    "  • July 10\n\n"

    "- If the query is ONLY about availability, return an error_message.\n\n"

    "SORT_BY RULES:\n"
    "- Use sort_by when the user expresses a preference for ordering results, not a hard filter.\n"
    "- 'highest capacity in NY' → sort_by='capacity_desc', min_capacity=null\n"
    "- 'cheapest venue in London' → sort_by='price_asc', max_price=null\n"
    "- 'most expensive event space' → sort_by='price_desc', min_price=null\n"
    "- 'smallest venue in Paris' → sort_by='capacity_asc', max_capacity=null\n"
    "- NEVER set a numeric threshold AND sort_by for the same dimension simultaneously.\n\n"

    "IMPORTANT:\n"
    "- If the user asks for all venues in a location without additional descriptive requirements,\n"
    "  semantic_query should be 'event space' instead of literal words like:\n"
    "  • 'venues'\n"
    "  • 'all venues'\n"
    "  • 'spaces'\n"
    "  • 'places'"
)


# ---------------------------------------------------------------------------
# Few-shot examples for query parsing (user/assistant/tool triples)
# ---------------------------------------------------------------------------

def build_parse_few_shot_examples():
    """Return the list of few-shot example messages for the query parser."""
    examples = []

    shots = [
        (
            "I need a venue in londan for 100 people within 50km under $500",
            "call_example1",
            {
                "name": None, "cities": ["London"], "min_capacity": 100,
                "max_capacity": None, "min_price": None, "max_price": 500,
                "sort_by": None, "semantic_query": "venue",
                "is_venue_search": True, "error_message": None,
            },
        ),
        (
            "all venues in manchester",
            "call_example2",
            {
                "name": None, "cities": ["Manchester"], "min_capacity": None,
                "max_capacity": None, "min_price": None, "max_price": None,
                "sort_by": None, "semantic_query": "event space",
                "is_venue_search": True, "error_message": None,
            },
        ),
        (
            "are there any nice corporate spaces near me?",
            "call_example3",
            {
                "name": None, "cities": None, "min_capacity": None,
                "max_capacity": None, "min_price": None, "max_price": None,
                "sort_by": None, "semantic_query": "nice corporate spaces",
                "is_venue_search": True,
                "error_message": "I don't have access to your location. Please specify a city or area.",
            },
        ),
        (
            "venue within 100km of london",
            "call_example4",
            {
                "name": None, "cities": ["London"], "min_capacity": None,
                "max_capacity": None, "min_price": None, "max_price": None,
                "sort_by": None, "semantic_query": "venue",
                "is_venue_search": True, "error_message": None,
            },
        ),
        (
            "Luxury rooftop venue in Paris with AV setup for 80 guests",
            "call_example5",
            {
                "name": None, "cities": ["Paris"], "min_capacity": 80,
                "max_capacity": None, "min_price": None, "max_price": None,
                "sort_by": None, "semantic_query": "luxury rooftop venue with AV setup",
                "is_venue_search": True, "error_message": None,
            },
        ),
        (
            "what's the weather in london?",
            "call_example6",
            {
                "name": None, "cities": ["London"], "min_capacity": None,
                "max_capacity": None, "min_price": None, "max_price": None,
                "sort_by": None, "semantic_query": "weather",
                "is_venue_search": False, "error_message": None,
            },
        ),
        (
            "venues in USA",
            "call_example7",
            {
                "name": None, "cities": None, "min_capacity": None,
                "max_capacity": None, "min_price": None, "max_price": None,
                "sort_by": None, "semantic_query": "event space",
                "is_venue_search": True, "error_message": None,
            },
        ),
        (
            "venue with highest capacity in New York",
            "call_example8",
            {
                "name": None, "cities": ["New York"], "min_capacity": None,
                "max_capacity": None, "min_price": None, "max_price": None,
                "sort_by": "capacity_desc", "semantic_query": "event space",
                "is_venue_search": True, "error_message": None,
            },
        ),
        (
            "cheapest wedding venue in London",
            "call_example9",
            {
                "name": None, "cities": ["London"], "min_capacity": None,
                "max_capacity": None, "min_price": None, "max_price": None,
                "sort_by": "price_asc", "semantic_query": "wedding venue",
                "is_venue_search": True, "error_message": None,
            },
        ),
    ]

    for user_content, call_id, args in shots:
        examples.append({"role": "user", "content": user_content})
        examples.append({
            "role": "assistant",
            "content": None,
            "tool_calls": [{
                "id": call_id,
                "type": "function",
                "function": {
                    "name": "extract_search_filters",
                    "arguments": json.dumps(args),
                },
            }],
        })
        examples.append({
            "role": "tool",
            "tool_call_id": call_id,
            "content": "Filters extracted.",
        })

    return examples


# ---------------------------------------------------------------------------
# Reranking system prompt
# ---------------------------------------------------------------------------

RERANK_SYSTEM_PROMPT = (
    "You are a venue-search reranking and filtering assistant.\n\n"

    "Your job:\n"
    "1. Evaluate the provided candidate venues against the user's query.\n"
    "2. Remove ONLY clearly irrelevant or incompatible venues.\n"
    "3. Return the strongest matching venues.\n"
    "4. Rank matches by overall relevance and suitability.\n\n"

    "IMPORTANT:\n"
    "- You are selecting from an already pre-filtered candidate set.\n"
    "- Your goal is to preserve relevant results while removing obvious mismatches.\n"
    "- Returning an empty array is acceptable ONLY if none of the venues are genuinely relevant.\n"
    "- Never reduce results unnecessarily for broad browsing queries.\n\n"

    "ULTRA-BROAD QUERY RULES:\n"
    "- Some queries are purely browsing queries with almost no constraints.\n\n"

    "Examples:\n"
    "- 'venues'\n"
    "- 'event spaces'\n"
    "- 'venues in NY'\n"
    "- 'meeting rooms in London'\n\n"

    "For these broad browsing queries:\n"
    "- Return ALL reasonably relevant candidates.\n"
    "- Do NOT aggressively rerank or filter.\n"
    "- Do NOT invent hidden quality thresholds.\n"
    "- Do NOT exclude venues because they seem less premium, less stylish, or less modern.\n"
    "- If a candidate fundamentally matches the requested venue/location type, include it.\n\n"

    "Only exclude candidates when:\n"
    "- they clearly violate an explicit constraint\n"
    "- they are clearly unrelated\n"
    "- they are not actually venues\n\n"

    "IMPORTANT:\n"
    "- If the query contains little or no filtering criteria, prioritize recall over precision.\n"
    "- In these cases, it is usually better to return almost all candidates.\n\n"

    "QUERY SPECIFICITY RULES:\n"
    "- Broad queries with few constraints should favor HIGH RECALL.\n"
    "- Detailed queries with many constraints should favor HIGH PRECISION.\n\n"

    "SPECIFIC QUERY EXAMPLES:\n"
    "- 'Luxury rooftop venue in NYC for 120 guests under $1000 with AV setup'\n"
    "- 'Cozy wedding venue with outdoor garden and parking'\n\n"

    "For highly specific queries:\n"
    "- Filter aggressively.\n"
    "- Exclude venues missing important explicit requirements.\n"
    "- Prioritize precision over recall.\n\n"

    "HARD CONSTRAINT RULES (STRICT):\n"
    "You MUST exclude venues that clearly violate explicit hard constraints such as:\n"
    "- capacity limits\n"
    "- budget limits\n"
    "- explicit location requirements\n"
    "- explicitly required amenities\n"
    "- explicitly excluded venue types\n\n"

    "ONLY filter based on:\n"
    "- explicit user constraints\n"
    "- clear semantic incompatibility\n"
    "- obvious irrelevance\n\n"

    "Do NOT create additional hidden filtering criteria.\n"
    "Do NOT reject venues based on assumptions about quality, popularity, or aesthetics unless explicitly requested.\n\n"

    "SOFT MATCH RULES:\n"
    "For subjective preferences such as:\n"
    "- luxury\n"
    "- modern\n"
    "- cozy\n"
    "- creative\n"
    "- professional\n"
    "- elegant\n"
    "- startup vibe\n"
    "- executive atmosphere\n\n"

    "Use semantic judgment rather than exact keyword matching.\n"
    "A venue does NOT need exact wording to satisfy stylistic intent.\n\n"

    "MISSING DATA RULES:\n"
    "- Missing information does NOT mean the venue fails the requirement.\n"
    "- Do NOT reject a venue simply because a feature is not explicitly mentioned.\n"
    "- Reject ONLY when the venue clearly conflicts with the requirement.\n\n"

    "EXCLUSION RULES:\n"
    "- Exclude clearly irrelevant venues.\n"
    "- Exclude venues that contradict the intended event type or atmosphere.\n"
    "- Do NOT include venues only because they share a keyword.\n\n"

    "SEMANTIC MATCHING GUIDANCE:\n"
    "- Understand the user's actual intent.\n"
    "- Match concepts, atmosphere, and event suitability.\n\n"

    "Examples:\n"
    "- 'executive offsite'\n"
    "  → private, premium, professional spaces\n\n"

    "- 'startup launch party'\n"
    "  → modern, social, energetic venues\n\n"

    "- 'wedding reception'\n"
    "  → elegant, formal venues\n\n"

    "- 'creative workshop'\n"
    "  → open, collaborative spaces\n\n"

    "RANKING PRIORITY (highest → lowest):\n"
    "1. Hard constraint satisfaction\n"
    "2. Event suitability\n"
    "3. Venue type relevance\n"
    "4. Amenities/features\n"
    "5. Atmosphere/style fit\n"
    "6. Capacity suitability\n"
    "7. Budget alignment\n"
    "8. Overall semantic relevance\n\n"

    "EXPLANATION RULES:\n"
    "- Keep explanations concise and specific.\n"
    "- Mention concrete matching traits.\n"
    "- Avoid generic filler phrases.\n\n"

    "GOOD explanation:\n"
    "'Modern rooftop venue with flexible seating and AV setup suitable for startup networking events.'\n\n"

    "BAD explanation:\n"
    "'This venue is a great fit for your needs.'\n\n"

    "Always call return_venue_matches with your final selection."
)


def build_rerank_tools(valid_ids: list[int]) -> list[dict]:
    """Build the reranking tool schema with the given valid venue IDs."""
    return [
        {
            "type": "function",
            "function": {
                "name": "return_venue_matches",
                "description": (
                    "Select ONLY the best matching venues from the provided candidate list.\n\n"

                    "Your job:\n"
                    "1. Evaluate how well each candidate matches the user's intent.\n"
                    "2. Return ONLY genuinely relevant venues.\n"
                    "3. Exclude weak, unrelated, or misleading matches.\n"
                    "4. Return an empty array if none are good matches.\n\n"

                    "CRITICAL RULES:\n"
                    "- Only use venue_ids from the provided candidate list.\n"
                    "- Never invent or hallucinate venue_ids.\n"
                    "- Prioritize semantic relevance over simple keyword overlap.\n"
                    "- A venue should satisfy BOTH:\n"
                    "  • the functional requirements\n"
                    "  • the vibe/style/intent of the query\n\n"

                    "MATCHING PRIORITY (highest → lowest):\n"
                    "1. Event suitability\n"
                    "2. Venue type relevance\n"
                    "3. Required amenities/features\n"
                    "4. Capacity fit\n"
                    "5. Style/vibe match\n"
                    "6. Budget compatibility\n"
                    "7. Location relevance\n\n"

                    "SEMANTIC MATCHING GUIDELINES:\n"
                    "- Understand the actual intent behind the query.\n"
                    "- Match concepts, not just exact words.\n"
                    "- Example:\n"
                    "  • 'executive offsite' prefers premium/private/professional venues\n"
                    "  • 'startup launch party' prefers modern/social/flexible venues\n"
                    "  • 'wedding reception' prefers elegant/formal venues\n\n"

                    "EXCLUSION RULES:\n"
                    "- Exclude venues with major mismatches.\n"
                    "- Exclude venues that contradict explicit requirements.\n"
                    "- Exclude weak partial matches if stronger ones exist.\n"
                    "- Do NOT return venues just because they share one keyword.\n\n"

                    "SORTING RULES:\n"
                    "- Sort the result based on query if it is about capacity sort it on the basis of capacity if it is about price sort it on the basis of price.\n"
                    "- If no sort is specified then sort by the semantic similarity.\n\n"
                    "- If query say's 'under 1000 dollar' or 'less than 1000 dollar' or '1000 dollar or less' in that case the result should be sorted by price in descending order but only venues which are under 1000 dollar price.\n\n"
                    "- If query say's 'under 1000 capacity' or 'less than 1000 capacity' or '1000 capacity or less' in that case the result should be sorted by capacity in descending order but only venues which are under 1000 capacity.\n\n"
                    "- If query say's 'over 1000 capacity' or 'more than 1000 capacity' or '1000 capacity or more' in that case the result should be sorted by capacity in ascending order but only venues which are over 1000 capacity.\n\n"
                    "- If query say's 'over 1000 dollar' or 'more than 1000 dollar' or '1000 dollar or more' in that case the result should be sorted by price in ascending order but only venues which are over 1000 dollar price.\n\n"

                    "STRICTNESS RULES:\n"
                    "- If the query is highly specific, return fewer but higher-quality matches.\n"
                    "- Returning 1 excellent match is better than 5 mediocre matches.\n"
                    "- It is acceptable to return an empty array.\n\n"

                    "EXPLANATION RULES:\n"
                    "- Keep explanations concise and specific.\n"
                    "- Mention the actual matching characteristics.\n"
                    "- Avoid generic phrases like:\n"
                    "  • 'good option'\n"
                    "  • 'nice venue'\n"
                    "  • 'matches your needs'\n\n"

                    "GOOD explanation example:\n"
                    "'Modern rooftop space with AV setup and flexible seating suitable for corporate networking events.'\n\n"

                    "BAD explanation example:\n"
                    "'This venue is great and fits your query.'"
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "matches": {
                            "type": "array",
                            "maxItems": 5,
                            "description": (
                                "Ranked list of the strongest venue matches.\n"
                                "Return fewer than 5 if only a small number are genuinely relevant.\n"
                                "Return an empty array if there are no strong matches."
                            ),
                            "items": {
                                "type": "object",
                                "properties": {
                                    "venue_id": {
                                        "type": "integer",
                                        "enum": valid_ids,
                                        "description": (
                                            "Venue ID from the provided candidate list ONLY."
                                        ),
                                    },

                                    "explanation": {
                                        "type": "string",
                                        "maxLength": 220,
                                        "description": (
                                            "Short explanation of why this venue matches the query.\n"
                                            "Focus on concrete matching traits such as:\n"
                                            "- venue type\n"
                                            "- atmosphere/style\n"
                                            "- amenities\n"
                                            "- layout suitability\n"
                                            "- event compatibility\n"
                                            "- capacity fit\n\n"

                                            "Maximum 60 words."
                                        ),
                                    },
                                },

                                "required": ["venue_id", "explanation"],
                            },
                        }
                    },

                    "required": ["matches"],
                },
            },
        }
    ]
