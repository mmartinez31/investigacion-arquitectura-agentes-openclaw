---
name: "mulesoft-platform-architecture-doc"
description: "Generate a MuleSoft Anypoint Platform Architecture Document (DOCX) + editable Miro diagrams from the Anypoint Platform APIs (CloudHub 2.0)."
---

# MuleSoft Anypoint Platform Architecture Document

Produce a brand-accurate **Anypoint Platform Architecture Document** (DOCX) for a MuleSoft
customer, plus **native, editable Miro diagrams**, sourcing the real platform configuration
from the **Anypoint Platform APIs**. Audience: solution architects and IT executives. English.

Reference implementation (copy these as starting templates; bundled under `scripts/`):
`pull_anypoint_data.py`, `gen_diagrams.py` (DOCX diagrams), `build_arch_doc_example.py` (DOCX
builder), `miro_layout.py` (shared diagram layout), `miro_build.py` (layout to Miro),
`miro_preview.py` (layout to PNG for QA). Validated doc links in `references/mulesoft-doc-links.md`.
A full worked output lives at
`/Users/sssllc/phidimensions-mulesoft-architecture/platform_architecture_documentation/accelerant/`.

## 0. Inputs from the user
- Customer name and a connected-app **client_id / client_secret** (read-only platform access is enough).
- The standard MuleSoft template DOCX (canonical base, already CloudHub 2.0): the Lion Group instance at
  `.../platform_architecture_documentation/Lion Group Anypoint_Platform_Architecture_Document_v0.2 (5).docx`.
  Clone THIS; do not rebuild branding from scratch.
- Customer narrative the API cannot give: project names, why MuleSoft, which patterns apply, what
  lives in Confluence vs separate docs, secret-storage roadmap.

## 1. Pull real data from the Anypoint Platform APIs
OAuth2 client_credentials. **Try the US control plane first, then EU** (an org lives on one):
US `https://anypoint.mulesoft.com`, EU `https://eu1.anypoint.mulesoft.com`. Use `pull_anypoint_data.py`.
Endpoints: `/accounts/api/me`, `/accounts/api/organizations/{org}` (entitlements, subscription, identity
provider), `/accounts/api/organizations/{org}/environments`,
`/accounts/api/organizations/{org}/connectedApplications` (list the connected apps for the doc),
`/runtimefabric/api/organizations/{org}/privatespaces` (+ `/{id}` and `/{id}/connections` for CIDR,
internal DNS, special domains, static IPs, VPN/Transit Gateway),
`/amc/application-manager/api/v2/organizations/{org}/environments/{envId}/deployments` (app counts).
Full endpoint catalog (including the Anypoint Monitoring time-series proxy, Metering/Usage, deployment
`/specs` size history, and API Manager instances used for the **consumption analysis**) lives in
`references/anypoint-platform-apis.md`. Several of those are not covered by a public MuleSoft doc page;
that file flags them and gives the exact InfluxQL/queries to reproduce. The repeatable consumption
runbook is `/Users/sssllc/phidimensions_mulesoft_configuration/mulesoft-cloudhub-analisis-consumo/`.

## 2. SECURITY: never put secrets in deliverables
The connections endpoint returns **VPN pre-shared keys (psk)** and tunnel params. State VPN name,
dual-tunnel HA, BGP ASNs, remote IP, but **never the PSKs**. Keep the leaked-secret check in the build.

## 3. Build the DOCX by cloning the template
Use `build_arch_doc_example.py` as the model. Technique:
1. `Document(TEMPLATE)`, clear the body but **keep the final `w:sectPr`** (carries the header MuleSoft
   logo + page setup); re-append sectPr last after writing content.
2. Reuse template styles by name: `Title`/H2/H4 are MuleSoft blue `00A1DF`, H3 `414042` (renders italic,
   correct), H5/H6 grey `666666`. Do not override fonts.
3. Bullets = `Normal` paragraph + injected `numPr` numId 10.
4. Tables: header row shaded `00A1DF`, white bold; single `BFBFBF` borders; no body fill.
5. Hyperlinks: real `w:hyperlink` rels, blue underlined runs.
6. Insert a real `TOC` field (`TOC \o "1-3" \h \z \u`) and set `updateFields=true`.
7. **Strip orphan hyperlink rels** the cloned base carries (the prior customer's team URLs and links you
   replaced); remove any hyperlink rel not referenced in the body.

## 4. Document taxonomy
Title page -> Document Control -> TOC -> Introduction -> Context -> Approach and Methodology -> Scope and
Documentation Model -> Architecture Dimensions (Business [Context Diagram, Catalog of Systems], Platform
[Subscription, Deployment Model, Components: Environments / Private Spaces / DNS / Private Network
Connections, HA, DR, Gap], Security [Management Plane, Runtime Plane, Application, Gap], Data [per-project
in Confluence, DDD recommendation], Application [Integration Patterns, Layers, Components, API Taxonomy,
Dev Best Practices, Agentic Governance, Gap]) -> Common Mechanisms -> Common Services -> SDLC -> About
MuleSoft. End each subsection with a `Reference:`/`References:` list of validated doc links.

## 5. Content rules (technical/design-doc style guide)
- **No em-dashes (U+2014) or en-dashes (U+2013)** anywhere (AI tell). Use colons, commas, parentheses, new sentence.
- Exact product names: MuleSoft, Anypoint Platform, CloudHub 2.0, Private Space, Anypoint VPN, AWS PrivateLink, Microsoft Azure, Azure Key Vault, AWS Secrets Manager, Entra ID.
- **CloudHub 2.0 vocabulary only.** No CloudHub 1.0 terms (Workers, VPC -> Private Space, Shared/Dedicated Load Balancer). Keep the "what is inside what" hierarchy explicit: Control Plane / CloudHub 2.0 (runtime plane) / Private Spaces (network-isolation components within CloudHub 2.0) / environments.
- Third person, only verifiable facts (no invented vCores, percentages, timings).
- Platform doc = **shared platform only**. Per-project solution design, full backend catalog, and the active-project list live in **Confluence** (one space per project). **CI/CD and branching strategy are separate documents** (reference them). Application secrets: encrypted Mule secure properties, key added **manually** in CloudHub 2.0 app settings; future state Azure Key Vault / AWS Secrets Manager by target cloud.

## 6. Diagrams (two outputs, one layout)
DOCX diagrams: `gen_diagrams.py` (pure PIL). Palette blue `#00A1DF`, dark `#414042`, grey `#666666`,
Azure `#0078D4`, AWS `#FF9900`; Arial from `/System/Library/Fonts/Supplemental/`. Produce Context,
CloudHub 2.0 Deployment Model, Network Connectivity. Embed centered ~6.4 in with captions. Do not paste
the MuleSoft logo into diagrams (the DOCX header already carries it).

## 7. Validate every documentation link
HTTP-check each URL (follow redirects), require 200 before shipping. Canonical CloudHub 2.0 slugs in
`references/mulesoft-doc-links.md`. MuleSoft changes slugs; always re-validate.

## 8. Visual QA
DOCX: render headless with LibreOffice and rasterize with PyMuPDF.
`/Applications/LibreOffice.app/Contents/MacOS/soffice --headless --convert-to pdf --outdir <dir> <docx>`
then `fitz` `get_pixmap(dpi=100)`. Spot-check title (logo, blue band, blue title), diagrams, tables (blue
header), reference hyperlinks. Headless PDF QA does not need the screen lock.

## 9. Verify by code before delivery
Over the built DOCX: zero em/en-dashes; zero CloudHub 1.0 terms; zero leaked PSKs; all required phrases
present (CloudHub 2.0, subscription type, Confluence, project names, Client ID enforcement, etc.); every
external hyperlink returns 200.

## 10. Deliver to Drive
Stage the DOCX in `~/.openclaw/media/inbound/` and upload with the browser tool (profile `user`, screen
lock for visible browser): New > File upload, reveal the hidden `input[type=file]` via evaluate (set an
aria-label, make it visible), snapshot for its ref, then `action=upload` with inputRef. Before any
Replace, download the current Drive version and diff. Record the Drive file ID. Trashing a file via the
Drive UI is fragile (select the file, then click the toolbar "Move to trash" by snapshot ref; keyboard
shortcuts do not work via CDP); confirm by reloading the folder.

## 11. Diagrams in Miro (native, editable)
Goal: editable diagrams the customer maintains in Miro, not flat images.
- **Shared layout:** `miro_layout.py` defines `DIAGRAMS` (boxes, arrows, labels) once. `miro_build.py`
  renders it to native Miro shapes/connectors/text; `miro_preview.py` renders the identical geometry to
  PNG. Edit the layout once; both stay in sync. This is what lets you QA reliably (see below).
- **Token (no admin needed):** user creates an app at developers.miro.com, scopes `boards:read`
  `boards:write`, clicks "Install app and get OAuth token". If the org restricts installs, the token lands
  on the user's personal "Dev team" and the board is created there (user drags it into the target Space).
  Verify with GET `/v1/oauth-token` (shows team + scopes). Token via env `MIRO_TOKEN` only; never on disk.
- **Build:** `miro_build.py --smoke` first (one board + one shape; read it back to confirm style), then
  the full run. POST `/v2/boards`, `/boards/{id}/frames`, `/boards/{id}/shapes`
  (`data.shape=round_rectangle`, `data.content` HTML with `<b>`/`<br>`, **escape `&<>`**),
  `/boards/{id}/connectors` (startItem/endItem ids, `shape=straight`, `style.strokeStyle=dashed` for
  dashed), `/boards/{id}/texts` for labels. Items parented to a frame use coordinates **relative to the
  frame top-left** (origin center); do NOT also subtract the frame offset.
- **Label placement:** put arrow labels as colored **text beside** the arrow (color-matched to the
  arrow), never a filled chip ON the line. A chip over a short arrow hides it. Give short arrows room
  (space the connected boxes apart) so the line stays visible.
- **Visual QA:** the browser screenshot of the Miro WebGL canvas is unreliable in this environment (the
  image response fails MCP schema validation). Inspect `miro_preview.py` output instead; because it shares
  `miro_layout.DIAGRAMS`, it is faithful to the board. Confirm: arrows visible, labels beside lines, no
  overlaps. Then have the user glance at the live board.
- **Idempotent rebuild:** to iterate, delete the old board (DELETE `/v2/boards/{id}`) and rebuild; clean
  up any partial boards from failed runs (list and delete). Always report the (changed) board link.
