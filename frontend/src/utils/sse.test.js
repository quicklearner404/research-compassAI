import { test } from "node:test";
import assert from "node:assert/strict";

import { createSSEParser } from "./sse.js";

function collect(chunks) {
  const events = [];
  const parser = createSSEParser((event, data) => events.push([event, data]));
  chunks.forEach((chunk) => parser.feed(chunk));
  parser.flush();
  return events;
}

const STREAM =
  'event: sources\ndata: [{"ref":"P1"}]\n\n' +
  'event: delta\ndata: {"text":"Hello "}\n\n' +
  ": keep-alive\n\n" +
  'event: delta\ndata: {"text":"world [P1]"}\n\n' +
  'event: done\ndata: {"cited":["P1"]}\n\n';

test("parses a whole stream", () => {
  assert.deepEqual(collect([STREAM]), [
    ["sources", [{ ref: "P1" }]],
    ["delta", { text: "Hello " }],
    ["delta", { text: "world [P1]" }],
    ["done", { cited: ["P1"] }],
  ]);
});

test("result does not depend on chunk boundaries", () => {
  const whole = collect([STREAM]);
  for (let size = 1; size < 20; size++) {
    const chunks = [];
    for (let i = 0; i < STREAM.length; i += size) chunks.push(STREAM.slice(i, i + size));
    assert.deepEqual(collect(chunks), whole);
  }
});

test("handles CRLF line endings and non-JSON data", () => {
  assert.deepEqual(collect(["event: error\r\ndata: plain text\r\n\r\n"]), [
    ["error", "plain text"],
  ]);
});
