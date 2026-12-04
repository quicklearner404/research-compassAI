import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { BookOpen, MessageSquareText, Search } from "lucide-react";

import DashboardLayout from "../components/dashboard/DashboardLayout";
import AskPanel from "../components/project/AskPanel";
import LibraryPanel from "../components/project/LibraryPanel";
import SearchPanel from "../components/project/SearchPanel";
import { getProject, listLibrary } from "../services/api";

const TABS = [
  { id: "search", label: "Find papers", icon: Search },
  { id: "library", label: "Library", icon: BookOpen },
  { id: "ask", label: "Ask", icon: MessageSquareText },
];

export default function ProjectWorkspace() {
  const { projectId } = useParams();
  const [tab, setTab] = useState("search");

  const project = useQuery({ queryKey: ["project", projectId], queryFn: () => getProject(projectId) });
  const library = useQuery({ queryKey: ["library", projectId], queryFn: () => listLibrary(projectId) });

  const papers = library.data || [];
  const savedKeys = new Set(papers.map((p) => p.paper_key));

  if (project.isError) {
    return (
      <DashboardLayout title="Project not found">
        <p className="text-[14px] text-slate-600">
          This project doesn't exist or isn't yours.{" "}
          <Link to="/dashboard" className="font-medium text-blue-600 hover:underline">Back to projects</Link>
        </p>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout title={project.data?.title || "Loading…"} subtitle={project.data?.description}>
      <div className="flex gap-1 border-b border-slate-200" role="tablist">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            role="tab"
            aria-selected={tab === id}
            onClick={() => setTab(id)}
            className={`-mb-px inline-flex items-center gap-2 border-b-2 px-4 py-2.5 text-[14px] font-medium transition ${
              tab === id
                ? "border-blue-600 text-blue-700"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            <Icon size={16} />
            {label}
            {id === "library" && papers.length > 0 && (
              <span className="rounded-full bg-slate-100 px-2 text-[12px] text-slate-600">{papers.length}</span>
            )}
          </button>
        ))}
      </div>

      {/* Panels stay mounted so search results and answers survive tab switches. */}
      <div hidden={tab !== "search"}>
        <SearchPanel projectId={projectId} savedKeys={savedKeys} initialQuery={project.data?.title || ""} key={project.data?.id} />
      </div>
      <div hidden={tab !== "library"}>
        <LibraryPanel projectId={projectId} papers={papers} isLoading={library.isLoading} />
      </div>
      <div hidden={tab !== "ask"}>
        <AskPanel projectId={projectId} libraryCount={papers.length} />
      </div>
    </DashboardLayout>
  );
}
