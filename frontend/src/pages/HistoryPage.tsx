import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import type { ChangeHistoryEntry } from "@/types/settings";

export function HistoryPage() {
  const { data, isLoading } = useQuery<{ data: ChangeHistoryEntry[] }>({
    queryKey: ["history"],
    queryFn: async () => {
      const { data } = await api.get("/settings/history");
      return data;
    },
  });

  const entries = data?.data ?? [];

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <h1 className="text-xl font-bold mb-4">Change History</h1>

      {isLoading ? (
        <div className="text-center py-12 text-[hsl(var(--muted-foreground))]">Loading...</div>
      ) : entries.length === 0 ? (
        <div className="text-center py-12 text-[hsl(var(--muted-foreground))]">No changes recorded yet</div>
      ) : (
        <div className="border border-[hsl(var(--border))] rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-[hsl(var(--muted))]">
              <tr>
                <th className="text-left p-3 font-medium">Parameter</th>
                <th className="text-left p-3 font-medium">Old Value</th>
                <th className="text-left p-3 font-medium">New Value</th>
                <th className="text-left p-3 font-medium">Changed By</th>
                <th className="text-left p-3 font-medium">When</th>
                <th className="text-left p-3 font-medium">Applied</th>
                <th className="text-left p-3 font-medium">Notes</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry) => (
                <tr key={entry.id} className="border-t border-[hsl(var(--border))]">
                  <td className="p-3 font-mono text-xs">{entry.parameter_name}</td>
                  <td className="p-3 text-red-600">{entry.old_value ?? "—"}</td>
                  <td className="p-3 text-green-600">{entry.new_value ?? "—"}</td>
                  <td className="p-3">{entry.changed_by}</td>
                  <td className="p-3 text-xs">{new Date(entry.changed_at).toLocaleString()}</td>
                  <td className="p-3">{entry.applied ? "Yes" : "No"}</td>
                  <td className="p-3 text-xs truncate max-w-[200px]">{entry.notes ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
