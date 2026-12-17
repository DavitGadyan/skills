# Architecture review: is the design actually correct?

A pretty board with a wrong architecture is worse than no board. A client
reads it as a promise, and the first engineer who looks at it closely stops
trusting everything else on the page. Run this review on your component
list and edge list **before** you place a single tile. Fix the model first,
then draw it.

Every item below comes from a correction a real client-facing design needed
after it had been drawn.

## 1. The request path is the spine

- Write the path out as one line before drawing:
  `User → Boards → Service Bus → AI Gateway → Writer agent → … → PR`.
  This is the left-to-right row of the board. If you can't write the line,
  you don't understand the system yet. Read more code or ask.
- Every component must sit on that path or serve it: state, secrets,
  observability, sandbox. A component that does neither is decoration.
  Delete it, or say in its popover why it is there.
- Remove "Sources" sprawl. One user icon that creates a ticket beats a
  column of input boxes. Collapse a family into one icon that expands
  (a composite). Example: "Foundry Models" opens to show 7 providers, rather
  than 7 tiles on the main board.

## 2. Gates sit in front of what they protect

- An AI / API gateway screens input **before** the agent sees it (inbound)
  and screens model calls **before** they reach the model (outbound). If an
  edge lets traffic reach the agent or the model without passing the
  gateway, the security story is false. Re-route it.
- A tool gateway is the agent's only way to act: repo writes, ticket
  updates, test runs. No edge should go from an agent straight to a system
  it changes.
- Secrets flow from the vault to the gateway or service that uses them,
  never to the agent. Draw that edge if secrets matter.

## 3. No redundant hops

- Watch for a model call that only re-confirms what an earlier step
  decided. One example: an LLM in front of the gateway to "understand the
  ticket" and then another LLM behind it doing the same. Merge them: the
  gateway screens, the agent understands.
- Picking a model belongs to whoever has the context, usually the agent's
  router. The gateway enforces (allowlist, budget, failover). Say which one
  decides, in the popovers of both.
- Two services with the same job (two queues, two loggers) need a reason
  in their popovers, or one of them goes.

## 4. Every edge says what flows, and which way

- The label names the payload or action: `ticket`, `questions`,
  `LLM calls`, `branch · PR`, `logs`. Not `connects` or `uses`.
- The arrow points the way the data moves. If both directions matter,
  draw two edges with different anchors (e.g. `s:'r@.35'` and
  `s:'l@.7'`). Don't draw one two-headed arrow.
- **Synchronous vs async.** A REST response comes back on the same call;
  don't draw it as an event on the bus. Example: the PR-created
  confirmation comes back in the REST response to the tool gateway, while
  human PR reviews arrive later as events.
- Return paths a human depends on use `style: 'return'` (dashed amber):
  clarification questions back to the user, review verdicts back to the
  writer, status back to the ticket.

## 5. Every component names its real service

- `svc` holds the exact managed service, its tier or edition, and its
  size where size is a choice. Examples:
  `Azure Service Bus · Standard (dev) · Premium (prod, private network)`;
  `Cloud Run · 1 vCPU / 512 MiB · min 1 instance`;
  `Cloud SQL for PostgreSQL 16 · Enterprise · db-custom-2-8192 · HA`.
  For a model service, name the model family and how it is invoked
  (e.g. `Amazon Bedrock · Claude Sonnet via Converse API · cross-region
  inference profile`).
  This is the line a technical buyer checks first. "Message queue" says
  nothing.
- If it is self-hosted, say what runs it: `self-hosted · Container Apps
  running Qdrant`. If it is a third party, say so: `external · Stripe
  webhooks`.
- Tile `sub` is the short form (≤ 16 chars on a 120px tile). The popover
  carries the full `svc`.

## 6. "Why it matters" is specific to this client

- `why` answers "what breaks or costs more without this, for *them*?". A
  generic line like "improves security" is worthless. "Anyone with Boards
  access can write to the model, so every ticket is screened" earns its
  place. Use the client's domain: payouts, PCI, audit, latency budget.
- Unknown numbers stay unknown. Write "to be measured in the pilot", never
  an invented figure.

## 7. Optional and disabled parts are visible, and say why

- Something proposed but off in phase 1 gets `off: 'Off in the pilot ·
  Phase 2 option'`. That makes it dashed and faded, with the reason in the
  popover. Hiding it loses the upsell; drawing it solid oversells.
- An optional edge uses `style: 'off'`.

## 8. Canvas discipline

- No decorative outline cards around groups, such as an "Azure DevOps"
  box around Boards and Repos, or "Your subscription". Group colour
  already says it, and the legend lists the groups.
- Long text never goes on the canvas. Tiles carry an icon, a label and a
  short sub-line; everything else goes in the popover.
- Aim for 8–14 top-level tiles. More than that means some belong inside a
  composite.

## Questions to ask the user when you can't infer them

Ask only what changes the drawing:

1. **Cloud / platform:** Azure, AWS, GCP, hybrid, self-hosted? This
   decides every icon and `svc`.
2. **Tiers:** dev and prod tiers, private networking, regions.
3. **Phase:** what is in this phase vs later. Later parts are `off`.
4. **Client context:** who reads this (CTO, security, procurement) and
   which risks they care about. This shapes every `why`.
5. **Hard constraints:** compliance (PCI, HIPAA, SOC 2), data residency,
   budget ceilings.
