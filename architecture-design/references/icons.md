# Icons

**Hard rule:** a component whose service is a cloud or vendor product uses
that product's official icon. No exceptions for "internal" parts or
people. The builder fails on a generic glyph next to a cloud `svc`.

Official icons are what make a board read as a real architecture rather
than a sketch. An Azure buyer recognises the Service Bus icon before
reading the label. Always look for the official one first. Draw your own
only when no official icon exists.

## Key syntax

| key | source | use for |
| --- | --- | --- |
| `az:<service>` | official Azure architecture icons: the az-icons.com index (643 icons, slugs as keys, e.g. `az:azure-service-bus`, `az:users`), then the V25 zip | any Azure service, Entra users |
| `aws:<service>` | AWS architecture icon package (latest, scraped from aws.amazon.com/architecture/icons) | any AWS service |
| `gcp:<service>` | Google Cloud core-product, legacy and category packs | any GCP service |
| `si:<slug>` | simple-icons@16.40.0, filled with the brand colour | SaaS and dev tools: `si:stripe`, `si:github`, `si:postgresql`, `si:redis`, `si:kafka` (`apachekafka`), `si:docker` |
| `sv:<name>` | svgl.app (cached) | brands simple-icons removed: `sv:slack`, `sv:microsoft`, `sv:openai` |
| `lh:<name>` | @lobehub/icons-static-svg@1.107.0 | AI providers: `lh:claude-color`, `lh:openai`, `lh:gemini-color`, `lh:meta-color`, `lh:mistral-color`, `lh:deepseek-color`, `lh:grok`, `lh:microsoft-color` |
| `lc:<name>` | bundled `glyphs.json`, then lucide-static@1.90.0 | generic concepts: `lc:user`, `lc:database`, `lc:queue`, `lc:shield`, `lc:git-pull-request`, `lc:bot` |
| `svg:<markup>` | inline, drawn by you | last resort (see below) |

The Azure keys from the reference build resolve instantly from
`assets/icons/azure-core.json`:

> devops, functions, servicebus, containerenv, sandbox, apim, aigateway,
> contentsafety, foundry, foundrymodels, agentservice, ailanguage,
> keyvault, postgres, storage, aisearch, appinsights, monitor,
> loganalytics, sentinel, alerts, redis, managedid, monitorpipeline,
> workbooks, metrics, repo

Other cloud keys are fuzzy-matched against the pack's file names, with
aliases for common short names (`aws:s3`, `aws:sqs`, `az:aks`, `az:cosmos`,
`gcp:pubsub`, `gcp:gcs`, …).

## Finding the right key

```bash
python3 <skill>/scripts/fetch_icons.py --search az "front door"
python3 <skill>/scripts/fetch_icons.py --search aws bucket
python3 <skill>/scripts/fetch_icons.py --search gcp "load balancing"
python3 <skill>/scripts/fetch_icons.py aws:bedrock si:stripe lh:claude-color   # resolve + report
```

The first run downloads each cloud pack once (Azure ~1 MB, AWS ~14 MB, GCP
~1 MB) into `~/.cache/architecture-design/`. The build report marks each
key:

- `ok`: an exact or near-exact match.
- `fuzzy`: check the file name it picked, and the listed alternatives.
- `missing`: change the key, or draw it.

**Product vs concept.** Use the product icon for the product (`az:apim`
for API Management). Use a glyph (`lc:`) for a role inside a product that
has no icon of its own, e.g. "Output guard" inside the gateway. Don't
reuse an unrelated product icon because it "looks similar". A wrong
vendor icon is a factual error.

Some services have no icon in V25. Map them like the reference build:
Azure Boards → `az:devops`; Azure Repos → `az:repo` (TFS VC Repository).

## Drawing your own (`svg:`)

Only draw an icon when the four sources above have nothing. Typical cases:
a client's internal system, or an abstract role.

Rules, so a drawn icon sits next to the official ones without looking
amateur:

- 24×24 grid, stroke only. No fills, no text, no gradients. The page
  renders it with `stroke: currentColor`, width 1.8, round caps and joins,
  tinted by the group colour.
- 2–6 primitives (`path`, `circle`, `rect`, `ellipse`). Keep 2px from the
  edges.
- Draw the thing's function, not its name: a ledger is stacked lines with
  a check; a rules engine is a branching diamond.
- Put the markup straight in the key, e.g.
  `icon: 'svg:<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M8 9h8M8 13h5"/>'`.

## Licensing line

The build adds the right credit line to the footer for each icon family it
embedded (Microsoft, AWS, Google, Simple Icons, svgl, LobeHub). Don't
remove it from client deliverables.
