import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { FolderOpen } from "lucide-react";

import { listProjects } from "../../services/api";
import { formatDate } from "../../utils/format";

export default function ProjectList() {
  const { data: projects, isLoading, isError, error } = useQuery({
    queryKey: ["projects"],
    queryFn: listProjects,
  });

  return (
    <section className="rounded-[24px] border border-slate-200 bg-white p-6 shadow-sm">
      <h3 className="text-[18px] font-semibold text-slate-900">Your projects</h3>

      {isLoading && <p className="mt-4 text-[14px] text-slate-500">Loading…</p>}
      {isError && <p className="mt-4 text-[14px] text-red-600">{error.message}</p>}
      {projects?.length === 0 && (
        <p className="mt-4 rounded-2xl bg-slate-50 p-4 text-[14px] text-slate-500">
          No projects yet. Create one to start building your literature review.
        </p>
      )}

      <ul className="mt-4 grid gap-3 md:grid-cols-2">
        {projects?.map((project) => (
          <li key={project.id}>
            <Link
              to={`/projects/${project.id}`}
              className="flex h-full gap-3 rounded-2xl border border-slate-200 p-4 transition hover:border-blue-300 hover:bg-blue-50/40"
            >
              <FolderOpen size={20} className="mt-0.5 shrink-0 text-blue-600" />
              <div className="min-w-0">
                <p className="truncate text-[15px] font-semibold text-slate-900">{project.title}</p>
                {project.description && (
                  <p className="mt-1 line-clamp-2 text-[13px] text-slate-500">{project.description}</p>
                )}
                <p className="mt-2 text-[12px] text-slate-400">Updated {formatDate(project.updated_at)}</p>
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
