import { useState, useEffect } from "react";
import api from "../api/client";
import { usePolling } from "../hooks/usePolling";

const POLL_TIMEOUT_MS = 30000;

/**
 * AI-powered search component.
 * Captures natural language queries, submits an async job, polls the backend
 * until completion, and surfaces either the semantic results or clear error feedback.
 */
export default function AISearchBar({ filters = {}, onResults, onAIError, onClear, onSearchStart }) {
  const [query, setQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [status, setStatus] = useState("idle");
  const [jobId, setJobId] = useState(null);
  const [error, setError] = useState("");
  const [pollStartTime, setPollStartTime] = useState(null);

  const handleError = (msg) => {
    setStatus("failed");
    setError(msg);
    setJobId(null);
    if (onAIError) onAIError(msg);
  };

  const pollJob = async () => {
    if (!jobId) return;

    if (Date.now() - pollStartTime > POLL_TIMEOUT_MS) {
      handleError("Search is taking too long. Please try again.");
      return;
    }

    try {
      const { data } = await api.get(`/venues/search/${jobId}/`);

      if (data.status === "complete") {
        setJobId(null);
        if (!data.results || data.results.length === 0) {
          handleError(data.error || "No matches found. Try different wording or relax your filters.");
        } else {
          setStatus("complete");
          setError("");
          onResults(data.results);
        }
      } else if (data.status === "failed") {
        handleError(data.error || "Search failed. Please try again.");
      }
    } catch (err) {
      if (err.response?.status === 404) {
        handleError("Search job not found. Please try again.");
      } else if (err.response?.status >= 500) {
        handleError("Server error. Please try again in a moment.");
      }
    }
  };

  usePolling(pollJob, 2000, status === "polling");

  // When the user changes UI filters while an AI search result is active,
  // re-run the same query with the updated filters so UI filters always win.
  useEffect(() => {
    if (!submittedQuery) return; // no AI search has been run yet
    if (status === "loading" || status === "polling") return; // already in-flight
    handleSearch(submittedQuery);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  const handleSearch = async (queryOverride = null) => {
    const queryToUse = typeof queryOverride === "string" ? queryOverride : query;
    const trimmed = queryToUse.trim();

    if (!trimmed) {
      setError("Please enter a search query.");
      return;
    }

    if (trimmed.length > 500) {
      setError("Query too long. Maximum 500 characters.");
      return;
    }

    setStatus("loading");
    setError("");
    setSubmittedQuery(trimmed);
    if (onSearchStart) onSearchStart(trimmed);

    try {
      const { data } = await api.post("/venues/search/", {
        query: trimmed,
        ...(filters.city && { city: filters.city }),
        ...(filters.min_capacity && { min_capacity: filters.min_capacity }),
        ...(filters.max_capacity && { max_capacity: filters.max_capacity }),
        ...(filters.max_price && { max_price: filters.max_price }),
      });

      setJobId(data.job_id);
      setPollStartTime(Date.now());
      setStatus("polling");
    } catch (err) {
      if (err.response?.status === 400) {
        handleError(err.response.data?.detail || "Invalid search parameters.");
      } else if (err.response?.status === 401) {
        handleError("Please log in to use AI search.");
      } else if (err.response?.status === 429) {
        handleError("Too many requests. Please wait a moment and try again.");
      } else if (err.response?.status >= 500) {
        handleError("Server error. Please try again in a moment.");
      } else if (!err.response) {
        handleError("No connection to server. Please check your internet.");
      } else {
        handleError("Failed to start search. Please try again.");
      }
    }
  };

  const handleReset = () => {
    setQuery("");
    setSubmittedQuery("");
    setStatus("idle");
    setError("");
    setJobId(null);
    if (onClear) onClear();
  };

  const isSearching = status === "loading" || status === "polling";
  const activeFilterLabels = [
    filters.city && `City: ${filters.city}`,
    filters.min_capacity && `Min capacity: ${filters.min_capacity}`,
    filters.max_capacity && `Max capacity: ${filters.max_capacity}`,
    filters.max_price && `Max price: $${filters.max_price}`,
  ].filter(Boolean);

  return (
    <div className="relative group overflow-hidden bg-gradient-to-r from-blue-600 to-indigo-700 rounded-3xl p-8 shadow-xl shadow-blue-200">
      <div className="absolute top-0 right-0 -mt-4 -mr-4 w-32 h-32 bg-white/10 rounded-full blur-2xl group-hover:bg-white/20 transition-all duration-700" />
      <div className="absolute bottom-0 left-0 -mb-8 -ml-8 w-48 h-48 bg-black/10 rounded-full blur-3xl" />

      <div className="relative z-10">

        <h2 className="text-2xl font-bold text-white mb-4 tracking-tight">
          AI Powered Search
        </h2>

        {activeFilterLabels.length > 0 && (
          <p className="text-xs text-blue-200 mb-4 bg-white/10 rounded-xl px-3 py-2 w-fit">
            Active filters: {activeFilterLabels.join(" · ")}
          </p>
        )}

        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <input
              className={`w-full bg-white/10 backdrop-blur-md border rounded-2xl px-6 py-4 text-white placeholder-blue-100 focus:outline-none focus:ring-2 focus:ring-white/30 focus:bg-white/20 transition-all shadow-inner ${
                error ? "border-red-400/60" : "border-white/20"
              }`}
              placeholder='Try "Modern rooftop in London for 100 people with a bar"'
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                if (error) setError("");
              }}
              onKeyDown={(e) => e.key === "Enter" && !isSearching && handleSearch()}
              disabled={isSearching}
              maxLength={500}
            />
            {isSearching && (
              <div className="absolute right-4 top-1/2 -translate-y-1/2 flex items-center gap-2 bg-white/10 px-3 py-1 rounded-full border border-white/10">
                <div className="w-2 h-2 bg-white rounded-full animate-ping" />
                <span className="text-[10px] font-bold text-white uppercase tracking-wider">Analyzing</span>
              </div>
            )}
          </div>
          <button
            onClick={handleSearch}
            disabled={isSearching}
            className="bg-white text-blue-600 rounded-2xl px-8 py-4 font-bold hover:bg-blue-50 transition-all shadow-lg active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap"
          >
            Find Venues
          </button>
          {(status === "complete" || status === "failed") && (
            <button
              onClick={handleReset}
              className="border border-white/30 text-white rounded-2xl px-5 py-4 font-medium hover:bg-white/10 transition-all whitespace-nowrap"
            >
              Clear
            </button>
          )}
        </div>

        {isSearching && (
          <p className="text-xs text-blue-100 mt-3 animate-pulse">
            {status === "loading" ? "Starting AI search…" : "AI is finding the best venues for you…"}
          </p>
        )}



        {status === "complete" && (
          <p className="text-xs text-green-300 mt-3">✓ Search complete</p>
        )}

        {status === "idle" && (
          <p className="mt-4 text-xs text-blue-100/70 font-medium italic">
            Tip: Be specific about the occasion, capacity, and must-have features.
          </p>
        )}
      </div>
    </div>
  );
}
