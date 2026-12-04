---
name: "upwork-job-hunting"
description: "Find, evaluate, apply to Upwork jobs and write outreach; screens for build-vs-config, self-executability, requirements, and client/escrow risk."
---

# Upwork Job Hunting & Outreach

Single entry point for finding work on Upwork and writing job-application or outreach messages
(Upwork proposals, LinkedIn "can you help with X" replies, inbound-lead replies). Invoking this
skill loads Miguel's profile, positioning, the live-demand findings, the message-writing standard,
and the rules of engagement.

## When to use (trigger phrases)
- "let's find work on Upwork" / "let's look for jobs" / "search Upwork"
- "refine an Upwork message" / "write a proposal" / "draft a cover letter for this job"
- "apply to this job" / "should I bid on this?"
- "respond to this LinkedIn request" / "someone asked me to help with X, what do I say?"

## On activation, read these (load full context)
1. Message-writing standard: `/Users/sssllc/base-conocimiento/01-comercial/11-job-application-messages.md`
2. Positioning + live demand: `/Users/sssllc/proyectos/upwork/busqueda-fixed-price-2026-06-20/04-research-competitors-jobs.md`
3. Profile state: `/Users/sssllc/proyectos/upwork/busqueda-fixed-price-2026-06-20/02-perfil-freelancer-individual.md`
4. Companion search skill: `upwork-fixed-price-search`

Profile URL: `https://www.upwork.com/freelancers/miguelm121`

## Miguel's positioning (verify against file 04 before quoting)
- Senior integration engineer who builds reliable production systems. Upwork volume is API
  integration + automation; Java / Spring Boot / Kafka / MuleSoft are the credibility layer.
  Camel / WSO2 / Spring Integration have near-zero Upwork demand.
- Python is opportunistic only (he is weak in it; the agent handles it). Do not position Python-first.
- Rate USD 55/hr (research recommends 65 to 85). Target fresh jobs, under ~10 to 15 proposals.
- Skills listed: API Integration, REST API, Python, n8n, Make.com, Zapier, PostgreSQL, Supabase,
  Node.js, Automation, Web Scraping, API Development, OpenAI API, Database Design, WhatsApp, Stripe,
  Airtable. NO portfolio published. NO JSS yet. Located USA. Treat "portfolio required" and
  high-JSS-required jobs as fit risks.

## Writing the message
Follow `11-job-application-messages.md` exactly. Core rules:
- Natural, professional, peer to peer. 80 to 160 words. Contractions are fine.
- Start with the greeting and the substance. No signpost openers ("Here's how I'd build this",
  "One thing most X get wrong", "One practical note", "I'm excited to").
- Stick to the scope. Mention only what the client named. At most one in-scope dependency question.
- Never minimize the work ("easy to add", "simple", "just"). Never position above other bidders.
  No marketing fluff. No em dashes. Value, never need.
- Draft in Miguel's voice and run the Section 7 checklist before showing it.

## Searching and evaluating jobs (Upwork operations)
- Browser `profile="user"`; Upwork tab usually open (targetId 12).
- Screen lock mandatory: `~/.openclaw/workspace/locks/screen-lock.sh acquire upwork-<task>` before
  browsing, `renew upwork-<task>` each turn, `release upwork-<task>` when done (even on early exit).
- Search URL: `https://www.upwork.com/nx/search/jobs/?q=<keywords>&sort=recency&t=1` (t=1 fixed).

### Read every description (mandatory). Never shortlist from the card alone.
1. SELF-EXECUTABLE BY THE AGENT (primary). Only surface jobs the agent can deliver end to end with
   its own tools, where Miguel only makes a few decisions, grants access, approves output, and
   handles client comms. A few days of build is fine.
   - BUILD, NOT CONFIG. The deliverable must be BUILDING or WRITING software: code, integrations,
     scripts, data layers, APIs, automations authored from a spec. REJECT deployment-only,
     configuration, environment/server/infra setup, provisioning, and platform-specialist setup
     tasks, even on a known stack and even if "code already written". Examples to reject: "deploy
     my existing repo to Railway/Vercel", "set up / configure GoHighLevel / HubSpot / ClickUp /
     Salesforce", "DevOps / Linux server setup", "install and connect X". These need heavy hands-on
     human attention (credentials, live access, real-time troubleshooting, many small decisions) and
     are not agent-self-executable builds. When a job is mixed, judge by the bulk of the work.
   - Also DISQUALIFY: real-world/manual labor (calls, manual data entry, transcription, FOIA,
     contacting institutions); live synchronous time (video interviews/screen-shares as deliverable,
     real-time pairing, required competency calls); ongoing human staffing / fractional roles;
     credential/identity gates we cannot meet (in-country requirement, portfolio required when none
     published, named certifications); proprietary tools/access we lack; regulated/sensitive builds
     needing oversight unless flagged and accepted.
   - EXCLUDED STACKS (Miguel's standing rule): PHP, WordPress, HivePress, WooCommerce, Shopify
     theme/app, Webflow, Wix, Squarespace.
   - EXCLUDE design-heavy work: fancy UX/UI, graphic/visual design, branding, Figma/pixel-perfect,
     logo, animation, illustration, "polished/social-ready" creative video. Plain functional UI ok.
   - LOW-CODE (Make.com / n8n / Zapier / GoHighLevel): case-by-case. Include when there is real
     custom integration or API/code work; exclude pure platform setup/config. (Confirm with Miguel
     if his standing preference changes.)
2. REQUIREMENT MATCH. Read Required/Must-have/Mandatory-skills and match every hard requirement to
   Miguel's skills and portfolio. Budget/low competition do NOT override an unmet hard requirement.
3. CLIENT / ESCROW RISK. Flag complexity-mismatch (one-time "project" for an ongoing system,
   magic-dashboard with no infra awareness). Client verification is SECONDARY: an unverified or
   $0-spent client is acceptable when the engagement is structured as funded Upwork milestones, with
   each milestone funded in escrow before its work begins. Escrow funding, not the verification
   badge, is the protection. Still skip clients whose request itself shows they do not understand
   the work.
4. CARD METRICS. Then weigh budget, proposals, posted age, last-viewed. Skip stale and saturated
   (20+ proposals).

State the build-vs-config, self-executability, requirement-fit, and client/escrow verdict per job.

## Rules of engagement
- Do NOT submit, message, or apply to anything without Miguel's explicit go-ahead. Draft, show, wait.
- Connects discipline: never Boost a low-budget job; apply early and plainly on fresh ones.
- Structure fixed-price work as small funded milestones; advise Miguel to start a milestone only
  once it is funded in escrow.
- After every message correction, append it to the lessons log (Section 8 of
  `11-job-application-messages.md`) and fold recurring lessons into the standard.

## Lessons (job evaluation)
- 2026-06-22: shortlisted a ClickUp + Make.com job on card data; it required a ClickUp portfolio
  Miguel lacks. Always open the job and match the Required block to his profile and portfolio.
- 2026-06-22: primary rule. Only surface jobs the agent can execute itself with little intervention.
  Manual-labor, live-call, on-site, ongoing-staffing, credential-gated jobs are out.
- 2026-06-22: SHEIN Trend Intelligence Dashboard. "Log in each morning" dashboard for what is
  actually a perpetual anti-bot scraping pipeline. Detect complexity-mismatch; high-risk fixed-price.
- 2026-06-22: BUILD vs CONFIG. A "Deploy existing Node.js repo to Railway + Supabase" job was
  rejected by Miguel as deployment/config, not a build. Reject deploy/config/setup/platform tasks.
- 2026-06-22: ESCROW over verification. Miguel: an unverified client is fine as long as they pay in
  funded Upwork milestones. Do not reject good builds solely for an unverified/$0-spent client;
  structure as funded milestones instead.
