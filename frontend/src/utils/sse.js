/**
 * Incremental Server-Sent Events parser.
 *
 * EventSource cannot send an Authorization header, so streamed answers are
 * read with fetch() and parsed here. Feed decoded text in any chunk sizes;
 * complete events come out in order.
 */
export function createSSEParser(onEvent) {
  let buffer = "";

  function dispatch(block) {
    let event = "message";
    const data = [];

    for (const line of block.split("\n")) {
      if (line.startsWith(":")) continue; // comment / keep-alive
      const colon = line.indexOf(":");
      const field = colon === -1 ? line : line.slice(0, colon);
      let value = colon === -1 ? "" : line.slice(colon + 1);
      if (value.startsWith(" ")) value = value.slice(1);

      if (field === "event") event = value;
      else if (field === "data") data.push(value);
    }

    if (data.length === 0) return;

    const raw = data.join("\n");
    let parsed;
    try {
      parsed = JSON.parse(raw);
    } catch {
      parsed = raw;
    }
    onEvent(event, parsed);
  }

  return {
    feed(text) {
      buffer += text.replace(/\r\n?/g, "\n");
      let end;
      while ((end = buffer.indexOf("\n\n")) !== -1) {
        const block = buffer.slice(0, end);
        buffer = buffer.slice(end + 2);
        if (block.trim()) dispatch(block);
      }
    },
    flush() {
      if (buffer.trim()) dispatch(buffer);
      buffer = "";
    },
  };
}
