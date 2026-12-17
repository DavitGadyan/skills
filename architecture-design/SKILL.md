---
name: architecture-design
description: >-
  Design a system's architecture and deliver it as one self-contained 2D
  HTML page: an interactive board with official cloud icons (Azure, AWS,
  GCP) and brand logos, labelled directional connections, tiles that open
  to show their internal parts, and a popover on left-click that gives each
  component's exact managed service and tier, what it does, and why it
  matters. Use this skill whenever someone asks for an architecture design,
  architecture diagram, system design, system map, solution architecture,
  "how would you build X on Azure/AWS/GCP", an architecture page for a
  proposal, pitch, Upwork bid or client demo, or wants an existing
  architecture drawn, reviewed or redrawn with proper icons, even if they
  never say "HTML" or "diagram". Also use it when a diagram's connections
  look wrong, its icons are generic, or it needs hover/click details per
  component. Command: /architecture-design. Prefer the separate
  architecture-explorer skill only when a 3D force-graph explorer inside a
  React/Next.js app is explicitly wanted, and draw.io only for an editable
  .drawio file.
---

# Architecture design board

You produce **one HTML file** that a client can open offline. It shows the
architecture as a 2D board:

- one bare official icon per component (no card or box around it), with
  its label and service under it, coloured by role;
- labelled arrows showing what flows, and which way;
- composite tiles (with `+`) that open an overlay of their internal parts;
- a **left-click popover** at the icon. It shows the exact managed service
  and tier, what the component does, why it matters for this client, and
  tech tags;
- hover highlights a component's connections;
- light theme by default (a Theme button switches to dark), zoom,
  fullscreen, and a phone layout.

The engine, icon resolver, builder and validator already exist and are
tested. Your work is the part that can't be automated: getting the
architecture **right** and writing content that earns each tile its place.
A beautiful board with a wrong data flow, or with "improves security" in
every popover, is a failed deliverable.

The reference is `assets/example.arch.js`, the transfers.io code factory:
12 tiles, 8 composites. It was built over dozens of correction rounds with
a real client, and it passes the validator with 0 errors and 0 warnings.
Open it whenever you're unsure how something should look in data.

`<skill>` below means this skill's base directory, given when the skill
loads.

## Workflow

### 1. Learn the system

Read what you've been given: the brief, the repo (entry points, queues,
services, infra files such as Terraform/Bicep/CDK, docker-compose,
`.env.example`), or an existing diagram. Write the request path as one
line, e.g. `User → Boards → Service Bus → AI Gateway → Writer agent →
Tool Gateway → Repos (PR)`.

If something that changes the drawing is unclear, ask. Keep it to one
short round, and only about: cloud/platform, tiers and networking, what is
in this phase vs later, who the audience is, and hard constraints
(compliance, residency). Don't ask about things you can infer or sensibly
default. If the user wants you to proceed without questions, choose
sensible defaults and list them in your final message.

### 2. Review the architecture before drawing it

Read `references/architecture-review.md` and apply it to your component
and edge lists. In short:

- gates sit in front of what they protect;
- no redundant hops;
- every edge says what flows, and which way;
- a synchronous response is not drawn as an event;
- every component has a real service and a client-specific *why*;
- human return paths are drawn;
- later-phase parts are marked `off`;
- no decorative group boxes, and no long text on the canvas.

If the user handed you an architecture with a flaw (say, the agent can
reach the model without the gateway), fix it in the design **and tell
them** what you changed and why. Correcting the design is part of the job.

### 3. Lay it out and write the data

Create `<name>.arch.js` next to where the HTML should live: the project's
`docs/` folder, or the current folder. The format, layout grid, anchor
syntax, composite rules and a skeleton are in `references/data-format.md`.
Read it before writing.

Key habits:

- **Hand-place tiles on the 1240×640 grid.** Request path on the top row,
  left to right. Actors and execution in the middle. State and
  observability at the bottom.
- **Aim for 8–14 top-level tiles.** Anything with internal structure worth
  explaining becomes a composite: a gateway's policy chain, an agent's
  graph, a broker's topics, a model catalogue, the storage trio. Don't add
  more tiles to the main board.
- **Opposite-direction pairs get different anchors** so that their
  curves and labels separate. Return paths use `style: 'return'`.
- **Content density:**
  - `label` and `sub`: ≤ 16 characters each.
  - `what`: 1–3 sentences.
  - `why`: one sentence specific to this client.
  - `svc`: the exact product and tier.
  - Lists go in `what` as `<ul>`.

### 4. Choose icons: real icons are a hard rule

Read `references/icons.md`. Every component whose `svc` is a cloud or
vendor service gets **that service's official icon**:

- Azure from az-icons.com, which indexes the 643 official Azure
  architecture icons, or the Azure V25 zip;
- AWS and GCP from their official packs;
- brands from `si:`, `sv:` or `lh:`.

This includes people (Azure: `az:users`) and the internal steps of a
composite. An agent step that calls a model shows the model service's
icon (`az:foundrymodels`). A step that checkpoints shows the database
(`az:postgres`).

Glyphs (`lc:`) and drawn SVGs (`svg:`) are only for things with no vendor
service: an on-prem system, an abstract role. The builder rejects a glyph
on any part whose `svc` names a cloud service.

To find a key, run:
`python3 <skill>/scripts/fetch_icons.py --search <az|aws|gcp> "<words>"`.
To browse Azure visually, use https://az-icons.com. Never use a different
product's icon because it looks similar.

### 5. Build and validate

```bash
python3 <skill>/scripts/build.py path/to/<name>.arch.js -o path/to/<name>-architecture.html --check
```

The builder evaluates your data with Node and lints it: unknown ids,
missing `what`/`why`/`svc`, unlabelled edges. It resolves and embeds every
icon, then runs `check_layout.py` in headless Chromium. The checker fails
on:

- overlapping tiles;
- edges running through tiles;
- labels on tiles or on each other;
- parts outside their overlay, or on its header or footer;
- missing icons;
- any icon whose left-click popover is not fully inside the viewport;
- horizontal page scroll at 390px.

It warns on truncated text and orphan tiles.

Fix every error and every warning, then rebuild. Usual fixes:

- move a tile;
- change an edge's `s`/`t` anchors;
- move a label with `at`/`lx`/`ly`;
- widen a part (`w`) or shorten its `sub`;
- make an overlay taller.

**Then look at the screenshots** in `<name>-architecture-shots/`:
`board-light.png` (the default theme clients see), `board-dark.png`, one `comp-*.png` per composite, the
`pop-*.png` popovers, and `mobile-390*.png`. The validator catches
geometry, not meaning. Check that:

- the board reads left to right;
- arrows point the way data really flows;
- nothing important is dimmed;
- the light theme has enough contrast.

Delete the shots folder and `-check.json` afterwards unless the user wants
them.

Don't edit the generated HTML by hand. The next change would overwrite
it, and the `.arch.js` is the source of truth. If the engine itself needs
a change (new behaviour, a styling bug), edit `assets/template.html` in
the skill and rebuild.

### 6. Deliver

Tell the user:

- where the `.html` and `.arch.js` are;
- the request path in one line;
- any architecture corrections you made or defaults you assumed;
- that left-click on any icon opens its details, and `+` tiles open to
  show their parts.

Offer once to publish it as a shareable page (it is self-contained), and
to export a PNG for slides. To export, rerun `check_layout.py` and use
`board-light.png`.

## Scope

The deliverable is the board only. Don't add page sections such as a
ticket lifecycle, Gantt, cost tables, comparison tables, an event catalogue
or scenario playback, unless the user asks for them. When they do, add
them as separate sections below the board in the generated HTML's
`.page` container, written by hand, and say that a rebuild will drop them.
