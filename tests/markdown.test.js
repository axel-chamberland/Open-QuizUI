// @vitest-environment jsdom

import { describe, it, expect } from "vitest";
import { renderMarkdown, toMarkdown } from "../frontend/src/shared/markdown.js";

describe("renderMarkdown", () => {
  it("preserves escaped asterisks as literal text", () => {
    const container = document.createElement("div");
    container.innerHTML = renderMarkdown(
      String.raw`<p>Here is a literal \*asterisk\* and *real emphasis*.</p>`,
      false,
    );
    expect(container.textContent).toBe(
      "Here is a literal *asterisk* and real emphasis.",
    );
    expect(container.querySelector("i").textContent).toBe("real emphasis");
  });

  it("renders bold and italic Markdown", () => {
    expect(renderMarkdown("**bold** and *italic*", true)).toBe(
      "<b>bold</b> and <i>italic</i>",
    );
  });

  it("protects math from Markdown processing", () => {
    expect(renderMarkdown("$**x**$", true)).toBe("$**x**$");
  });

  it("preserves TeX as DOM text for MathJax", () => {
    const math = "$x < y$ and $$x &lt; y$$ and \\(x < y\\) and \\[\nx > y\n\\]";
    const container = document.createElement("div");
    container.innerHTML = renderMarkdown(`<p>${math}</p>`, true);

    expect(container.querySelector("p").textContent).toBe(math);
  });

  it("renders math as code when math is not ready", () => {
    expect(renderMarkdown("$x^2$", false)).toBe("<code>x^2</code>");
    expect(renderMarkdown("\\(x < y\\) and \\[x > y\\]", false)).toBe(
      "<code>x &lt; y</code> and <code>x &gt; y</code>",
    );
  });

  it("renders HTML entities and tags literally in the math fallback", () => {
    expect(renderMarkdown("$x &lt; y$ and $<b>x</b>$", false)).toBe(
      "<code>x &amp;lt; y</code> and <code>&lt;b&gt;x&lt;/b&gt;</code>",
    );
  });

  it("preserves valid HTML", () => {
    expect(renderMarkdown("<b>hello</b>", true)).toBe("<b>hello</b>");
  });

  it("escapes an unmatched HTML tag", () => {
    expect(renderMarkdown("<custom>", true)).toBe("&lt;custom&gt;");
  });

  it("returns an empty string for empty input", () => {
    expect(renderMarkdown("", true)).toBe("");
  });
});

/**
 * @vitest-environment jsdom
 */
describe("toMarkdown", () => {
  it("converts bold and italic HTML to Markdown", () => {
    expect(toMarkdown("<b>bold</b> and <i>italic</i>")).toBe(
      "**bold** and *italic*",
    );
  });

  it("converts paragraphs and line breaks", () => {
    expect(toMarkdown("<p>Hello</p><p>World</p>")).toBe("Hello\n\nWorld");
  });

  it("converts links", () => {
    expect(toMarkdown('<a href="https://example.com">Example</a>')).toBe(
      "[Example](https://example.com)",
    );
  });

  it("converts links with titles", () => {
    expect(
      toMarkdown('<a href="https://example.com" title="Site">Example</a>'),
    ).toBe('[Example](https://example.com "Site")');
  });

  it("converts images", () => {
    expect(toMarkdown('<img src="image.png" alt="A picture">')).toBe(
      "![A picture](image.png)",
    );
  });

  it("converts inline code", () => {
    expect(toMarkdown("<code>x &lt; 5</code>")).toBe("`x < 5`");
  });

  it("converts fenced code blocks", () => {
    expect(toMarkdown("<pre><code>const x = 1;</code></pre>")).toBe(
      "```\nconst x = 1;\n```",
    );
  });

  it("converts unordered lists", () => {
    expect(toMarkdown("<ul><li>One</li><li>Two</li></ul>")).toBe(
      "- One\n- Two",
    );
  });

  it("converts ordered lists", () => {
    expect(toMarkdown("<ol><li>One</li><li>Two</li></ol>")).toBe(
      "1. One\n2. Two",
    );
  });

  it("converts headings", () => {
    expect(toMarkdown("<h2>Title</h2>")).toBe("## Title");
  });

  it("converts blockquotes", () => {
    expect(toMarkdown("<blockquote>Hello\nWorld</blockquote>")).toBe(
      "> Hello\n> World",
    );
  });

  it("converts tables", () => {
    expect(
      toMarkdown(`
        <table>
          <tr><th>Name</th><th>Age</th></tr>
          <tr><td>Alice</td><td>20</td></tr>
        </table>
      `),
    ).toBe("| Name | Age |\n| --- | --- |\n| Alice | 20 |");
  });

  it("escapes pipes inside table cells", () => {
    expect(
      toMarkdown(`
        <table>
          <tr><th>A | B</th></tr>
        </table>
      `),
    ).toBe("| A \\| B |\n| --- |");
  });

  it("returns an empty string for empty input", () => {
    expect(toMarkdown("")).toBe("");
  });
});

it("escapes HTML inside inline code", () => {
  expect(renderMarkdown("`<b>hello</b>`", true)).toBe(
    "<code>&lt;b&gt;hello&lt;/b&gt;</code>",
  );
});

it("protects inline code from Markdown formatting", () => {
  expect(renderMarkdown("`**not bold**`", true)).toBe(
    "<code>**not bold**</code>",
  );
});

it("escapes HTML inside fenced code", () => {
  expect(renderMarkdown("```\n<div>hello</div>\n```", true)).toBe(
    "<pre><code>&lt;div&gt;hello&lt;/div&gt;\n</code></pre>",
  );
});

it("protects fenced code from Markdown formatting", () => {
  expect(renderMarkdown("```\n**not bold**\n```", true)).toBe(
    "<pre><code>**not bold**\n</code></pre>",
  );
});

it("protects math from Markdown formatting", () => {
  expect(renderMarkdown("$**x**$", true)).toBe("$**x**$");
});
it("escapes unmatched HTML tags", () => {
  expect(renderMarkdown("<custom>", true)).toBe("&lt;custom&gt;");
});

describe("inline SVG quiz export", () => {
  it("preserves SVG geometry and labels when copying a quiz in either format", async () => {
    const { formatQuizAsText, formatQuizAsFlashcards } =
      await import("../frontend/src/shared/formatting.js");
    const question = `<p>Read the diagram.</p><span><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 20">
      <path d="M 0 5 L 60 5" />
      <svg x="2"><text x="5" y="15">[Site A](https://example.org) | B &amp; C</text></svg>
    </svg></span>`;
    const quiz = {
      title: "Diagrams",
      questions: [{ question, options: ["A", "B"], correct_index: 0 }],
    };
    for (const copy of [formatQuizAsText, formatQuizAsFlashcards]) {
      const output = copy(quiz);
      const markup = output.match(/<svg\b[^\n]*<\/svg>/)?.[0];
      expect(markup).toBeDefined();
      expect(markup).not.toContain("[Site A](");
      expect(markup).not.toContain("|");
      const holder = document.createElement("div");
      holder.innerHTML = markup;
      expect(holder.querySelector("svg").getAttribute("viewBox")).toBe(
        "0 0 60 20",
      );
      expect(holder.querySelector("svg path").getAttribute("d")).toBe(
        "M 0 5 L 60 5",
      );
      expect(holder.querySelector("svg svg text").textContent).toBe(
        "[Site A](https://example.org) | B & C",
      );
    }
  });
});

describe("fenced code blocks", () => {
  it("keeps a fence out of its paragraph and shows its HTML literally", () => {
    const html = renderMarkdown(
      "<p>Before\n```html\n<svg></svg>\n```\nAfter</p>",
      false,
    );
    const holder = document.createElement("div");
    holder.innerHTML = html;

    expect([...holder.children].map((node) => node.tagName)).toEqual([
      "P",
      "PRE",
      "P",
    ]);
    expect(holder.querySelector("pre code").textContent).toBe("<svg></svg>\n");
    expect(holder.querySelector("svg")).toBeNull();
  });

  it("keeps the language of a backend code block", () => {
    const html =
      '<pre><code class="language-html">&lt;svg&gt;**text**&lt;/svg&gt;\n</code></pre>';
    const holder = document.createElement("div");
    holder.innerHTML = renderMarkdown(html, false);

    expect(holder.querySelector("code").textContent).toBe(
      "<svg>**text**</svg>\n",
    );
    expect(holder.querySelector("svg")).toBeNull();
  });

  it("round-trips the language when copying back to Markdown", () => {
    const html =
      '<pre><code class="language-html">&lt;svg&gt;**text**&lt;/svg&gt;\n</code></pre>';
    expect(toMarkdown(html)).toBe("```html\n<svg>**text**</svg>\n```");
  });

  it("shows raw and backend-escaped code identically", () => {
    const source =
      '<svg><circle fill="#2563eb"/><text>A &amp; B</text></svg>\n';
    const encoded = source
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
    const block = (body) =>
      `<pre><code class="language-html">${body}</code></pre>`;

    for (const body of [source, encoded]) {
      const holder = document.createElement("div");
      holder.innerHTML = renderMarkdown(block(body), false);

      expect(holder.querySelector("svg")).toBeNull();
      expect(holder.querySelector("code").textContent).toBe(source);
    }
  });

  it("keeps a longer fence's content raw, including shorter backticks", () => {
    const html = renderMarkdown(
      "Read this:\n\n````markdown\n```html\n<svg></svg>\n```\n````",
      false,
    );
    const holder = document.createElement("div");
    holder.innerHTML = html;

    expect(holder.querySelector("svg")).toBeNull();
    expect(holder.querySelector("code").className).toBe("language-markdown");
    expect(holder.querySelector("code").textContent).toBe(
      "```html\n<svg></svg>\n```\n",
    );
  });

  it("uses a longer fence and keeps the language when copying back", () => {
    const html =
      '<pre><code class="language-markdown">```html\n&lt;svg&gt;&lt;/svg&gt;\n```\n</code></pre>';
    expect(toMarkdown(html)).toBe(
      "````markdown\n```html\n<svg></svg>\n```\n````",
    );
  });

  it("keeps a multi-backtick inline span literal", () => {
    const html = renderMarkdown(
      "A fenced ```html block with `<svg></svg>` inside```",
      false,
    );
    const holder = document.createElement("div");
    holder.innerHTML = html;

    expect(holder.querySelector("svg")).toBeNull();
    expect(holder.querySelector("code").textContent).toBe(
      "html block with `<svg></svg>` inside",
    );
  });
});
