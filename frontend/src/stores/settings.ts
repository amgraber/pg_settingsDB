import { create } from "zustand";

interface SettingsFilters {
  category: string | null;
  search: string;
  context: string | null;
  showModifiableOnly: boolean;
}

interface SettingsStore {
  filters: SettingsFilters;
  page: number;
  setFilters: (filters: Partial<SettingsFilters>) => void;
  setPage: (page: number) => void;
  resetFilters: () => void;
}

const defaultFilters: SettingsFilters = {
  category: null,
  search: "",
  context: null,
  showModifiableOnly: false,
};

export const useSettingsStore = create<SettingsStore>((set) => ({
  filters: defaultFilters,
  page: 1,
  setFilters: (filters) =>
    set((state) => ({
      filters: { ...state.filters, ...filters },
      page: 1,
    })),
  setPage: (page) => set({ page }),
  resetFilters: () => set({ filters: defaultFilters, page: 1 }),
}));
