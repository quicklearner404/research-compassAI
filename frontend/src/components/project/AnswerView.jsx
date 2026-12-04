import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { formatAuthors } from "../../utils/format";
import { linkCitations } from "../../utils/citations";

/**
 * Renders a grounded answer. The server already strips links, images and
 * HTML from model output; rendering adds a second layer: images are not
 * rendered at all, and the only links shown are the app's own citation
 * anchors (#cite-P1). Raw HTML is never rendered by react-markdown.
 */
export default function AnswerView({ text, sources, streaming }) {
  const byRef = Object.fromEntries((sources || []).map((s) => [s.ref, s]));

  const components = {
    a({ href, children }) {
      const ref = href?.startsWith("#cite-") ? href.slice(6) : null;
      const source = ref && byRef[ref];
      if (!source) return <span>{children}</span>;
      return (
        <a
          href={`#ref-${ref}`}
          title={source.title}
          className="mx-0.5 inline-flex items-center rounded-md bg-blue-50 px-1.5 py-0.5 align-baseline text-[12px] font-semibold text-blue-700 no-underline hover:bg-blue-100"
        >
          {ref.slice(1)}
        </a>
      );
    },
  };

  return (
    <div>
      <div className="prose prose-slate max-w-none text-[15px]">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          disallowedElements={["img"]}
          components={components}
        >
          {linkCitations(text)}
        </ReactMarkdown>
        {streaming && <span className="ml-1 inline-block h-4 w-2 animate-pulse bg-blue-500 align-middle" />}
      </div>

      {sources?.length > 0 && (
        <ol className="mt-6 space-y-2 border-t border-slate-200 pt-4 text-[13px] text-slate-600">
          {sources.map((source) => (
            <li key={source.ref} id={`ref-${source.ref}`} className="flex gap-2">
              <span className="font-semibold text-blue-700">[{source.ref.slice(1)}]</span>
              <span>
                {formatAuthors(source.authors)} {source.year ? `(${source.year}). ` : ""}
                <SourceTitle source={source} />
                {source.venue ? `. ${source.venue}` : ""}
              </span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

function SourceTitle({ source }) {
  let href = null;
  try {
    const url = new URL(source.url);
    if (url.protocol === "https:" || url.protocol === "http:") href = url.href;
  } catch {
    href = null;
  }
  return href ? (
    <a href={href} target="_blank" rel="noopener noreferrer" className="font-medium text-slate-800 hover:text-blue-700">
      {source.title}
    </a>
  ) : (
    <span className="font-medium text-slate-800">{source.title}</span>
  );
}
