import { useCallback, useEffect, useState } from "react";
import api from "../api/client";
import AISearchBar from "../components/AISearchBar";
import SearchBar from "../components/SearchBar";
import ShortlistView from "../components/ShortlistView";
import VenueGrid from "../components/VenueGrid";
import VenueModal from "../components/VenueModal";
import Pagination from "../components/Pagination";
import { useAuth } from "../context/AuthContext";

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const [tab, setTab] = useState("search");
  const [venues, setVenues] = useState([]);
  const [shortlistIds, setShortlistIds] = useState(new Set());
  const [filters, setFilters] = useState({});
  const [loading, setLoading] = useState(false);
  const [venueError, setVenueError] = useState("");
  const [shortlistError, setShortlistError] = useState("");
  const [selectedVenue, setSelectedVenue] = useState(null);
  const [aiError, setAiError] = useState("");
  const [page, setPage] = useState(1);
  const [venueCount, setVenueCount] = useState(0);
  const [activeAiQuery, setActiveAiQuery] = useState(null);

  const loadVenues = useCallback(async (params = {}, pageNum = 1) => {
    setLoading(true);
    setVenueError("");
    setAiError("");
    try {
      const { data } = await api.get("/venues/", { params: { ...params, page: pageNum } });
      setVenues(data.results ?? data);
      setVenueCount(data.count ?? (Array.isArray(data) ? data.length : 0));
    } catch (err) {
      setVenueError(err.userMessage || "Failed to load venues. Please refresh.");
      setVenues([]);
      setVenueCount(0);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!activeAiQuery) {
      loadVenues(filters, page);
    }
  }, [filters, page, loadVenues, activeAiQuery]);

  // Tracks whether more shortlist pages exist beyond what's already loaded
  const [shortlistNextPage, setShortlistNextPage] = useState(null);

  const loadShortlistIds = useCallback(async () => {
    if (!user) return;
    try {
      // Fetch only the first page — enough to seed the shortlist indicator state.
      // toggleShortlist keeps the Set up-to-date optimistically for any changes made
      // during the session, so we don't need all pages upfront.
      const { data } = await api.get("/shortlist/", { params: { page: 1 } });
      const items = data.results ?? data;
      setShortlistIds(new Set(items.map((s) => s.venue.id)));
      // Remember whether additional pages exist for on-demand loading
      if (data.next) {
        const nextUrl = new URL(data.next);
        setShortlistNextPage(nextUrl.searchParams.get("page") ?? null);
      } else {
        setShortlistNextPage(null);
      }
    } catch (err) {
      console.error("Failed to load shortlist", err);
    }
  }, [user]);

  // Load the next page of shortlist IDs into the Set on demand.
  // Called lazily — e.g., when the user opens the shortlist tab.
  const loadMoreShortlistIds = useCallback(async () => {
    if (!shortlistNextPage) return;
    try {
      const { data } = await api.get("/shortlist/", { params: { page: shortlistNextPage } });
      const items = data.results ?? data;
      setShortlistIds((prev) => {
        const next = new Set(prev);
        items.forEach((s) => next.add(s.venue.id));
        return next;
      });
      if (data.next) {
        const nextUrl = new URL(data.next);
        setShortlistNextPage(nextUrl.searchParams.get("page") ?? null);
      } else {
        setShortlistNextPage(null);
      }
    } catch (err) {
      console.error("Failed to load more shortlist IDs", err);
    }
  }, [shortlistNextPage]);

  useEffect(() => {
    loadShortlistIds();
  }, [loadShortlistIds]);

  const toggleShortlist = async (venueId) => {
    if (!user) {
      setShortlistError("Please log in to shortlist venues.");
      return;
    }
    setShortlistError("");
    try {
      if (shortlistIds.has(venueId)) {
        await api.delete(`/venues/${venueId}/shortlist/`);
        setShortlistIds((prev) => {
          const s = new Set(prev);
          s.delete(venueId);
          return s;
        });
      } else {
        await api.post(`/venues/${venueId}/shortlist/`);
        setShortlistIds((prev) => new Set(prev).add(venueId));
      }
    } catch (err) {
      setShortlistError(err.userMessage || "Failed to update shortlist. Please try again.");
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white/80 backdrop-blur-md border-b border-slate-200 sticky top-0 z-50 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center shadow-lg shadow-blue-200">
              <span className="text-white font-bold text-xl">V</span>
            </div>
            <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Venuefinder</h1>
          </div>
          
          <div className="flex items-center gap-6">
            <div className="hidden md:flex flex-col items-end">
              <span className="text-sm font-semibold text-slate-900">{user?.username}</span>
            </div>
            <button 
              onClick={logout} 
              className="px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-50 rounded-lg transition-colors"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-10">
        <div className="flex items-center justify-between mb-10">
          <div className="flex bg-slate-200/50 p-1.5 rounded-2xl w-fit">
            {["search", "shortlist"].map((t) => (
              <button
                key={t}
                onClick={() => {
                  setTab(t);
                  if (t === "shortlist" && shortlistNextPage) {
                    loadMoreShortlistIds();
                  }
                }}
                className={`px-8 py-2.5 rounded-xl text-sm font-semibold capitalize transition-all duration-200 ${
                  tab === t
                    ? "bg-white text-blue-600 shadow-sm ring-1 ring-slate-200"
                    : "text-slate-500 hover:text-slate-700"
                }`}
              >
                {t}
              </button>
            ))}
          </div>
          
          <div className="text-sm text-slate-500">
            {tab === "search" ? `${venues.length} venues found` : `${shortlistIds.size} saved venues`}
          </div>
        </div>

        <div className="space-y-8">
          {tab === "search" && (
            <>
              <section className="flex flex-col gap-6">
                <div>
                  <SearchBar onFilter={(newFilters) => {
                    setFilters(newFilters);
                    setPage(1);
                  }} />
                </div>
                <div>
                  <AISearchBar
                    filters={filters}
                    onResults={(results) => {
                      setAiError("");
                      setVenues(results.map((r) => ({ ...r.venue, explanation: r.explanation })));
                      setVenueCount(results.length);
                    }}
                    onAIError={(err) => {
                      setAiError(err);
                      setVenues([]);
                      setVenueCount(0);
                    }}
                    onClear={() => {
                      setAiError("");
                      setActiveAiQuery(null);
                      setPage(1);
                      // useEffect will re-fetch
                    }}
                    onSearchStart={(q) => {
                      setAiError("");
                      setActiveAiQuery(q);
                    }}
                  />
                </div>
              </section>

              {shortlistError && (
                <p className="text-red-500 text-xs mb-2">{shortlistError}</p>
              )}

              {loading ? (
                <div className="flex flex-col items-center justify-center py-24 space-y-4">
                  <div className="w-12 h-12 border-4 border-blue-600/20 border-t-blue-600 rounded-full animate-spin" />
                  <p className="text-slate-400 font-medium animate-pulse">Curating the best venues for you...</p>
                </div>
              ) : venueError ? (
                <div className="text-center py-12">
                  <p className="text-red-500 text-sm mb-2">{venueError}</p>
                  <button
                    onClick={() => loadVenues(filters, page)}
                    className="text-sm text-blue-600 hover:underline"
                  >
                    Try again
                  </button>
                </div>
              ) : aiError ? (
                <div className="text-center py-24 bg-white rounded-3xl border border-red-100 shadow-sm flex flex-col items-center">
                  <h3 className="text-lg font-bold text-slate-800 mb-2">Search Failed</h3>
                  <p className="text-slate-500 max-w-md">{aiError}</p>
                  <button
                    onClick={() => {
                      setAiError("");
                      setActiveAiQuery(null);
                      setPage(1);
                      // useEffect will handle reloading venues
                    }}
                    className="mt-6 px-6 py-2 bg-slate-100 text-slate-700 font-medium rounded-xl hover:bg-slate-200 transition-colors"
                  >
                    Clear search and show all venues
                  </button>
                </div>
              ) : (
                <>
                  <VenueGrid
                    venues={venues}
                    shortlistIds={shortlistIds}
                    onToggleShortlist={toggleShortlist}
                    onSelectVenue={setSelectedVenue}
                  />
                  {!aiError && venueCount > 0 && (
                    <Pagination 
                      page={page} 
                      count={venueCount} 
                      onPageChange={setPage} 
                    />
                  )}
                </>
              )}
            </>
          )}

          {tab === "shortlist" && (
            <div className="bg-white rounded-3xl p-8 border border-slate-200 shadow-sm">
              <ShortlistView 
                shortlistIds={shortlistIds} 
                onToggleShortlist={toggleShortlist}
                onSelectVenue={setSelectedVenue}
              />
            </div>
          )}
        </div>
      </main>

      <VenueModal venue={selectedVenue} onClose={() => setSelectedVenue(null)} />
    </div>
  );
}
