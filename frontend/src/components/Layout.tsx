import { Link, Outlet, useNavigate } from "react-router-dom";
import { Database, History, LogOut, Settings } from "lucide-react";
import { useAuthStore } from "@/stores/auth";

export function Layout() {
  const { username, logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex flex-col">
      <header className="h-14 border-b border-[hsl(var(--border))] bg-[hsl(var(--card))] px-4 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2">
            <Database className="h-5 w-5 text-[hsl(var(--primary))]" />
            <span className="font-semibold">PG Settings</span>
          </div>
          <nav className="flex items-center gap-4">
            <Link to="/" className="flex items-center gap-1 text-sm hover:text-[hsl(var(--primary))]">
              <Settings className="h-4 w-4" />
              Settings
            </Link>
            <Link to="/history" className="flex items-center gap-1 text-sm hover:text-[hsl(var(--primary))]">
              <History className="h-4 w-4" />
              History
            </Link>
          </nav>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-sm text-[hsl(var(--muted-foreground))]">{username}</span>
          <button
            onClick={handleLogout}
            className="p-1.5 rounded-md hover:bg-[hsl(var(--accent))]"
            title="Sign out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </header>
      <Outlet />
    </div>
  );
}
