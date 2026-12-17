#!/usr/bin/env python3
"""Validate a built architecture board in a real browser and take review screenshots.

  check_layout.py page.html [--shots DIR] [--no-shots]

Errors (exit 1): unknown edge endpoints, missing icons, overlapping tiles, tiles or overlays
off the canvas, edge labels on tiles or on each other, edges running through unrelated
tiles, sub-parts outside their overlay or on its header/footer, wires through unrelated
parts, an icon whose left-click does not open a popover fully inside the viewport, page
horizontal scroll at phone width.
Warnings: truncated labels, orphan tiles, popovers covering their own trigger.
Screenshots go to <page>-shots/ : board-light (default), board-dark, one per open composite,
one popover per group, mobile-390 (board and popover sheet). Look at them.
Needs: pip install playwright && python3 -m playwright install chromium
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

GEOMETRY_JS = r"""
() => {
  const A = window.__arch; if (!A) return { fatal: 'window.__arch missing: page did not initialise (open DevTools console)' };
  const err = [], warn = [];
  A.problems.forEach(p => err.push(p));
  const inter = (a, b, pad = 0) => a.x < b.x + b.w - pad && a.x + a.w > b.x + pad && a.y < b.y + b.h - pad && a.y + a.h > b.y + pad;
  const inside = (p, r, pad = 3) => p.x > r.x + pad && p.x < r.x + r.w - pad && p.y > r.y + pad && p.y < r.y + r.h - pad;
  const R = n => ({ x: n.x, y: n.y, w: n.w, h: n.h });
  const top = A.nodes;

  document.querySelectorAll('.miss').forEach(m => err.push(`icon not resolved: ${m.dataset.miss}`));
  document.querySelectorAll('img.ic').forEach(i => { if (i.complete && i.naturalWidth === 0) err.push(`icon image failed to load in ${i.closest('[data-id]')?.dataset.id || 'header'}`); });

  for (let i = 0; i < top.length; i++) {
    const a = top[i];
    if (a.x < 0 || a.y < 0 || a.x + a.w > A.W || a.y + a.h > A.H) err.push(`tile ${a.id} is outside the ${A.W}x${A.H} canvas`);
    for (let j = i + 1; j < top.length; j++) if (inter(R(a), R(top[j]), -6)) err.push(`tiles ${a.id} and ${top[j].id} overlap or are closer than 6px`);
    if (!A.edges.some(e => e.from === a.id || e.to === a.id)) warn.push(`tile ${a.id} has no edges (orphan): connect it or explain why in its popover`);
  }
  /* edge labels and paths */
  const labels = [];
  document.querySelectorAll('svg.edges .edge').forEach(g => {
    const from = g.dataset.from, to = g.dataset.to, path = g.querySelector('path'), t = g.querySelector('text');
    if (t) {
      const b = t.getBBox(), r = { x: b.x - 2, y: b.y - 1, w: b.width + 4, h: b.height + 2, name: `${from}→${to} "${t.textContent}"` };
      for (const n of top) if (inter(r, R(n))) err.push(`edge label ${r.name} sits on tile ${n.id} (move it with at / lx / ly)`);
      for (const o of labels) if (inter(r, o)) err.push(`edge labels ${r.name} and ${o.name} overlap`);
      if (r.x < 0 || r.y < 0 || r.x + r.w > A.W || r.y + r.h > A.H) err.push(`edge label ${r.name} is outside the canvas`);
      labels.push(r);
    }
    const L = path.getTotalLength(), hits = new Set();
    for (let k = 1; k < 80; k++) {
      const p = path.getPointAtLength(L * k / 80);
      if (p.x < -2 || p.y < -2 || p.x > A.W + 2 || p.y > A.H + 2) { err.push(`edge ${from}→${to} leaves the canvas`); break; }
      for (const n of top) if (n.id !== from && n.id !== to && inside(p, R(n))) hits.add(n.id);
    }
    hits.forEach(id => err.push(`edge ${from}→${to} runs through tile ${id} (re-anchor with s/t, e.g. s:'t@.5')`));
  });
  /* labels crossed by other edges are ambiguous: which line does the label belong to? */
  const paths = [...document.querySelectorAll('svg.edges .edge')].map(g => ({ g, p: g.querySelector('path') }));
  document.querySelectorAll('svg.edges .edge text').forEach(t => {
    const own = t.closest('.edge'), b = t.getBBox(), r = { x: b.x - 1, y: b.y, w: b.width + 2, h: b.height };
    const crossing = [];
    for (const { g, p } of paths) {
      if (g === own) continue;
      const L = p.getTotalLength();
      for (let k = 0; k <= 120; k++) { const q = p.getPointAtLength(L * k / 120); if (q.x > r.x && q.x < r.x + r.w && q.y > r.y && q.y < r.y + r.h) { crossing.push(`${g.dataset.from}→${g.dataset.to}`); break; } }
    }
    if (crossing.length) warn.push(`edge label "${t.textContent}" (${own.dataset.from}→${own.dataset.to}) is crossed by ${crossing.join(', ')}; move it with at / lx / ly`);
  });
  /* tile text */
  document.querySelectorAll('#stage > .node').forEach(el => {
    const id = el.dataset.id, b = el.querySelector('b'), s = el.querySelector('small');
    if (b && b.scrollWidth > b.clientWidth + 1) warn.push(`tile ${id}: label "${b.textContent}" is clipped; shorten it`);
    if (s && s.scrollWidth > s.clientWidth) warn.push(`tile ${id}: sub-line "${s.textContent}" is truncated; shorten it (full text belongs in svc)`);
  });
  /* composites */
  for (const [pid, c] of Object.entries(A.COMP)) {
    if (c.x < 0 || c.y < 0 || c.x + c.w > A.W || c.y + c.h > A.H) err.push(`overlay ${pid} (${c.x},${c.y} ${c.w}x${c.h}) is outside the canvas`);
    A.closeAll(); A.open(pid);
    const o = document.querySelector(`.ovl[data-comp="${pid}"]`);
    const head = o.querySelector('.ovl-head'), foot = o.querySelector('.ovl-foot');
    const headB = head.offsetTop + head.offsetHeight;
    const footR = foot ? { x: foot.offsetLeft, y: foot.offsetTop, w: foot.offsetWidth, h: foot.offsetHeight } : null;
    if (footR && footR.y + footR.h > c.h - 2) err.push(`overlay ${pid}: footnote overflows the bottom; make h bigger`);
    const subs = c.subs || [];
    for (let i = 0; i < subs.length; i++) {
      const s = subs[i];
      if (s.x < 0 || s.x + s.w > c.w || s.y + s.h > c.h) err.push(`part ${s.id} is outside overlay ${pid}`);
      if (s.y < headB + 2) err.push(`part ${s.id} overlaps the ${pid} overlay header (y must be ≥ ${headB + 2})`);
      if (footR && inter(R(s), footR)) err.push(`part ${s.id} overlaps the ${pid} footnote (make the overlay taller or move the part up)`);
      for (let j = i + 1; j < subs.length; j++) if (inter(R(s), R(subs[j]), -4)) err.push(`parts ${s.id} and ${subs[j].id} overlap in ${pid}`);
      const el = o.querySelector(`[data-id="${s.id}"]`);
      const sm = el && el.querySelector('small'), bb = el && el.querySelector('b');
      if (bb && bb.scrollWidth > bb.clientWidth + 1) warn.push(`part ${s.id}: label clipped`);
      if (sm && sm.scrollWidth > sm.clientWidth) warn.push(`part ${s.id}: sub-line "${sm.textContent}" truncated`);
    }
    o.querySelectorAll('path.w').forEach(p => {
      const f = p.dataset.from, t = p.dataset.to, L = p.getTotalLength(), hits = new Set();
      for (let k = 1; k < 60; k++) { const q = p.getPointAtLength(L * k / 60); for (const s of subs) if (s.id !== f && s.id !== t && inside(q, R(s))) hits.add(s.id); }
      hits.forEach(id => err.push(`wire ${f}→${t} in ${pid} runs through part ${id} (use mode lbus/rbus or move parts)`));
    });
    o.querySelectorAll('svg.wires text.lbl').forEach(tx => {
      const b = tx.getBBox(), r = { x: b.x, y: b.y, w: b.width, h: b.height };
      for (const s of subs) if (inter(r, R(s))) err.push(`overlay label "${tx.textContent}" in ${pid} sits on part ${s.id}`);
      if (r.x + r.w > c.w - 4) err.push(`overlay label "${tx.textContent}" in ${pid} runs past the right edge`);
    });
  }
  A.closeAll();
  return { err, warn, ids: A.nodes.map(n => n.id), comps: Object.fromEntries(Object.entries(A.COMP).map(([k, c]) => [k, c.subs.map(s => s.id)])),
           groups: Object.fromEntries(A.nodes.map(n => [n.id, n.g])) };
}
"""

POP_STATE_JS = r"""
([id]) => {
  const pop = document.getElementById('pop');
  if (pop.hidden) return { open: false };
  const r = pop.getBoundingClientRect(), t = document.querySelector(`#stage [data-id="${id}"]`).getBoundingClientRect();
  return { open: true, side: pop.dataset.side, r: { l: r.left, t: r.top, r: r.right, b: r.bottom }, vw: innerWidth, vh: innerHeight,
           title: pop.querySelector('h3')?.textContent, hasSvc: !!pop.querySelector('dd.svc'),
           covers: r.left < t.right && r.right > t.left && r.top < t.bottom && r.bottom > t.top, forId: window.__arch.popFor() };
}
"""


def launch(p):
    try:
        return p.chromium.launch()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"Could not start Chromium ({e}).\nInstall it with: python3 -m playwright install chromium")


def click_center(page, sel):
    box = page.locator(sel).first.bounding_box()
    if not box:
        return None
    x, y = box["x"] + box["width"] / 2, box["y"] + min(box["height"] / 2, 30)
    top_id = page.evaluate("([x,y]) => document.elementFromPoint(x,y)?.closest('[data-id]')?.dataset.id || null", [x, y])
    page.mouse.click(x, y)
    return top_id


def check_pop(page, nid, err, warn, comp=False):
    st = page.evaluate(POP_STATE_JS, [nid])
    if not st["open"] or st.get("forId") != nid:
        err.append(f"left-click on {nid} did not open its popover")
        return
    r, vw, vh = st["r"], st["vw"], st["vh"]
    if r["l"] < 0 or r["t"] < 0 or r["r"] > vw + 0.5 or r["b"] > vh + 0.5:
        err.append(f"popover for {nid} goes outside the viewport ({r}) at {vw}x{vh}")
    if not st["hasSvc"]:
        warn.append(f"popover for {nid} has no service line")
    if st["covers"] and not comp and st["side"] != "sheet":
        warn.append(f"popover for {nid} covers its own icon (side={st['side']})")


def run(html: Path, shots: Path | None):
    from playwright.sync_api import sync_playwright

    url = html.resolve().as_uri()
    out = {"errors": [], "warnings": [], "shots": []}
    with sync_playwright() as p:
        b = launch(p)
        page = b.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        console = []
        page.on("pageerror", lambda e: console.append(str(e)))
        page.goto(url)
        page.wait_for_function("window.__arch !== undefined", timeout=10000)
        page.wait_for_timeout(300)
        g = page.evaluate(GEOMETRY_JS)
        if g.get("fatal"):
            sys.exit(g["fatal"])
        err, warn = out["errors"], out["warnings"]
        err += g["err"]; warn += g["warn"]
        err += [f"page error: {c}" for c in console]

        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            def snap(name, full=False):
                f = shots / f"{name}.png"
                (page.screenshot(path=str(f)) if full else page.locator("#board").screenshot(path=str(f)))
                out["shots"].append(str(f))
            snap("board-light")

        # popover on every top-level icon, and on every part of every composite
        done_groups = set()
        for nid in g["ids"]:
            page.keyboard.press("Escape"); page.keyboard.press("Escape")
            page.evaluate("window.__arch.closeAll()")
            top_id = click_center(page, f'#stage > [data-id="{nid}"]')
            if top_id != nid:
                err.append(f"tile {nid} is covered by {top_id or 'nothing clickable'} at its centre")
                continue
            page.wait_for_timeout(60)
            check_pop(page, nid, err, warn, comp=nid in g["comps"])
            if shots and g["groups"].get(nid) not in done_groups and nid not in g["comps"]:
                done_groups.add(g["groups"].get(nid)); snap(f"pop-{g['groups'].get(nid)}-{nid}", full=True)
        for pid, subs in g["comps"].items():
            page.keyboard.press("Escape"); page.keyboard.press("Escape")
            page.evaluate("window.__arch.closeAll()")
            click_center(page, f'#stage > [data-id="{pid}"]')
            page.wait_for_timeout(80)
            check_pop(page, pid, err, warn, comp=True)
            if shots:
                snap(f"comp-{pid}-popover", full=True)
            page.keyboard.press("Escape")
            if page.evaluate("!document.getElementById('pop').hidden"):
                err.append(f"Escape did not close the popover for {pid}")
            if shots:
                snap(f"comp-{pid}")
            for sid in subs:
                page.keyboard.press("Escape") if page.evaluate("!document.getElementById('pop').hidden") else None
                top_id = click_center(page, f'.ovl[data-comp="{pid}"] [data-id="{sid}"]')
                if top_id != sid:
                    err.append(f"part {sid} in {pid} is covered by {top_id or 'nothing clickable'}")
                    continue
                page.wait_for_timeout(40)
                check_pop(page, sid, err, warn)
            if shots and subs:
                snap(f"comp-{pid}-part-popover", full=True)
            page.evaluate("window.__arch.closeAll()")

        # outside click closes
        page.evaluate("window.__arch.closeAll()")
        click_center(page, f'#stage > [data-id="{g["ids"][0]}"]')
        page.mouse.click(5, 5)
        if page.evaluate("!document.getElementById('pop').hidden"):
            err.append("clicking outside did not close the popover")

        if shots:
            page.evaluate("window.__arch.closeAll(); document.documentElement.dataset.theme = 'dark'")
            page.wait_for_timeout(100)
            snap("board-dark")
            page.evaluate("document.documentElement.dataset.theme = 'light'")
        # phone width
        m = b.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        m.goto(url)
        m.wait_for_function("window.__arch !== undefined")
        sw = m.evaluate("document.documentElement.scrollWidth")
        if sw > 391:
            err.append(f"page scrolls horizontally at 390px (scrollWidth {sw})")
        if shots:
            f = shots / "mobile-390.png"; m.screenshot(path=str(f), full_page=True); out["shots"].append(str(f))
        m.locator(f'#stage > [data-id="{g["ids"][0]}"]').click()
        m.wait_for_timeout(80)
        st = m.evaluate(POP_STATE_JS, [g["ids"][0]])
        if not st["open"]:
            err.append("popover did not open at 390px")
        elif st["r"]["l"] < 0 or st["r"]["r"] > 390.5 or st["r"]["b"] > 844.5:
            err.append(f"mobile popover is outside the viewport: {st['r']}")
        if shots:
            f = shots / "mobile-390-popover.png"; m.screenshot(path=str(f)); out["shots"].append(str(f))
        b.close()
    # de-duplicate while keeping order
    out["errors"] = list(dict.fromkeys(out["errors"]))
    out["warnings"] = list(dict.fromkeys(out["warnings"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", type=Path)
    ap.add_argument("--shots", type=Path, help="screenshot folder (default: <page>-shots next to the page)")
    ap.add_argument("--no-shots", action="store_true")
    a = ap.parse_args()
    shots = None if a.no_shots else (a.shots or a.html.with_name(a.html.stem + "-shots"))
    res = run(a.html, shots)
    (a.html.with_name(a.html.stem + "-check.json")).write_text(json.dumps(res, indent=1))
    for e in res["errors"]:
        print("ERROR  ", e)
    for w in res["warnings"]:
        print("warning", w)
    print(f"\n{len(res['errors'])} error(s), {len(res['warnings'])} warning(s).", end=" ")
    if shots:
        print(f"Screenshots in {shots}/ : look at them before calling the board done.")
    else:
        print()
    sys.exit(1 if res["errors"] else 0)


if __name__ == "__main__":
    main()
