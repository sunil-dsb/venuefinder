export default function VenueCard({ venue, isShortlisted, onToggle, onClick }) {
  return (
    <div 
      className="group bg-white border border-slate-200 rounded-2xl p-6 flex flex-col gap-4 hover:shadow-xl hover:shadow-slate-200/50 hover:-translate-y-1 transition-all duration-300 cursor-pointer"
      onClick={onClick}
    >
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <h3 className="font-bold text-lg text-slate-900 group-hover:text-blue-600 transition-colors">
            {venue.name}
          </h3>
          <div className="flex items-center gap-1.5 text-slate-500">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
            <p className="text-sm font-medium">{venue.city}</p>
          </div>
        </div>
        <button
          onClick={(e) => {
            e.stopPropagation();
            onToggle(venue.id);
          }}
          className={`p-2.5 rounded-xl transition-all duration-200 ${
            isShortlisted
              ? "bg-yellow-50 text-yellow-500 ring-1 ring-yellow-200 shadow-sm"
              : "bg-slate-50 text-slate-400 hover:text-blue-500 hover:bg-blue-50 ring-1 ring-slate-100"
          }`}
          title={isShortlisted ? "Remove from shortlist" : "Add to shortlist"}
        >
          <svg className={`w-5 h-5 ${isShortlisted ? "fill-current" : "fill-none"}`} stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.175 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.382-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z" />
          </svg>
        </button>
      </div>

      <p className="text-sm text-slate-600 leading-relaxed line-clamp-2">{venue.description}</p>
      
      <div className="flex items-center gap-6 py-2 border-y border-slate-50">
        <div className="flex flex-col">
          <span className="text-[10px] uppercase tracking-wider font-bold text-slate-400">Capacity</span>
          <span className="text-sm font-semibold text-slate-700">{venue.capacity} guests</span>
        </div>
        <div className="flex flex-col">
          <span className="text-[10px] uppercase tracking-wider font-bold text-slate-400">Rate</span>
          <span className="text-sm font-semibold text-slate-700">${venue.price_per_day}<span className="text-xs text-slate-400 font-normal">/day</span></span>
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5 mt-auto">
        {venue.amenities.slice(0, 4).map((a) => (
          <span
            key={a}
            className="text-[10px] font-bold uppercase tracking-tight bg-slate-100 text-slate-500 px-2.5 py-1 rounded-md"
          >
            {a}
          </span>
        ))}
        {venue.amenities.length > 4 && (
          <span className="text-[10px] font-bold text-slate-400 px-1 py-1">+{venue.amenities.length - 4} more</span>
        )}
      </div>

      {venue.explanation && (
        <div className="relative bg-blue-50/50 border border-blue-100 rounded-xl p-3.5 overflow-hidden">
          <div className="absolute top-0 left-0 w-1 h-full bg-blue-400" />
          <p className="text-xs text-blue-800 leading-normal italic">
            <span className="font-bold not-italic mr-1">AI Recommendation:</span> 
            {venue.explanation}
          </p>
        </div>
      )}
    </div>
  );
}
