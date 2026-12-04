import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Download, Trash2 } from "lucide-react";

import { downloadBibtex, removePaper, updatePaperNotes } from "../../services/api";
import PaperCard from "./PaperCard";

function Notes({ projectId, paper }) {
  const [notes, setNotes] = useState(paper.notes);
  const queryClient = useQueryClient();
  const save = useMutation({
    mutationFn: () => updatePaperNotes(projectId, paper.id, notes),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["library", projectId] }),
  });

  return (
    <div className="mt-3">
      <textarea
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        onBlur={() => notes !== paper.notes && save.mutate()}
        maxLength={10000}
        rows={2}
        placeholder="Your notes: method, dataset, results, why it matters for your project…"
        className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-[13px] text-slate-700 outline-none focus:border-blue-500"
        aria-label={`Notes for ${paper.title}`}
      />
      <p className="h-4 text-[12px] text-slate-400">
        {save.isPending ? "Saving…" : save.isError ? save.error.message : save.isSuccess ? "Saved" : ""}
      </p>
    </div>
  );
}

export default function LibraryPanel({ projectId, papers, isLoading }) {
  const queryClient = useQueryClient();
  const [exportError, setExportError] = useState(null);

  const remove = useMutation({
    mutationFn: (paperId) => removePaper(projectId, paperId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["library", projectId] }),
  });

  const exportBib = async () => {
    setExportError(null);
    try {
      await downloadBibtex(projectId);
    } catch (error) {
      setExportError(error.message);
    }
  };

  if (isLoading) return <p className="text-[14px] text-slate-500">Loading library…</p>;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-[14px] text-slate-600">
          {papers.length} {papers.length === 1 ? "paper" : "papers"} in this project
        </p>
        <button
          onClick={exportBib}
          disabled={papers.length === 0}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-[13px] font-semibold text-slate-700 hover:border-blue-300 hover:text-blue-700 disabled:opacity-50"
        >
          <Download size={15} /> Export BibTeX
        </button>
      </div>
      {exportError && <p className="text-[13px] text-red-600">{exportError}</p>}

      {papers.length === 0 && (
        <p className="rounded-2xl bg-slate-50 p-4 text-[14px] text-slate-500">
          Your library is empty. Search for papers and save the ones that matter.
        </p>
      )}

      <div className="space-y-3">
        {papers.map((paper) => (
          <PaperCard
            key={paper.id}
            paper={paper}
            actions={
              <button
                onClick={() => remove.mutate(paper.id)}
                className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600"
                aria-label={`Remove ${paper.title}`}
                title="Remove from library"
              >
                <Trash2 size={16} />
              </button>
            }
          >
            <Notes projectId={projectId} paper={paper} />
          </PaperCard>
        ))}
      </div>
    </div>
  );
}
