// @vitest-environment jsdom

import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import {
  enhanceCodeBlocks,
  initializeCodeBlocks,
} from "../frontend/src/shared/code_block.js";

class StubCodeBlock extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) {
      return;
    }

    const root = this.attachShadow({ mode: "open" });
    const language = (this.getAttribute("language") || "").toUpperCase();

    root.innerHTML = `
      <div class="header">
        <div class="label-container"><span class="label">${language}</span></div>
        <div class="header-actions">
          <button class="copy-button" type="button">Copy</button>
        </div>
      </div>
      <div class="code-container"></div>`;
    root.querySelector(".code-container").textContent = this.textContent;
  }

  getCode() {
    return this.textContent;
  }
}

beforeAll(() => {
  if (!customElements.get("code-block")) {
    customElements.define("code-block", StubCodeBlock);
  }

  initializeCodeBlocks();
});

beforeEach(() => {
  document.body.innerHTML = "";
});

function renderBlock(markup) {
  const root = document.createElement("div");
  root.innerHTML = markup;
  document.body.appendChild(root);
  enhanceCodeBlocks(root);
  return root;
}

describe("code blocks", () => {
  it("upgrades a pre block to the ProfPowell code-block element", () => {
    const root = renderBlock(
      '<pre><code class="language-html">&lt;svg viewBox="0 0 10 10"&gt;\n&lt;circle r="4"/&gt;\n&lt;/svg&gt;\n</code></pre>',
    );

    expect(root.querySelector("pre")).toBeNull();

    const shell = root.querySelector(".code-block-shell");
    const block = shell.querySelector("code-block");

    expect(block.getAttribute("language")).toBe("html");
    expect(block.hasAttribute("show-lines")).toBe(true);
    expect(block.textContent).toBe(
      '<svg viewBox="0 0 10 10">\n<circle r="4"/>\n</svg>',
    );
    expect(block.shadowRoot.querySelector(".label").textContent).toBe("HTML");

    const [copyButton, previewButton] = block.shadowRoot.querySelectorAll(
      ".header-actions button",
    );

    expect(copyButton.querySelector("svg.lucide-copy")).not.toBeNull();
    expect(copyButton.getAttribute("aria-label")).toBe("Copy code");
    expect(previewButton.querySelector("svg.lucide-eye")).not.toBeNull();
    expect(previewButton.getAttribute("aria-label")).toBe("Preview code");
  });

  it("only adds Preview for html and svg blocks", () => {
    const root = renderBlock(
      '<pre><code class="language-js">const x = 1;\n</code></pre>',
    );
    const block = root.querySelector("code-block");

    expect(block.getAttribute("language")).toBe("js");
    expect(block.shadowRoot.querySelector(".preview-button")).toBeNull();
    expect(block.shadowRoot.querySelector(".code-block-preview")).toBeNull();
  });

  it("toggles a sandboxed preview from the shadow header button", () => {
    const root = renderBlock(
      '<pre><code class="language-html">&lt;svg viewBox="0 0 10 10"&gt;&lt;circle/&gt;&lt;/svg&gt;\n</code></pre>',
    );
    const block = root.querySelector("code-block");
    const previewButton = block.shadowRoot.querySelector(".preview-button");
    const codeContainer = block.shadowRoot.querySelector(".code-container");

    previewButton.click();

    const preview = block.shadowRoot.querySelector(".code-block-preview");

    expect(preview).not.toBeNull();
    expect(preview.hidden).toBe(false);
    expect(preview.previousElementSibling).toBe(codeContainer);
    expect(codeContainer.style.display).toBe("none");
    expect(preview.getAttribute("sandbox")).toBe("allow-same-origin");
    expect(preview.srcdoc).toContain('<svg viewBox="0 0 10 10">');
    expect(preview.srcdoc).toContain('class="svg-preview"');
    expect(previewButton.querySelector("svg.lucide-eye-off")).not.toBeNull();
    expect(previewButton.getAttribute("aria-label")).toBe("Close preview");
    expect(previewButton.getAttribute("aria-pressed")).toBe("true");

    previewButton.click();

    expect(preview.hidden).toBe(true);
    expect(codeContainer.style.display).toBe("");
    expect(previewButton.querySelector("svg.lucide-eye")).not.toBeNull();
    expect(previewButton.getAttribute("aria-label")).toBe("Preview code");
    expect(previewButton.getAttribute("aria-pressed")).toBe("false");
  });

  it("copies with lucide copy/check icons and shows feedback", async () => {
    vi.useFakeTimers();

    const writeText = vi.fn().mockResolvedValue(undefined);

    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText },
    });

    const root = renderBlock(
      '<pre><code class="language-js">const x = 1;\n</code></pre>',
    );
    const block = root.querySelector("code-block");
    const copy = block.shadowRoot.querySelector(".copy-button");

    expect(copy.querySelector("svg.lucide-copy")).not.toBeNull();

    copy.click();
    await vi.advanceTimersByTimeAsync(0);

    expect(writeText).toHaveBeenCalledWith("const x = 1;");
    expect(copy.querySelector("svg.lucide-check")).not.toBeNull();
    expect(copy.classList.contains("copied")).toBe(false);
    expect(copy.getAttribute("aria-label")).toBe("Code copied to clipboard");

    vi.advanceTimersByTime(2000);

    expect(copy.querySelector("svg.lucide-copy")).not.toBeNull();
    expect(copy.classList.contains("copied")).toBe(false);
    expect(copy.getAttribute("aria-label")).toBe("Copy code");
    vi.useRealTimers();
  });

  it("leaves plain code blocks untouched when the valve disables them", () => {
    initializeCodeBlocks({ enabled: false });

    const root = renderBlock(
      '<pre><code class="language-html">&lt;svg&gt;&lt;/svg&gt;\n</code></pre>',
    );

    expect(root.querySelector(".code-block-shell")).toBeNull();
    expect(root.querySelector("code-block")).toBeNull();
    expect(root.querySelector("pre code").textContent).toBe("<svg></svg>\n");

    initializeCodeBlocks({ enabled: true });
  });

  it("does not trigger an enclosing option button from preview or copy", () => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
    });

    const option = document.createElement("button");

    option.innerHTML =
      '<pre><code class="language-html">&lt;svg&gt;&lt;/svg&gt;\n</code></pre>';
    document.body.appendChild(option);
    enhanceCodeBlocks(option);

    const clicked = vi.fn();

    option.addEventListener("click", clicked);

    const block = option.querySelector("code-block");

    block.shadowRoot.querySelector(".preview-button").click();
    block.shadowRoot.querySelector(".copy-button").click();

    expect(clicked).not.toHaveBeenCalled();
    expect(
      block.shadowRoot.querySelector(".code-block-preview"),
    ).not.toBeNull();
  });
});
