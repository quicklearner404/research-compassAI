import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { FolderPlus } from "lucide-react";

import { createProject } from "../../services/api";

export default function NewProjectForm() {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  const create = useMutation({
    mutationFn: () => createProject(title.trim(), description.trim()),
    onSuccess: (project) => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      navigate(`/projects/${project.id}`);
    },
  });

  const submit = (event) => {
    event.preventDefault();
    if (title.trim()) create.mutate();
  };

  return (
    <form
      onSubmit={submit}
      className="rounded-[24px] border border-slate-200 bg-white p-6 shadow-sm lg:p-8"
    >
      <p className="text-[12px] font-semibold uppercase tracking-[0.2em] text-blue-600">
        New project
      </p>
      <h3 className="mt-2 text-[22px] font-semibold text-slate-900">
        What is your FYP or thesis about?
      </h3>
      <p className="mt-1 text-[14px] text-slate-500">
        Each project keeps its own paper library, notes and answers.
      </p>

      <div className="mt-5 grid gap-3">
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={200}
          placeholder="e.g. Detecting hallucinations in retrieval-augmented generation"
          className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-[14px] text-slate-800 outline-none focus:border-blue-500"
          aria-label="Project title"
        />
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          maxLength={2000}
          rows={2}
          placeholder="Optional: your research question, scope or supervisor's brief"
          className="resize-none rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-[14px] text-slate-800 outline-none focus:border-blue-500"
          aria-label="Project description"
        />
      </div>

      <div className="mt-4 flex items-center gap-3">
        <button
          type="submit"
          disabled={!title.trim() || create.isPending}
          className="inline-flex items-center gap-2 rounded-2xl bg-blue-600 px-5 py-2.5 text-[14px] font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          <FolderPlus size={16} />
          {create.isPending ? "Creating…" : "Create project"}
        </button>
        {create.isError && (
          <p className="text-[13px] text-red-600">{create.error.message}</p>
        )}
      </div>
    </form>
  );
}
