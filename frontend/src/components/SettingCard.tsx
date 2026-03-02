import type { PostgresSetting } from "@/types/settings";
import { Badge } from "@/components/ui/Badge";
import { AlertTriangle, Lock, Pencil } from "lucide-react";

interface SettingCardProps {
  setting: PostgresSetting;
  onEdit: (name: string) => void;
}

const contextColors: Record<string, "default" | "secondary" | "destructive" | "outline"> = {
  user: "default",
  superuser: "secondary",
  postmaster: "destructive",
  sighup: "outline",
  backend: "outline",
  internal: "outline",
};

export function SettingCard({ setting, onEdit }: SettingCardProps) {
  return (
    <div className="rounded-lg border border-[hsl(var(--border))] bg-[hsl(var(--card))] p-4 hover:shadow-md transition-shadow">
      <div className="flex justify-between items-start mb-2">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h3 className="font-mono text-sm font-semibold truncate">{setting.name}</h3>
            {setting.pending_restart && (
              <AlertTriangle className="h-4 w-4 text-amber-500 shrink-0" />
            )}
          </div>
          <p className="text-xs text-[hsl(var(--muted-foreground))] mt-0.5 truncate">
            {setting.short_desc}
          </p>
        </div>
        <Badge variant={contextColors[setting.context ?? ""] ?? "outline"}>
          {setting.context}
        </Badge>
      </div>

      <div className="flex justify-between items-end mt-3">
        <div>
          <span className="text-lg font-bold">{setting.current_value ?? "—"}</span>
          {setting.unit && (
            <span className="text-sm text-[hsl(var(--muted-foreground))] ml-1">
              {setting.unit}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-[hsl(var(--muted-foreground))]">
            {setting.category}
          </span>
          {setting.can_modify ? (
            <button
              onClick={() => onEdit(setting.name)}
              className="p-1.5 rounded-md hover:bg-[hsl(var(--accent))] transition-colors"
              title="Edit setting"
            >
              <Pencil className="h-4 w-4" />
            </button>
          ) : (
            <Lock className="h-4 w-4 text-[hsl(var(--muted-foreground))]" />
          )}
        </div>
      </div>
    </div>
  );
}
