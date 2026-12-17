# architecture-design

A Claude Code skill that designs a system's architecture and delivers it as **one self-contained HTML page**: an interactive 2D board with official Azure / AWS / GCP icons, labelled arrows, expandable composite tiles, and a click popover per component (exact service and tier, what it does, why it matters).

Command: `/architecture-design`

## Install

```bash
git clone https://github.com/DavitGadyan/skills.git
mkdir -p ~/.claude/skills
cp -r skills/architecture-design/architecture-design ~/.claude/skills/
```

Restart Claude Code, and `/architecture-design` is available.

**Requirements** (for building and validating the page):

- Python 3 and Node.js on your `PATH`
- Playwright with Chromium for the layout check:
  ```bash
  pip install playwright && python3 -m playwright install chromium
  ```

## Example

In Claude Code:

```
/architecture-design Design an Azure architecture for a support chatbot:
users chat on a web app, requests go through API Management to an AI agent
that answers from our docs (AI Search) and logs conversations to Cosmos DB.
```

Claude reviews the design, writes `support-bot.arch.js`, builds it and validates the layout. You get:

```
docs/support-bot.arch.js             # source of truth (edit this, not the HTML)
docs/support-bot-architecture.html   # open in any browser, works offline
```

To rebuild by hand after editing the `.arch.js`:

```bash
python3 ~/.claude/skills/architecture-design/scripts/build.py \
  docs/support-bot.arch.js -o docs/support-bot-architecture.html --check
```

See `assets/example.arch.js` for a full reference board (12 tiles, 8 composites).
