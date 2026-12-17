# Writing the nodes

The rendering is a copy job. This is the deliverable.

A node with the right four sentences turns a box into an argument. A node with
four plausible-sounding sentences turns the whole page into wallpaper — and the
failure is invisible while you are writing, because filler reads fine in
isolation and only becomes obvious when someone clicks four nodes in a row and
learns nothing.

## The data shape

```ts
interface ArchNode {
  id: string;
  label: string;
  tier: TierId;          // stage membership — drives colour and the filter chips
  parent?: string;       // ROOT_ID is logical and has no node of its own
  flowOrder?: number;    // top-level stages only — the pinned axis
  sub?: string;          // one line of technical detail under the label
  icon?: IconKey;        // canvas glyph from node-icons.ts
  size?: number;         // ~5 leaf, ~9 stage, ~12 for the one that matters most

  what: string;          // the four mandatory fields
  whyUsed: string;
  clientBenefit: string;
  userBenefit: string;

  metric?: { value: string; caption: string; estimated?: boolean };
  demoNote: string;      // the "Say this" line
}
```

## The four fields

Each answers a different person's question. Writing the same thing four ways is
the most common failure.

### `what` — one line, plain language

What it does, to someone who does not know the stack. No implementation detail.

> Stores each conversation's attention state on the GPU, so each new token
> reuses work already done rather than reprocessing the whole conversation.

### `whyUsed` — what breaks without it

Not "why it is good". What specifically goes wrong in its absence. This is the
field that proves the component is load-bearing rather than decorative, and it
is the one a technical evaluator reads most carefully.

> Without it, generating token *n* means re-reading tokens 1..*n*-1 — quadratic
> cost, and answers that get slower the longer the conversation runs.

### `clientBenefit` — cost, with a number

What it saves the person signing the cheque. Reach for a number every time.

> 5.5 GB instead of 15.2 GB — the difference between one $0.85/hour L4 and a
> card several times the price. The single largest cost decision in the system.

Weak: *"improves memory efficiency"*. That is true of everything and persuades
nobody.

### `userBenefit` — quality, as a feeling

What the end user experiences. Not a metric — a sensation.

> The pause before the assistant starts typing largely disappears.

Weak: *"reduces latency"*. The client already knows latency is good; they do not
know what this specific component does to their customer's afternoon.

## The metric tile

One hard number with a caption that makes it checkable.

```ts
metric: { value: "56 KiB", caption: "KV per token · ~16 GB free on a 24 GB L4" }
```

A number stated flatly reads as measured. Anything derived, projected or
estimated must say so — `estimated: true`, or wording that makes it plain.

This is not pedantry. A client who checks one figure and finds it invented
discounts every other figure on the page, and you will never know it happened.

## `demoNote` — the "Say this" line

The sentence the presenter speaks with this node on screen. It is a script
prompt that also reads as a summary to anyone browsing alone, which is why it is
visible rather than a comment.

Make it the *interesting* thing, not a restatement:

> This is why the prompt is assembled in a fixed order — stable content first.
> Reorder it and the cache is worth nothing.

## Include something that is switched off

Give at least one node to a capability that is built but **deliberately not
enabled**, and say why.

> Potentially more KV cache again on the same card — but **not enabled by
> default, and this is deliberate.** One-shot 2:4 sparsity on a 7B reliably
> costs real quality, and it costs it exactly where a support assistant cannot
> afford to: instruction following and faithfulness to retrieved policy.

This is the highest-leverage paragraph on the whole page. Every other claim
becomes more credible because this one is against interest, and it pre-empts the
"what are they not telling me" reflex that a uniformly positive deck triggers.

## The guided tour

An ordered walk with narration. This is what gets recorded, so it carries more
weight than any individual node.

```ts
{ nodeId: "vllm", chapter: "7 · Serving it yourself",
  say: "One GPU at roughly $0.85 an hour. A per-token API bills you again every
        month; this does not. Open the card — the model is inside, and the
        techniques that make it fit." }
```

Rules the tests enforce, each for a reason:

- **Open on the user's problem, not the technology.** Stop 1 is the person with
  the question. Everything after it earns its place by serving that.
- **Never double back.** If a stop appears before the stage it belongs to, the
  story doubles back and stops making sense. Asserted by pipeline position, not
  by node id, so a restructure does not silently break the narrative.
- **Cover every component carrying the commercial argument.** A tour that skips
  the cost decisions does not explain why the system costs what it costs.
- **End on how it is run** — operations, or how it improves. Ending on a
  technique leaves the viewer with a feature, not a system.

Fifteen to twenty-five stops is the workable range. Each `say` should be two to
three sentences: long enough to carry an idea, short enough to speak in one
breath while the camera is still moving.

## Sizing and colour

- `size` — leaves ~5–7, stages ~9, and the one component the argument rests on
  ~12. Size is a claim about importance; make it deliberately.
- Tier colours should be muted and distinguishable at small sizes. One accent
  reserved for the stage that matters most. Nine saturated colours read as a
  toy; the eye stops being able to group anything.
- Give the improvement loop the strongest colour if the system has one — its
  edges are the only ones flowing back upstream, and that is worth seeing.

## A quick self-check before you ship

Read four nodes in a row as if you were the buyer.

If you could swap two `clientBenefit` fields between unrelated nodes and not
notice, they are filler and the page is wallpaper. Rewrite them with numbers, or
with the specific thing that breaks — the difference between a diagram someone
scrolls past and one they ask questions about is entirely in these four fields.
