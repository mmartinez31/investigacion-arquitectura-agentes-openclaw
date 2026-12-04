#!/usr/bin/env python3
"""Pull the configuration of a MuleSoft Anypoint org for the Platform Architecture Document.

Usage: python3 pull_anypoint_data.py <client_id> <client_secret> [outdir]
Resolves the control plane (US then EU), then writes JSON + prints a summary.
NOTE: connection objects contain VPN pre-shared keys (psk). NEVER put those in the document.
"""
import sys, json, os, urllib.request

PLANES = ["https://anypoint.mulesoft.com", "https://eu1.anypoint.mulesoft.com"]

def post(url, data):
    req = urllib.request.Request(url, data=json.dumps(data).encode(),
                                headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))

def get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    return json.load(urllib.request.urlopen(req, timeout=30))

def auth(plane, cid, secret):
    try:
        r = post(plane + "/accounts/api/v2/oauth2/token",
                 {"grant_type": "client_credentials", "client_id": cid, "client_secret": secret})
        return r.get("access_token")
    except Exception:
        return None

def main():
    cid, secret = sys.argv[1], sys.argv[2]
    outdir = sys.argv[3] if len(sys.argv) > 3 else "."
    os.makedirs(outdir, exist_ok=True)
    plane = token = None
    for p in PLANES:
        t = auth(p, cid, secret)
        if t:
            plane, token = p, t
            break
    if not token:
        print("AUTH FAILED on both control planes"); sys.exit(1)
    print("control plane:", plane)
    me = get(plane + "/accounts/api/me", token)
    org = me["user"]["organization"]
    oid = org["id"]
    print("org:", org["name"], oid, "| domain:", org.get("domain"))
    print("subscription:", org.get("subscription"))
    full = get(plane + "/accounts/api/organizations/" + oid, token)
    json.dump(full, open(os.path.join(outdir, "org.json"), "w"), indent=1)
    print("entitlements keys:", list(full.get("entitlements", {}).keys()))
    envs = get(plane + "/accounts/api/organizations/%s/environments" % oid, token)
    json.dump(envs, open(os.path.join(outdir, "environments.json"), "w"), indent=1)
    for e in envs.get("data", []):
        print("  env:", e.get("name"), e.get("type"), "prod=" + str(e.get("isProduction")), e.get("id"))
    try:
        ca = get(plane + "/accounts/api/organizations/%s/connectedApplications" % oid, token)
        for a in ca.get("data", []):
            print("  connected app:", a.get("client_name"), "| grant:", ",".join(a.get("grant_types", [])))
    except Exception as ex:
        print("connected apps pull failed:", ex)
    try:
        ps = get(plane + "/runtimefabric/api/organizations/%s/privatespaces" % oid, token)
        items = ps.get("content", ps if isinstance(ps, list) else [])
        json.dump(ps, open(os.path.join(outdir, "privatespaces.json"), "w"), indent=1)
        for s in items:
            det = get(plane + "/runtimefabric/api/organizations/%s/privatespaces/%s" % (oid, s["id"]), token)
            net = det.get("network", {})
            print("  PS:", s.get("name"), "|", net.get("region"), "| CIDR:", net.get("cidrBlock"),
                  "| specialDomains:", (net.get("internalDns") or {}).get("specialDomains"))
            conns = get(plane + "/runtimefabric/api/organizations/%s/privatespaces/%s/connections" % (oid, s["id"]), token)
            json.dump(conns, open(os.path.join(outdir, "conn_%s.json" % s["name"]), "w"), indent=1)
            for c in (conns if isinstance(conns, list) else conns.get("content", [])):
                print("     connection:", c.get("name"), "(do NOT print/store the psk in the doc)")
    except Exception as ex:
        print("private spaces pull failed:", ex)
    print("saved JSON to", outdir)

if __name__ == "__main__":
    main()
