BooleSystems makes open-source software that is written entirely by AI. A person decides what to build and in what order; Claude Code writes the code, the tests and the documentation, commit by commit. Nobody types the implementation by hand, and the projects say so up front.

That only works if the checks are strict, so every project runs on the same rules:

- **Written rules, not memory.** Each repository has a `CLAUDE.md` with its conventions, its definition of done and its release checklist. Every AI session reads it before it starts.
- **Tests decide what ships.** Work lands on `nightly`. It moves to `current` only after the automated test suite passes, and to `stable` only after a stricter release gate passes on the exact file that gets published.
- **Everything in the open.** Code, history, changelogs and roadmaps are public on GitHub.
