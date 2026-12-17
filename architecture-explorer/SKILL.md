---
name: architecture-explorer
description: >-
  Build an interactive 3D architecture explorer — an expandable pipeline graph
  where clicking a component isolates it and shows what it does, why it exists,
  what it saves the buyer and what the user feels. Use this skill whenever
  someone wants to explain, present, demo, pitch or document how a system works:
  "architecture diagram", "architecture design", "system diagram", "component
  diagram", "show how this works", "explain my architecture", "diagram for a
  demo video", "an architecture page for the frontend", "visualise the request
  flow", "3D graph of the system", or a client/investor/sales presentation of a
  technical system. Also use it when adding an Architecture tab to a Next.js or
  React app, when someone needs per-component cost and quality rationale, or
  when a force-directed graph looks flat, unreadable, or fights the mouse.
  Prefer this over hand-rolling a graph or reaching for draw.io whenever the
  diagram needs to be explored live rather than exported as a static picture.
---

# Interactive architecture explorer

A static box-and-arrow diagram tells a viewer what the parts are called. It
cannot tell them why any of it is worth paying for. This skill builds the thing
that can: a 3D pipeline you fly through, where every component answers four
questions in plain language and a scripted tour walks the commercial argument in
order.

The bundled components are the debugged result of building one of these for a
real client demo. Every rule below exists because its absence failed visibly.

## What you are producing

Two things, and the second is the one that matters:

1. **The explorer** — five React components, copied essentially verbatim from
   `assets/`. This part is solved; do not rewrite it.
2. **The content** — one typed data file describing *this* system, and a guided
   tour through it. This is where all the work and all the value is.

The split matters because people naturally invert it. They spend their effort on
the rendering and write the node descriptions in five minutes, and the result is
a beautiful graph that says nothing. The rendering is a copy job. The content is
the deliverable.

## Workflow

### 1. Learn the system before drawing it

Read the repository. You need the request path — what actually happens between a
user's action and their answer — not the folder structure. Look for the entry
point, the middleware chain, the service that does the expensive work, where
results are persisted, and what observes it.

Ask the user for anything you cannot find, especially the numbers: what the
hardware costs, what the latency is, how many concurrent users it holds. A node
that says "improves performance" is worthless. A node that says "5.5 GB instead
of 15.2, which is the difference between a $0.85/hour GPU and one several times
the price" is the entire pitch.

If a number has not been measured, say so on the node. One overstated figure a
client checks and disproves discredits every other number on the page.

### 2. Design the pipeline

Choose **7–9 top-level stages** in the order a request travels. Fewer and the
diagram is a truism; more and the first view is unreadable. Each stage expands
into its parts.

A workable default, adapted to what the system actually is:

```
User → Client app → Gateway/security → Context assembly → The expensive engine
     → Persistence → Monitoring & audit → Improvement loop → Platform
```

Two judgement calls worth making deliberately:

- **Name the real component, not the fashionable one.** "RAG retrieval" belongs
  in a system that retrieves from a document corpus. In a vision system the
  equivalent slot is an enrolment index or a frame buffer, and a client who
  works in that domain will spot a mis-labelled node instantly.
- **One stage carries the commercial argument** — usually whatever costs the
  most money. Give that one the most children and the best writing.

### 3. Write the content

`assets/architecture-data.test.ts` is the specification for this file. Copy it
in first and let it tell you what is missing; it checks id uniqueness, that
every node reaches the root, that all four rationale fields are present and
substantial, that the tour never doubles back, and that the mandated components
all exist.

Read `references/writing-nodes.md` before writing the prose. The four fields are
easy to fill with plausible-sounding filler, and filler is exactly what makes a
demo feel generic.

### 4. Install the components

Copy from `assets/`:

| File | Destination | Change it? |
|---|---|---|
| `graph-3d.tsx` | `components/architecture/` | No — this is the debugged engine |
| `node-icons.ts` | `lib/` | Add glyphs; keep the existing ones |
| `detail-panel.tsx` | `components/architecture/` | Restyle to the host design system |
| `architecture-explorer.tsx` | `components/architecture/` | Restyle; it owns the toolbar and tour |
| `product-mark.tsx` | `components/architecture/` | Add brand colours |
| `architecture-data.test.ts` | `tests/` | Extend with project-specific invariants |

Dependencies: `react-force-graph-3d` and `three`. Import the graph with
`next/dynamic` and `ssr: false` — Three.js needs `window`.

Beyond those, the assets import exactly four things from the host project.
Substitute the host's equivalents, or stub them — none is load-bearing:

| Import | What it needs to be |
|---|---|
| `@/lib/utils` → `cn()` | Any `clsx`/`tailwind-merge` class joiner |
| `@/lib/theme-store` | `subscribeResolved` / `getResolvedSnapshot` / `getResolvedServerSnapshot` for `useSyncExternalStore`. No theme store? Replace the hook with `const isDark = false` and move on |
| `@/components/ui/button` → `Button` | Any button with `variant` and `size` |
| `@/components/ui/badge` → `Badge` | Any small pill |

Styling assumes Tailwind design tokens (`text-primary`, `bg-surface`,
`border-border`, `text-tertiary`). If the host uses different token names, a
find-and-replace across the four presentational files is the whole job —
`graph-3d.tsx` draws to a canvas and barely touches CSS.

### 5. Verify it actually works

Run the data tests, then look at it in a browser. Specifically check:

- All stages fit on screen with readable, non-overlapping labels.
- Dragging moves the graph and it **stays** where you put it.
- Clicking a stage isolates it; clicking again returns to the full network.
- The tour runs start to finish **with the backend stopped**.

That last one is not a nicety. This page gets shown live to people who make
buying decisions, and a demo that fails because a service is cold is a demo that
failed for no reason. The data is static precisely so that cannot happen — prove
it with a test that runs with nothing else running.

## The rules that are not negotiable

These are short because each one is explained properly in
`references/graph-mechanics.md`. Read that file before modifying `graph-3d.tsx`
or when the graph misbehaves.

- **Pin one axis, not two.** Pin `x` for top-level stages only; leave `y` and
  `z` free. Pinning two makes it a flowchart drawn in WebGL — the feedback on
  the first attempt was "it is kinda 2d". Pinning none makes it a sphere.
- **The root is logical, not a node.** A rendered root becomes a hub every stage
  hangs off, which is the shape a pipeline exists to replace.
- **Click isolates.** Expanding in place leaves the subject competing with
  thirty other nodes, so the thing being discussed becomes the least prominent
  thing on screen.
- **Never fight the user for the camera.** A drag claims it; auto-framing stands
  down until Reset. Re-framing on every simulation settle makes panning look
  broken, which is the single worst bug this component can have.
- **Nodes and labels are constant size on screen.** A pipeline spans thousands
  of world units while a node is ~10 across, so perspective-scaled nodes are
  under ten pixels at any framing that fits the whole diagram.
- **Glyphs are drawn on canvas, never fetched.** The page must render offline
  and in CI, and brand SVGs are trademarked artwork.
- **Prose is HTML, never 3D text.** WebGL text is unreadable once a video is
  compressed, and the cost figures are the part that has to be read.
- **Roll links up to the nearest visible ancestor**, or the collapsed view shows
  containment and no flow at all.

## Reference files

- `references/graph-mechanics.md` — every fix, with the failure it prevents.
  Read before editing `graph-3d.tsx`, or when the graph looks or behaves wrong.
- `references/writing-nodes.md` — how to write the four rationale fields, the
  metric tile and the tour so they persuade rather than describe.

## When this is the wrong tool

If the user wants a picture to paste into a slide, a PDF or a README, they want
draw.io or Mermaid, not this. This skill is for a diagram someone *explores* —
in a live demo, a recorded walkthrough, or a page a prospect clicks through on
their own. Building a whole React view for a static export is a poor trade, and
saying so is more useful than delivering one.
