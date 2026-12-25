import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Markdown } from "./components/markdown";
import { normalizeMath } from "./math";

const formulas = (container: HTMLElement) =>
  [...container.querySelectorAll("annotation")].map((a) => a.textContent);

describe("formulas in Markdown", () => {
  it("renders inline and display formulas", () => {
    const { container } = render(
      <Markdown
        content={"So \\( \\displaystyle \\frac{1}{3} \\approx 0.33 \\) (rounded).\n\n\\[\nx^2\n\\]"}
      />,
    );
    expect(formulas(container)).toEqual(["\\displaystyle \\frac{1}{3} \\approx 0.33", "x^2"]);
    expect(container.querySelectorAll(".katex-display")).toHaveLength(1);
    expect(screen.getByText(/\(rounded\)/)).toBeInTheDocument();
  });

  it("keeps a display formula inside its list item", () => {
    const { container } = render(<Markdown content={"1. First:\n   \\[ a+b \\]\n2. Second"} />);
    expect(container.querySelectorAll("li")).toHaveLength(2);
    expect(container.querySelector("li .katex-display")).not.toBeNull();
  });

  it("leaves money and code alone", () => {
    const text = "It costs $5 to $10. `\\(x\\)`\n\n```tex\n\\[ y \\]\n```";
    const { container } = render(<Markdown content={text} />);
    expect(formulas(container)).toEqual([]);
    expect(screen.getByText(/It costs \$5 to \$10\./)).toBeInTheDocument();
    expect(normalizeMath(text)).toBe(text);
  });

  it("survives an invalid or unfinished formula, and unsafe commands", () => {
    const { container } = render(
      <Markdown content={"\\(\\frac{1}\\) then \\( open. \\[\\href{javascript:alert(1)}{x}\\]"} />,
    );
    expect(container.textContent).toContain("open.");
    expect(container.querySelector("a")).toBeNull();
  });
});
