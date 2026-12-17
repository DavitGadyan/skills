# The `.arch.js` data format

One file per board. It is plain JavaScript that defines `const ARCH = {...}`.
Comments, helper functions and spread are fine; the builder evaluates it
with Node and inlines the result as JSON. Keep it next to the HTML it
produces. Edit the data and rebuild; never hand-edit the generated HTML.

`assets/example.arch.js` is a complete, validated board: 12 tiles, 8
composites, 21 edges. Copy patterns from it.

## Contents
- Top level
- Groups and colours
- Nodes (tiles)
- Edges
- Composites (tiles that open)
- Layout grid and sizing rules
- Minimal skeleton

## Top level

```js
const ARCH = {
  title: 'acme payments: webhook pipeline',        // h1 + <title>
  subtitle: 'Stripe → Pub/Sub → Cloud Run → BigQuery. Click any icon for the exact service and why it is there.',
  serviceLabel: 'GCP service',                      // popover heading for svc ("Azure service", "AWS service", "Service")
  boardTitle: 'System map',                         // optional
  hint: 'Click an icon for details. Icons with + open to show their parts.', // optional
  canvas: { w: 1240, h: 640 },                      // keep the default unless the system truly needs more room
  groups: { ... }, nodes: [ ... ], edges: [ ... ], composites: { ... },
  credits: ['Optional extra footer lines'],         // icon-source credits are added automatically
};
```

## Groups and colours

```js
groups: {
  user:   { label: 'User',            color: 'slate' },
  ingress:{ label: 'Ingress',         color: 'cyan' },
  broker: { label: 'Event broker',    color: 'amber' },
  app:    { label: 'Application',     color: 'violet' },
  sec:    { label: 'Security',        color: 'red' },
  ai:     { label: 'Model & compute', color: 'green' },
  data:   { label: 'State & storage', color: 'orange' },
  obs:    { label: 'Observability',   color: 'blue' },
}
```

Named colours: `slate cyan amber violet purple red green orange blue pink
teal lime`. Each has a dark-theme value and a darker light-theme twin, so
both themes stay readable. Custom colours: `color: { dark: '#7cd4ff',
light: '#1576a8' }`. Pick the light value yourself; don't reuse the dark
one. Use 5–9 groups. A group is a role (security, data), not a vendor.

## Nodes (tiles)

```js
{ id: 'aigw', g: 'sec', icon: 'az:aigateway', x: 600, y: 70,
  label: 'AI Gateway',                  // ≤ 16 chars, shown bold on the tile
  sub: 'API Management',                // ≤ 16 chars mono line; it is truncated if longer, and check_layout warns
  svc: 'Azure API Management · Basic v2 (dev) · Standard v2 (prod) · API /ai',   // exact service + tier/edition + size where it applies (e.g. 'Cloud Run · 1 vCPU / 512 MiB · min 1', 'Cloud SQL PostgreSQL 16 · Enterprise · db-custom-2-8192 · HA')
  what: 'Two policy chains in one gateway. Inbound: every ticket is screened before the agent starts. Outbound: every model call is budgeted, masked, checked and logged.',
  why: 'Nothing reaches the agent or the model without passing it.',
  tech: ['Azure API Management', 'AI Gateway policies'],
  off: 'Off in the pilot · Phase 2 option',   // optional: dashed + reason in popover
  w: 120, h: 100 }                       // optional; default 120×100
```

- `what` and `why` may contain light HTML: `<b>`, `<br>`, `<code>`, or
  `<ul><li>…<code>detail</code></li></ul>`.
- `svc` is plain text.
- `id` must be unique across nodes **and** parts.
- A node whose `id` is also a key in `composites` becomes openable: it
  gets the `+` badge, and a click opens the overlay plus the popover.

## Edges

```js
{ from: 'boards', to: 'bus', label: 'hook' }
{ from: 'boards', to: 'user', label: 'questions', style: 'return', s: 'l@.7', t: 'r@.7' }
{ from: 'aigw', to: 'claude', label: 'model calls', s: 't@.5', t: 't@.5' }   // arcs over the row
{ from: 'repos', to: 'bus', label: 'PR reviews', s: 'r@.3', t: 'b@.33', at: 0.22, lx: 34 }
```

| field | meaning |
| --- | --- |
| `style` | omitted = request/call (solid, grey). `'return'` = reply/feedback (dashed amber). `'off'` = optional/disabled (dotted, no moving dot). |
| `s`, `t` | anchor on the source / target tile: `side@fraction`. Side is `l r t b`. The fraction runs top→bottom on `l`/`r` and left→right on `t`/`b`. Omit both for the automatic side-midpoint anchor. |
| `at` | where on the curve the label sits (0–1, default 0.5). |
| `lx`, `ly` | extra label nudge in px. |
| `both` | arrowheads at both ends. Rarely right; prefer two edges. |
| `k1`, `k2` | control-point lengths, if a curve needs more or less bend. |

**Pairs in opposite directions** (ticket → / ← questions; admitted → / ←
LLM calls) must use different anchor fractions, e.g. `r@.35` out and
`l@.7` back. Otherwise the two curves and their labels lie on top of each
other.

**Edges that would cross a tile:** re-anchor them over the top or under
the bottom of the row (`s:'t@.5', t:'t@.5'` or `b@…`). Curves clamp to the
canvas, so a top-to-top edge arcs along the top margin. The validator
names every tile an edge runs through.

## Composites (tiles that open)

```js
composites: {
  aigw: {
    x: 270, y: 20, w: 495, h: 560,            // overlay box in canvas coordinates; must fit inside the canvas
    title: 'Inside the AI Gateway', icon: 'az:aigateway',
    subs: [
      { id: 'g_auth', g: 'sec', icon: 'az:managedid', x: 14, y: 78, w: 216, label: 'Identity & caller', sub: 'Entra ID · IP allowlist',
        svc: 'Microsoft Entra ID + APIM validate-jwt / ip-filter', what: '…', why: '…', tech: ['Entra ID'] },
      // more parts; coordinates are relative to the overlay, default size 190×46
    ],
    wires: [ ['g_auth', 'g_rate'], ['g_route', 'g_claude', { mode: 'h' }], ['gate', 'ask', { style: 'return', both: true, mode: 'lbus' }] ],
    labels: [ [14, 64, 'Inbound · from Service Bus'], [14, 384, 'no → ask · reply → resume', 'note'] ],
    foot: '<b>Blocked at any step</b> → 4xx + event on the security topic.',
  },
}
```

Part kinds (`kind`):

- *(default)*: icon + label + sub-line row, 190×46.
- `'topic'`: tall column listing event names in `chips: ['TICKET_RECEIVED', …]`. No icon. Use it for broker topics and queues.
- `'logo'`: square logo-only tile (56×56) on a white plate, for model or SaaS providers. Add `dark: true` only for a white logo that needs a dark plate. The name shows on hover and in the popover.
- `'bar'`: wide dashed strip with `text`. Use it for a dead-letter queue or a shared bus.

Wire options: `mode` is `'v'` (default, straight vertical), `'h'` (curve
from the right side to the left side), `'lbus'` or `'rbus'` (orthogonal
via the overlay's left/right gutter; `off` = gutter distance, default 8).
`style` is `'return'`, `'bad'` or `'off'`. `both: true` puts arrows on
both ends.

**Overlay sizing rules** (the validator enforces them):

- Header is ~46px. The first parts start at `y ≥ 60`, with lane labels at
  `y ≈ 50–66` above them.
- Leave ~40px (or more for a 2–3 line footnote) between the last part and
  the bottom when `foot` is set.
- Parts must stay inside the box, must not overlap, and wires must not run
  through other parts. Use `lbus`/`rbus` for loop-backs.
- The overlay must fit inside the canvas. It may cover other tiles; that
  is the point.
- Two columns of parts fit in ~495–560px width (part width 190–216).

## Layout grid and sizing rules

Hand-place coordinates. Auto-layout makes client-facing boards look
random.

- **Columns** (120px tiles): x = 20, 210, 400, 600, 800, 985 / 1100.
  Leave ≥ 70px between tiles that share a labelled edge, and ≥ 90px when
  the label is longer than one word.
- **Rows:** y = 70 (request path), 205 (secondary actors such as a
  reviewer), 330 (actions and execution), 500 (state, observability).
- Request path left → right on the top row. Things that act sit on the
  middle row. State and observability go on the bottom row.
- Edge labels are ~6px per character in 10px mono. A 12-character label
  needs ~80px of clear curve.
- If the system has more than ~14 top-level parts, group them into
  composites rather than shrinking tiles.

## Minimal skeleton

```js
const ARCH = {
  title: 'acme: support bot', serviceLabel: 'AWS service', canvas: { w: 1240, h: 640 },
  groups: { user: { label: 'User', color: 'slate' }, edge: { label: 'Edge', color: 'cyan' }, app: { label: 'Application', color: 'violet' },
            ai: { label: 'Model', color: 'green' }, data: { label: 'Data', color: 'orange' } },
  nodes: [
    { id: 'user', g: 'user', icon: 'lc:user', x: 20, y: 70, label: 'Customer', sub: 'web chat', svc: 'external · browser', what: '…', why: '…' },
    { id: 'cdn', g: 'edge', icon: 'aws:cloudfront', x: 210, y: 70, label: 'CloudFront', sub: 'CDN · WAF', svc: 'Amazon CloudFront + AWS WAF', what: '…', why: '…' },
  ],
  edges: [ { from: 'user', to: 'cdn', label: 'HTTPS' } ],
  composites: {},
};
```
