import { test } from "node:test";
import assert from "node:assert/strict";

import { linkCitations } from "./citations.js";

test("links citation markers", () => {
  assert.equal(linkCitations("A [P1][P12] B"), "A [P1](#cite-P1)[P12](#cite-P12) B");
});

test("leaves other brackets and existing links alone", () => {
  assert.equal(linkCitations("[note] and [P1](#cite-P1)"), "[note] and [P1](#cite-P1)");
});
