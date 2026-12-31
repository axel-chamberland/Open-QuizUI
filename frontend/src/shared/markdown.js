function escapeHtml(value) {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/'/g, "&#39;");
}

// A code block the backend already turned into HTML: <pre><code>…</code></pre>.
const CODE_BLOCK_HTML =
  /<pre\b[^>]*>\s*<code\b[^>]*>[\s\S]*?<\/code>\s*<\/pre>/g;
const CODE_BLOCK_BODY = /(<code\b[^>]*>)([\s\S]*?)(<\/code>)/;

// A Markdown fence still present in frontend-only text: ```lang\n…\n```.
// The closing fence must be at least as long as the opening one.
const CODE_FENCE =
  /^(`{3,})([\w+-]*)[^\S\n]*\n([\s\S]*?)^[ \t]*\1`*[^\S\n]*$/gm;

// An inline code span, delimited by matching runs of backticks so the
// backticks of a longer fence are not paired off as empty spans.
const INLINE_CODE = /(?<!`)(`+)(?!`)([\s\S]*?)(?<!`)\1(?!`)/g;

// A paragraph holding one or more preformatted blocks, either kept whole by
// the backend or protected while the surrounding Markdown was rendered.
const PARAGRAPH_WITH_CODE = /<p>([\s\S]*?)<\/p>/g;
const CODE_BLOCK = /(<pre\b[^>]*>[\s\S]*?<\/pre>)/g;

/**
 * Whether the inside of a <code> element is still raw source. The backend
 * escapes what it produces, so an unescaped `<` means the code came from the
 * frontend (an editor, a copy) and must not become live markup.
 */
function needsEscaping(body) {
  return body.includes("<");
}

/**
 * Bake a code block into the HTML it should display as. A block coming from
 * the backend, or from the editor, may hold unescaped source; escaping only
 * the body keeps the <code> tag and its language class intact.
 */
function codeBlockHtml(block) {
  return block.replace(
    CODE_BLOCK_BODY,
    (_, opening, body, closing) =>
      opening + (needsEscaping(body) ? escapeHtml(body) : body) + closing,
  );
}

/** Turn a ``` fence into the same <pre><code> the backend emits. */
function fencedCodeHtml(language, content) {
  const className = language ? ` class="language-${language}"` : "";
  return `<pre><code${className}>${escapeHtml(content)}</code></pre>`;
}

/** The language a <code> element was tagged with, if any. */
function codeLanguage(code) {
  return code?.className.match(/(?:^|\s)language-([\w+-]+)/)?.[1] || "";
}

/**
 * Move <pre> blocks out of the paragraph that wraps them, keeping any text
 * around them in its own paragraph. Markdown puts a fence inside <p> when the
 * backend emitted it before the block/no-block boundary was handled.
 */
function hoistCodeBlocks(html) {
  return html.replace(PARAGRAPH_WITH_CODE, (paragraph, inner) => {
    if (!inner.includes("<pre")) return paragraph;

    return inner
      .split(CODE_BLOCK)
      .map((part, index) => {
        // Even indexes are paragraphs, odd ones are the code blocks.
        if (index % 2) return part;
        const text = part.trim();
        return text ? `<p>${text}</p>` : "";
      })
      .join("");
  });
}

export function renderMarkdown(text, mathReady) {
  if (!text) return "";

  const protectedParts = [];

  function protect(value) {
    const index = protectedParts.length;
    protectedParts.push(value);
    return `\uE000${index}\uE001`;
  }

  // Protect fenced code blocks first.
  // Everything inside a fenced block is treated literally.
  // The backend already emits <pre><code>, so accept both forms.
  text = text.replace(CODE_BLOCK_HTML, (block) =>
    protect(codeBlockHtml(block)),
  );
  text = text.replace(CODE_FENCE, (_, fence, language, content) =>
    protect(fencedCodeHtml(language, content)),
  );

  // Protect inline code.
  // Everything between backticks is treated literally.
  text = text.replace(INLINE_CODE, (_, ticks, content) =>
    protect(`<code>${escapeHtml(content)}</code>`),
  );

  // Protect math from Markdown processing.
  text = text.replace(
    /\$\$[\s\S]*?\$\$|\$(?!\$)[^\r\n]*?\$(?!\$)|\\\([^\r\n]*?\\\)|\\\[[\s\S]*?\\\]/g,
    (match) => {
      if (mathReady) return protect(escapeHtml(match));

      const delimiterLength =
        match.startsWith("$") && !match.startsWith("$$") ? 1 : 2;
      return protect(
        `<code>${escapeHtml(match.slice(delimiterLength, -delimiterLength))}</code>`,
      );
    },
  );

  // Escape things that look like HTML tags but aren't actually
  // part of a valid HTML element.
  const voidElements = new Set([
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
  ]);

  text = text.replace(
    /<\/?(\p{L}[\p{L}\p{N}-]*)(?:\s[^>]*)?>/gu,
    (match, tagName, offset, wholeText) => {
      const tag = tagName.toLowerCase();

      // Closing tags are valid if they appear.
      if (match.startsWith("</")) {
        return match;
      }

      // Self-closing tags are valid.
      if (/\/>$/.test(match)) {
        return match;
      }

      // Void HTML elements don't need a closing tag.
      if (voidElements.has(tag)) {
        return match;
      }

      // For normal elements, require a matching closing tag.
      const closingTag = new RegExp(`</${tag}\\s*>`, "iu");

      if (closingTag.test(wholeText.slice(offset + match.length))) {
        return match;
      }

      // Otherwise, treat it as literal text.
      return match.replace(/</g, "&lt;").replace(/>/g, "&gt;");
    },
  );

  // Markdown.
  // Code spans and code blocks are already protected.
  text = text
    .replace(/(?<!\\)((?:\\\\)*)\\\*/g, (_, slashes) =>
      protect("\\".repeat(slashes.length / 2) + "&#42;"),
    )
    .replace(/\*\*(.*?)\*\*/g, "<b>$1</b>")
    .replace(/\*(.*?)\*/g, "<i>$1</i>");

  // Restore protected content, then unwrap paragraphs around code blocks.
  const html = text.replace(
    /\uE000(\d+)\uE001/g,
    (_, index) => protectedParts[Number(index)],
  );

  return hoistCodeBlocks(html);
}

function svgToMarkdown(svg) {
  const copy = svg.cloneNode(true);
  const original = svg.outerHTML;
  let prefix = "SVG_TEXT_";
  while (original.includes(prefix)) prefix += "_";
  const labels = [];
  const walker = document.createTreeWalker(copy, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    // Keep label punctuation literal through Markdown and table parsing.
    const label = node.data.replace(
      /[&<>\[\]()*_`$|!~\\\r\n]/g,
      (char) => `&#${char.charCodeAt(0)};`,
    );
    node.data = `${prefix}${labels.push(label) - 1};`;
  }
  return copy.outerHTML
    .replace(/\r?\n/g, " ")
    .replace(new RegExp(`${prefix}(\\d+);`, "g"), (_, index) => labels[index]);
}

/*
 * Removes <p> and <br> HTML tags from formatted text.
 * Other HTML and Markdown content is preserved.
 */
export function toMarkdown(text) {
  if (!text) return "";

  // Apply custom markdown rendering rules to preserve protected items
  text = renderMarkdown(text, true);

  // fallback for if CDN is not allowed or offline
  const container = document.createElement("div");
  container.innerHTML = text;

  function convert(node) {
    if (node.nodeType === Node.TEXT_NODE) {
      return node.textContent;
    }

    if (node.nodeType !== Node.ELEMENT_NODE) {
      return "";
    }

    const tag = node.tagName.toLowerCase();

    if (tag === "svg" && node.namespaceURI === "http://www.w3.org/2000/svg") {
      return svgToMarkdown(node);
    }

    const content = [...node.childNodes].map(convert).join("");

    switch (tag) {
      // Text formatting
      case "strong":
      case "b":
        return `**${content}**`;

      case "em":
      case "i":
        return `*${content}*`;

      case "u":
        return `<u>${content}</u>`;

      case "s":
      case "strike":
      case "del":
        return `~~${content}~~`;

      // Paragraphs
      case "p":
        return `${content}\n\n`;

      case "br":
        return "\n";

      case "hr":
        return "\n\n---\n\n";

      // Links
      case "a": {
        const href = node.getAttribute("href");

        // A literal <a> with no content/href.
        if (!href && !content.trim()) {
          return "<a>";
        }

        if (!href) {
          return content;
        }

        const title = node.getAttribute("title");
        const titlePart = title ? ` "${title}"` : "";

        return `[${content}](${href}${titlePart})`;
      }

      // Images
      case "img": {
        const src = node.getAttribute("src");

        if (!src) {
          return "<img>";
        }

        const alt = node.getAttribute("alt") || "";
        const title = node.getAttribute("title");
        const titlePart = title ? ` "${title}"` : "";

        return `![${alt}](${src}${titlePart})`;
      }

      // Code
      case "code":
        if (node.parentElement?.tagName.toLowerCase() === "pre") {
          return content;
        }

        return `\`${content.replace(/`/g, "\\`")}\``;

      case "pre": {
        const code = node.querySelector(":scope > code");
        const value = code ? code.textContent : node.textContent;
        const language = codeLanguage(code);
        const content = value.replace(/\n+$/, "");
        const backtickRuns = content.match(/`+/g) || [];
        const fenceLength = Math.max(
          3,
          ...backtickRuns.map((run) => run.length + 1),
        );
        const fence = "`".repeat(fenceLength);

        return `\n\n${fence}${language}\n${content}\n${fence}\n\n`;
      }

      // Lists
      case "ul":
        return (
          "\n\n" +
          [...node.children]
            .filter((child) => child.tagName.toLowerCase() === "li")
            .map((child) => `- ${convert(child).trim()}`)
            .join("\n") +
          "\n\n"
        );

      case "ol":
        return (
          "\n\n" +
          [...node.children]
            .filter((child) => child.tagName.toLowerCase() === "li")
            .map((child, index) => `${index + 1}. ${convert(child).trim()}`)
            .join("\n") +
          "\n\n"
        );

      case "li":
        return content;

      // Tables
      case "table":
        return convertTable(node);

      // Blockquote
      case "blockquote":
        return (
          "\n\n" +
          content
            .trim()
            .split("\n")
            .map((line) => `> ${line}`)
            .join("\n") +
          "\n\n"
        );

      // Headings
      case "h1":
      case "h2":
      case "h3":
      case "h4":
      case "h5":
      case "h6": {
        const level = Number(tag[1]);
        return `\n\n${"#".repeat(level)} ${content.trim()}\n\n`;
      }

      // Media with no Markdown equivalent
      case "video":
      case "audio":
      case "iframe":
        return node.outerHTML;

      // Other elements: preserve their contents
      default:
        return content;
    }
  }

  function convertTable(table) {
    const rows = [
      ...table.querySelectorAll(":scope > tbody > tr, :scope > tr"),
    ];

    if (!rows.length) {
      return "";
    }

    const data = rows.map((row) =>
      [...row.children]
        .filter((cell) => ["th", "td"].includes(cell.tagName.toLowerCase()))
        .map((cell) =>
          convert(cell).trim().replace(/\|/g, "\\|").replace(/\n+/g, " "),
        ),
    );

    if (!data.length) {
      return "";
    }

    const columnCount = Math.max(...data.map((row) => row.length));

    const header = Array.from(
      { length: columnCount },
      (_, i) => data[0][i] || "",
    );

    const separator = Array.from({ length: columnCount }, () => "---");

    const body = data
      .slice(1)
      .map((row) =>
        Array.from({ length: columnCount }, (_, i) => row[i] || ""),
      );

    return [
      "",
      `| ${header.join(" | ")} |`,
      `| ${separator.join(" | ")} |`,
      ...body.map((row) => `| ${row.join(" | ")} |`),
      "",
    ].join("\n");
  }

  return [...container.childNodes]
    .map(convert)
    .join("")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}
