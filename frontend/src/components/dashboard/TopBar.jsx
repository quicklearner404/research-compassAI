import { Moon, Sun } from "lucide-react";
import { useTheme } from "../../context/ThemeContext";

export default function TopBar({ title = "Research Workspace", subtitle }) {
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="flex h-24 items-center justify-between border-b border-slate-200 bg-white px-6 lg:px-8">
      <div className="min-w-0">
        <h1 className="truncate text-[26px] font-semibold leading-tight text-slate-900">{title}</h1>
        {subtitle && <p className="mt-1 truncate text-[14px] text-slate-500">{subtitle}</p>}
      </div>

      <div className="flex items-center gap-3">
        <button
          onClick={toggleTheme}
          className="rounded-2xl border border-slate-200 bg-white p-2.5 text-slate-600 transition hover:bg-slate-50"
          aria-label="Toggle theme"
        >
          {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
        </button>
      </div>
    </header>
  );
}