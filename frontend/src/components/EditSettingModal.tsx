import { useState } from "react";
import type { PostgresSetting } from "@/types/settings";
import { AlertTriangle, X } from "lucide-react";

interface EditSettingModalProps {
  setting: PostgresSetting;
  onSave: (name: string, value: string, notes: string) => Promise<void>;
  onClose: () => void;
}

function validate(setting: PostgresSetting, value: string): string | null {
  if (!value.trim()) return "Value is required";

  if (setting.vartype === "integer") {
    const num = Number(value);
    if (!Number.isInteger(num)) return "Must be an integer";
    if (setting.min_val != null && num < Number(setting.min_val))
      return `Must be >= ${setting.min_val}`;
    if (setting.max_val != null && num > Number(setting.max_val))
      return `Must be <= ${setting.max_val}`;
  }

  if (setting.vartype === "real") {
    if (isNaN(Number(value))) return "Must be a number";
  }

  if (setting.vartype === "bool") {
    if (!["on", "off", "true", "false", "yes", "no", "1", "0"].includes(value.toLowerCase()))
      return "Must be a boolean (on/off, true/false)";
  }

  if (setting.vartype === "enum" && setting.enumvals) {
    if (!setting.enumvals.includes(value))
      return `Must be one of: ${setting.enumvals.join(", ")}`;
  }

  return null;
}

export function EditSettingModal({ setting, onSave, onClose }: EditSettingModalProps) {
  const [value, setValue] = useState(setting.current_value ?? "");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const error = validate(setting, value);

  const handleSave = async () => {
    if (error) return;
    setSaving(true);
    try {
      await onSave(setting.name, value, notes);
      onClose();
    } catch {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div
        className="bg-[hsl(var(--card))] rounded-lg shadow-xl w-full max-w-lg mx-4 p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex justify-between items-start mb-4">
          <div>
            <h2 className="text-lg font-semibold font-mono">{setting.name}</h2>
            <p className="text-sm text-[hsl(var(--muted-foreground))]">{setting.short_desc}</p>
          </div>
          <button onClick={onClose} className="p-1 hover:bg-[hsl(var(--accent))] rounded">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">Current Value</label>
            <div className="text-sm text-[hsl(var(--muted-foreground))] bg-[hsl(var(--muted))] p-2 rounded">
              {setting.current_value} {setting.unit && `(${setting.unit})`}
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">New Value</label>
            {setting.vartype === "enum" && setting.enumvals ? (
              <select
                value={value}
                onChange={(e) => setValue(e.target.value)}
                className="w-full p-2 border border-[hsl(var(--input))] rounded-md bg-[hsl(var(--background))]"
              >
                {setting.enumvals.map((v) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            ) : setting.vartype === "bool" ? (
              <select
                value={value}
                onChange={(e) => setValue(e.target.value)}
                className="w-full p-2 border border-[hsl(var(--input))] rounded-md bg-[hsl(var(--background))]"
              >
                <option value="on">on</option>
                <option value="off">off</option>
              </select>
            ) : (
              <input
                type="text"
                value={value}
                onChange={(e) => setValue(e.target.value)}
                className={`w-full p-2 border rounded-md bg-[hsl(var(--background))] ${
                  error ? "border-red-500" : "border-[hsl(var(--input))]"
                }`}
              />
            )}
            {error && <p className="text-xs text-red-500 mt-1">{error}</p>}
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs text-[hsl(var(--muted-foreground))]">
            <div>Type: {setting.vartype}</div>
            <div>Context: {setting.context}</div>
            {setting.min_val && <div>Min: {setting.min_val}</div>}
            {setting.max_val && <div>Max: {setting.max_val}</div>}
            <div>Default: {setting.boot_val}</div>
            <div>Source: {setting.source}</div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">Notes (optional)</label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Reason for this change..."
              className="w-full p-2 border border-[hsl(var(--input))] rounded-md bg-[hsl(var(--background))] h-20 resize-none"
            />
          </div>

          {setting.pending_restart && (
            <div className="flex items-center gap-2 p-3 bg-amber-50 border border-amber-200 rounded-md text-sm text-amber-800">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              This setting requires a database restart to take effect.
            </div>
          )}
        </div>

        <div className="flex justify-end gap-2 mt-6">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm border border-[hsl(var(--border))] rounded-md hover:bg-[hsl(var(--accent))]"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={!!error || saving}
            className="px-4 py-2 text-sm bg-[hsl(var(--primary))] text-[hsl(var(--primary-foreground))] rounded-md hover:opacity-90 disabled:opacity-50"
          >
            {saving ? "Saving..." : "Save Change"}
          </button>
        </div>
      </div>
    </div>
  );
}
