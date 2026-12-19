import { el } from "../dom.js";

export function renderSourceHeader(container, source, callbacks = {}) {
  if (!source) return;

  const formattedTime = source.downloaded
    ? source.isLive
      ? new Date(source.downloaded).toLocaleString("en-CA", {
          year: "numeric",
          month: "short",
          day: "numeric",
          hour: "2-digit",
          minute: "2-digit",
        })
      : new Date(source.downloaded).toLocaleDateString("en-CA", {
          year: "numeric",
          month: "long",
          day: "numeric",
          timeZone: "UTC",
        })
    : "unknown date";

  if (source.isMultiCompany) {
    const modeLabel = source.isLive
      ? `Live from ${source.companyCount} public `
      : `Fallback snapshot of ${source.companyCount} public `;
    const timeLabel = source.isLive
      ? `fetched ${formattedTime}`
      : `snapshot dated ${formattedTime}`;

    const refreshBtn = callbacks.onRefreshLive
      ? el(
          "button",
          {
            type: "button",
            class: "refresh-live-btn",
            style:
              "margin-left: 8px; background: none; border: none; color: var(--accent); cursor: pointer; font: inherit; font-size: 12px; text-decoration: underline; padding: 0;",
            onclick: () => callbacks.onRefreshLive(),
          },
          "↻ Refresh live"
        )
      : null;

    container.replaceChildren(
      `Data: ${modeLabel}`,
      el("span", { style: "font-weight: 600;" }, "Ashby"),
      ` job board feeds (${source.boardNames || "tracked companies"}), ${timeLabel}.`,
      refreshBtn,
      " An independent prototype, not affiliated with any of the named companies or Ashby."
    );
    return;
  }

  container.replaceChildren(
    `Data: a snapshot of the public ${source.provider || "Ashby"} `,
    el("a", { href: source.feed_url, rel: "noopener", target: "_blank" }, "job board feed"),
    ` for ${source.board}, downloaded ${formattedTime}. An independent prototype, ` +
      `not affiliated with ${source.board} or ${source.provider || "Ashby"}.`
  );
}
