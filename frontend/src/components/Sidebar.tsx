import { useSettingsStore } from "@/stores/settings";

interface SidebarProps {
  categories: string[];
}

export function Sidebar({ categories }: SidebarProps) {
  const { filters, setFilters } = useSettingsStore();

  return (
    <aside className="w-64 shrink-0 border-r border-[hsl(var(--border))] p-4 space-y-6">
      <div>
        <h3 className="text-sm font-semibold mb-2">Categories</h3>
        <ul className="space-y-1">
          <li>
            <button
              onClick={() => setFilters({ category: null })}
              className={`w-full text-left text-sm px-2 py-1 rounded ${
                !filters.category ? "bg-[hsl(var(--accent))] font-medium" : "hover:bg-[hsl(var(--accent))]"
              }`}
            >
              All Categories
            </button>
          </li>
          {categories.map((cat) => (
            <li key={cat}>
              <button
                onClick={() => setFilters({ category: cat })}
                className={`w-full text-left text-sm px-2 py-1 rounded truncate ${
                  filters.category === cat
                    ? "bg-[hsl(var(--accent))] font-medium"
                    : "hover:bg-[hsl(var(--accent))]"
                }`}
                title={cat}
              >
                {cat}
              </button>
            </li>
          ))}
        </ul>
      </div>

      <div>
        <h3 className="text-sm font-semibold mb-2">Filters</h3>
        <label className="flex items-center gap-2 text-sm cursor-pointer">
          <input
            type="checkbox"
            checked={filters.showModifiableOnly}
            onChange={(e) => setFilters({ showModifiableOnly: e.target.checked })}
            className="rounded"
          />
          Show only modifiable
        </label>
      </div>

      <div>
        <h3 className="text-sm font-semibold mb-2">Context</h3>
        <select
          value={filters.context ?? ""}
          onChange={(e) => setFilters({ context: e.target.value || null })}
          className="w-full text-sm p-1.5 border border-[hsl(var(--input))] rounded-md bg-[hsl(var(--background))]"
        >
          <option value="">All contexts</option>
          <option value="user">user</option>
          <option value="superuser">superuser</option>
          <option value="postmaster">postmaster</option>
          <option value="sighup">sighup</option>
          <option value="backend">backend</option>
          <option value="internal">internal</option>
        </select>
      </div>
    </aside>
  );
}
