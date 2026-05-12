export default function Pagination({ page, count, pageSize = 12, onPageChange }) {
  const totalPages = Math.ceil(count / pageSize);

  if (totalPages <= 1) return null;

  return (
    <div className="flex items-center justify-center space-x-3 py-8">
      <button
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
        className="px-5 py-2.5 text-sm font-medium text-slate-700 bg-white border border-slate-200 shadow-sm rounded-xl hover:bg-slate-50 hover:shadow disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 active:scale-95"
      >
        Previous
      </button>
      <div className="text-sm text-slate-600 font-semibold px-4 bg-slate-100 py-2 rounded-lg">
        Page {page} of {totalPages}
      </div>
      <button
        disabled={page >= totalPages}
        onClick={() => onPageChange(page + 1)}
        className="px-5 py-2.5 text-sm font-medium text-slate-700 bg-white border border-slate-200 shadow-sm rounded-xl hover:bg-slate-50 hover:shadow disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 active:scale-95"
      >
        Next
      </button>
    </div>
  );
}
