import type { Citation } from "@/lib/api/types";

/** Link target that stands for citation N inside rendered Markdown. */
const CITATION_HREF = /^#citation-(\d+)$/;
const MARKER = /\[S(\d+)\]/g;

export function citationNumber(href: string | undefined): number | null {
  const match = CITATION_HREF.exec(href ?? "");
  return match ? Number(match[1]) : null;
}

interface MdNode {
  type: string;
  value?: string;
  url?: string;
  children?: MdNode[];
}

/**
 * Remark plugin: turn the backend's [S1] markers into links the Markdown
 * component renders as citation buttons. Only text is touched, so code that
 * happens to contain "[S1]" is left alone.
 */
export function remarkCitations() {
  const visit = (node: MdNode): void => {
    if (!node.children || node.type === "link") return;
    node.children = node.children.flatMap((child) => {
      if (child.type !== "text" || !child.value) {
        visit(child);
        return [child];
      }
      const parts: MdNode[] = [];
      let last = 0;
      for (const match of child.value.matchAll(MARKER)) {
        if (match.index > last) parts.push({ type: "text", value: child.value.slice(last, match.index) });
        parts.push({
          type: "link",
          url: `#citation-${match[1]}`,
          children: [{ type: "text", value: match[0] }],
        });
        last = match.index + match[0].length;
      }
      if (last < child.value.length) parts.push({ type: "text", value: child.value.slice(last) });
      return parts;
    });
  };
  return visit;
}

/** "page 4", "pages 4–5", a section name, or both. */
export function citationLocation(citation: Citation): string {
  const { page_start: start, page_end: end, heading } = citation;
  const pages =
    start == null ? null : end == null || end === start ? `page ${start}` : `pages ${start}–${end}`;
  return [pages, heading].filter(Boolean).join(" · ");
}

/** The reply as plain text for the clipboard, with its sources listed. */
export function textWithSources(content: string, citations: Citation[]): string {
  if (citations.length === 0) return content;
  const sources = citations.map((c) => {
    const location = citationLocation(c);
    return `[${c.marker}] ${c.filename}${location ? `, ${location}` : ""}`;
  });
  return `${content.replace(MARKER, "[$1]")}\n\nSources:\n${sources.join("\n")}`;
}
