import VenueCard from "./VenueCard";

export default function VenueGrid({ venues, shortlistIds, onToggleShortlist, onSelectVenue }) {
  if (!venues.length) {
    return (
      <p className="text-center text-gray-400 py-16">
        No venues found. Try adjusting your filters.
      </p>
    );
  }
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      {venues.map((v) => (
        <VenueCard
          key={v.id}
          venue={v}
          isShortlisted={shortlistIds.has(v.id)}
          onToggle={onToggleShortlist}
          onClick={() => onSelectVenue && onSelectVenue(v)}
        />
      ))}
    </div>
  );
}
