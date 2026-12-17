/**
 * The architecture graph's content. TEMPLATE — replace with the real system.
 *
 * Structured as the request pipeline, in the order a request actually travels.
 * Each stage is one card that expands into its parts, so a viewer meets a
 * handful of boxes and drills into whichever matters to them.
 *
 * Every node answers four questions — what it does, why it exists, what it
 * saves the buyer, what the user feels — because a diagram of boxes and arrows
 * explains nothing to the person deciding whether to pay for it.
 *
 * Numbers are real where they have been measured or derived. Anything not
 * implemented is said plainly rather than implied: one overstated capability
 * discredits the rest.
 *
 * Deliberately static. The Architecture tab renders with the backend stopped,
 * so a demo can never fail because a service is cold.
 */

import type { IconKey } from "@/lib/node-icons";

// ---------------------------------------------------------------------------
// Tiers — one per top-level stage. Colours muted and distinguishable at small
// sizes; reserve the strongest for the stage the commercial argument rests on.
// ---------------------------------------------------------------------------

export type TierId =
  | "client"
  | "ui"
  | "gateway"
  | "context"
  | "engine"
  | "data"
  | "ops"
  | "platform";

export interface Tier {
  id: TierId;
  label: string;
  blurb: string;
  color: string;
}

export const TIERS: Tier[] = [
  { id: "client", label: "User", blurb: "Where the request starts", color: "#8d99a4" },
  { id: "ui", label: "Client App", blurb: "What the user touches", color: "#3f7a75" },
  { id: "gateway", label: "Gateway", blurb: "Rate limiting and security", color: "#a9661b" },
  { id: "context", label: "Context", blurb: "What the engine is given", color: "#7a6ba8" },
  { id: "engine", label: "Engine", blurb: "The expensive part", color: "#c8821f" },
  { id: "data", label: "Data", blurb: "Where results are saved", color: "#5b7596" },
  { id: "ops", label: "Monitoring & Audit", blurb: "Proof it works", color: "#b04e72" },
  { id: "platform", label: "Platform", blurb: "How it scales and ships", color: "#6b7280" },
];

// ---------------------------------------------------------------------------
// Nodes
// ---------------------------------------------------------------------------

export interface ArchNode {
  id: string;
  label: string;
  tier: TierId;
  /** Hierarchy. The graph opens collapsed and expands on click. */
  parent?: string;
  /**
   * Position along the flow axis, for top-level stages only.
   *
   * Pinning just this one axis makes the pipeline read left to right in the
   * order a request travels, while leaving height and depth free — so it is a
   * genuine 3D graph rather than a flowchart drawn in WebGL.
   */
  flowOrder?: number;
  sub?: string;
  logo?: string;
  /** Glyph drawn on the node. Shape carries further than 11px type. */
  icon?: IconKey;
  size?: number;

  what: string;
  whyUsed: string;
  clientBenefit: string;
  userBenefit: string;
  metric?: { value: string; caption: string; estimated?: boolean };
  demoNote: string;
}

/** Logical parent only — deliberately has no node. See references/graph-mechanics.md. */
export const ROOT_ID = "root";

export const NODES: ArchNode[] = [
  // ======================================================== 0. the user
  {
    id: "user",
    label: "User",
    tier: "client",
    parent: ROOT_ID,
    flowOrder: 0,
    sub: "makes a request",
    icon: "user",
    size: 8,
    what: "REPLACE: who this person is and what they are actually trying to do, in their words.",
    whyUsed:
      "REPLACE: the entry point. Everything downstream exists to serve this correctly, or to fail honestly.",
    clientBenefit:
      "REPLACE: what each successfully handled request is worth — a ticket not opened, an hour not spent.",
    userBenefit: "REPLACE: what they get instead of the status quo.",
    demoNote: "REPLACE: the line you say on camera. Start with the problem, not the technology.",
  },

  // ======================================================== 1. client app
  {
    id: "app",
    label: "Client App",
    tier: "ui",
    parent: ROOT_ID,
    flowOrder: 1,
    sub: "REPLACE: framework",
    icon: "browser",
    size: 9,
    what: "REPLACE",
    whyUsed: "REPLACE",
    clientBenefit: "REPLACE — include a number",
    userBenefit: "REPLACE — a feeling, not a metric",
    demoNote: "REPLACE",
  },

  // ======================================================== 2. gateway
  {
    id: "stage-gateway",
    label: "Gateway",
    tier: "gateway",
    parent: ROOT_ID,
    flowOrder: 2,
    sub: "REPLACE",
    icon: "gateway",
    size: 9,
    what: "REPLACE",
    whyUsed: "REPLACE",
    clientBenefit: "REPLACE",
    userBenefit: "REPLACE",
    demoNote: "REPLACE",
  },
  // Children of a stage: same shape, `parent` set, no flowOrder, size ~5.
  {
    id: "authn",
    label: "Authentication",
    tier: "gateway",
    parent: "stage-gateway",
    sub: "REPLACE",
    icon: "shield",
    size: 5,
    what: "REPLACE",
    whyUsed: "REPLACE",
    clientBenefit: "REPLACE",
    userBenefit: "REPLACE",
    demoNote: "REPLACE",
  },

  // ======================================================== 3. context
  // ======================================================== 4. engine
  //
  // This is usually the stage that carries the commercial argument — whatever
  // costs the most money. Give it the most children and the best writing, and
  // include one child that is built but deliberately NOT enabled, with the
  // reason. See references/writing-nodes.md.
  //
  // ======================================================== 5. data
  // ======================================================== 6. monitoring & audit
  // ======================================================== 7. platform
];

// ---------------------------------------------------------------------------
// Links
// ---------------------------------------------------------------------------

export interface ArchLink {
  source: string;
  target: string;
  /**
   * `tree` is containment. `request` is the live path a request takes.
   * `context` is data pulled *into* the engine. The rest support.
   *
   * Add a kind here and `LINK_COLOR` in graph-3d.tsx will fail to compile until
   * it is given a colour — which is the point.
   */
  kind: "tree" | "request" | "context" | "data" | "observe" | "platform";
  label?: string;
}

export const LINKS: ArchLink[] = [
  { source: "user", target: "app", kind: "request" },
  { source: "app", target: "authn", kind: "request" },
  // REPLACE: chain the real path through to persistence and observation.
];

// ---------------------------------------------------------------------------
// Derived — no need to edit below this line
// ---------------------------------------------------------------------------

export const NODE_BY_ID = new Map(NODES.map((n) => [n.id, n]));
export const TIER_BY_ID = new Map(TIERS.map((t) => [t.id, t]));

export const CHILDREN_BY_PARENT = NODES.reduce((map, node) => {
  if (!node.parent) return map;
  const siblings = map.get(node.parent) ?? [];
  siblings.push(node);
  map.set(node.parent, siblings);
  return map;
}, new Map<string, ArchNode[]>());

export function hasChildren(id: string): boolean {
  return (CHILDREN_BY_PARENT.get(id)?.length ?? 0) > 0;
}

export function ancestorsOf(id: string): string[] {
  const chain: string[] = [];
  let current = NODE_BY_ID.get(id)?.parent;
  while (current) {
    chain.push(current);
    if (current === ROOT_ID) break;
    current = NODE_BY_ID.get(current)?.parent;
  }
  return chain;
}

/** Containment edges, derived from `parent` so the two can never disagree. */
export const TREE_LINKS: ArchLink[] = NODES.filter((n) => n.parent).map((n) => ({
  source: n.parent!,
  target: n.id,
  kind: "tree" as const,
}));

/** Top-level stages, in pipeline order. */
export const STAGES = NODES.filter((n) => n.flowOrder !== undefined).sort(
  (a, b) => a.flowOrder! - b.flowOrder!,
);

// ---------------------------------------------------------------------------
// Guided tour — the thing that gets recorded
// ---------------------------------------------------------------------------

export interface TourStop {
  nodeId: string;
  chapter: string;
  say: string;
}

export const TOUR: TourStop[] = [
  {
    nodeId: "user",
    chapter: "1 · The problem",
    say: "REPLACE: open on the person and their problem. Everything after this earns its place by serving it.",
  },
  // REPLACE: 15–25 stops, following the pipeline in order, never doubling back.
  // Cover every component that carries the commercial argument, include the
  // honest stop about what is deliberately not enabled, and end on how the
  // system is operated or improved rather than on a technique.
];

export { TIERS as ARCH_TIERS };
