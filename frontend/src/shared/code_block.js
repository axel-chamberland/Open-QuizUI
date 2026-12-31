import { copyToClipboard } from "./clipboard.js";

const CODE_BLOCK_URL =
  "https://cdn.jsdelivr.net/npm/@profpowell/code-block@2.10.0/dist/code-block.js";
const PREVIEW_LANGUAGES = new Set(["html", "htm", "svg", "xhtml"]);
const PREVIEW_STYLES =
  "body{padding:12px;font-family:system-ui}" +
  "img,svg,video,canvas{max-width:100%;height:auto}svg{max-height:240px}" +
  ".svg-preview{display:flex;align-items:center;justify-content:center;min-height:160px}" +
  ".svg-preview svg{width:auto;height:auto}";

const ICONS = {
  copy: '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  eye: '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
  "eye-off":
    '<path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.747 10.747 0 0 1-1.444 2.49"/><path d="M14.084 14.158a3 3 0 0 1-4.242-4.242"/><path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143"/><path d="m2 2 20 20"/>',
  "triangle-alert":
    '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
};

let libraryPromise;
let libraryFailed = false;
let initialized = false;
let enabled = true;

const codeLanguage = (element) =>
  element?.className?.match(/(?:^|\s)language-([\w+-]+)/)?.[1] || "";

function icon(name) {
  return (
    `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" ` +
    `stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" ` +
    `class="lucide lucide-${name}" aria-hidden="true">${ICONS[name]}</svg>`
  );
}

function styleIconButton(button) {
  Object.assign(button.style, {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    width: "28px",
    height: "28px",
    padding: "0",
    lineHeight: "0",
    flexShrink: "0",
  });
}

function isDarkTheme() {
  const background = getComputedStyle(document.body).backgroundColor || "";
  const rgbMatch = /^rgba?\(([^)]+)\)/i.exec(background);
  const rgb = rgbMatch?.[1].match(/[\d.]+/g);

  if (rgb?.length >= 3) {
    if (rgb.length >= 4 && Number(rgb[3]) === 0) {
      return false;
    }

    const [r, g, b] = rgb.map(Number);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b < 128;
  }

  const oklch = /oklch\(\s*([\d.]+)(%?)/i.exec(background);

  if (oklch) {
    let lightness = Number(oklch[1]);

    if (oklch[2] === "%" || lightness > 1) {
      lightness /= 100;
    }

    return lightness < 0.5;
  }

  return false;
}

function buildPreviewDocument(code, language) {
  if (/^\s*(?:<!doctype\s+html|<html\b)/i.test(code)) {
    return code;
  }

  const styles = getComputedStyle(document.body);
  const dark = isDarkTheme();
  const background =
    styles.backgroundColor && styles.backgroundColor !== "rgba(0, 0, 0, 0)"
      ? styles.backgroundColor
      : dark
        ? "#0d1117"
        : "#ffffff";
  const color = styles.color || (dark ? "#e6edf3" : "#111111");
  const isSvg = language === "svg" || /^\s*<svg[\s>]/i.test(code);
  const bodyClass = isSvg ? ' class="svg-preview"' : "";
  const scheme = dark ? "dark" : "light";
  const previewStyles =
    `*{box-sizing:border-box}html,body{margin:0;color-scheme:${scheme};` +
    `background:${background};color:${color}}` +
    PREVIEW_STYLES;

  return (
    `<!doctype html><html><head><meta charset="utf-8">` +
    `<style>${previewStyles}</style></head><body${bodyClass}>${code}</body></html>`
  );
}

function resizePreview(preview) {
  try {
    const document = preview.contentDocument;

    if (!document) {
      return;
    }

    const height = Math.max(
      document.documentElement?.scrollHeight || 0,
      document.body?.scrollHeight || 0,
    );

    if (height > 0) {
      preview.style.height = `${Math.min(Math.max(height, 80), 480)}px`;
    }
  } catch {}
}

function setPreviewState(button, open) {
  button.innerHTML = icon(open ? "eye-off" : "eye");
  button.setAttribute("aria-pressed", String(open));

  const label = open ? "Close preview" : "Preview code";

  button.setAttribute("aria-label", label);
  button.title = label;
}

function togglePreview(block, button, source, language) {
  const root = block.shadowRoot;

  if (!root) {
    return;
  }

  const existing = root.querySelector(".code-block-preview");
  const codeContainer = root.querySelector(".code-container");
  const expandButton = root.querySelector(".expand-button");

  if (existing && !existing.hidden) {
    existing.hidden = true;
    existing.style.display = "none";
    codeContainer.style.display = "";
    if (expandButton) {
      expandButton.style.display = "";
    }
    setPreviewState(button, false);
    return;
  }

  let preview = existing;

  if (!preview) {
    preview = document.createElement("iframe");
    preview.className = "code-block-preview";
    preview.title = "Code preview";
    preview.setAttribute("sandbox", "allow-same-origin");
    preview.srcdoc = buildPreviewDocument(source, language);
    preview.addEventListener("load", () => resizePreview(preview));
    Object.assign(preview.style, {
      display: "block",
      width: "100%",
      border: "0",
      background: "transparent",
      minHeight: "80px",
    });
    codeContainer.after(preview);
  }

  codeContainer.style.display = "none";
  if (expandButton) {
    expandButton.style.display = "none";
  }
  preview.hidden = false;
  preview.style.display = "block";
  setPreviewState(button, true);
}

function setupCopyButton(block, source) {
  const actions = block.shadowRoot?.querySelector(".header-actions");
  const original = actions?.querySelector(
    ".copy-button:not(.preview-button):not([data-quiz-copy])",
  );

  if (!original) {
    return;
  }

  const button = document.createElement("button");
  let resetTimer;

  button.type = "button";
  button.className = "copy-button";
  button.dataset.quizCopy = "true";
  button.title = "Copy code";
  button.setAttribute("aria-label", "Copy code");
  button.innerHTML = icon("copy");
  styleIconButton(button);

  const showState = (name, label, className) => {
    button.innerHTML = icon(name);
    button.setAttribute("aria-label", label);
    button.title = label;
    button.classList.remove("copied", "failed");

    if (className) {
      button.classList.add(className);
    }
  };

  button.addEventListener("click", async (event) => {
    event.stopPropagation();

    const copied = await copyToClipboard(source);

    showState(
      copied ? "check" : "triangle-alert",
      copied ? "Code copied to clipboard" : "Failed to copy code",
      copied ? "" : "failed",
    );
    clearTimeout(resetTimer);
    resetTimer = setTimeout(() => {
      showState("copy", "Copy code", "");
    }, 2000);
  });

  original.replaceWith(button);
}

function setupPreviewButton(shell, block, source, language) {
  if (!PREVIEW_LANGUAGES.has(language)) {
    return;
  }

  const actions = block.shadowRoot?.querySelector(".header-actions");

  if (!actions || actions.querySelector(".preview-button")) {
    return;
  }

  const button = document.createElement("button");

  button.type = "button";
  button.className = "copy-button preview-button";
  button.dataset.quizPreview = "true";
  setPreviewState(button, false);
  styleIconButton(button);
  button.addEventListener("click", (event) => {
    event.stopPropagation();
    togglePreview(block, button, source, language);
  });
  actions.appendChild(button);
}

function applyButtonStyles(block) {
  const root = block.shadowRoot;

  if (!root || root.querySelector("style[data-quiz-code-block]")) {
    return;
  }

  const style = document.createElement("style");

  style.dataset.quizCodeBlock = "true";
  style.textContent =
    ".copy-button:focus{outline:none}" +
    ".copy-button:focus-visible{outline:2px solid var(--cb-focus-color);outline-offset:2px}";
  root.appendChild(style);
}

function enhanceHeader(shell, block, source, language) {
  const attach = () => {
    const actions = block.shadowRoot?.querySelector(".header-actions");

    if (!actions) {
      return false;
    }

    applyButtonStyles(block);
    setupCopyButton(block, source);
    setupPreviewButton(shell, block, source, language);

    return true;
  };

  if (!attach()) {
    let attempts = 0;
    const timer = setInterval(() => {
      if (attach() || ++attempts > 20) {
        clearInterval(timer);
      }
    }, 25);
  }
}

function upgradePre(pre) {
  const code = pre.querySelector("code");
  const source = (code?.textContent ?? pre.textContent ?? "").replace(
    /\n+$/,
    "",
  );
  const language = (
    codeLanguage(code) ||
    codeLanguage(pre) ||
    "plaintext"
  ).toLowerCase();
  const parent = pre.parentNode;

  if (!parent) {
    return;
  }

  pre.removeAttribute("data-code-block-pending");

  const shell = document.createElement("div");
  const block = document.createElement("code-block");

  shell.className = "code-block-shell";
  block.setAttribute("language", language);
  block.setAttribute("show-lines", "");
  block.setAttribute("theme", isDarkTheme() ? "dark" : "light");
  block.textContent = source;
  block.addEventListener("click", (event) => {
    const origin = event.composedPath?.()[0];

    if (origin?.closest?.("button, a")) {
      event.stopPropagation();
    }
  });

  try {
    shell.appendChild(block);
    parent.insertBefore(shell, pre);

    if (!block.shadowRoot) {
      throw new Error("Code block component did not render");
    }

    enhanceHeader(shell, block, source, language);
    pre.remove();
  } catch {
    shell.remove();
  }
}

function revertPending() {
  document.querySelectorAll("pre[data-code-block-pending]").forEach((pre) => {
    pre.removeAttribute("data-code-block-pending");
  });
}

function upgradePending() {
  document.querySelectorAll("pre[data-code-block-pending]").forEach((pre) => {
    if (!pre.closest(".code-block-shell")) {
      upgradePre(pre);
    } else {
      pre.removeAttribute("data-code-block-pending");
    }
  });
}

function loadLibrary() {
  if (
    typeof customElements !== "undefined" &&
    customElements.get("code-block")
  ) {
    upgradePending();
    return Promise.resolve(true);
  }

  if (libraryFailed || libraryPromise) {
    return libraryPromise || Promise.resolve(false);
  }

  libraryPromise = new Promise((resolve) => {
    const script = document.createElement("script");
    const fail = () => {
      libraryFailed = true;
      revertPending();
      resolve(false);
    };

    script.type = "module";
    script.src = CODE_BLOCK_URL;
    script.onload = () => {
      if (
        typeof customElements !== "undefined" &&
        customElements.get("code-block")
      ) {
        upgradePending();
        resolve(true);
      } else {
        fail();
      }
    };
    script.onerror = fail;
    document.head.appendChild(script);
  });

  return libraryPromise;
}

export function enhanceCodeBlocks(root = document) {
  if (!root || !enabled) {
    return;
  }

  const pres = [];

  if (root.nodeType === Node.ELEMENT_NODE && root.matches?.("pre")) {
    pres.push(root);
  }

  root.querySelectorAll?.("pre").forEach((pre) => pres.push(pre));

  if (!pres.length) {
    return;
  }

  if (
    typeof customElements !== "undefined" &&
    customElements.get("code-block")
  ) {
    pres.forEach((pre) => {
      if (!pre.closest(".code-block-shell")) {
        upgradePre(pre);
      }
    });
    return;
  }

  if (libraryFailed) {
    return;
  }

  let pending = false;

  pres.forEach((pre) => {
    if (!pre.closest(".code-block-shell")) {
      pre.dataset.codeBlockPending = "true";
      pending = true;
    }
  });

  if (pending) {
    loadLibrary();
  }
}

export function initializeCodeBlocks({ enabled: on = true } = {}) {
  enabled = on;

  if (!enabled || initialized) {
    return;
  }

  initialized = true;

  enhanceCodeBlocks(document);

  new MutationObserver((mutations) => {
    mutations.forEach((mutation) =>
      mutation.addedNodes.forEach((node) => {
        if (node.nodeType === Node.ELEMENT_NODE) {
          enhanceCodeBlocks(node);
        }
      }),
    );
  }).observe(document.body, { childList: true, subtree: true });
}
