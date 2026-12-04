/** Turn [P3] citation markers into in-page anchors that AnswerView renders as chips. */
export function linkCitations(text = "") {
  return text.replace(/\[(P\d{1,3})\](?!\()/g, "[$1](#cite-$1)");
}
