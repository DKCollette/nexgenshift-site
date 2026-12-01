"""Generate config/pricing-public.json allowlist from config/pricing.json (v4).
Public-safe: Starter legs + Growth/Premium capability names only. FAILS CLOSED
on any numeric Growth/Premium price or secret-looking token.
Usage: python3 config/generate-public.py
"""
import json, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "pricing.json"
DST = ROOT / "pricing-public.json"
BANNED = ["sk_live", "sk_test", "whsec_", "price_1", "prod_", "xoxb-", "AKIA"]

def money(c):
    return "$%s" % format(c // 100, ",d")

def main():
    d = json.loads(SRC.read_text())
    assert d.get("version", 0) >= 4, "expected v4 catalog, got %r" % d.get("version")
    out = {
        "version": "1-public",
        "generated": d.get("lastUpdated"),
        "catalogVersion": d.get("version"),
        "promotions": d.get("promotions"),
        "services": [],
    }
    for s in d["services"]:
        for tier in ("growth", "premium"):
            t = s[tier]
            if t.get("price") is not None:
                sys.exit("FAIL-CLOSED: numeric %s price in %s — refusing to publish" % (tier, s["id"]))
        st = s["starter"]
        out["services"].append({
            "id": s["id"], "name": s["name"], "icon": "",
            "starter": {
                "oneTimeDisplay": st.get("oneTimeDisplay"),
                "monthly_cents": st.get("monthly_cents"),
                "annual_upfront_cents": st.get("annual_upfront_cents"),
                "annual_list_cents": st.get("annual_list_cents"),
                "includes": st.get("includes"),
                "excludes": st.get("excludes"),
                "unavailable": bool(st.get("unavailable", False)),
            },
            "consult_tiers": [
                {"name": "Growth", "benefits": (s["growth"].get("includes") or [])[:5]},
                {"name": "Premium", "benefits": (s["premium"].get("includes") or [])[:5]},
            ],
        })
    raw = json.dumps(out, indent=1, ensure_ascii=False)
    for bad in BANNED:
        if bad in raw:
            sys.exit("FAIL-CLOSED: banned token %r in output" % bad)
    # math check: annual upfront must be ~77% of 12x monthly
    for s in out["services"]:
        st = s["starter"]
        m, a, al = st["monthly_cents"], st["annual_upfront_cents"], st["annual_list_cents"]
        if m:
            assert al is None or abs(al - m * 12) <= 1000, "annual_list mismatch %s" % s["id"]
            ratio = a / (m * 12)
            assert 0.75 <= ratio <= 0.79, "annual ratio off %s %s" % (s["id"], ratio)
    DST.write_text(raw + "\n")
    print("wrote %s from catalog v%s (%d services)" % (DST.name, d["version"], len(out["services"])))

if __name__ == "__main__":
    main()
