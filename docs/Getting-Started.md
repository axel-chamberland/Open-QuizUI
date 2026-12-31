# Getting Started

## Installation

Open QuizUI is installed through Open WebUI's Tools and Functions pages.

### Tool

1. Download or copy [tool.py](https://github.com/axel-chamberland/Open-QuizUI/blob/main/release/tool.py).
2. Open **Workspace → Tools** in Open WebUI.
3. Create a new function and paste the Open QuizUI code.
4. Save the function and enable it.
5. Some features may require you to enable **Settings → Interface → iframe Sandbox Allow Same Origin**

### Function

1. Download or copy [tool.py](https://github.com/axel-chamberland/Open-QuizUI/blob/main/release/action_function.py).
2. Open **Admin Panel → Functions** in Open WebUI.
3. Create a new function and paste the Open QuizUI code.
4. Save the function and enable it.
5. To enable it globally, select **`...` → `Global`**.
6. Some features may require you to enable **Settings → Interface → iframe Sandbox Allow Same Origin**

## Configuration

Open the function/tool's settings in Open WebUI to configure the available options.

**Render LaTeX** (`render_latex`), **Enhanced Code Blocks** (`enhanced_code_blocks`) and **Spaced Repetition** (`spaced_repetition`) are off by default. They load their libraries from the jsDelivr CDN: MathJax (`mathjax@3`) renders LaTeX, `@profpowell/code-block` provides the enhanced code blocks, and `ts-fsrs@5.4.2` schedules spaced repetition reviews. All quiz content remains private.
