import { useState } from "react";

export default function SearchBar({ onFilter }) {
  const [form, setForm] = useState({
    city: "",
    min_capacity: "",
    max_capacity: "",
    max_price: "",
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    const params = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== ""));
    onFilter(params);
  };

  const handleReset = () => {
    setForm({ city: "", min_capacity: "", max_capacity: "", max_price: "" });
    onFilter({});
  };

  return (
    <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-sm">

      <form onSubmit={handleSubmit} className="flex flex-wrap items-end gap-4">
        {[
          { key: "city", label: "Preferred City", type: "select", options: ["New York", "San Francisco", "Chicago", "Austin", "Miami", "Seattle", "Denver", "Las Vegas"] },
          { key: "min_capacity", label: "Min Guests", type: "number", placeholder: "e.g. 50" },
          { key: "max_capacity", label: "Max Guests", type: "number", placeholder: "e.g. 200" },
          { key: "max_price", label: "Budget ($)", type: "number", placeholder: "e.g. 2000" },
        ].map(({ key, label, type, placeholder, options }) => (
          <div key={key} className="flex-1 min-w-[150px] flex flex-col gap-1.5">
            <label className="text-[11px] font-bold uppercase tracking-wider text-slate-400 ml-1">
              {label}
            </label>
            {type === "select" ? (
              <select
                value={form[key]}
                onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value }))}
                className={`bg-slate-50 border border-slate-100 rounded-xl px-4 py-2.5 text-sm w-full focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:bg-white focus:border-blue-500 transition-all ${!form[key] ? "text-slate-400" : "text-slate-700"}`}
              >
                <option value="">Any City</option>
                {options.map((opt) => (
                  <option key={opt} value={opt} className="text-slate-700">
                    {opt}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type={type}
                placeholder={placeholder}
                value={form[key]}
                onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value }))}
                className="bg-slate-50 border border-slate-100 rounded-xl px-4 py-2.5 text-sm w-full focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:bg-white focus:border-blue-500 transition-all placeholder:text-slate-300"
              />
            )}
          </div>
        ))}
        
        <div className="flex gap-3 mb-0.5">
          <button
            type="submit"
            className="bg-blue-600 text-white rounded-xl px-5 py-2.5 text-sm font-bold hover:bg-blue-700 shadow-lg shadow-blue-200 transition-all active:scale-[0.98]"
          >
            Apply
          </button>
          <button
            type="button"
            onClick={handleReset}
            className="px-5 py-2.5 border border-slate-200 rounded-xl text-sm font-bold text-slate-500 hover:bg-slate-50 hover:text-slate-700 transition-all active:scale-[0.98]"
          >
            Reset
          </button>
        </div>
      </form>
    </div>
  );
}
