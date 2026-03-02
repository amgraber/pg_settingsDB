import { useEffect, useMemo, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Search } from "lucide-react";
import api from "@/lib/api";
import type { PostgresSetting, SettingsListResponse } from "@/types/settings";
import { useSettingsStore } from "@/stores/settings";
import { SettingCard } from "@/components/SettingCard";
import { EditSettingModal } from "@/components/EditSettingModal";
import { Sidebar } from "@/components/Sidebar";

export function SettingsPage() {
  const { filters, page, setFilters, setPage } = useSettingsStore();
  const [editSetting, setEditSetting] = useState<PostgresSetting | null>(null);
  const [searchInput, setSearchInput] = useState(filters.search);
  const queryClient = useQueryClient();

  // Debounce search
  useEffect(() => {
    const t = setTimeout(() => setFilters({ search: searchInput }), 300);
    return () => clearTimeout(t);
  }, [searchInput, setFilters]);

  const { data, isLoading } = useQuery<SettingsListResponse>({
    queryKey: ["settings", filters.category, filters.search, filters.context, page],
    queryFn: async () => {
      const params: Record<string, string | number> = { page, limit: 50 };
      if (filters.category) params.category = filters.category;
      if (filters.search) params.search = filters.search;
      if (filters.context) params.context = filters.context;
      const { data } = await api.get("/settings", { params });
      return data;
    },
  });

  const updateMutation = useMutation({
    mutationFn: async ({ name, value, notes }: { name: string; value: string; notes: string }) => {
      await api.post(`/settings/${name}`, { value, notes, apply_immediately: true });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
    },
  });

  const settings = useMemo(() => {
    let list = data?.data ?? [];
    if (filters.showModifiableOnly) {
      list = list.filter((s) => s.can_modify);
    }
    return list;
  }, [data, filters.showModifiableOnly]);

  const categories = useMemo(() => {
    const cats = new Set((data?.data ?? []).map((s) => s.category).filter(Boolean) as string[]);
    return Array.from(cats).sort();
  }, [data]);

  const totalPages = Math.ceil((data?.pagination.total ?? 0) / 50);

  const handleEdit = (name: string) => {
    const setting = settings.find((s) => s.name === name);
    if (setting) setEditSetting(setting);
  };

  return (
    <div className="flex h-[calc(100vh-3.5rem)]">
      <Sidebar categories={categories} />

      <main className="flex-1 overflow-auto p-6">
        <div className="mb-6">
          <div className="relative max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[hsl(var(--muted-foreground))]" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search settings..."
              className="w-full pl-10 pr-4 py-2 border border-[hsl(var(--input))] rounded-md bg-[hsl(var(--background))]"
            />
          </div>
        </div>

        {isLoading ? (
          <div className="text-center py-12 text-[hsl(var(--muted-foreground))]">Loading settings...</div>
        ) : settings.length === 0 ? (
          <div className="text-center py-12 text-[hsl(var(--muted-foreground))]">No settings found</div>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {settings.map((setting) => (
                <SettingCard key={setting.name} setting={setting} onEdit={handleEdit} />
              ))}
            </div>

            {totalPages > 1 && (
              <div className="flex justify-center gap-2 mt-6">
                <button
                  onClick={() => setPage(page - 1)}
                  disabled={page <= 1}
                  className="px-3 py-1 text-sm border rounded disabled:opacity-50"
                >
                  Previous
                </button>
                <span className="px-3 py-1 text-sm">
                  Page {page} of {totalPages}
                </span>
                <button
                  onClick={() => setPage(page + 1)}
                  disabled={page >= totalPages}
                  className="px-3 py-1 text-sm border rounded disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            )}
          </>
        )}
      </main>

      {editSetting && (
        <EditSettingModal
          setting={editSetting}
          onSave={async (name, value, notes) => {
            await updateMutation.mutateAsync({ name, value, notes });
          }}
          onClose={() => setEditSetting(null)}
        />
      )}
    </div>
  );
}
