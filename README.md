# Open QuizUI

Open QuizUI is a tool / action function for displaying interactive multiple-choice quizzes and flashcards inside Open WebUI using rich UI element embedding.

## Features

[Showcase Quiz: Click here to test it online!](https://axel-chamberland.github.io/Open-QuizUI/examples/Feature_Showcase.html)

- Render LaTeX expressions with MathJax¹
- Enhanced Code Blocks with syntax highlighting, copy and HTML/SVG preview¹
- Full-screen / focus mode²
- Separate light/dark themes
- Multiple-choice quizzes or flashcards, parsed from one message
- Optional spaced repetition review (FSRS)¹
- Save a quiz as an HTML file, or copy it back out as text to keep and reuse (works outside Open WebUI)
- Add, remove, reorder and edit questions after generation, from the quiz page
- Embed anything with HTML (images, videos, iframes, etc.)
- Results/stats page at the end with corrections
- Use one of many colour schemes or make your own
- Optional per-question explanations shown after answering
- Fits nicely on small screens

¹ Off by default. Turn on **Render LaTeX** (`render_latex`), **Enhanced Code Blocks** (`enhanced_code_blocks`) or **Spaced Repetition** (`spaced_repetition`) in the function's valves (settings). The libraries (`mathjax@3`, `@profpowell/code-block` and `ts-fsrs@5.4.2`) load from the jsDelivr CDN; code blocks render as plain text when off or offline.

² On WebKit-based browsers (iOS/iPadOS), enable **"iframe Sandbox Allow Same Origin"** in Open WebUI's interface settings.

## Example

<details open>
<summary>Dark Mode</summary>
<p align="center">
  <img src="examples/dark_mode.png" width="80%" />
</p>
</details>

<details>
<summary>Light Mode</summary>

<p align="center">
  <img src="examples/light_mode.png" width="80%" />
</p>

</details>

## Usage

There are two ways to use Open QuizUI:

- **Tool:** Add `release/tool.py` through **Workspace → Tools → New Tool**.
- **Action Function:** Add `release/action_function.py` through **Admin Panel → Functions → New Function**.

Both options work, but the **action function is recommended for larger quizzes**. It allows the LLM to write quizzes naturally instead of having to follow a specific structure for tool calling.

The action function is triggered by pressing the action button below an LLM's message.

If the action function doesn't work with a particular format, it is often because the LLM made a formatting error. You can either fix the formatting manually or ask the LLM to use the tool in a follow-up message.

If you encounter a format that should be supported but isn't, please submit a bug report with the message content so it can be investigated. You can also try to fix the issue yourself and include any fixes or findings in the issue.

## Recommendations

- Any model will work. However, small models such as Qwen3.5 9B can fail heavy tool calls or break the action function by making formatting mistakes or doubting themselves outside a think block. Gemma usually has better formatting.
- For the recommended question and answer format for the action function, see the [Recommended Format](docs/Usage.md#recommended-format) documentation.
- The action function currently looks for French and English keywords such as `Question`, `Answer`, `A`, `Réponse`, and `R`, as well as numbered questions. If you use another language, you can add custom keywords in the settings or adjust your prompt.
- The questions and answers must be in the **same message** for the action function to parse them. If the LLM provides them in separate messages, you can edit the first message and paste the answer key into it.

## Documentation

More detailed documentation is available in the [`docs/`](docs/) directory:

- [Getting Started](docs/Getting-Started.md)
- [Usage](docs/Usage.md)
- [Formatting](docs/Formatting.md)
- [Customization](docs/Customization.md)
- [Troubleshooting](docs/Troubleshooting.md)
- [Release Notes](docs/Release-Notes.md)
- [Development](docs/Development.md)
- [Contributing](docs/Contributing.md)
