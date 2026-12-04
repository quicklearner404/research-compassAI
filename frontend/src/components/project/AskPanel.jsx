import { useRef, useState } from "react";
import { ShieldCheck, Sparkles, Square } from "lucide-react";

import { askProject } from "../../services/api";
import AnswerView from "./AnswerView";

const EMPTY = { sources: [], text: "", report: null, error: null, streaming: false };

export default function AskPanel({ projectId, libraryCount }) {
  const [question, setQuestion] = useState("");
  const [preferredScope, setScope] = useState("library");
  // With an empty library the only possible source is a fresh search.
  const scope = libraryCount === 0 ? "search" : preferredScope;
  const [answer, setAnswer] = useState(EMPTY);
  const controller = useRef(null);

  const ask = async (event) => {
    event.preventDefault();
    if (question.trim().length < 3 || answer.streaming) return;

    controller.current = new AbortController();
    setAnswer({ ...EMPTY, streaming: true });

    try {
      await askProject(
        projectId,
        { question: question.trim(), scope },
        {
          onSources: (sources) => setAnswer((a) => ({ ...a, sources })),
          onDelta: (text) => setAnswer((a) => ({ ...a, text: a.text + text })),
          onDone: (report) => setAnswer((a) => ({ ...a, report })),
          onError: (error) => setAnswer((a) => ({ ...a, error })),
        },
        controller.current.signal
      );
    } catch (error) {
      if (error.name !== "AbortError") setAnswer((a) => ({ ...a, error: error.message }));
    } finally {
      setAnswer((a) => ({ ...a, streaming: false }));
    }
  };

  const removed = answer.report
    ? answer.report.invalid_citations.length + answer.report.links_removed
    : 0;

  return (
    <div className="space-y-4">
      <form onSubmit={ask} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          maxLength={1000}
          rows={3}
          placeholder="e.g. What are the main approaches to detecting hallucinations in RAG, and what gaps remain?"
          className="w-full resize-none bg-transparent text-[14px] text-slate-800 outline-none"
          aria-label="Your question"
        />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <div className="inline-flex rounded-xl bg-slate-100 p-1 text-[13px]" role="radiogroup" aria-label="Answer from">
            {[
              ["library", `My library (${libraryCount})`],
              ["search", "Fresh search"],
            ].map(([value, label]) => (
              <button
                key={value}
                type="button"
                role="radio"
                aria-checked={scope === value}
                disabled={value === "library" && libraryCount === 0}
                onClick={() => setScope(value)}
                className={`rounded-lg px-3 py-1.5 font-medium transition disabled:opacity-40 ${
                  scope === value ? "bg-white text-slate-900 shadow-sm" : "text-slate-500"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {answer.streaming ? (
            <button
              type="button"
              onClick={() => controller.current?.abort()}
              className="inline-flex items-center gap-2 rounded-xl bg-slate-800 px-4 py-2 text-[14px] font-semibold text-white"
            >
              <Square size={14} /> Stop
            </button>
          ) : (
            <button
              type="submit"
              disabled={question.trim().length < 3}
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2 text-[14px] font-semibold text-white hover:bg-blue-700 disabled:bg-slate-300"
            >
              <Sparkles size={15} /> Ask
            </button>
          )}
        </div>
      </form>

      {(answer.text || answer.streaming || answer.error) && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm" aria-live="polite">
          {answer.streaming && !answer.text && (
            <p className="text-[14px] italic text-slate-500">
              {answer.sources.length ? `Reading ${answer.sources.length} papers…` : "Finding papers…"}
            </p>
          )}
          {answer.text && (
            <AnswerView text={answer.text} sources={answer.sources} streaming={answer.streaming} />
          )}
          {answer.error && <p className="mt-3 text-[14px] text-red-600">{answer.error}</p>}
          {answer.report && (
            <p className="mt-4 inline-flex items-center gap-1.5 text-[12px] text-slate-500">
              <ShieldCheck size={14} className="text-emerald-600" />
              Every citation points to a paper listed above.
              {removed > 0 && ` Removed ${removed} unsupported link${removed === 1 ? "" : "s"} or citation${removed === 1 ? "" : "s"}.`}
            </p>
          )}
        </section>
      )}
    </div>
  );
}
