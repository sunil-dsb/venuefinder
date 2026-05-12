import { useState, useEffect, useCallback } from "react";
import api from "../api/client";
import VenueCard from "./VenueCard";
import Pagination from "./Pagination";
import { useAuth } from "../context/AuthContext";

export default function ShortlistView({ shortlistIds, onToggleShortlist, onSelectVenue }) {
  const { user } = useAuth();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [itemCount, setItemCount] = useState(0);

  const load = useCallback(async (pageNum = 1) => {
    if (!user) return;
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/shortlist/", { params: { page: pageNum } });
      setItems(data.results ?? data);
      setItemCount(data.count ?? (Array.isArray(data) ? data.length : 0));
    } catch (err) {
      if (err.response?.status === 401) {
        setError("Please log in to view your shortlist.");
      } else {
        setError(err.userMessage || "Failed to load shortlist. Please refresh.");
      }
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    load(page);
  }, [load, page, shortlistIds]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-4">
        <div className="w-12 h-12 border-4 border-blue-600/20 border-t-blue-600 rounded-full animate-spin" />
        <p className="text-slate-400 font-medium">Retrieving your favorites...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-500 text-sm">{error}</p>
      </div>
    );
  }

  if (!items.length) {
    return (
      <div className="flex flex-col items-center justify-center py-32 text-center">
        <div className="w-20 h-20 bg-slate-50 rounded-3xl flex items-center justify-center mb-6">
          <svg className="w-10 h-10 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.175 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.382-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z" />
          </svg>
        </div>
        <h3 className="text-xl font-bold text-slate-900 mb-2">No venues shortlisted yet</h3>
        <p className="text-slate-500 max-w-xs">
          Browse our curated collection and save the ones that catch your eye.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-bold text-slate-900">Your Saved Venues</h3>
        <span className="text-sm font-medium text-blue-600 bg-blue-50 px-3 py-1 rounded-full">
          {itemCount} venue{itemCount !== 1 ? "s" : ""}
        </span>
      </div>
      
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {items.map(({ venue }) => (
          <VenueCard
            key={venue.id}
            venue={venue}
            isShortlisted={shortlistIds.has(venue.id)}
            onToggle={onToggleShortlist}
            onClick={() => onSelectVenue && onSelectVenue(venue)}
          />
        ))}
      </div>
      
      {itemCount > 0 && (
        <Pagination 
          page={page} 
          count={itemCount} 
          onPageChange={setPage} 
        />
      )}
    </div>
  );
}
