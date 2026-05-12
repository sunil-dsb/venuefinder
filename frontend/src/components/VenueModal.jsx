import React from "react";

export default function VenueModal({ venue, onClose }) {
  if (!venue) return null;

  return (
    <div 
      className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm" 
      onClick={onClose}
    >
      <div 
        className="bg-white rounded-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto shadow-2xl p-6" 
        onClick={e => e.stopPropagation()}
      >
        <div className="flex justify-between items-start mb-4">
          <h2 className="text-2xl font-bold text-slate-900">{venue.name}</h2>
          <button 
            onClick={onClose} 
            className="p-2 text-slate-400 hover:text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-full transition-colors"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
          </button>
        </div>
        
        <div className="flex items-center gap-2 text-slate-500 mb-6">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          <span className="font-medium text-lg">{venue.city}</span>
        </div>

        <div className="grid grid-cols-2 gap-4 mb-6">
          <div className="bg-slate-50 p-4 rounded-xl border border-slate-100">
            <p className="text-sm text-slate-500 font-semibold mb-1">Capacity</p>
            <p className="text-xl font-bold text-slate-800">{venue.capacity} guests</p>
          </div>
          <div className="bg-slate-50 p-4 rounded-xl border border-slate-100">
            <p className="text-sm text-slate-500 font-semibold mb-1">Price per Day</p>
            <p className="text-xl font-bold text-slate-800">${venue.price_per_day}</p>
          </div>
        </div>

        <div className="mb-6">
          <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider mb-3">Amenities</h3>
          <div className="flex flex-wrap gap-2">
            {venue.amenities.map(a => (
              <span key={a} className="bg-blue-50 text-blue-700 px-3 py-1.5 rounded-lg text-sm font-medium border border-blue-100">
                {a}
              </span>
            ))}
          </div>
        </div>

        <div>
          <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider mb-3">Description</h3>
          <p className="text-slate-600 leading-relaxed whitespace-pre-wrap">{venue.description}</p>
        </div>
        
        {venue.explanation && (
          <div className="mt-6 bg-blue-50/80 border border-blue-200 rounded-xl p-4">
            <h3 className="text-sm font-bold text-blue-900 uppercase tracking-wider mb-2">AI Match Explanation</h3>
            <p className="text-sm text-blue-800">{venue.explanation}</p>
          </div>
        )}
      </div>
    </div>
  );
}
