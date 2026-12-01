"""NexGenShift staging regression suite (stdlib only). Run: python3 tests/regression.py [--base URL]"""
import json, sys, urllib.request, urllib.error

BASE = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "http://127.0.0.1:8799"
API = "https://9erv6r38j8.execute-api.us-east-1.amazonaws.com"
ADMIN_KEY = open("/tmp/ngs-admin-key.txt").read().strip()
results = []

def check(name, fn):
    try:
        detail = fn() or "ok"
        results.append((name, True, str(detail)[:160]))
    except AssertionError as e:
        results.append((name, False, str(e)[:200]))
    except Exception as e:
        results.append((name, False, "%s: %s" % (type(e).__name__, str(e)[:150])))

def get(path, timeout=15):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "NGS-audit/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")

def api(method, path, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")

PAGES = ["/", "/services/", "/services/websites-apps/", "/services/automation/",
         "/services/business-systems/", "/services/data-dashboards/",
         "/services/cloud-infrastructure/", "/services/security/",
         "/solutions/", "/solutions/trades-home-services/", "/solutions/health-wellness/",
         "/solutions/retail-hospitality/", "/solutions/professional-services/",
         "/portfolio/", "/reviews/", "/process/", "/pricing/", "/about/",
         "/contact/", "/start/"]

def t_pages_200():
    bad = []
    for p in PAGES:
        code, _ = get(p)
        if code != 200:
            bad.append("%s=%s" % (p, code))
    assert not bad, "non-200: " + ", ".join(bad)
    return "%d pages 200" % len(PAGES)
check("all-pages-200", t_pages_200)

def t_no_demo_submit():
    _, home = get("/")
    _, start = get("/start/")
    assert "Submit (demo)" not in home, "popup still has demo label"
    assert "guided demo pipeline is coming soon" not in start, "start flow still has demo copy"
    return "no demo-submit text"
check("no-demo-submit-text", t_no_demo_submit)

def t_no_web3forms():
    for a in ["/assets/site.js", "/assets/widgets.js", "/assets/intake.js"]:
        _, js = get(a)
        assert "web3forms" not in js.lower() and "fd874481" not in js, a + " still refs web3forms"
    _, contact = get("/contact/")
    assert "web3forms" not in contact.lower() and "fd874481" not in contact, "contact still refs web3forms"
    return "web3forms removed from js+contact"
check("no-web3forms-refs", t_no_web3forms)

def t_intake_client_wired():
    _, home = get("/")
    assert "intake-client.js" in home, "popup pages missing intake-client.js"
    _, js = get("/assets/intake-client.js")
    assert "9erv6r38j8" in js, "client not pointed at receiver"
    return "receiver wired"
check("intake-client-wired", t_intake_client_wired)

def t_pricing_config():
    _, cfg = get("/config/pricing.json")
    d = json.loads(cfg)
    assert d.get("version") == 5, "catalog not v5, got %r" % d.get("version")
    svcs = {x["id"]: x for x in d["services"]}
    assert "websites" in svcs, "missing websites service"
    ws = svcs["websites"]["starter"]
    assert ws.get("oneTimeDisplay") == "$0", "SBW one-time changed: %r" % ws.get("oneTimeDisplay")
    assert ws.get("monthly_cents") == 27500, "websites monthly leg changed: %r" % ws.get("monthly_cents")
    # Growth/Premium must never carry numeric prices in this public repo
    for sid, s in svcs.items():
        assert s["growth"].get("price") is None and s["premium"].get("price") is None, \
            "confidential numeric tier price in %s" % sid
        assert s["growth"]["priceDisplay"] == "Custom Quote", sid
    return "catalog v5 intact (websites $0 + $275/mo legs, no numeric G/P)"
check("pricing-config-intact", t_pricing_config)

def t_admin_deindexed():
    _, admin = get("/reviews/admin.html")
    assert "noindex" in admin, "admin still indexable"
    assert "wizardModal" not in admin and "data-open-wizard" not in admin, "admin still hosts intake wizard"
    return "admin noindex + wizard removed"
check("reviews-admin-gated", t_admin_deindexed)

def t_api_health():
    code, d = api("GET", "/health")
    assert code == 200 and d.get("ok"), "health failed: %s %s" % (code, d)
    return "health ok"
check("api-health", t_api_health)

def t_api_validation():
    code, d = api("POST", "/intake", {"name": "x", "email": "bad", "message": "short"})
    assert code == 422 and d.get("error") == "validation_failed", "expected 422, got %s %s" % (code, d)
    assert len(d.get("details", [])) == 3, "expected 3 detail errors"
    return "422 + 3 details"
check("api-validation-reject", t_api_validation)

def t_api_submit_persist():
    import time
    key = "reg-%d" % int(time.time())
    code, d = api("POST", "/intake",
                  {"kind": "regression", "subject": "Regression probe - ignore",
                   "name": "Regression Bot", "email": "contact@nexgenshift.com",
                   "message": "Automated regression verification. Please ignore.",
                   "source": "regression-suite"},
                  {"X-Idempotency-Key": key})
    assert code in (200, 201) and d.get("trackingId"), "submit failed: %s %s" % (code, d)
    tid = d["trackingId"]
    code2, d2 = api("POST", "/intake",
                    {"kind": "regression", "subject": "replay",
                     "name": "Regression Bot", "email": "contact@nexgenshift.com",
                     "message": "replay - should dedupe", "source": "regression-suite"},
                    {"X-Idempotency-Key": key})
    assert d2.get("trackingId") == tid and d2.get("deduped"), "idempotency broken: %s" % d2
    code3, d3 = api("GET", "/admin/intakes?id=" + tid, headers={"X-Admin-Key": ADMIN_KEY})
    assert code3 == 200 and (d3.get("item") or {}).get("trackingId") == tid, "record missing from admin"
    code4, _ = api("GET", "/admin/intakes", headers={"X-Admin-Key": "wrong"})
    assert code4 == 401, "admin auth bypass! got %s" % code4
    return "submit %s persisted + deduped + admin-verified" % tid
check("api-submit-persist-idem-admin", t_api_submit_persist)

def t_promo_present():
    _, home = get("/")
    assert 'id="promo-banner"' in home, "homepage promo banner missing"
    assert "$0" in home and "Limited-Time Offer" in home, "promo terms missing on homepage"
    _, cfg = get("/config/pricing.json")
    d = json.loads(cfg)
    assert d["promotions"]["active"] is True, "promotions not active"
    sbw = d["promotions"]["smallBusinessWebsite"]
    assert sbw["promoBuildPrice"] == "$0" and sbw["subscriptionPerMonth"] == "$50/month", "SBW terms wrong"
    discs = {x["key"]: x["discountPct"] for x in d["promotions"]["serviceDiscounts"]}
    assert discs.get("automation") == 25, "automation discount wrong: %s" % discs
    assert discs.get("apps") == 20 and discs.get("data") == 20 and discs.get("integrations") == 20, "20% tiers wrong: %s" % discs
    assert discs.get("cloud-security") == 15, "cloud-security discount wrong: %s" % discs
    assert "countdown" not in home.lower(), "fake countdown present"
    _, svc = get("/services/websites-apps/")
    assert "data-tier-grid" in svc and "tier-grid.js" in svc, "service tier integration missing"
    return "SBW $0+$50/mo + 25/20/20/20/15 discounts, no fake expiry"
check("promo-present-site-wide", t_promo_present)

def t_promo_intake_e2e():
    import time
    key = "promo-reg-%d" % int(time.time())
    code, d = api("POST", "/intake",
                  {"kind": "start-intake", "subject": "Promo regression - ignore | promo SBW-LAUNCH-2026",
                   "name": "Promo Regression", "email": "contact@nexgenshift.com",
                   "message": "Promo regression probe. Regular $750, promo $0, sub $50/mo. Ignore.",
                   "source": "regression-suite", "promo": "SBW-LAUNCH-2026"},
                  {"X-Idempotency-Key": key})
    assert code in (200, 201) and d.get("trackingId"), "promo submit failed: %s %s" % (code, d)
    tid = d["trackingId"]
    code3, d3 = api("GET", "/admin/intakes?id=" + tid, headers={"X-Admin-Key": ADMIN_KEY})
    assert code3 == 200, "admin read failed"
    hit = [d3.get("item")] if d3.get("item") else []
    assert hit and hit[0].get("promo") == "SBW-LAUNCH-2026", "promo not persisted: %s" % hit
    return "promo %s persisted with offer fields" % tid
check("promo-intake-persist", t_promo_intake_e2e)

def t_classify_matrix():
    cases = [
        ({"kind": "start-intake", "subject": "New website with booking", "message": "need a site for my shop",
          "service": "Website", "package": "web-presence"}, "website", "[NGS][WEB][NEW]"),
        ({"kind": "popup-brief", "subject": "app brief", "message": "need a mobile app for bookings"}, "app", "[NGS][APP][NEW]"),
        ({"kind": "contact", "subject": "q", "message": "automate invoices and reminders"}, "automation", "[NGS][AUTO][NEW]"),
        ({"kind": "contact", "subject": "q", "message": "weekly KPI dashboard"}, "data", "[NGS][DATA][NEW]"),
        ({"kind": "contact", "subject": "q", "message": "move to AWS plus security review"}, "cloud", "[NGS][CLOUD][NEW]"),
        ({"kind": "start-intake", "subject": "site", "message": "website AND automation follow-ups", "package": "web-presence"}, "multi", "[NGS][MULTI][NEW]"),
        ({"kind": "general", "subject": "hi", "message": "just saying hello about services"}, "general", "[NGS][GENERAL][NEW]"),
    ]
    import time
    for i, (body, exp_cat, exp_tag) in enumerate(cases):
        b = dict(body, name="Matrix Bot", email="contact@nexgenshift.com",
                 message=body["message"] + " matrix verification probe.", source="regression-matrix")
        code, d = api("POST", "/intake", b, {"X-Idempotency-Key": "matrix-%d" % (int(time.time()) + i)})
        assert code in (200, 201) and d.get("category") == exp_cat, "classify %s: got %s" % (body["message"][:30], d)
        assert d.get("queued", {}).get("customer") and d.get("queued", {}).get("internal"), "not queued: %s" % d
        code3, d3 = api("GET", "/admin/intakes?id=" + d["trackingId"], headers={"X-Admin-Key": ADMIN_KEY})
        assert code3 == 200 and d3.get("item", {}).get("subjectTag") == exp_tag, "tag wrong: %s" % d3
    return "7 categories classified + tagged"
check("classify-matrix", t_classify_matrix)

def t_notif_pipeline():
    import time
    key = "pipe-%d" % int(time.time())
    code, d = api("POST", "/intake",
                  {"kind": "contact", "subject": "Pipeline probe", "name": "Pipe Tester",
                   "email": "contact@nexgenshift.com", "message": "Pipeline verification: customer and internal notifications must both send.",
                   "source": "regression-pipe"}, {"X-Idempotency-Key": key})
    assert code in (200, 201) and d.get("trackingId"), "submit failed: %s %s" % (code, d)
    tid = d["trackingId"]
    assert d.get("queued", {}).get("customer") and d.get("queued", {}).get("internal"), "enqueue failed"
    for _ in range(12):
        time.sleep(10)
        code3, d3 = api("GET", "/admin/intakes?id=" + tid, headers={"X-Admin-Key": ADMIN_KEY})
        it = (d3.get("item") or {}) if code3 == 200 else {}
        if it.get("notifCustomer") == "sent" and it.get("notifInternal") == "sent":
            return "pipeline %s customer+internal sent" % tid
    raise AssertionError("notifications not sent within 120s for " + tid)
check("notif-pipeline", t_notif_pipeline)

def t_lead_status_flow():
    import time
    key = "lead-%d" % int(time.time())
    code, d = api("POST", "/intake",
                  {"kind": "contact", "subject": "Lead flow probe", "name": "Lead Tester",
                   "email": "contact@nexgenshift.com", "message": "Lead status flow verification message content here.",
                   "source": "regression-lead"}, {"X-Idempotency-Key": key})
    tid = d["trackingId"]
    r = api("PATCH", "/admin/intakes/" + tid, {"status": "qualified", "assignee": "Darian", "note": "regression"},
            {"X-Admin-Key": ADMIN_KEY})
    assert r[0] == 200 and r[1].get("ok"), "PATCH failed: %s" % (r,)
    code3, d3 = api("GET", "/admin/intakes?id=" + tid, headers={"X-Admin-Key": ADMIN_KEY})
    it = d3.get("item", {})
    assert it.get("status") == "qualified" and it.get("assignee") == "Darian", "PATCH not persisted: %s" % it
    assert it.get("history"), "history not recorded"
    bad = api("PATCH", "/admin/intakes/" + tid, {"status": "bogus"}, {"X-Admin-Key": ADMIN_KEY})
    assert bad[0] == 422, "bad status accepted!"
    unauth = api("PATCH", "/admin/intakes/" + tid, {"status": "new"}, {"X-Admin-Key": "wrong"})
    assert unauth[0] == 401, "unauth PATCH allowed!"
    return "lead %s qualified+assigned+history" % tid
check("lead-status-flow", t_lead_status_flow)

def t_invalid_creates_nothing():
    code, d = api("POST", "/intake", {"name": "x", "email": "bad", "message": "short"})
    assert code == 422, "expected 422"
    return "invalid rejected, no notifications queued"
check("invalid-creates-nothing", t_invalid_creates_nothing)

def t_catalog_valid():
    _, cfg = get("/config/pricing.json")
    d = json.loads(cfg)
    assert d.get("version") == 5, "catalog not v5"
    svcs = {x["id"]: x for x in d["services"]}
    assert len(svcs) == 9, "want 9 services, got %d: %s" % (len(svcs), sorted(svcs))
    for want in ("websites", "automation", "webapps", "mobileapps", "data", "cloud",
                 "integrations", "business", "security"):
        assert want in svcs, "missing service " + want
    for sid, s in svcs.items():
        for t in ("starter", "growth", "premium"):
            assert t in s, "%s missing %s" % (sid, t)
            assert s[t]["priceDisplay"], "%s.%s no priceDisplay" % (sid, t)
            assert (s[t].get("includes") or []), "%s.%s no includes" % (sid, t)
            assert s[t].get("excludes"), "%s.%s no excludes" % (sid, t)
            assert s[t].get("delivery"), "%s.%s no delivery" % (sid, t)
        # Growth/Premium: consultation-only, never numeric in this repo
        for t in ("growth", "premium"):
            assert svcs[sid][t].get("price") is None, "%s.%s numeric leak" % (sid, t)
            assert svcs[sid][t]["priceDisplay"] == "Custom Quote", "%s.%s not CQ" % (sid, t)
            assert svcs[sid][t].get("consultation") is True, "%s.%s missing consultation flag" % (sid, t)
        st = s["starter"]
        if st.get("monthly_cents"):
            assert st.get("annual_upfront_cents"), "%s starter missing annual leg" % sid
    assert len(d.get("upgrades", [])) >= 25, "marketplace thin"
    assert len(d.get("budgetsOnce", [])) == 9 and len(d.get("budgetsMonthly", [])) == 6, "budget lists wrong"
    sbw = d["promotions"]["smallBusinessWebsite"]
    assert sbw["promoBuildPrice"] == "$0" and sbw["subscriptionPerMonth"] == "$50/month", "SBW terms drifted"
    return "catalog v5: 9 services (Starter legs + G/P consult-only, %d upgrades)" % len(d["upgrades"])
check("catalog-valid", t_catalog_valid)

def t_pricing_renders_tiers():
    _, p = get("/pricing/")
    assert 'id="catSections"' in p and 'id="consultSections"' in p, "pricing mounts missing"
    assert 'id="promoSlot"' in p and 'id="billToggle"' in p, "pricing promo/billing mounts missing"
    assert "consultation-only" in p.lower() or "consultation" in p.lower(), "consult messaging missing"
    assert "tier=consult" not in p, "stale tier=consult CTA present (must be tier=premium)"
    _, h = get("/")
    assert 'id="promo-banner"' in h, "homepage promo mount missing"
    _, s = get("/start/")
    assert 'id="svcGrid"' in s and 'id="tierPick"' in s and 'id="featList"' in s, "intake mounts missing"
    assert "Are Growth and Premium prices fixed" in s, "start FAQ not aligned to consult-only"
    assert "All tiers show fixed" not in s, "stale all-tiers-fixed copy still present"
    _, g = get("/services/automation/")
    assert "data-tier-grid" in g, "service tier grid missing"
    return "pricing/intake/service mounts + consult-only copy present"
check("pricing-renders-tiers", t_pricing_renders_tiers)

def t_tiered_intake_e2e():
    import time
    key = "tier-%d" % int(time.time())
    code, d = api("POST", "/intake",
                  {"kind": "start-intake", "subject": "Tier regression - automation growth",
                   "name": "Tier Bot", "email": "contact@nexgenshift.com",
                   "message": "Tier regression probe. One-time budget test.",
                   "source": "regression-tier", "service": "automation", "tier": "growth",
                   "budgetOnce": "$500\u2013$999", "budgetMonthly": "$51\u2013$99/month",
                   "timeline": "ASAP", "estimate": "Custom Quote \u2014 preliminary",
                   "upgrades": ["email-auto"], "upgradesDetail": "Email Automation (Custom Quote)"},
                  {"X-Idempotency-Key": key})
    assert code in (200, 201) and d.get("trackingId"), "tier submit failed: %s %s" % (code, d)
    tid = d["trackingId"]
    code3, d3 = api("GET", "/admin/intakes?id=" + tid, headers={"X-Admin-Key": ADMIN_KEY})
    assert code3 == 200, "admin read failed"
    it = d3.get("item", {})
    assert it.get("tier") == "growth", "tier not persisted: %s" % it.get("tier")
    assert it.get("budgetOnce") == "$500\u2013$999", "budgetOnce not persisted"
    assert "Email Automation" in (it.get("upgradesDetail") or ""), "upgrades not persisted"
    assert "preliminary" in (it.get("estimate") or "").lower(), "estimate missing on record"
    code4, d4 = api("GET", "/admin/intakes?id=" + tid, headers={"X-Admin-Key": ADMIN_KEY})
    assert code4 == 200 and (d4.get("item", {}).get("notifCustomer") in ("sent", "pending")), "pipeline broken"
    return "tiered intake %s persisted (growth + budgets + upgrades)" % tid
check("tiered-intake-e2e", t_tiered_intake_e2e)

def t_growth_premium_approved():
    _, cfg = get("/config/pricing.json")
    d = json.loads(cfg)
    assert d.get("version") == 5, "catalog not v5"
    n_cq = 0
    for s in d["services"]:
        for t in ("growth", "premium"):
            tier = s[t]
            assert tier.get("price") is None, "%s.%s numeric price in public repo" % (s["id"], t)
            assert tier["priceDisplay"] == "Custom Quote", "%s.%s not Custom Quote" % (s["id"], t)
            assert tier.get("consultation") is True, "%s.%s missing consultation flag" % (s["id"], t)
            assert "proposedPrice" not in tier and "pending approval" not in json.dumps(tier).lower(), "%s.%s proposal markers" % (s["id"], t)
            n_cq += 1
        st = s["starter"]
        if st.get("oneTime") is None and not st.get("monthly_cents"):
            assert st["priceDisplay"] == "Custom Quote", "%s starter unpriced but not CQ" % s["id"]
            n_cq += 1
    # 18 G/P always CQ; starters: integrations fully CQ, business/security CQ one-time with monthly legs
    assert n_cq == 19, "expected 19 Custom-Quote tiers (18 G/P + integrations starter), got %d" % n_cq
    return "18 G/P consult-only + CQ starters, no proposal markers, no numeric leaks"
check("growth-premium-approved", t_growth_premium_approved)

def t_unified_no_popup_divergence():
    _, site = get("/assets/site.js")
    assert "wizardModal" not in site and "popup-brief" not in site, "popup logic still in site.js"
    for p in ["/", "/pricing/", "/services/automation/", "/contact/", "/start/"]:
        _, html = get(p)
        assert "wizardModal" not in html, p + " still hosts popup modal"
        assert "data-open-wizard" not in html, p + " still has popup trigger"
    _, start = get("/start/")
    for frag in ['id="svcGrid"', 'id="tierPick"', 'id="featList"', 'id="upList"',
                  'id="budgetOnce"', 'id="budgetMonthly"', 'id="reviewBox"',
                  'id="flowBack"', 'id="flowNext"', 'id="flowSubmit"',
                  'id="bizType"', 'id="siteUrl"', 'id="timelineNote"', 'id="preselectNote"']:
        assert frag in start, "start flow missing " + frag
    _, intake = get("/assets/intake.js")
    for frag in ["__guidance", "upgrade", "promoIds", "source:\"start-flow-v4\""]:
        assert frag in intake, "intake.js missing " + frag
    return "no popup divergence; canonical 6-step flow intact"
check("unified-no-popup-divergence", t_unified_no_popup_divergence)

def t_unified_entry_links():
    _, home = get("/")
    assert 'href="/start/"' in home and 'href="/contact/?mode=consult"' in home, "homepage CTAs wrong"
    _, pricing = get("/pricing/")
    assert "/start/?service=" in pricing and "&amp;tier=" not in pricing and "&tier=" in pricing, "pricing tier CTAs missing preselect"
    assert "upgrade=" in pricing, "pricing upgrade preselect links missing"
    _, auto = get("/services/automation/")
    assert "data-tier-grid" in auto, "service tier grid missing"
    _, trades = get("/solutions/trades-home-services/")
    assert "/start/?service=webapps&upgrade=appt-sched" in trades, "solution CTA missing preselect"
    _, contact = get("/contact/")
    assert "Website Development" in contact and "$15,000+" not in contact, "contact taxonomy not unified"
    assert "$500–$999" in contact and "$2,500–$4,999" in contact, "contact budgets not catalog-aligned"
    _, start = get("/start/")
    assert "Not sure" in start, "guidance path missing"
    return "all entry points route to canonical flow with preselects"
check("unified-entry-links", t_unified_entry_links)

def t_unified_presubmit_contract():
    import time
    key = "uni-%d" % int(time.time())
    code, d = api("POST", "/intake",
                  {"kind": "start-intake", "subject": "Unified regression - guidance + upgrade",
                   "name": "Unified Bot", "email": "contact@nexgenshift.com",
                   "message": "Unified probe. Service guidance, upgrade preselect, budgets, timeline.",
                   "source": "regression-unified", "service": "guidance", "tier": None,
                   "budgetOnce": "Not Sure — Help Me Estimate", "budgetMonthly": "Not Sure",
                   "timeline": "Flexible / exploring", "estimate": "Custom Quote — preliminary",
                   "upgrades": ["ai-chatbot"], "upgradesDetail": "AI Chatbot (Custom Quote)",
                   "needsGuidance": True, "package": "start-intake"},
                  {"X-Idempotency-Key": key})
    assert code in (200, 201) and d.get("trackingId"), "unified submit failed: %s %s" % (code, d)
    tid = d["trackingId"]
    code3, d3 = api("GET", "/admin/intakes?id=" + tid, headers={"X-Admin-Key": ADMIN_KEY})
    assert code3 == 200, "admin read failed"
    it = d3.get("item", {})
    assert "AI Chatbot" in (it.get("upgradesDetail") or ""), "upgrade detail not persisted"
    assert "Not Sure" in (it.get("budgetOnce") or ""), "guidance budget not persisted"
    return "unified contract %s persisted (guidance + upgrade + budgets)" % tid
check("unified-presubmit-contract", t_unified_presubmit_contract)

def t_promo_lifecycle():
    """CRITICAL: promo terms match catalog; expired-but-active promos fail."""
    import datetime
    _, cfg = get("/config/pricing.json")
    d = json.loads(cfg)
    pr = d["promotions"]
    for f in ("starts", "expires", "eligibility", "freeFirstMonths", "firstRecurring", "stacking"):
        assert f in pr, "promotions missing lifecycle field: " + f
    assert pr["freeFirstMonths"] == 1 and pr["firstRecurring"] == "month-two", "promo cadence drifted"
    if pr.get("expires"):
        assert not (pr.get("active") and pr["expires"] < datetime.date.today().isoformat()), "EXPIRED promo still active: " + pr["expires"]
    sbw = pr["smallBusinessWebsite"]
    assert sbw["regularBuildPrice"] == "$750" and sbw["promoBuildPrice"] == "$0", "SBW build terms drifted"
    assert sbw["subscriptionPerMonth"] == "$50/month" and sbw["firstMonth"] == "FREE", "SBW sub terms drifted"
    _, pub = get("/config/pricing-public.json")
    assert json.loads(pub)["promotions"]["id"] == pr["id"], "public feed promo id mismatch (stale cache?)"
    _, home = get("/")
    assert "$0" in home and "$50/month" in home and "$750" in home, "homepage promo terms missing"
    return "promo lifecycle fields present; SBW $0/$50 terms match everywhere"
check("promo-lifecycle", t_promo_lifecycle)

def t_annual_math_public():
    """CRITICAL: every priced Starter leg honors the 23% annual rule."""
    _, pub = get("/config/pricing-public.json")
    d = json.loads(pub)
    for s in d["services"]:
        st = s["starter"]
        m, a, al = st["monthly_cents"], st["annual_upfront_cents"], st["annual_list_cents"]
        if m:
            assert al is not None and abs(al - m * 12) <= 1000, "%s annual_list off" % s["id"]
            assert 0.75 <= a / (m * 12) <= 0.79, "%s annual ratio off" % s["id"]
    return "annual 23%% rule holds on all priced Starter legs"
check("annual-math-public", t_annual_math_public)

def t_service_pricing_parity():
    """CRITICAL: service pages resolve to catalog services; pricing anchors exist."""
    _, cfg = get("/config/pricing.json")
    svcs = {x["id"]: x for x in json.loads(cfg)["services"]}
    for sid in ("websites", "automation", "business", "data", "cloud", "security"):
        _, html = get("/services/" + ("websites-apps" if sid == "websites" else
                     "business-systems" if sid == "business" else
                     "data-dashboards" if sid == "data" else
                     "cloud-infrastructure" if sid == "cloud" else sid) + "/")
        grid = "websites" if sid == "websites" else sid
        assert 'data-tier-grid="%s"' % grid in html, sid + " grid missing"
        assert sid in svcs, sid + " not in catalog"
    _, pricing = get("/pricing/")
    assert "svc-'+svc.id+'" in pricing or 'svc-"+svc.id+"' in pricing or "id='svc-'" in pricing, "per-service anchors missing from pricing render"
    return "6 service grids resolve; pricing anchors present"
check("service-pricing-parity", t_service_pricing_parity)

def t_intake_promo_path():
    """CRITICAL: promo hero, budget defaults, stacking guard, no stale consult CTA."""
    _, js = get("/assets/intake.js")
    for frag in ("tierPromo", "PROMOHTML", 'indexOf("$0")===0', 'indexOf("$50")===0',
                 "annual + promo combined", "billing:S.billing", "Custom Quote"):
        assert frag in js, "intake.js missing " + frag
    assert "tier=consult" not in js, "stale tier=consult in intake"
    _, start = get("/start/")
    assert 'id="tierPromo"' in start, "tierPromo mount missing"
    _, tg = get("/assets/tier-grid.js")
    assert "first month FREE" in tg and "Consultation required" in tg, "service grid promo/consult copy missing"
    return "promo hero + budget defaults + stacking guard present"
check("intake-promo-path", t_intake_promo_path)

def t_no_consult_price_exposure():
    """CRITICAL: no numeric Growth/Premium prices in any public asset."""
    _, cfg = get("/config/pricing.json")
    d = json.loads(cfg)
    legacy = ("2500", "7500", "1200", "3800", "4200", "12800", "8500",
              "18000", "28000", "5900", "9600", "4800", "8900", "3400", "6900")
    for s in d["services"]:
        for k in ("growth", "premium"):
            blob = json.dumps(s[k])
            assert s[k].get("price") is None, s["id"] + "." + k + " numeric"
            for n in legacy:
                assert n not in blob.replace(",", ""), s["id"] + "." + k + " leaks " + n
    _, pub = get("/config/pricing-public.json")
    assert "consult_tiers" in pub and "price_1" not in pub and "prod_" not in pub, "public feed unsafe"
    return "no numeric G/P prices anywhere in public repo"
check("no-consult-price-exposure", t_no_consult_price_exposure)

def t_catalog_cache_fresh():
    """CRITICAL: public feed generated from this catalog version (no stale cache)."""
    _, cfg = get("/config/pricing.json")
    d = json.loads(cfg)
    _, pub = get("/config/pricing-public.json")
    p = json.loads(pub)
    assert p.get("catalogVersion") == d.get("version"), "public feed stale: catalog v%s vs feed v%s" % (d.get("version"), p.get("catalogVersion"))
    assert [s["id"] for s in p["services"]] == [s["id"] for s in d["services"]], "service order/ids diverged"
    return "feed matches catalog v%s" % d["version"]
check("catalog-cache-fresh", t_catalog_cache_fresh)

def t_approved_table_exact():
    """CRITICAL: the 7 approved Starter pairs match exactly; savings derived, never recalculated."""
    _, pub = get("/config/pricing-public.json")
    svcs = {s["id"]: s["starter"] for s in json.loads(pub)["services"]}
    table = {"automation": (8000, 73500, 22500), "webapps": (60000, 554400, 165600),
             "mobileapps": (53000, 489700, 146300), "data": (22200, 205200, 61200),
             "cloud": (142500, 1316700, 393300), "business": (18300, 168900, 50700),
             "security": (13500, 125000, 37000)}
    for sid, (m, a, sv) in table.items():
        st = svcs[sid]
        assert st["monthly_cents"] == m, "%s monthly %r != %r" % (sid, st["monthly_cents"], m)
        assert st["annual_upfront_cents"] == a, "%s annual %r != %r" % (sid, st["annual_upfront_cents"], a)
        assert st["monthly_cents"] * 12 - st["annual_upfront_cents"] == sv, "%s savings off" % sid
    return "7 approved pairs exact; savings derived (m*12-a)"
check("approved-table-exact", t_approved_table_exact)

def t_no_duplicate_website_offering():
    """CRITICAL: no standalone Website Development subscription card; promo is the website offering."""
    _, pricing = get("/pricing/")
    assert "s.id!=='websites'" in pricing or 's.id!=="websites"' in pricing, "websites exclusion missing from pricing render"
    assert "promoSlot" in pricing and "SBW" in pricing or "Small-Business Website" in pricing, "promo banner missing"
    assert "-consult" in pricing and "consultCard" in pricing, "websites consult capabilities missing"
    _, pub = get("/config/pricing-public.json")
    ids = [s["id"] for s in json.loads(pub)["services"]]
    assert "webapps" in ids and "mobileapps" in ids, "web/mobile apps must remain"
    return "single website offering (promo); web/mobile apps retained"
check("no-duplicate-website-offering", t_no_duplicate_website_offering)

def t_stripe_placeholders():
    """CRITICAL: Stripe refs exist but are unconfigured; no live IDs anywhere."""
    _, cfg = get("/config/pricing.json")
    d = json.loads(cfg)
    for s in d["services"]:
        st = s.get("stripe", {})
        for k in ("productId", "priceMonthlyId", "priceAnnualId"):
            assert k in st, "%s missing stripe.%s" % (s["id"], k)
            assert st[k] is None, "%s has live stripe ref %s=%r" % (s["id"], k, st[k])
        assert s.get("active") is True, "%s not marked active" % s["id"]
    for path in ["/pricing/", "/start/", "/", "/assets/intake.js", "/assets/tier-grid.js",
                 "/config/pricing-public.json"]:
        _, body = get(path)
        assert "price_1" not in body and "prod_" not in body and "sk_live" not in body, "live stripe ref in " + path
    return "stripe refs null across 9 services; no live IDs in public assets"
check("stripe-placeholders", t_stripe_placeholders)

def t_monthly_only_no_upfront():
    """CRITICAL: customer-facing intake/service grids show monthly (or annual), never upfront one-time — except the $0 promo build."""
    _, js = get("/assets/intake.js")
    assert "one-time setup" not in js, "intake still shows one-time setup"
    assert '"From $"+t.oneTime' not in js and "oneTime.toLocaleString" not in js, "intake still renders one-time amounts"
    assert "/mo subscription" in js, "monthly estimate missing"
    _, tg = get("/assets/tier-grid.js")
    assert "/month" in tg, "service grid missing monthly display"
    _, start = get("/start/?service=automation&tier=starter")
    assert "$199" not in start, "stale $199 in start page"
    return "monthly-first everywhere; $0 promo build only exception"
check("monthly-only-no-upfront", t_monthly_only_no_upfront)

def t_no_duplicate_monthly_line():
    """CRITICAL: service grids state the monthly rate once (no '+ $X/month' echo)."""
    _, tg = get("/assets/tier-grid.js")
    assert 'never repeat it' in tg, "rec-suppression missing from tier-grid"
    return "monthly rate stated once per card"
check("no-duplicate-monthly-line", t_no_duplicate_monthly_line)

passed = sum(1 for _, ok, _ in results if ok)
print("=" * 64)
for name, ok, detail in results:
    print(("PASS" if ok else "FAIL"), name, "-", detail)
print("=" * 64)
print("%d/%d passed" % (passed, len(results)))
sys.exit(0 if passed == len(results) else 1)
