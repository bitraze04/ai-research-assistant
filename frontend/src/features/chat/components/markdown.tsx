import "katex/dist/katex.min.css";

import { Check, Copy } from "lucide-react";
import * as React from "react";
import ReactMarkdown, { type Components, type Options } from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";

import type { Citation } from "@/lib/api/types";
import { useCopy } from "@/lib/use-copy";

import { citationNumber, remarkCitations } from "../citations";
import { normalizeMath } from "../math";
import { CitationChip } from "./citation";

const CitationsContext = React.createContext<Citation[]>([]);

function MarkdownLink({ href, children }: { href?: string; children?: React.ReactNode }) {
  const citations = React.useContext(CitationsContext);
  const number = citationNumber(href);
  if (number !== null) {
    const citation = citations.find((c) => c.marker === number);
    return citation ? <CitationChip citation={citation} /> : <>{children}</>;
  }
  // Model output may contain links: open them safely outside the app.
  return (
    <a href={href} target="_blank" rel="noopener noreferrer nofollow">
      {children}
    </a>
  );
}

function CodeBlock({ children }: { children?: React.ReactNode }) {
  const ref = React.useRef<HTMLPreElement>(null);
  const { copied, copy } = useCopy();
  const code = React.Children.toArray(children)[0];
  const language = React.isValidElement<{ className?: string }>(code)
    ? /language-([\w-]+)/.exec(code.props.className ?? "")?.[1]
    : undefined;

  return (
    <div className="code-block">
      <div className="code-block-header">
        <span>{language ?? "code"}</span>
        <button
          type="button"
          onClick={() => void copy(ref.current?.textContent ?? "")}
          aria-label={copied ? "Copied" : "Copy code"}
        >
          {copied ? <Check /> : <Copy />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre ref={ref}>{children}</pre>
    </div>
  );
}

const components: Components = {
  pre: ({ children }) => <CodeBlock>{children}</CodeBlock>,
  a: ({ href, children }) => <MarkdownLink href={href}>{children}</MarkdownLink>,
  table: ({ children }) => (
    <div className="table-wrap">
      <table>{children}</table>
    </div>
  ),
  // No remote images: they would leak the reader's IP to arbitrary hosts.
  img: ({ alt }) => (alt ? <span className="text-muted-foreground">[image: {alt}]</span> : null),
};

const remarkPlugins: Options["remarkPlugins"] = [
  remarkGfm,
  [remarkMath, { singleDollarTextMath: false }],
  remarkCitations,
];
// maxSize stops a formula from asking for enormous boxes.
const rehypePlugins: Options["rehypePlugins"] = [[rehypeKatex, { strict: false, maxSize: 20 }]];
const NO_CITATIONS: Citation[] = [];

/**
 * Renders model output as Markdown. Raw HTML is dropped (`skipHtml`) and
 * react-markdown's default URL transform strips `javascript:` and similar.
 */
export const Markdown = React.memo(function Markdown({
  content,
  citations = NO_CITATIONS,
}: {
  content: string;
  citations?: Citation[];
}) {
  return (
    <CitationsContext value={citations}>
      <div className="markdown">
        <ReactMarkdown
          remarkPlugins={remarkPlugins}
          rehypePlugins={rehypePlugins}
          components={components}
          skipHtml
        >
          {normalizeMath(content)}
        </ReactMarkdown>
      </div>
    </CitationsContext>
  );
});
