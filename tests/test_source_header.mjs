import assert from "node:assert/strict";
import test from "node:test";
import { renderSourceHeader } from "../docs/js/views/source_header.js";

function makeFakeDom() {
  const created = [];
  function createElement(tag) {
    const node = {
      tag,
      attrs: {},
      listeners: {},
      children: [],
      setAttribute(k, v) {
        this.attrs[k] = String(v);
      },
      addEventListener(evt, fn) {
        this.listeners[evt] = fn;
      },
      append(...items) {
        this.children.push(...items);
      },
      replaceChildren(...items) {
        this.children = items.filter((c) => c !== null && c !== undefined);
      },
    };
    created.push(node);
    return node;
  }
  return {
    document: { createElement },
    created,
  };
}

test("renderSourceHeader wires refresh-live button, loading state, seconds timestamp, and status notice", () => {
  const { document } = makeFakeDom();
  globalThis.document = document;

  const container = document.createElement("p");
  let clicked = 0;
  const source = {
    isMultiCompany: true,
    isLive: true,
    companyCount: 2,
    boardNames: "Ashby, Cohere",
    downloaded: "2026-12-21T20:25:42Z",
  };

  renderSourceHeader(container, source, {
    isRefreshing: false,
    refreshNotice: null,
    onRefreshLive: () => {
      clicked += 1;
    },
  });

  const btn = container.children.find((c) => c && typeof c === "object" && c.tag === "button");
  assert.ok(btn, "expected Refresh live button");
  assert.equal(btn.children[0], "↻ Refresh live");
  assert.equal(btn.attrs.disabled, undefined);
  assert.equal(typeof btn.listeners.click, "function");
  btn.listeners.click();
  assert.equal(clicked, 1);

  // Live timestamp includes seconds so back-to-back refreshes visibly advance
  const textParts = container.children.filter((c) => typeof c === "string").join(" ");
  assert.match(textParts, /\d{2}:\d{2}:\d{2}/);

  // Loading state disables button and displays Refreshing...
  renderSourceHeader(container, source, {
    isRefreshing: true,
    refreshNotice: null,
    onRefreshLive: () => {},
  });
  const busyBtn = container.children.find((c) => c && typeof c === "object" && c.tag === "button");
  assert.equal(busyBtn.children[0], "↻ Refreshing…");
  assert.equal(busyBtn.attrs.disabled, "");
  assert.equal(busyBtn.attrs["aria-busy"], "true");

  // Completion notice renders inline status confirmation
  renderSourceHeader(container, source, {
    isRefreshing: false,
    refreshNotice: { kind: "ok", text: "Refreshed 2 live boards (140 jobs)" },
    onRefreshLive: () => {},
  });
  const notice = container.children.find(
    (c) => c && typeof c === "object" && c.attrs.class === "refresh-live-notice"
  );
  assert.ok(notice, "expected status notice span");
  assert.equal(notice.children[0], "✓ Refreshed 2 live boards (140 jobs)");
});
