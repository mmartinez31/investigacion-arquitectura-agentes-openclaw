#!/usr/bin/env python3
"""Single shared layout for the Accelerant architecture diagrams.

Both miro_build.py (renders to native Miro shapes/connectors) and miro_preview.py
(renders an identical PNG for visual QA) import DIAGRAMS from here, so the preview
I inspect is the same geometry the Miro board gets.

Coordinates are top-left based (like the PIL preview). Miro children parented to a
frame use the same numbers as frame-relative coordinates.
"""
BLUE   = "#00A1DF"; BLUE_L = "#E0F4FC"
DARK   = "#414042"; GREY   = "#666666"; WHITE = "#FFFFFF"
AZURE  = "#0078D4"; AZURE_L= "#E0F0FC"; AZURE_T = "#0A5DA8"
AWS    = "#FF9900"; AWS_L  = "#FFF3E0"; AWS_T   = "#B46E00"

def box(x, y, w, h, lines, fill=WHITE, border=BLUE, tcolor=DARK, fs=14,
        bold_title=True, align="center"):
    return dict(x=x, y=y, w=w, h=h, lines=lines, fill=fill, border=border,
                tcolor=tcolor, fs=fs, bold_title=bold_title, align=align)

# capability chips for the context diagram
_chips = ["API-Led Connectivity", "Event-Driven", "Scheduled ETL",
          "API Management", "API Governance", "Agentic Governance"]
_chip_boxes = {}
for i, c in enumerate(_chips):
    col, row = i % 3, i // 3
    _chip_boxes["chip%d" % i] = box(490 + col * 245, 470 + row * 70, 225, 55, [c],
                                    fill=WHITE, border=BLUE, tcolor="#007AAA", fs=13)

CONTEXT = {
    "key": "context", "w": 1700, "h": 1120, "title": "Figure 1. Context Diagram",
    "boxes": {
        "consumers": box(120, 80, 460, 120,
                         ["API Consumers & Channels", "Internal applications, partners and",
                          "project front-ends (per project)"], fill=WHITE, border=GREY),
        "saas": box(1120, 80, 460, 120,
                    ["SaaS & External Systems", "Salesforce and other cloud",
                     "applications integrated per project"], fill=WHITE, border=GREY),
        "platform": box(470, 320, 760, 130,
                        ["MuleSoft Anypoint Platform",
                         "CloudHub 2.0  |  Control Plane: EU (eu1)  |  Runtime: EU (eu-west-1)"],
                        fill=BLUE_L, border=BLUE, fs=16),
        **_chip_boxes,
        "azure": box(300, 720, 460, 280,
                     ["Microsoft Azure", "SQL Server (Lloyds project)", "Azure SQL Database",
                      "Azure Blob Storage", "Corporate systems (accelins.com)",
                      "Reached over Anypoint VPN"], fill=AZURE_L, border=AZURE, tcolor=AZURE_T, fs=13),
        "aws": box(940, 720, 460, 280,
                   ["Amazon Web Services", "RedPanda OSS (Velocity project)",
                    "Reached over AWS PrivateLink", "(temporary, until RedPanda",
                    "Cloud is available)"], fill=AWS_L, border=AWS, tcolor=AWS_T, fs=13),
        "note": box(300, 1030, 1100, 60,
                    ["The most up-to-date catalog of all integrated systems is maintained in the project Confluence space. This document covers the shared platform only."],
                    fill=WHITE, border=WHITE, tcolor=GREY, fs=12, bold_title=False),
    },
    "arrows": [("consumers", "platform", BLUE, 3, False),
               ("saas", "platform", BLUE, 3, False),
               ("platform", "azure", GREY, 3, False),
               ("platform", "aws", GREY, 3, False)],
    "labels": [],
}

DEPLOYMENT = {
    "key": "deployment", "w": 1700, "h": 1120,
    "title": "Figure 2. CloudHub 2.0 Deployment Model",
    "boxes": {
        "mgmt": box(120, 80, 1460, 120,
                    ["Management Plane (Control Plane)",
                     "MuleSoft-hosted SaaS, EU region (eu1.anypoint.mulesoft.com)",
                     "Runtime Manager, API Manager, Exchange, Design Center, API Governance, Monitoring"],
                    fill=BLUE_L, border=BLUE),
        "runtime": box(120, 260, 1460, 760,
                       ["Runtime Plane: CloudHub 2.0",
                        "Private Spaces are network-isolation components within CloudHub 2.0"],
                       fill=WHITE, border=GREY, align="tl", fs=16),
        "pre": box(180, 360, 640, 250,
                   ["accelerant-pre-prod-ps", "Region: EU West (Ireland) eu-west-1",
                    "CIDR: 10.250.0.0/20", "Environments: dev, test, uat, pre-prod",
                    "Internal DNS: 10.101.0.4"], fill=BLUE_L, border=BLUE, fs=13),
        "prod": box(880, 360, 640, 250,
                    ["accelerant-prod-ps", "Region: EU West (Ireland) eu-west-1",
                     "CIDR: 10.250.16.0/20", "Environment: prod",
                     "Internal DNS: 10.101.0.4"], fill=BLUE_L, border=BLUE, fs=13),
        "azconn": box(180, 720, 640, 250,
                      ["Private connectivity (Azure)",
                       "acc-azure-pre-prod-vpn / acc-azure-prod-vpn",
                       "Anypoint VPN, dual tunnel (HA), BGP",
                       "To Azure SQL Server / Lloyds and systems under accelins.com"],
                      fill=AZURE_L, border=AZURE, tcolor=AZURE_T, fs=13),
        "awsconn": box(880, 720, 640, 250,
                       ["Private connectivity (AWS)", "AWS PrivateLink to RedPanda OSS",
                        "(pre-prod space, Velocity project)",
                        "Temporary until RedPanda Cloud is available"],
                       fill=AWS_L, border=AWS, tcolor=AWS_T, fs=13),
    },
    "arrows": [("mgmt", "runtime", BLUE, 3, False),
               ("pre", "azconn", AZURE, 3, False),
               ("prod", "awsconn", AWS, 3, False)],
    "labels": [dict(cx=968, cy=230, text="manage / deploy", color=GREY, w=150, fs=13)],
}

NETWORK = {
    "key": "network", "w": 1820, "h": 1020, "title": "Figure 3. Network Connectivity",
    "boxes": {
        "azure": box(80, 150, 440, 250,
                     ["Microsoft Azure", "SQL Server (Lloyds)",
                      "Azure SQL: database.windows.net", "Blob: blob.core.windows.net",
                      "Corporate: accelins.com"], fill=AZURE_L, border=AZURE, tcolor=AZURE_T, fs=13),
        "aws": box(80, 560, 440, 220,
                   ["Amazon Web Services", "RedPanda OSS", "redpanda.velocity.dev",
                    "Velocity project (pre-prod space)"], fill=AWS_L, border=AWS, tcolor=AWS_T, fs=13),
        "ps": box(740, 320, 480, 300,
                  ["Anypoint Private Spaces", "accelerant-pre-prod-ps  10.250.0.0/20",
                   "accelerant-prod-ps  10.250.16.0/20", "Region: eu-west-1",
                   "Internal DNS: 10.101.0.4"], fill=BLUE_L, border=BLUE, fs=14),
        "cons": box(1360, 320, 420, 300,
                    ["Consumers", "HTTPS only, via CloudHub 2.0 shared ingress",
                     "Authentication & authorization by API Manager",
                     "(Client ID enforcement)"], fill=WHITE, border=GREY, fs=13),
        "note": box(80, 900, 1660, 70,
                    ["Route and system updates per project are recorded in the project Confluence space. VPN pre-shared keys and tunnel parameters are managed in Anypoint and are not reproduced here."],
                    fill=WHITE, border=WHITE, tcolor=GREY, fs=12, bold_title=False),
    },
    "arrows": [("azure", "ps", AZURE, 4, False),
               ("aws", "ps", AWS, 4, True),
               ("ps", "cons", GREY, 4, False)],
    "labels": [dict(cx=620, cy=345, text="Anypoint VPN (dual tunnel, BGP)", color=AZURE_T, w=300, fs=13),
               dict(cx=620, cy=620, text="AWS PrivateLink (temporary)", color=AWS_T, w=270, fs=13),
               dict(cx=1290, cy=455, text="HTTPS", color=GREY, w=110, fs=13)],
}

DIAGRAMS = [CONTEXT, DEPLOYMENT, NETWORK]
