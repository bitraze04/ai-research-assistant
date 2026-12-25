/** Code (left alone), then \[display\] and \(inline\) formulas. */
const CODE_OR_MATH = new RegExp(
  [
    String.raw`^[ \t]*(?<fence>${"`"}{3,}|~{3,})[\s\S]*?(?:^[ \t]*\k<fence>|(?![\s\S]))`,
    "(?<!`)(?<ticks>`+)(?!`)(?:(?!\\n[ \\t]*\\n)[\\s\\S])*?(?<!`)\\k<ticks>(?!`)",
    String.raw`^(?<indent>[ \t]*)(?<!\\)\\\[(?<block>[\s\S]+?)\\\][ \t]*$`,
    String.raw`(?<!\\)\\\[(?<display>[\s\S]+?)\\\]`,
    String.raw`(?<!\\)\\\((?<inline>[\s\S]+?)\\\)`,
  ].join("|"),
  "gm",
);

/**
 * Models write formulas as \(x\) and \[x\], but Markdown reads "\(" as an
 * escaped bracket. Rewrite them as $$x$$, which remark-math understands.
 * (Single dollars stay text: "$5 to $10" is money, not maths.)
 */
export function normalizeMath(markdown: string): string {
  if (!markdown.includes("\\(") && !markdown.includes("\\[")) return markdown;
  return markdown.replace(CODE_OR_MATH, (match: string, ...args: unknown[]) => {
    const groups = args.at(-1) as Record<string, string | undefined>;
    const formula = groups.block ?? groups.display ?? groups.inline;
    if (formula === undefined || formula.includes("$$")) return match;
    if (groups.block === undefined) return `$$${formula.trim()}$$`;
    const indent = groups.indent ?? "";
    return `${indent}$$\n${indent}${formula.trim()}\n${indent}$$`;
  });
}
