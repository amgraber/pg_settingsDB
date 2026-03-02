export interface PostgresSetting {
  name: string;
  current_value: string | null;
  unit: string | null;
  category: string | null;
  short_desc: string | null;
  extra_desc: string | null;
  context: string | null;
  vartype: string | null;
  source: string | null;
  min_val: string | null;
  max_val: string | null;
  enumvals: string[] | null;
  boot_val: string | null;
  reset_val: string | null;
  pending_restart: boolean | null;
  can_modify: boolean;
}

export interface SettingsListResponse {
  data: PostgresSetting[];
  pagination: {
    total: number;
    page: number;
    limit: number;
  };
}

export interface ChangeHistoryEntry {
  id: number;
  parameter_name: string;
  old_value: string | null;
  new_value: string | null;
  changed_by: string;
  changed_at: string;
  change_context: string | null;
  applied: boolean;
  applied_at: string | null;
  notes: string | null;
}
