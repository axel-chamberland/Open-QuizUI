# Release Notes

## 3.0.1 — 2026-12-31

This is a minor release which introduces Enhanced Code Blocks and fixes for LaTeX, SVGs, flashcards, question parsing and a few other tweaks. 3.1.0 should be released in the coming week with some features you can peak at in the issues tab on the GitHub. I’ve also been working on another project which uses Open QuizUI as the UI for quizzes (unrelated to Open WebUI) that will be revealed at the same time.

### Enhanced Code Blocks

<p align="center">
  <img src="../examples/code_blocks.png" alt="Enhanced Code Blocks">
</p>

- Fenced code blocks now render with syntax highlighting, a language label, line numbers, a **Copy** button and a **Preview** button for HTML/SVG blocks. Preview replaces the code inside the block with a sandboxed iframe.
- Enhanced Code Blocks use **@profpowell/code-block** from the jsDelivr CDN, controlled by the new **`enhanced_code_blocks`** valve (off by default, with a user override for the Action function). When off, or if the CDN fails to load, blocks render as plain `<pre><code>` with no controls.
- Longer fences containing shorter fences and inline code spans now parse correctly, and inline code has its own styling. Copying a quiz to Markdown keeps the code block language.

### Reveal-answer button

- Clicking the reveal-answer eye button again hides the answer for both multiple-choice questions and flashcards, and switches the button back to the eye icon.

### Answering

- The new **Maximum Attempts** (`max_attempts`) valve sets the default number of wrong choices allowed before revealing the answer; 0 uses all choices but one. The editor's **Additional Settings** can override it per quiz.

### Bug fixes

- Added support for LaTeX delimited with `\(...\)` and `\[...\]`. TeX escapes and the plain-text fallback are preserved.
- Escaped asterisks (`\*`) render as literal asterisks.
- Answer keys written as Markdown headings (`### 1. B`) are recognized, including multiline explanations and lettered lists. Punctuation and em-dash separators in explanations and answer keys are kept.
- The last question in an answer key keeps all paragraphs of its explanation instead of cutting off at the first blank line.
- Inline SVGs keep their markup and text labels when a quiz is copied to Markdown, and render when that Markdown is pasted back into a quiz.
- Custom `question_pattern` and `choice_pattern` valves are now passed to the question parser.
- The Tool now returns an error asking the model to retry when the quiz title is not text, instead of rendering the quiz with that value as its title.
- Restoring defaults no longer fails when browser storage is blocked.
- Quiz text containing placeholder strings such as `__LIGHT_THEME__` is preserved.
- Fullscreen flashcard mode now keeps a top margin above the card.

### Changed

- Toggle valves are named after their features instead of starting with `enable_`: **Render LaTeX** (`render_latex`), **Enhanced Code Blocks** (`enhanced_code_blocks`), **Include Explanations** (`include_explanations`), and **Spaced Repetition** (`spaced_repetition`). Values saved under the old keys are ignored, so re-check the function's valves after upgrading.
- The FSRS editor toggles **Fuzz** and **Short-term scheduling** no longer start with Enable.

### Upgrading / Installing

Replace both functions with the files from this release:

- **Admin Panel → Functions**, re-import [`release/action_function.py`](https://github.com/axel-chamberland/Open-QuizUI/blob/main/release/action_function.py)
- **Workspace → Tools**, re-import [`release/tool.py`](https://github.com/axel-chamberland/Open-QuizUI/blob/main/release/tool.py)

Turn on **Enhanced Code Blocks** (`enhanced_code_blocks`) to render fenced code blocks with syntax highlighting, copy and HTML/SVG preview.

## 3.0 — 2026-10-19

### Introducing Open QuizUI 3.0

Open QuizUI allows models to create **powerful interactive quizzes** inside Open WebUI. 3.0 is the biggest update since the project started: **flashcards** are now supported, **spaced repetition (FSRS)** is built in, and **questions** can be fully **edited, reordered, added or deleted** without leaving the editor.

---

Open QuizUI 2.0 was released a month ago. Bug fixes and minor improvements came soon after in 2.1 and 2.2. It was already pretty great for multiple choice questions. But, as I received **feedback**, got my **Reddit account shadowbanned**, and continued using it for **hundreds of questions**, I kept on updating it. Now, it’s time to release the new and improved version out of the development branch!

This release hopefully fixes all your previous issues with the original plugin. As teased above, it also adds a ton of new functionality that makes it a lot better than the quiz interfaces used by ChatGPT and Gemini/NotebookLM. Let me know if you encounter bugs or need a missing feature, and consider helping out on the GitHub, as I do this all for free.

### New features

#### Flashcard mode

<p align="center">
  <img src="../examples/flashcards.png" alt="Flashcard Mode">
</p>

Open QuizUI is **no longer limited** to multiple choice and truth/false questions! It now features a flashcard mode, which, intelligently, can be toggled on even after generating a multiple choice quiz.

- Rate the card **✗** (unknown) or **✓** (known) with the buttons or keys / tap zones. Ratings are recorded and appear in the results.
- Action Function: a message of questions + answers (Markdown table, or question labels with the answer beneath) is now read as flashcards and rendered as reveal-and-rate cards. The tool also has a toggle in the settings. Entirely optional: you can turn of the flashcard parser in the options. If you experience any bugs with it, please let me know here or on GitHub.

#### Spaced repetition (FSRS)

<p align="center">
  <img src="../examples/fsrs.png" alt="Spaced Repetition">
</p>

Ever took a quiz and had a few questions which you got wrong, and wished for a way to retake it later? Well, take a look at the new spaced repetition mode!

- **Toggle Repetition** in the **⋮** menu switches a quiz to FSRS review and back, and the choice is remembered.
- Configurable FSRS scheduling for both MCQ and flashcard modes, with a four-point rating (Again / Hard / Good / Easy).
- Default configuration: Rating a question “Easy” when it first shows up will prevent it from coming up again, just like you’re used to. If you want a question to come up again as you’re struggling on it, click on the “Again” rating!

#### Upgraded Question editor

<p align="center">
  <img src="../examples/question_editor.png" alt="Question Editor">
</p>

Previously, anything more complicated than a quick edit meant copying the quiz into plain text and editing it manually. Well, those days are over! (Unless you're like me, creating 256-question quizzes, in which case . . . some surgery will be needed.)

- **Add, delete, reorder, and navigate** with the new "Edit Questions" list under “Additional Settings” in the Question Editor.
- Reorder with **style**: effortlessly **drag** questions where you want them to be; chances are **colour coded**, and as usual everything depends on your chosen colour scheme!
- Tested for **touch devices** (Android and iOS).

#### Improvements to Copy / download

Both support everything mentioned above!

- Copy Quiz and Copy Question intelligently determine if you are copying flashcards or multiple-choice-questions; new **Copy as Flashcards** for those of you who which to extract flashcards from a multiple choice quiz (copies as a Markdown table, which you could import in Anki or other programs).
- Download HTML saves the question order and SRS state configuration.

#### Results / UI

<p align="center">
  <img src="../examples/results_page.png" alt="Results Page">
</p>

No more squinting your eyes to find which questions you missed!

- Results reworked: each question is **colour coded** depending on how you answered it, and the confusing donut chart has been replaced with a labelled horizontal bar.
- Rating indicator in the page corner after each rating (✗ / ✓ / ✓✓, in the button's colour).
- There were **so many buttons**, I had to add a “More” **dropdown menus** in most pages.
- Full-screen improvements : entirely remove the title row from full-screen to avoid distractions!
- Hover over any new button to see what it does!

#### Better Documentation

I added multiple new explanations in the docs. If you have any questions, changes are your answer is somewhere in there!

Worth mentioning: if you use iOS or iPadOS and want to do quizzes outside Open WebUI, entirely offline, then I finally found a good solution!

> iOS/iPadOS does not currently have a native way to view downloaded HTML Web Apps. Consider using something such as [HTML Preview](https://avinashs.com/html-preview), which you can install as a web app for offline use (tested on Safari, iPadOS 26).

#### Better remembered across a refresh

Your mode, review state and settings are saved per quiz and restored when the page reloads.

### Bug fixes

Most bug fixes were entirely in the scope of the dev branch, as release was already stable as of 2.2.1.

- The results page no longer takes all the height it needs: a long list of corrections **scrolls inside the message** instead of stretching the chat page. This one slipped in with a refactor back in September, so 2.2.1 has it too; re-importing the function fixes it there as well.

### Under the hood

The **test suite grew a lot**, including a headless-browser end-to-end test of the page Open WebUI actually serves, and CI runs both suites through npm.

The repo now includes an [AGENTS.md](../AGENTS.md) to speed up development.

Take a look at the list of issues on GitHub or add new ones; feedback and contributions would be much appreciated.

### Upgrading / Installing

Replace both functions with the files from this release:

- **Admin Panel → Functions**, re-import [`release/action_function.py`](https://github.com/axel-chamberland/Open-QuizUI/blob/main/release/action_function.py)
- **Workspace → Tools**, re-import [`release/tool.py`](https://github.com/axel-chamberland/Open-QuizUI/blob/main/release/tool.py)
- Bookmark and upvote the [tool](https://openwebui.com/posts/open_quizui_interactive_quiz_generator_tool_afcbe686) and the [action function](https://openwebui.com/posts/open_quizui_interactive_quiz_generator_58a378ef) to be updated on new releases and bug fixes.
