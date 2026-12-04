import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BookmarkCheck, BookmarkPlus, Search } from "lucide-react";

import { savePaper, searchPapers } from "../../services/api";
import { sourceLabel } from "../../utils/format";
import PaperCard from "./PaperCard";

export default function SearchPanel({ projectId, savedKeys, initialQuery = "" }) {
  const [query, setQuery] = useState(initialQuery);
  const queryClient = useQueryClient();

  const search = useMutation({ mutationFn: (q) => searchPapers(q) });
  const save = useMutation({
    mutationFn: (paper) => savePaper(projectId, paper),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["library", projectId] }),
  });

  const submit = (event) => {
    event.preventDefault();
    if (query.trim().length >= 2) search.mutate(query.trim());
  };

  const result = search.data;

  return (
    <div className="space-y-4">
      <form onSubmit={submit} className="flex items-center rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
        <Search size={18} className="text-slate-400" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          maxLength={300}
          placeholder="Search Semantic Scholar, OpenAlex and arXiv at once…"
          className="ml-3 w-full bg-transparent text-[14px] text-slate-800 outline-none"
          aria-label="Search papers"
        />
        <button
          type="submit"
          disabled={query.trim().length < 2 || search.isPending}
          className="ml-3 rounded-xl bg-blue-600 px-4 py-2 text-[14px] font-semibold text-white hover:bg-blue-700 disabled:bg-slate-300"
        >
          {search.isPending ? "Searching…" : "Search"}
        </button>
      </form>

      {search.isError && <p className="text-[14px] text-red-600">{search.error.message}</p>}

      {result && (
        <p className="text-[13px] text-slate-500">
          {result.papers.length} papers · {result.cached ? "from cache" : `${(result.took_ms / 1000).toFixed(1)}s`}
          {result.failed_sources.length > 0 && (
            <span className="text-amber-700">
              {" "}· unavailable right now: {result.failed_sources.map(sourceLabel).join(", ")}
            </span>
          )}
        </p>
      )}

      {result?.papers.length === 0 && (
        <p className="rounded-2xl bg-slate-50 p-4 text-[14px] text-slate-500">
          No papers found. Try broader or different keywords.
        </p>
      )}

      <div className="space-y-3">
        {result?.papers.map((paper) => {
          const saved = savedKeys.has(paper.key);
          const saving = save.isPending && save.variables?.key === paper.key;
          return (
            <PaperCard
              key={paper.key}
              paper={paper}
              actions={
                <button
                  onClick={() => save.mutate(paper)}
                  disabled={saved || saving}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-[13px] font-semibold transition ${
                    saved
                      ? "bg-emerald-50 text-emerald-700"
                      : "border border-slate-200 text-slate-700 hover:border-blue-300 hover:text-blue-700"
                  }`}
                >
                  {saved ? <BookmarkCheck size={15} /> : <BookmarkPlus size={15} />}
                  {saved ? "Saved" : saving ? "Saving…" : "Save"}
                </button>
              }
            />
          );
        })}
      </div>
    </div>
  );
}
