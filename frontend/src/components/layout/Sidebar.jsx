import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  NavLink,
  useNavigate,
  useLocation,
} from "react-router-dom";
import {
  ChevronLeft,
  ChevronRight,
  FolderOpen,
  LayoutGrid,
  LogOut,
  Settings,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";
import { listProjects } from "../../services/api";

const navItems = [
  { label: "Projects", icon: LayoutGrid, to: "/dashboard" },
  { label: "Settings", icon: Settings, to: "/settings" },
];

export default function Sidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const { data: projects = [], isLoading: loadingProjects } = useQuery({
    queryKey: ["projects"],
    queryFn: listProjects,
  });

  const { currentUser, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const displayName = currentUser?.displayName || "Research User";
  const email = currentUser?.email || "Signed in with Google";

  const initials = displayName
    .split(" ")
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();

  return (
    <aside
      className={`flex h-screen flex-col border-r border-slate-200 bg-white px-4 py-6 transition-all duration-200 ${
        collapsed ? "w-[84px]" : "w-[270px]"
      }`}
    >
      {/* Logo */}
      <div className="flex items-center justify-between">
        <div
          className={`flex items-center gap-3 ${
            collapsed ? "justify-center" : ""
          }`}
        >
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-sm">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              className="h-5 w-5"
            >
              <path d="m21 21-4.35-4.35" />
              <circle cx="11" cy="11" r="6" />
            </svg>
          </div>

          {!collapsed && (
            <div>
              <p className="text-sm font-semibold text-slate-900">
                Research Compass AI
              </p>
              <p className="text-xs text-slate-500">
                Literature review co-pilot
              </p>
            </div>
          )}
        </div>

        <button
          onClick={() => setCollapsed((value) => !value)}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="rounded-full border border-slate-200 bg-white p-1.5 text-slate-500 hover:bg-slate-50"
        >
          {collapsed ? (
            <ChevronRight size={16} />
          ) : (
            <ChevronLeft size={16} />
          )}
        </button>
      </div>

      {/* Navigation */}
      <nav className="mt-8 space-y-1">
        {navItems.map(({ label, icon: Icon, to }) => (
          <NavLink
            key={label}
            to={to}
            className={({ isActive }) =>
              [
                "flex items-center rounded-2xl px-3 py-2.5 text-sm font-medium transition-colors",
                collapsed ? "justify-center" : "gap-3",
                isActive
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-600 hover:bg-blue-50 hover:text-blue-700",
              ].join(" ")
            }
          >
            {({ isActive }) => (
              <>
                <Icon
                  size={18}
                  className={
                    isActive ? "text-white" : "text-slate-400"
                  }
                />
                {!collapsed && <span>{label}</span>}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Projects */}
      <div className="mt-8 flex-1 overflow-y-auto">
        {!collapsed && (
          <h3 className="mb-3 px-2 text-xs font-semibold uppercase tracking-[0.15em] text-slate-500">
            Projects
          </h3>
        )}

        {loadingProjects ? (
          !collapsed && <p className="px-2 text-sm text-slate-500">Loading...</p>
        ) : projects.length === 0 ? (
          !collapsed && (
            <div className="rounded-xl bg-slate-100 p-3 text-sm text-slate-500">
              No projects yet.
            </div>
          )
        ) : (
          <div className="space-y-1">
            {projects.map((project) => {
              const isActive = location.pathname === `/projects/${project.id}`;

              return (
                <button
                  key={project.id}
                  onClick={() => navigate(`/projects/${project.id}`)}
                  title={project.title}
                  className={`flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm transition ${
                    collapsed ? "justify-center" : ""
                  } ${
                    isActive
                      ? "bg-blue-600 text-white shadow-sm"
                      : "text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  <FolderOpen
                    size={16}
                    className={`shrink-0 ${isActive ? "text-white" : "text-slate-400"}`}
                  />
                  {!collapsed && <span className="truncate font-medium">{project.title}</span>}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Account */}
      <div className="mt-4 rounded-2xl border border-slate-200 bg-slate-50 p-3">
        <div
          className={`flex items-center ${
            collapsed ? "justify-center" : "gap-3"
          }`}
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-600 text-sm font-semibold text-white">
            {initials}
          </div>

          {!collapsed && (
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-slate-900">
                {displayName}
              </p>
              <p className="truncate text-xs text-slate-500">
                {email}
              </p>
            </div>
          )}

          {!collapsed && (
            <button
              onClick={logout}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
              aria-label="Sign out"
              title="Sign out"
            >
              <LogOut size={16} />
            </button>
          )}
        </div>
      </div>
    </aside>
  );
}