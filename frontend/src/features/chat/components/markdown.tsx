import { Check, Copy } from "lucide-react";
import * as React from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

import { useCopy } from "@/lib/use-copy";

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
  // Model output may contain links: open them safely outside the app.
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noopener noreferrer nofollow">
      {children}
    </a>
  ),
  table: ({ children }) => (
    <div className="table-wrap">
      <table>{children}</table>
    </div>
  ),
  // No remote images: they would leak the reader's IP to arbitrary hosts.
  img: ({ alt }) => (alt ? <span className="text-muted-foreground">[image: {alt}]</span> : null),
};

const remarkPlugins = [remarkGfm];

/**
 * Renders model output as Markdown. Raw HTML is dropped (`skipHtml`) and
 * react-markdown's default URL transform strips `javascript:` and similar.
 */
export const Markdown = React.memo(function Markdown({ content }: { content: string }) {
  return (
    <div className="markdown">
      <ReactMarkdown remarkPlugins={remarkPlugins} components={components} skipHtml>
        {content}
      </ReactMarkdown>
    </div>
  );
});
