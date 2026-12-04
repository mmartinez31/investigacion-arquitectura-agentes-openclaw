#!/usr/bin/env python3
"""Single source of truth for the Accelerant Anypoint Platform Architecture Document.

Approach: clone the MuleSoft standard template (the Lion Group instance, already in
CloudHub 2.0 vocabulary) to inherit the exact brand design, header logo, footer,
paragraph styles (Title=00A1DF, Heading colors) and page setup; clear the body and
rewrite all content for Accelerant using data pulled from the Anypoint Platform APIs.

Run:  python3 build_accelerant_arch.py
Out:  Accelerant_Anypoint_Platform_Architecture_Document_v0.1.docx
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "/Users/sssllc/phidimensions-mulesoft-architecture/platform_architecture_documentation/Lion Group Anypoint_Platform_Architecture_Document_v0.2 (5).docx"
OUT = os.path.join(HERE, "Accelerant_Anypoint_Platform_Architecture_Document_v0.2.docx")
DIAG = os.path.join(HERE, "diagrams")

BLUE = RGBColor(0x00, 0xA1, 0xDF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREY = RGBColor(0x66, 0x66, 0x66)

# ----------------------------------------------------------------- validated links
L = {
    "apiled": "https://www.mulesoft.com/lp/whitepaper/api/api-led-connectivity",
    "ddd": "https://dddcommunity.org/learning-ddd/what_is_ddd/",
    "subs": "https://www.mulesoft.com/prod-subscription-plans",
    "ch2arch": "https://docs.mulesoft.com/cloudhub-2/ch2-architecture",
    "ch2net": "https://docs.mulesoft.com/cloudhub-2/ch2-networking-guide",
    "ch2deploy": "https://docs.mulesoft.com/cloudhub-2/ch2-deploy",
    "ps": "https://docs.mulesoft.com/cloudhub-2/ch2-private-space-about",
    "psconf": "https://docs.mulesoft.com/cloudhub-2/ps-create-configure",
    "psfw": "https://docs.mulesoft.com/cloudhub-2/ch2-private-space-about#firewall-rules",
    "vpnabout": "https://docs.mulesoft.com/cloudhub-2/ps-vpn-about",
    "vpncreate": "https://docs.mulesoft.com/cloudhub-2/ps-create-configure-vpn",
    "tgw": "https://docs.mulesoft.com/cloudhub-2/ps-create-configure-tgw",
    "bg": "https://docs.mulesoft.com/access-management/business-groups",
    "extid": "https://docs.mulesoft.com/access-management/external-identity",
    "teams": "https://docs.mulesoft.com/access-management/teams",
    "capps": "https://docs.mulesoft.com/access-management/connected-apps-overview",
    "exchange": "https://docs.mulesoft.com/exchange/",
    "portals": "https://docs.mulesoft.com/exchange/about-portals",
    "policies": "https://docs.mulesoft.com/mule-gateway/policies-included-overview",
    "secureprops": "https://docs.mulesoft.com/mule-runtime/latest/secure-configuration-properties",
    "monitoring": "https://docs.mulesoft.com/monitoring/",
    "alerts": "https://docs.mulesoft.com/runtime-manager/alerts-on-runtime-manager",
    "jsonlogger": "https://github.com/mulesoft-consulting/json-logger",
    "governance": "https://docs.mulesoft.com/api-governance/",
}

# ----------------------------------------------------------------- low level helpers

def clear_body(doc):
    body = doc.element.body
    sectPr = body.find(qn("w:sectPr"))
    for child in list(body):
        if child is not sectPr:
            body.remove(child)
    return sectPr

def move_sectpr_last(doc, sectPr):
    body = doc.element.body
    body.remove(sectPr)
    body.append(sectPr)

def set_run(run, size=None, bold=None, color=None, italic=None):
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color

def para(doc, text="", style=None, size=None, bold=None, color=None, italic=None,
         space_after=None, space_before=None):
    p = doc.add_paragraph(style=style)
    if text:
        r = p.add_run(text)
        set_run(r, size, bold, color, italic)
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if space_before is not None:
        p.paragraph_format.space_before = Pt(space_before)
    return p

def h1(doc, t): return para(doc, t, style="Heading 1")
def h2(doc, t): return para(doc, t, style="Heading 2")
def h3(doc, t): return para(doc, t, style="Heading 3")
def h4(doc, t): return para(doc, t, style="Heading 4")

def bullet(doc, text="", numId=10, level=0):
    p = doc.add_paragraph(style="Normal")
    if text:
        p.add_run(text)
    pPr = p._p.get_or_add_pPr()
    numPr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl"); ilvl.set(qn("w:val"), str(level)); numPr.append(ilvl)
    nid = OxmlElement("w:numId"); nid.set(qn("w:val"), str(numId)); numPr.append(nid)
    pPr.append(numPr)
    return p

def add_hyperlink(paragraph, text, url):
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    c = OxmlElement("w:color"); c.set(qn("w:val"), "00A1DF"); rPr.append(c)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rPr.append(u)
    new_run.append(rPr)
    t = OxmlElement("w:t"); t.text = text; new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)
    return hyperlink

def reference(doc, items, label="Reference"):
    """items: list of (text, url). One label line, then bulleted links."""
    para(doc, label + ":", style="Normal", bold=True, color=GREY, space_after=2)
    for text, url in items:
        p = bullet(doc)
        add_hyperlink(p, text, url)

def set_cell_bg(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)

def set_table_borders(table, color="BFBFBF", sz="4"):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), sz)
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        borders.append(e)
    tblPr.append(borders)

def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.autofit = True
    set_table_borders(t)
    hdr = t.rows[0].cells
    for i, htext in enumerate(headers):
        set_cell_bg(hdr[i], "00A1DF")
        p = hdr[i].paragraphs[0]
        r = p.add_run(htext)
        set_run(r, size=9.5, bold=True, color=WHITE)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            p = cells[i].paragraphs[0]
            r = p.add_run(str(val))
            set_run(r, size=9.5)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    # spacer after table
    para(doc, "", style="Normal")
    return t

def add_image(doc, path, width_in=6.4, caption=None):
    if os.path.exists(path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Inches(width_in))
        if caption:
            cp = para(doc, caption, style="Normal", size=9, italic=True, color=GREY)
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER

def page_break(doc):
    doc.add_page_break()

def toc(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    fldChar1 = OxmlElement("w:fldChar"); fldChar1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fldChar2 = OxmlElement("w:fldChar"); fldChar2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "Right-click and choose “Update Field” to build the table of contents."
    fldChar3 = OxmlElement("w:fldChar"); fldChar3.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1); run._r.append(instr); run._r.append(fldChar2)
    run._r.append(t); run._r.append(fldChar3)

def enable_update_fields(doc):
    settings = doc.settings.element
    upd = OxmlElement("w:updateFields"); upd.set(qn("w:val"), "true")
    settings.append(upd)

# ================================================================= BUILD
doc = Document(BASE)
sectPr = clear_body(doc)

# ---- Title page
para(doc, "Anypoint Platform Architecture", style="Title")
para(doc, "Accelerant", style="Subtitle")
para(doc, "", style="Normal")
p = para(doc, "", style="Normal"); p.add_run("Prepared by: ").bold = True; p.add_run("Miguel Martinez")
p = para(doc, "", style="Normal"); p.add_run("Prepared for: ").bold = True; p.add_run("Platform Admins, Architects, and Developers")
p = para(doc, "", style="Normal"); p.add_run("Last updated: ").bold = True; p.add_run("June 15, 2026")
p = para(doc, "", style="Normal"); p.add_run("Version: ").bold = True; p.add_run("0.2")
para(doc, "", style="Normal")
para(doc, "Document Control", style="Heading 3")
table(doc,
      ["Version", "Date", "Author", "Description"],
      [["0.1", "June 15, 2026", "Miguel Martinez", "Initial platform architecture baseline for Accelerant, generated from the Anypoint Platform APIs."],
       ["0.2", "June 15, 2026", "Miguel Martinez", "Removed on-premises network (all systems in Azure or AWS); Salesforce added; CloudHub 2.0 and Private Space hierarchy clarified; connected apps listed; logging, alerts, external logging, and CI/CD marked as open items; repository corrected to GitHub."]],
      widths=[0.7, 1.1, 1.6, 3.6])

page_break(doc)
para(doc, "Table of contents", style="Heading 1")
toc(doc)
page_break(doc)

# ---- Introduction
h1(doc, "Introduction")
para(doc, "This document provides a detailed view of the architecture dimensions of the "
     "Accelerant Anypoint Platform organization, covering the platform, security, data, and "
     "application perspectives that are shared across Accelerant integration projects. Accelerant "
     "uses MuleSoft Anypoint Platform as its strategic platform for integration, APIs, and agentic "
     "governance.", style="Normal")
para(doc, "This document is a living document. It describes the shared foundation of the platform "
     "and is updated over time as the organization and its projects evolve. The solution design of "
     "each individual project, including the full catalog of backend systems, is maintained in the "
     "project Confluence space and is not duplicated here.", style="Normal")

# ---- Context
h1(doc, "Context")
para(doc, "Accelerant is a data-driven risk exchange that connects specialty insurance "
     "underwriters with risk capital providers. Its platform ingests, validates, and transforms "
     "data to provide automated portfolio monitoring and real-time insights, including AI-driven "
     "risk scoring and claims assessment. Operating across many countries and product lines, "
     "Accelerant runs a portfolio of integration projects on a multi-cloud footprint that spans "
     "Microsoft Azure and Amazon Web Services.", style="Normal")
para(doc, "Accelerant selected MuleSoft Anypoint Platform as the strategic platform for "
     "integration, APIs, and agentic governance. The platform provides a single place to design, "
     "build, deploy, secure, and govern reusable interfaces across projects, and to apply "
     "consistent governance to both APIs and the AI agents that consume them. Project teams "
     "deliver on a common, governed foundation rather than building point-to-point integrations "
     "in isolation.", style="Normal")

# ---- Approach and Methodology
h1(doc, "Approach and Methodology")
para(doc, "The approach follows established MuleSoft guidelines and best practices. API-Led "
     "connectivity is the primary pattern, with an emphasis on reusable interfaces that can be "
     "discovered and consumed across projects. Two additional patterns are applied where they fit "
     "the use case:", style="Normal")
bullet(doc, "Event-Driven design for applications that react to events and require asynchronous, "
       "decoupled processing.")
bullet(doc, "Scheduled ETL for orchestrated processes that move data between multiple source and "
       "target systems on a schedule.")
para(doc, "Domain-Driven Design informs the boundaries of APIs and domains. The software "
     "development life cycle is based on agile methodologies and tooling.", style="Normal")
reference(doc, [("API-led connectivity: The next step in the evolution of SOA", L["apiled"]),
                ("What is Domain-Driven Design?", L["ddd"])], label="References")

# ---- Scope and Documentation Model
h1(doc, "Scope and Documentation Model")
para(doc, "This document describes the shared Anypoint Platform foundation. To keep it accurate and "
     "maintainable, the following information is maintained in dedicated locations and is referenced, "
     "not duplicated, here:", style="Normal")
bullet(doc, "The list of active projects and the solution design for each project are maintained in "
       "the customer Confluence site, with one space per project.")
bullet(doc, "The full catalog of backend systems and the per-project routing and connectivity "
       "updates are maintained in the project Confluence space.")
bullet(doc, "The CI/CD pipeline design is documented in a separate document.")
bullet(doc, "The branching strategy is documented in a separate document (branching-strategy-v1.0).")
para(doc, "When a project introduces a new system or a new network route, the change is recorded "
     "in the project Confluence space and, when it affects the shared platform, reflected in this "
     "document.", style="Normal")

# ---- Architecture Dimensions
h1(doc, "Architecture Dimensions")
para(doc, "The following sections cover the architecture of the platform across multiple "
     "dimensions: business, platform, security, data, and application.", style="Normal")

# Business Architecture
h2(doc, "Business Architecture")
para(doc, "The goal of the platform is to provide Accelerant with a governed, reusable integration "
     "foundation that supports many concurrent projects across a multi-cloud estate. Reusable "
     "system and process APIs reduce duplicated effort between projects, while API and agentic "
     "governance keep interfaces consistent, discoverable, and compliant as the portfolio grows.",
     style="Normal")
h3(doc, "Context Diagram")
para(doc, "The following diagram shows a high-level view of the systems and actors involved in the "
     "scope of the platform. Per-project detail is maintained in Confluence.", style="Normal")
add_image(doc, os.path.join(DIAG, "context.png"), 6.4)
h3(doc, "Catalog of Main Systems Involved")
para(doc, "The platform integrates systems hosted in Microsoft Azure and Amazon Web Services, "
     "together with SaaS applications such as Salesforce. The categories below summarize the main "
     "system groups. The most up-to-date catalog of all integrated systems, for every project, is "
     "maintained in the project Confluence space; the table below is a summary, not the complete "
     "list.", style="Normal")
table(doc, ["System group", "Description"],
      [["Microsoft Azure", "SQL Server (Lloyds project), Azure SQL Database, Azure Blob Storage, and corporate systems under the accelins.com domain, reached over Anypoint VPN."],
       ["Amazon Web Services", "RedPanda OSS (Velocity project), reached over an AWS PrivateLink connection."],
       ["SaaS applications", "Salesforce and other cloud applications integrated per project."]],
      widths=[1.9, 4.6])
para(doc, "The complete, current list of systems for each project is maintained in the project "
     "Confluence space.", style="Normal")

# Platform Architecture
h2(doc, "Platform Architecture")
para(doc, "This section drills down on the MuleSoft Anypoint Platform box shown in the context "
     "diagram. The organization runs on the European control plane and deploys applications to "
     "CloudHub 2.0 in the EU West (Ireland) region.", style="Normal")

h3(doc, "Subscription Information")
para(doc, "Accelerant holds an Integration Unlimited subscription. Capacity is usage-based, so "
     "vCores are not pre-allocated to environments. The main platform entitlements are summarized "
     "below, as reported by the Anypoint Platform APIs.", style="Normal")
table(doc, ["Entitlement", "Value"],
      [["Subscription", "Integration Unlimited (usage-based)"],
       ["Control plane region", "Europe (eu1.anypoint.mulesoft.com)"],
       ["Runtime region", "EU West, Ireland (eu-west-1)"],
       ["Private Spaces", "2 in use of 5 entitled"],
       ["Network connections", "Up to 10 entitled (VPN and Transit Gateway)"],
       ["Static IPs", "Up to 10 entitled"],
       ["High Availability", "Enabled"],
       ["API Governance", "Enabled"],
       ["Anypoint MQ", "Enabled"]],
      widths=[2.6, 3.9])
reference(doc, [("Anypoint Platform Subscription Plans", L["subs"])])

h3(doc, "Deployment Model")
para(doc, "The deployment model uses CloudHub 2.0. The management plane (control plane) is hosted "
     "by MuleSoft in the EU region. Applications run on CloudHub 2.0 in the runtime plane. Within "
     "CloudHub 2.0, Private Spaces are the network-isolation components that hold the deployments "
     "and their private connectivity. The following diagram shows the deployment model selected for "
     "Accelerant.", style="Normal")
add_image(doc, os.path.join(DIAG, "deployment.png"), 6.4)
reference(doc, [("About CloudHub 2.0 Architecture", L["ch2arch"]),
                ("Deploy Applications to CloudHub 2.0", L["ch2deploy"])])

h3(doc, "Components")
h4(doc, "Environments")
para(doc, "Five environments are configured. Four are sandbox environments and one is the "
     "production environment.", style="Normal")
table(doc, ["Environment", "Type", "Purpose"],
      [["dev", "Sandbox", "Initial development and integration."],
       ["test", "Sandbox", "Functional and integration testing."],
       ["uat", "Sandbox", "User acceptance testing."],
       ["pre-prod", "Sandbox", "Final validation against a production-like configuration."],
       ["prod", "Production", "Live workloads, requiring high stability and security."]],
      widths=[1.4, 1.3, 3.8])

h4(doc, "Private Spaces")
para(doc, "Private Spaces are the network-isolation components within CloudHub 2.0. Two Private "
     "Spaces are configured in the EU West (Ireland) region. The non-production environments run in "
     "the pre-production Private Space, and the production environment runs in its own Private "
     "Space, isolating production network and runtime from non-production.", style="Normal")
table(doc, ["Private Space", "Region", "CIDR", "Environments", "Status"],
      [["accelerant-pre-prod-ps", "eu-west-1", "10.250.0.0/20", "dev, test, uat, pre-prod", "Active"],
       ["accelerant-prod-ps", "eu-west-1", "10.250.16.0/20", "prod", "Active"]],
      widths=[1.9, 1.1, 1.2, 1.5, 0.8])
reference(doc, [("Private Spaces", L["ps"]),
                ("Creating and Configuring Private Spaces", L["psconf"])])

h4(doc, "DNS")
para(doc, "Each Private Space resolves Accelerant internal domains through the internal DNS server "
     "at 10.101.0.4. The following private domains are resolved from the Private Spaces so that Mule "
     "applications can reach backend systems by name:", style="Normal")
bullet(doc, "accelins.com (Accelerant corporate domain in Azure)")
bullet(doc, "database.windows.net (Azure SQL)")
bullet(doc, "blob.core.windows.net (Azure Blob Storage)")
para(doc, "RedPanda for the Velocity project is reached over the AWS PrivateLink connection rather "
     "than through Private Space DNS. Its name resolution is configured on the AWS PrivateLink "
     "connection end and is described under Private Network Connections.", style="Normal")
reference(doc, [("Creating and Configuring Private Spaces", L["psconf"])])

h4(doc, "Private Network Connections")
para(doc, "Private connectivity from the Private Spaces to Accelerant networks is provided by "
     "Anypoint VPN connections and, for one project, by a private connection to AWS. The following "
     "diagram shows the private connectivity of the platform.", style="Normal")
add_image(doc, os.path.join(DIAG, "network.png"), 6.4)
para(doc, "Azure connectivity:", style="Normal", bold=True)
bullet(doc, "Each Private Space has an Anypoint VPN connection to the Accelerant Azure network "
       "(acc-azure-pre-prod-vpn and acc-azure-prod-vpn).")
bullet(doc, "Each VPN uses two redundant tunnels for high availability, with dynamic routing over "
       "BGP (local ASN 64512, remote ASN 65515).")
bullet(doc, "The Azure VPN was established initially to reach the SQL Servers for the Lloyds "
       "project, and it now also serves Azure SQL Database, Azure Blob Storage, and corporate "
       "systems under accelins.com.")
para(doc, "AWS connectivity:", style="Normal", bold=True)
bullet(doc, "The Velocity project reaches RedPanda OSS in AWS over an AWS PrivateLink connection "
       "from the pre-production Private Space. The RedPanda name resolution is configured on the "
       "AWS PrivateLink connection end.")
bullet(doc, "This is a temporary solution that will remain in place until RedPanda Cloud is fully "
       "available for the Velocity project.")
para(doc, "Route and system updates per project are recorded in the project Confluence space. VPN "
     "pre-shared keys and tunnel parameters are managed in Anypoint Platform and are not reproduced "
     "in this document.", style="Normal")
table(doc, ["Connection", "Private Space", "Type", "Routing", "Purpose"],
      [["acc-azure-pre-prod-vpn", "accelerant-pre-prod-ps", "Anypoint VPN (dual tunnel)", "BGP", "Azure systems for non-production environments"],
       ["acc-azure-prod-vpn", "accelerant-prod-ps", "Anypoint VPN (dual tunnel)", "BGP", "Azure systems for production"],
       ["RedPanda PrivateLink", "accelerant-pre-prod-ps", "AWS PrivateLink (temporary)", "Static", "RedPanda OSS for the Velocity project"]],
      widths=[1.7, 1.6, 1.6, 0.7, 0.9])
reference(doc, [("Anypoint Virtual Private Network", L["vpnabout"]),
                ("Creating VPN Connections", L["vpncreate"]),
                ("Creating Transit Gateway Attachments", L["tgw"]),
                ("CloudHub 2.0 Networking Architecture", L["ch2net"])])

h3(doc, "High Availability")
para(doc, "High availability is provided out of the box by CloudHub 2.0 by running more than one "
     "replica of each deployment. Replicas are distributed by the platform within the region.", style="Normal")
reference(doc, [("About CloudHub 2.0 Architecture", L["ch2arch"])])

h3(doc, "Disaster Recovery")
para(doc, "Disaster recovery based on a multi-region CloudHub 2.0 deployment is not in scope for "
     "the current platform baseline.", style="Normal")

h3(doc, "Gap Analysis")
para(doc, "A production-only Private Space and dual-tunnel VPN resilience are already in place. The "
     "open items at the platform level are:", style="Normal")
bullet(doc, "Define the multi-region disaster recovery strategy.")
bullet(doc, "Migrate the Velocity project from the temporary AWS PrivateLink connection to RedPanda Cloud.")

# Security Architecture
h2(doc, "Security Architecture")
para(doc, "This section drills down on the security mechanisms of the platform, organized by the "
     "management plane, the runtime plane, and the application level.", style="Normal")
bullet(doc, "Management plane level")
bullet(doc, "Runtime plane level")
bullet(doc, "Application level")

h3(doc, "Management Plane Security")
h4(doc, "Business Groups")
para(doc, "Accelerant operates as a single root organization. Projects are separated by "
     "environment rather than by business group, which keeps shared assets discoverable across the "
     "portfolio while isolating runtime and configuration per environment.", style="Normal")
reference(doc, [("Business Groups", L["bg"])])
h4(doc, "External Identity")
para(doc, "Single sign-on is configured with an external identity provider. The organization is "
     "federated to Microsoft Entra ID (Azure) over SAML 2.0, so platform access follows Accelerant "
     "corporate identity and access policies.", style="Normal")
reference(doc, [("About Identity Management", L["extid"])])
h4(doc, "Teams and Permissions")
para(doc, "Access is managed with Teams, which map platform permissions to groups of users and to "
     "the corresponding Entra ID groups. The detailed permission assignments are documented in "
     "Anypoint_Permissions_Matrix.xlsx, which has already been shared with the team.", style="Normal")
reference(doc, [("Teams", L["teams"])])
h4(doc, "Client Management")
para(doc, "No external client management system is used. API client identities are managed with "
     "the out-of-the-box Client ID enforcement policy in API Manager.", style="Normal")
h4(doc, "Connected Apps")
para(doc, "Connected apps are used for programmatic and automated access to the platform, scoped to "
     "the permissions each use case requires. The connected apps currently configured in the "
     "organization are:", style="Normal")
table(doc, ["Connected app", "Grant type", "Purpose"],
      [["platform-administration-connected-app", "Client credentials", "Platform administration and automation."],
       ["platform-admin-authorization-code", "Authorization code", "Interactive platform administration on behalf of a user."],
       ["read_only_platform_access", "Client credentials", "Read-only platform queries (including the generation of this document)."],
       ["exchange-connected-app", "Client credentials", "Automated access to Anypoint Exchange assets."],
       ["Developer_Maven_Exchange_Access", "Client credentials", "Maven access to Exchange for developer builds."],
       ["accelerant-qa-team-logs", "Client credentials", "QA team access to application logs."]],
      widths=[2.7, 1.5, 2.3])
para(doc, "Connected apps are also used by the CI/CD pipelines, scoped to the permissions each "
     "pipeline requires.", style="Normal")
reference(doc, [("Connected Apps", L["capps"])])
h4(doc, "Exchange Portals")
para(doc, "The private Exchange portal is used as the internal catalog of reusable assets, "
     "accessible to users with the appropriate permissions in the Accelerant organization. A public "
     "portal is not used in the current scope.", style="Normal")
reference(doc, [("Anypoint Exchange", L["exchange"]),
                ("Exchange Portals", L["portals"])])

h3(doc, "Runtime Plane Security")
h4(doc, "Private Space Firewall")
para(doc, "Inbound and outbound access to applications is controlled by Private Space firewall "
     "rules. Each Private Space exposes a dedicated set of inbound and outbound static IP addresses, "
     "which are used to allow-list traffic on the systems Accelerant integrates with.", style="Normal")
reference(doc, [("Private Space Firewall Rules", L["psfw"])])

h3(doc, "Application Security")
h4(doc, "API Access")
para(doc, "Access to APIs is always over HTTPS. Authentication and authorization for API access are "
     "managed by API Manager, using Client ID enforcement.", style="Normal")
h4(doc, "API Policies")
para(doc, "The baseline policy applied to managed APIs is Client ID enforcement. Additional "
     "policies are applied per API as required and are recorded in the project Confluence space.",
     style="Normal")
bullet(doc, "Client ID enforcement")
reference(doc, [("Policies Included with Anypoint Platform", L["policies"])])
h4(doc, "Mule Application Properties")
para(doc, "Sensitive passwords and data in property files are encrypted using the Mule secure "
     "properties placeholder. The encryption key is added manually in the CloudHub 2.0 application "
     "settings for each application and environment, so the key is never stored in source control.",
     style="Normal")
para(doc, "As the platform evolves, secret storage will move to a managed secret store, selected "
     "by the cloud of the system being connected to: Azure Key Vault for systems in Azure and AWS "
     "Secrets Manager for systems in AWS.", style="Normal")
reference(doc, [("Secure Configuration Properties", L["secureprops"])])
h4(doc, "Backend System Users")
para(doc, "Each application uses a dedicated integration user per backend system and per "
     "environment, so that access can be granted, audited, and revoked independently. The specific "
     "accounts are recorded in the project Confluence space.", style="Normal")

h3(doc, "Gap Analysis")
para(doc, "Single sign-on with Entra ID, Client ID enforcement, and encrypted application "
     "properties are in place. The open items at the security level are:", style="Normal")
bullet(doc, "Configure connectivity with an identity provider for OAuth 2.0 / OpenID Connect (OIDC), "
       "to support token-based authorization for APIs and their consumers, including AI agents.")
bullet(doc, "Adopt Azure Key Vault and AWS Secrets Manager for managed secret storage, selected by "
       "the cloud of the system being connected to.")
bullet(doc, "Formalize the Private Space firewall rules per system.")

# Data Architecture
h2(doc, "Data Architecture")
para(doc, "The data architecture is documented per project in the project Confluence space. Each "
     "project identifies its own data domains and canonical models there.", style="Normal")
h3(doc, "Domains Identified")
para(doc, "Data domains are defined per project and aligned to Accelerant business objects. System "
     "APIs expose underlying systems in a domain-based canonical form, so that consumers depend on "
     "stable domain models rather than on the structure of any single backend system.", style="Normal")
h3(doc, "Recommended Approach")
para(doc, "Each project is recommended to apply Domain-Driven Design and to invest the time to model "
     "its data based on DDD. Modeling domains explicitly, rather than mapping system structures "
     "directly, is what makes APIs and canonical models reusable across projects as the portfolio "
     "grows.", style="Normal")
reference(doc, [("What is Domain-Driven Design?", L["ddd"])])
h3(doc, "Gap Analysis")
para(doc, "A shared, organization-wide canonical model is an opportunity for consolidation as the "
     "number of projects grows. It is tracked per project today.", style="Normal")

# Application Architecture
h2(doc, "Application Architecture")
para(doc, "This section drills down on the application components and their interactions.", style="Normal")
h3(doc, "Integration Patterns")
para(doc, "The following integration patterns are applied across projects:", style="Normal")
table(doc, ["Pattern", "Description"],
      [["API-Led connectivity", "The primary pattern. Reusable system, process, and experience APIs that can be discovered and consumed across projects."],
       ["Event-Driven design", "Applications that react to events and process messages asynchronously, used where decoupling and responsiveness are required."],
       ["Scheduled ETL", "Orchestrated processes that move data between multiple source and target systems on a schedule."]],
      widths=[1.8, 4.7])
h3(doc, "Layers")
para(doc, "API-Led connectivity organizes APIs into three layers:", style="Normal")
para(doc, "System Layer", style="Normal", bold=True)
para(doc, "System APIs provide access to the data of underlying core systems and expose that data "
     "in a domain-based canonical form, insulating consumers from the details of each system.", style="Normal")
para(doc, "Process Layer", style="Normal", bold=True)
para(doc, "Process APIs encapsulate business processes that shape and combine data across systems, "
     "independent of the source systems and of the channels that consume them.", style="Normal")
para(doc, "Experience Layer", style="Normal", bold=True)
para(doc, "Experience APIs present data to specific consumers and channels in the form each one "
     "requires, reusing the process and system layers underneath.", style="Normal")
reference(doc, [("API-led connectivity: The next step in the evolution of SOA", L["apiled"])])
h3(doc, "Components View")
para(doc, "The component view of each project, including the Mule applications and their "
     "interactions, is provided in the project solution design in the Confluence space.", style="Normal")
h3(doc, "API Taxonomy")
para(doc, "APIs follow REST design patterns. The API taxonomy for each project is provided in the "
     "project solution design in the Confluence space.", style="Normal")
h3(doc, "Development Best Practices")
para(doc, "Mule development best practices are provided in the project solution design in the "
     "Confluence space.", style="Normal")
h3(doc, "Agentic Governance")
para(doc, "Accelerant uses Anypoint Platform to govern not only APIs but also the AI agents that "
     "consume them. API Governance applies consistent rulesets to API specifications across "
     "projects, so that the interfaces exposed to applications and to AI agents are validated "
     "against defined standards. This keeps the platform consistent and compliant as agentic "
     "consumers are added.", style="Normal")
reference(doc, [("API Governance", L["governance"])])
h3(doc, "Gap Analysis")
para(doc, "Reusable system and process APIs are in place per project. The open items at the "
     "application level are:", style="Normal")
bullet(doc, "Configure the CI/CD strategy (the design is in a separate document; the implementation "
       "across pipelines and environments is pending).")
bullet(doc, "Consolidate shared assets and API Governance rulesets across projects as the portfolio grows.")

# ---- Common Mechanisms
h1(doc, "Common Mechanisms")
h2(doc, "Logging")
para(doc, "Open item. A standard logging framework is not yet in place. The JSON Logger component "
     "is the recommended approach, because it produces structured logs that are straightforward to "
     "search and to forward to external systems, and its adoption is pending.", style="Normal")
reference(doc, [("JSON Logger", L["jsonlogger"])])
h2(doc, "Alerts and Notifications")
para(doc, "Gap. No alerts or notifications are configured today. The recommended baseline is alerts "
     "in Runtime Manager (CPU, memory, and unresponsive replicas) and in API Manager (policy "
     "violations and traffic thresholds), with the thresholds and distribution lists defined per "
     "environment.", style="Normal")
reference(doc, [("Configure Alerts", L["alerts"])])
h2(doc, "Monitoring")
para(doc, "Monitoring uses the out-of-the-box Anypoint Monitoring and Visualizer capabilities for "
     "application and platform metrics.", style="Normal")
reference(doc, [("Anypoint Monitoring", L["monitoring"])])
h2(doc, "Send Anypoint Platform Data to External Systems")
para(doc, "Gap. Forwarding of platform logs and metrics to an external system is not yet "
     "configured. The plan is to integrate with Datadog so that logs and metrics from the platform "
     "are available alongside the rest of Accelerant observability.", style="Normal")

# ---- Common Services
h1(doc, "Common Services")
h2(doc, "Examples and Templates")
para(doc, "This is work in progress, in preparation for adopting AI-assisted development. Standard "
     "application skeletons give new Mule applications a consistent starting point and a clean base "
     "for AI-assisted generation, and cover the platform best practices, including:", style="Normal")
for item in ["Naming conventions", "Maven dependencies kept up to date",
             "Properties per environment", "Encrypted users and passwords",
             "DataWeave scripts externalized", "APIKit with a default error-handling flow",
             "Mule Maven plugin configured for CloudHub 2.0 deployment"]:
    bullet(doc, item)
h2(doc, "API Fragments")
para(doc, "A shared library provides reusable API fragments, including common security schemes and "
     "standard error-code definitions for HTTP 4xx and 5xx responses, published in Exchange for "
     "reuse across projects.", style="Normal")
h2(doc, "Health Check Mechanism")
para(doc, "Each application exposes a /health-check endpoint for use by external monitoring "
     "systems. The endpoint returns the status of the application and of its key dependencies.", style="Normal")

# ---- SDLC
h1(doc, "SDLC")
para(doc, "This section describes the software development life cycle of a Mule application at the "
     "platform level. The detailed CI/CD design and the branching strategy are maintained in "
     "separate documents.", style="Normal")
h2(doc, "Source Control and Versioning Strategy")
bullet(doc, "Repository: Git, hosted in GitHub.")
bullet(doc, "Repository strategy: one repository per Mule application.")
bullet(doc, "Branching strategy: documented in a separate document (branching-strategy-v1.0).")
h2(doc, "Deployment and Sizing Strategy")
para(doc, "Under the CloudHub 2.0 deployment model, each application runs in its own isolated "
     "replicas and is sized independently. Sizing is set per application based on its workload.", style="Normal")
h3(doc, "Deployment Naming Conventions")
para(doc, "Applications are named with a consistent convention that includes the organization, the "
     "environment, and the API or application name, so that deployments are easy to identify across "
     "environments.", style="Normal")
h2(doc, "CI/CD")
para(doc, "The CI/CD pipeline design, including build, test, packaging, and deployment to CloudHub "
     "2.0, is documented in a separate document. Pipelines authenticate to the platform using "
     "connected apps scoped to the permissions each pipeline requires. The configuration of the "
     "CI/CD strategy is an open item (see the Application Gap Analysis).", style="Normal")

# ---- About MuleSoft
para(doc, "", style="Normal")
para(doc, "About MuleSoft", style="Heading 3")
para(doc, "MuleSoft, a Salesforce company", style="Normal", bold=True)
para(doc, "MuleSoft’s mission is to help organizations change and innovate faster by making it "
     "easy to connect the world’s applications, data, and devices. With its API-led approach to "
     "connectivity, MuleSoft’s market-leading Anypoint Platform empowers over 1,600 organizations "
     "in approximately 60 countries to build application networks. For more information, visit "
     "mulesoft.com.", style="Normal", size=9, color=GREY)
para(doc, "MuleSoft is a registered trademark of MuleSoft, LLC, a Salesforce company. All other "
     "marks are those of respective owners.", style="Normal", size=8, color=GREY, italic=True)

def strip_orphan_hyperlinks(doc):
    """Remove external hyperlink relationships left over from the cloned base
    document that are no longer referenced by any w:hyperlink in the body."""
    HL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
    body_xml = doc.element.body
    used = set()
    for hl in body_xml.iter(qn("w:hyperlink")):
        rid = hl.get(qn("r:id"))
        if rid:
            used.add(rid)
    part = doc.part
    removed = 0
    for rid in list(part.rels):
        rel = part.rels[rid]
        if rel.reltype == HL and rid not in used:
            del part.rels[rid]
            removed += 1
    return removed

move_sectpr_last(doc, sectPr)
enable_update_fields(doc)
n = strip_orphan_hyperlinks(doc)
print("stripped orphan hyperlink rels:", n)
doc.save(OUT)
print("SAVED:", OUT)
print("paragraphs:", len(doc.paragraphs), "tables:", len(doc.tables))
