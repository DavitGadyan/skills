# architecture-explorer

A Claude Code skill that builds an **interactive 3D architecture explorer** for a React / Next.js app: an expandable pipeline graph where clicking a component isolates it and explains what it does, why it exists, what it saves the buyer and what the user feels, plus a scripted guided tour for demos.

Command: `/architecture-explorer`

## Install

```bash
git clone https://github.com/DavitGadyan/skills.git
mkdir -p ~/.claude/skills
cp -r skills/architecture-design/architecture-explorer ~/.claude/skills/
```

Restart Claude Code, and `/architecture-explorer` is available.

**Requirements** in the app where the explorer is added:

```bash
npm install react-force-graph-3d three
```

The graph is loaded with `next/dynamic` and `ssr: false` (Three.js needs `window`).

## Example

In Claude Code, from your Next.js project:

```
/architecture-explorer Add an Architecture tab that explains how our
document-QA app works for an investor demo: Next.js client → API gateway
→ retrieval over Postgres/pgvector → GPU inference → audit logging.
```

Claude reads the repo, designs 7–9 pipeline stages, and installs:

```
components/architecture/graph-3d.tsx             # 3D engine (copied as-is)
components/architecture/architecture-explorer.tsx # toolbar + guided tour
components/architecture/detail-panel.tsx          # per-node rationale panel
components/architecture/product-mark.tsx
lib/node-icons.ts
lib/architecture-data.ts                          # your system's content
tests/architecture-data.test.ts                   # checks the content is complete
```

Open the page, click a stage to isolate it, click again to return, or press **▶ Guided tour** to walk through the system.
