import { test } from "node:test";
import assert from "node:assert/strict";

import { formatAuthors } from "./format.js";

test("formatAuthors", () => {
  assert.equal(formatAuthors([]), "Unknown authors");
  assert.equal(formatAuthors(["Ashish Vaswani"]), "Vaswani");
  assert.equal(formatAuthors(["Ashish Vaswani", "Noam Shazeer", "Niki Parmar"]), "Vaswani, Shazeer et al.");
});
