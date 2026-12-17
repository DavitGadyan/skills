# Graph mechanics: every fix, and the failure it prevents

`assets/graph-3d.tsx` already contains all of this. Read this file before
editing it, or when the graph is doing something wrong — most misbehaviour is
one of these fixes having been removed or never applied.

Each section names the symptom first, because that is how you will arrive here.

## Contents

1. [It looks 2D](#it-looks-2d)
2. [One node hangs off on its own](#one-node-hangs-off-on-its-own)
3. [The collapsed view has no arrows](#the-collapsed-view-has-no-arrows)
4. [Edges vanish after the first interaction](#edges-vanish-after-the-first-interaction)
5. [Dragging does nothing / it springs back](#dragging-does-nothing--it-springs-back)
6. [Reset leaves the graph on its side](#reset-leaves-the-graph-on-its-side)
7. [The graph sits in a corner](#the-graph-sits-in-a-corner)
8. [Nodes are tiny dots](#nodes-are-tiny-dots)
9. [Labels sit on top of their nodes](#labels-sit-on-top-of-their-nodes)
10. [Expanding a card buries it](#expanding-a-card-buries-it)
11. [Dragging a node crashes the page](#dragging-a-node-crashes-the-page)
12. [It crashes on load](#it-crashes-on-load)
13. [The graph is a flat ribbon with empty space above](#the-graph-is-a-flat-ribbon-with-empty-space-above)
14. [Children overlap their parent](#children-overlap-their-parent)

---

## It looks 2D

**Cause:** pinning both `x` and `y`.

Pin **only** the flow axis, and only for top-level stages:

```ts
...(node.flowOrder !== undefined && !isolatedId
  ? { fx: (node.flowOrder - (STAGES.length - 1) / 2) * FLOW_SPACING }
  : {}),
```

Height and depth stay free, so the force layout lifts the pipeline into a ribbon
with real depth while it still reads left-to-right in request order. Pinning two
axes produces a flowchart rendered in WebGL, which is worse than a flowchart
because it costs a WebGL context. Pinning none produces a sphere, which is not
architecture.

Children are never pinned at all — they cluster around their parent under the
link force, and that clustering is what makes an expanded card read as
*contained* rather than as scattered unrelated nodes.

While a card is isolated, drop the pin: the flow axis only means anything when
the other stages are on screen, and holding a lone card at `x = +1080` pushes it
into a corner with its contents trailing off the edge.

## One node hangs off on its own

**Cause:** rendering the root.

`ROOT_ID` is a logical parent with no node. Traverse *through* it without adding
it to the visible set:

```ts
if (id === ROOT_ID) {
  for (const child of CHILDREN_BY_PARENT.get(id) ?? []) walk(child.id);
  return;                       // deliberately NOT added to `seen`
}
```

A rendered root becomes a hub with a spoke to every stage — exactly the shape a
pipeline exists to replace — and the first stage visibly dangles off it.

The `seen` detail matters: a link must never roll up to a node that is not on
screen, or you get an edge to nowhere.

Watch the ordering when you implement this. Checking `NODE_BY_ID.get(id)` before
handling `ROOT_ID` returns `undefined`, returns early, and renders nothing at
all.

## The collapsed view has no arrows

**Cause:** request-path edges connect leaf nodes, and in the collapsed view every
leaf is hidden inside a card.

Roll each edge up to the nearest ancestor that is actually visible:

```ts
const visibleAncestor = (id: string): string | null => {
  let current: string | undefined = id;
  while (current) {
    if (seen.has(current)) return current;
    current = NODE_BY_ID.get(current)?.parent;
  }
  return null;
};
```

Then aggregate, dropping self-loops (both ends inside the same collapsed card is
an internal detail):

```ts
for (const link of LINKS) {
  const source = visibleAncestor(link.source);
  const target = visibleAncestor(link.target);
  if (!source || !target || source === target) continue;
  aggregated.set(`${source}->${target}:${link.kind}`, { source, target, kind: link.kind });
}
```

Now `Gateway → Context` is drawn because `authz → retriever` exists underneath
it, and edges resolve to finer granularity as cards open. Without this the
diagram shows containment and no flow whatsoever.

## Edges vanish after the first interaction

**Cause:** the library rewrites `source` and `target` from ids to node objects
**in place**, on the array you handed it.

If you pass your module-level `TREE_LINKS` through a `filter`, you have passed
the library references to your own constants. It mutates them, and the next
render's `seen.has(l.source)` compares an object against a set of strings —
silently dropping every containment edge.

Copy on the way out:

```ts
const treeLinks: GraphLink[] = TREE_LINKS
  .filter((l) => l.source !== ROOT_ID && seen.has(l.source) && seen.has(l.target))
  .map((l) => ({ source: l.source, target: l.target, kind: l.kind }));
```

## Dragging does nothing / it springs back

**Cause:** auto-framing running on every simulation settle.

This is the worst bug this component can have, because it reads as "panning is
broken" rather than as a subtle layout issue. You drag, and a beat later the
camera yanks back.

The fix has two halves. First, distinguish a drag from a click by movement, not
by the fact that a press happened — clicking a node should still be allowed to
re-frame:

```ts
const handlePointerDown = (e) => { pressOrigin.current = { x: e.clientX, y: e.clientY }; };
const handlePointerMove = (e) => {
  const o = pressOrigin.current;
  if (!o) return;
  if (Math.hypot(e.clientX - o.x, e.clientY - o.y) > 4) {
    userMovedCamera.current = true;
    pressOrigin.current = null;
  }
};
```

Second, gate every auto-frame on it:

```ts
if (selectedId || userMovedCamera.current) return;
```

`reset()` clears the flag — it is the deliberate way back to the framed view.

Watching the pointer beats subscribing to the controls' `change` event, which
also fires for your own programmatic camera moves and would therefore switch
auto-framing off the first time it ran.

## Reset leaves the graph on its side

**Cause:** `zoomToFit` only changes distance; it keeps whatever direction the
camera is currently pointing.

After the user rotates, Reset re-frames the pipeline while leaving it standing on
end — tidy but unreadable, with no way back short of a page reload. Square up
first:

```ts
const orbit = graph.controls() as { target: THREE.Vector3 };
const { position } = graph.camera();
const distance = position.distanceTo(orbit.target) || 1000;
graph.cameraPosition(
  { x: orbit.target.x, y: orbit.target.y, z: orbit.target.z + distance },
  orbit.target,
  0,
);
graph.zoomToFit(500, 40);
```

## The graph sits in a corner

**Cause:** tightening the fit by scaling the camera position toward the world
origin.

The graph's bounding box is not centred on the origin — the pipeline is pinned
symmetrically on the flow axis but free on the other two. Scaling toward the
origin swings the view *direction* as well as shortening it, so the graph slides
off to one side.

Scale toward the controls target instead:

```ts
const t = orbit.target;
graph.cameraPosition({
  x: t.x + (position.x - t.x) * tighten,
  y: t.y + (position.y - t.y) * tighten,
  z: t.z + (position.z - t.z) * tighten,
}, t, 400);
```

Use a looser tighten when a single card is isolated (~0.95) than for the full
pipeline (~0.72). The full pipeline is wide and thin and leaves the viewport half
empty; one card and its parts is a compact cluster where the same tightening
crops the outermost child off the edge — losing exactly what the click asked to
see.

Also: refit when the **simulation stops**, not on a timer. A timed fit frames a
layout that no longer exists a second later, which is how the graph ends up
parked off-centre even with the maths above correct.

## Nodes are tiny dots

**Cause:** perspective scaling.

The pipeline spans thousands of world units while a node is about ten across, so
at any framing that fits the whole diagram a perspective-scaled node is under ten
pixels — and the glyph inside it is decorative rather than legible.

Make nodes and labels constant on screen:

```ts
new THREE.SpriteMaterial({ map: texture, transparent: true, sizeAttenuation: false })
```

Scale is then a fraction of viewport height (1.0 ≈ full height), so a node is
`radius * 0.006` and a label is `0.23` wide.

The cost is losing size as a depth cue. The links and the flow axis already carry
depth, and legibility is worth more — this is the same reasoning that keeps prose
out of the 3D scene.

## Labels sit on top of their nodes

**Cause:** a world-space offset under a screen-space sprite.

`sprite.position.set(0, -(radius + 26), 0)` shrinks toward nothing as the camera
pulls back, so the label creeps onto the node it names.

Use the sprite's own `center`, which is measured in sprite heights and therefore
constant on screen:

```ts
const clearance = iconScreenSize(radius) / 2 + LABEL_SCREEN_HEIGHT * 0.18;
sprite.center.set(0.5, 1 + clearance / LABEL_SCREEN_HEIGHT);
```

`center.y = 1` puts the sprite's top edge at the node; the extra term clears the
node's own disc.

## Expanding a card buries it

**Cause:** expanding in place.

Opening the vLLM card in a thirty-node graph leaves its five children competing
with everything else. On a recording the effect is worse: the thing being
discussed becomes the least prominent element on screen.

Isolate instead — start the traversal at the clicked node:

```ts
walk(isolatedId ?? ROOT_ID);
```

Links leaving the subtree are dropped automatically by `visibleAncestor`
returning `null`, so nothing extra is needed.

Clicking the same node again must restore the full network. The way back has to
be the thing you just clicked — a presenter should not hunt the toolbar
mid-sentence — with `Esc` and a visible button as backups, because a view that
hides everything needs a stated exit.

## Dragging a node crashes the page

**Cause:** `controlType="orbit"` together with `enableNodeDrag`.

The orbit controls and the drag controls fight over the pointer, and ending a
node drag throws inside `OrbitControls.onPointerUp` — it processes a release it
never saw the press for.

Use the default trackball. Node dragging is the more valuable of the two, and
trackball handles the handover cleanly. Its free tumbling is the cost; Reset
squaring up to the flow axis is the mitigation.

Pin nodes where they are dropped, or the simulation pulls them straight back and
the drag looks like it failed:

```ts
onNodeDragEnd={(node) => { node.fx = node.x; node.fy = node.y; node.fz = node.z; }}
```

## It crashes on load

**Cause:** touching `d3Force` at mount.

`TypeError: Cannot read properties of undefined (reading 'tick')`, and a blank
canvas. The simulation does not exist until the graph has rendered once.

Configure forces on the first tick, guarded by a ref:

```ts
const forcesConfigured = React.useRef(false);
const configureForces = React.useCallback(() => {
  if (forcesConfigured.current) return;
  const charge = fgRef.current?.d3Force("charge");
  if (!charge) return;
  charge.strength(-1800).distanceMax(1400);
  ...
  forcesConfigured.current = true;
}, []);
// onEngineTick={configureForces}
```

Related: `cameraPosition()` is typed as a setter only, so read the camera back
with `graph.camera().position` rather than calling it with no arguments.

## The graph is a flat ribbon with empty space above

**Cause:** flow-link rest length at or below the pinned spacing.

If flow edges want a distance shorter than the pinned `x` gap, the only way to
satisfy them is to pull the endpoints together in `y` and `z` — squashing the
graph flat onto the line.

Set the rest length **above** the spacing so the only way to reach it is to
separate vertically:

```ts
?.distance((link) => link.kind === "tree" ? CHILD_DISTANCE : FLOW_SPACING * 1.5)
```

This is what fills the frame. Eight stages in a straight row is a very wide, very
thin shape: fitting it leaves most of the viewport empty and every node small,
and zooming past that crops the ends off. Giving stages room to rise and fall
trades unusable width for usable height, and separates consecutive labels
vertically as a bonus.

## Children overlap their parent

**Cause:** containment rest length tuned for a flat case.

This is a 3D distance and the labels are 2D. A child pushed mostly along `z` sits
the full rest length away in the scene while landing almost on top of its parent
on screen. Be generous — `CHILD_DISTANCE = 240` for a card with seven children —
and re-check after adding any child, since crowding scales with count.
