# Formatting

Open QuizUI supports **HTML formatting within quiz questions and answer choices**. Any valid HTML can be used to format their content.

When using the **Action** function, Markdown formatting is also supported and is converted to HTML when the Action is called.

**Render LaTeX** uses MathJax to render mathematical expressions (optional setting).

## HTML

HTML can be used directly within questions and answer choices. This includes standard elements such as:

* **Text formatting** (`<strong>`, `<em>`, `<u>`, etc.)
* **Links** (`<a>`)
* **Images** (`<img>`)
* **Videos** (`<video>`)
* **Iframes** (`<iframe>`)
* **Lists** (`<ul>`, `<ol>`, `<li>`)
* **Code** (`<code>`, `<pre>`)
* **SVG** (`<svg>`)
* **Tables** (`<table>`, `<tr>`, `<td>`, etc.)

Any valid HTML can be used as part of a question or answer choice.


> **Note:** Files uploaded to Open WebUI can be embedded using the `/api/files/<file_id>/content` endpoint. For example, an uploaded image can be referenced with `<img src="/api/files/<file_id>/content">`. However, these URLs will stop working if the quiz is downloaded and opened outside of Open WebUI. Keep this in mind when embedding your own files. Images can also be encoded as Base64 and stored directly inside the quiz, allowing them to work when the quiz is used outside of Open WebUI.


## Mathematics

LaTeX expressions can be rendered with MathJax when the **Render LaTeX** (`render_latex`) valve is on.

Inline math:

```text
$E = mc^2$
```

or:

```text
\(E = mc^2\)
```

Displayed math:

```text
$$
E = mc^2
$$
```

or:

```text
\[
E = mc^2
\]
```

## Code

Code can be included using HTML:

```html
<pre><code>print("Hello, world!")</code></pre>
```

When using the Action function or the editor, Markdown code blocks and inline code are also supported. A fenced code block uses three backticks, optionally followed by the language:

````markdown
```html
<svg viewBox="0 0 10 10"><circle cx="5" cy="5" r="4"/></svg>
```
````

The **Enhanced Code Blocks** setting (`enhanced_code_blocks`) is off by default. When on, fenced blocks render with syntax highlighting, a language label, line numbers and a **Copy** button. HTML and SVG blocks also get a **Preview** button that shows the rendered result inside the block.

If the setting is off, or the CDN cannot be reached, code blocks render as plain `<pre><code>` without highlighting or buttons. See [Customization](Customization.md#enhanced-code-blocks).

## Tables

HTML tables can be used directly within questions and answer choices.

When using the Action function or the tool is called, Markdown tables are converted to HTML.
