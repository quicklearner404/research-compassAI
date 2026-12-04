import { useState } from "react";
import { ExternalLink, FileText, Quote } from "lucide-react";

import { formatAuthors, sourceLabel } from "../../utils/format";

/** Only http(s) links are rendered; anything else shows as plain text. */
function safeHref(url) {
  try {
    const parsed = new URL(url);
    return parsed.protocol === "https:" || parsed.protocol === "http:" ? parsed.href : null;
  } catch {
    return null;
  }
}

export default function PaperCard({ paper, actions, children }) {
  const [expanded, setExpanded] = useState(false);
  const href = safeHref(paper.url);
  const pdf = safeHref(paper.pdf_url);
  const meta = [formatAuthors(paper.authors), paper.year, paper.venue].filter(Boolean).join(" · ");

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h4 className="text-[15px] font-semibold leading-snug text-slate-900">
            {href ? (
              <a href={href} target="_blank" rel="noopener noreferrer" className="hover:text-blue-700">
                {paper.title}
              </a>
            ) : (
              paper.title
            )}
          </h4>
          <p className="mt-1 text-[13px] text-slate-500">{meta}</p>
        </div>
        {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-[12px]">
        {paper.citation_count != null && (
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-1 font-medium text-amber-700">
            <Quote size={12} /> {paper.citation_count.toLocaleString()} citations
          </span>
        )}
        {(paper.sources || []).map((source) => (
          <span key={source} className="rounded-full bg-slate-100 px-2.5 py-1 text-slate-600">
            {sourceLabel(source)}
          </span>
        ))}
        {pdf && (
          <a
            href={pdf}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-1 font-medium text-blue-700 hover:bg-blue-100"
          >
            <FileText size={12} /> PDF <ExternalLink size={11} />
          </a>
        )}
      </div>

      {paper.abstract && (
        <div className="mt-3">
          <p className={`text-[13px] leading-6 text-slate-600 ${expanded ? "" : "line-clamp-3"}`}>
            {paper.abstract}
          </p>
          <button
            onClick={() => setExpanded((v) => !v)}
            className="mt-1 text-[12px] font-medium text-blue-600 hover:underline"
          >
            {expanded ? "Show less" : "Show abstract"}
          </button>
        </div>
      )}

      {children}
    </article>
  );
}
