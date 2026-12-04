/** "12 Mar 2026" from an ISO timestamp the API sends in UTC without a zone. */
export function formatDate(value) {
  if (!value) return "";
  const date = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`);
  return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

/** "Vaswani, Shazeer et al." */
export function formatAuthors(authors = [], max = 2) {
  if (authors.length === 0) return "Unknown authors";
  const surnames = authors.slice(0, max).map((name) => name.split(" ").at(-1));
  return surnames.join(", ") + (authors.length > max ? " et al." : "");
}

const SOURCE_LABELS = { semantic_scholar: "Semantic Scholar", openalex: "OpenAlex", arxiv: "arXiv" };
export const sourceLabel = (name) => SOURCE_LABELS[name] || name;
