"""Search basics for nexgenshift.com. Run from the site's folder after changing a page: python3 config/search.py
Writes the business details search engines read, page titles and descriptions, the four pages by kind of business, social links and the page list.
It only repeats what the pages say. Running it again replaces its own work."""
import glob, html, json, re
SITE = "https://nexgenshift.com"
SOCIAL = {}   # the business's own pages, such as {"Facebook": "https://www.facebook.com/..."}. Empty: nothing is shown.
ABOUT = "Websites, booking, online shops, automation and custom apps for small businesses across the US, built by a team or by you."
WORDS = {   # page: (title, description)
 "": ("Small business websites, booking and automation | NexGenShift", "Get a website, booking system or automation for your business. Fixed price in writing before work begins, or build your own site free. US-wide."),
 "services/": ("Website design, automation and business systems | NexGenShift", "Websites and apps, automation, business systems, dashboards, cloud hosting and security for small businesses, with one team and one fixed price."),
 "services/websites-apps/": ("Business website and app design | NexGenShift", "Business websites, customer portals, web apps and phone apps that load fast and are easy to update. Business websites from $699, booking sites from $1,799."),
 "services/automation/": ("Business automation and AI assistants | NexGenShift", "Let software handle follow-ups, invoices, reminders and new inquiries. We set up automation and AI assistants for small businesses."),
 "services/business-systems/": ("Custom CRM, booking and scheduling systems | NexGenShift", "Customer lists, booking, scheduling and team tools built around the way your business already works."),
 "services/data-dashboards/": ("Business dashboards and reports | NexGenShift", "See sales, costs and jobs in one place, with dashboards and reports that update themselves."),
 "services/cloud-infrastructure/": ("Cloud hosting, backups and monitoring | NexGenShift", "Hosting, backups, monitoring and clear cloud costs for small businesses, set up and looked after for you."),
 "services/security/": ("Small business cybersecurity setup | NexGenShift", "Practical security for small businesses: safer sign-in, encryption, access reviews and backups you can rely on."),
 "solutions/": ("Websites by type of business | NexGenShift", "Websites, booking and automation for trades, health and wellness, shops and restaurants, and professional services. See examples and where to start."),
 "portfolio/": ("Website examples and projects | NexGenShift", "See websites made with our builder for all kinds of businesses, plus the apps, portals and dashboards our team has built."),
 "pricing/": ("Website prices for small businesses | NexGenShift", "Business websites from $699, booking or store sites from $1,799, and monthly plans to build your own. A fixed price in writing before work begins."),
 "about/": ("About NexGenShift: websites, apps and automation", "NexGenShift plans and builds websites, apps and automation for small businesses across the US, in plain English and at a fixed price."),
 "start/": ("Start a website or app project | NexGenShift", "Tell us what you want to build. The consultation is free and we reply within 2 business days."),
}
def fig(k, name, what): return f'<figure><img src="/assets/portfolio/sites/{k}.webp" alt="{name} website, made with our builder" width="800" height="500" loading="lazy"><figcaption>{name}, {what}</figcaption></figure>'
KINDS = {
 "trades-home-services": dict(anchor="trades", short="Trades and home services", title="Websites for plumbers, electricians and home services | NexGenShift",
  desc="Websites for plumbers, electricians, landscapers, cleaners and other home services, with quote forms and online booking. Business sites from $699.",
  h1="Websites for trades and home services", lead="For plumbers, electricians, landscapers, cleaners, movers and mechanics who would rather be on the job than on the phone.",
  need="What your customers look for first", list=["What you do and which areas you cover", "A number they can tap to call, and a short quote form", "Photos of finished work", "Hours, and what to do in an emergency"],
  figs=[fig("plumber","Northline Plumbing","plumber"), fig("electrician","Copperline Electric","electrician"), fig("landscaper","Greenfold Landscapes","landscaper")],
  adds=[("Online booking","Customers choose a service and a free time. You both get an email."),("Quote requests","A few clear questions, so you know the job before you call back."),("Reminders","Fewer missed visits, without anyone making calls."),("One schedule","Jobs and crews in one place your team can check from a phone.")],
  faq=[("Can customers ask for a quote from the website?","Yes. The form can ask about the job, the address and the best time to call, and it goes straight to your inbox."),("Can I list the towns I serve?","Yes. Listing the areas you really cover helps customers, and it helps search engines show you to the right people."),("I only want something simple. Is that fine?","Yes. A business website starts at $699 with about 5 pages and a contact form. You can also build one yourself, free.")]),
 "health-wellness": dict(anchor="health", short="Health and wellness", title="Websites for dentists, gyms and wellness businesses | NexGenShift",
  desc="Calm, clear websites for dental offices, yoga studios, gyms, salons and wellness businesses, with online appointments and reminders. From $699.",
  h1="Websites for health and wellness", lead="For dental offices, studios, gyms, salons and wellness practices that want the first visit to feel easy.",
  need="What new visitors want to know", list=["Which services you offer and who they’re for", "What happens at a first visit and what to bring", "How to book, change or cancel", "Where you are, where to park and when you’re open"],
  figs=[fig("dentist","Harbor Family Dental","dental office"), fig("yoga","Still Water Yoga","yoga studio"), fig("salon","Willow &amp; Comb","hair salon")],
  adds=[("Online appointments","People choose a service and a time that suits them, at any hour."),("Reminders","A message before the visit, so fewer are forgotten."),("Clear service pages","One plain page for each thing you do, with prices if you share them."),("Easy to read","Strong contrast, large text and simple menus on any phone.")],
  faq=[("Can people book a class or an appointment online?","Yes. They pick a service, a day and a free time, and you both get an email. Booking sites start at $1,799."),("Can the website collect medical details?","We keep health details out of ordinary website forms. If you need a private patient portal, tell us and we’ll plan it separately with the right protections."),("Can I change my hours and prices myself?","Yes. We set it up so you can change words and pictures, and show you how.")]),
 "retail-hospitality": dict(anchor="retail", short="Shops, food and hospitality", title="Websites for restaurants, cafes and local shops | NexGenShift",
  desc="Websites for restaurants, cafes, bakeries, florists and local shops, with menus, online orders and bookings you can update yourself. From $699.",
  h1="Websites for shops, food and hospitality", lead="For restaurants, cafes, bakeries, florists and local shops that want more people through the door.",
  need="What people check before they come", list=["The menu or what’s in stock, with prices", "Hours today, including holidays", "Where you are and how to order", "Photos that make them want to visit"],
  figs=[fig("restaurant","Marlow Street Kitchen","restaurant"), fig("bakery","Oven &amp; Rye","bakery"), fig("florist","Field &amp; Stem","florist")],
  adds=[("Menus as real pages","Easy to read on a phone and easy for search engines to understand, unlike a photo of a menu."),("Online orders","Products, checkout and payments, tied to how you deliver or hand over."),("Tables and catering","Bookings and larger requests that arrive with the details you need."),("Quick changes","Update a price or a holiday closing yourself in a minute.")],
  faq=[("Can I change the menu myself?","Yes. You can change dishes, prices and hours whenever you like."),("Can customers order and pay online?","Yes. A website with a store starts at $1,799. The payment company charges its own fee on each sale."),("I already have a website. Can you improve it?","Yes. Tell us the address and what isn’t working, and we’ll suggest where to start.")]),
 "professional-services": dict(anchor="professional", short="Professional services", title="Websites for accountants, tutors and consultants | NexGenShift",
  desc="Websites and client portals for accountants, tutors, photographers and consultants, with easy inquiries, documents and follow-ups. From $699.",
  h1="Websites for professional services", lead="For accountants, tutors, photographers, consultants and small firms whose clients choose them on trust.",
  need="What helps a client choose you", list=["Who you help and what you’re known for", "How working together goes, step by step", "Real examples and honest reviews", "One simple way to get in touch"],
  figs=[fig("accountant","Tally &amp; Reed","accountant"), fig("tutor","Clearpath Tutoring","tutoring"), fig("photographer","June Ellery Photography","photographer")],
  adds=[("First calls booked online","Clients choose a time from the ones you offer."),("A client portal","One private place for documents, progress and messages."),("Follow-ups that send themselves","A thank-you, a reminder or a next step, on time."),("Pages for each service","So the right client lands on the right page.")],
  faq=[("Can clients send me documents safely?","Yes, through a private portal with its own sign-in. Portals are quoted separately because every business needs something different."),("Can you help with the words?","Yes. Tell us how you’d explain it to a client in person, and we’ll turn that into clear pages."),("How soon can we start?","The consultation is free and we reply within 2 business days. Work begins once you approve a fixed price in writing.")]),
}
def page(k, d, shell):
    li = "".join(f"<li>{x}</li>" for x in d["list"]); dl = "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in d["adds"]); q = "".join(f"<details><summary>{a}</summary><p>{b}</p></details>" for a, b in d["faq"])
    more = "".join(f'<li><a href="/solutions/{o}/">{v["short"]}</a></li>' for o, v in KINDS.items() if o != k)
    body = f'''<main id="main">
<section class="page-hero"><div class="container"><h1>{d["h1"]}</h1>
<p>{d["lead"]}</p></div></section>
<section class="sect"><div class="wrap kind"><div><h2 class="h2">{d["need"]}</h2><ul>{li}</ul><p class="cr-go"><a class="btn btn-primary" href="/start/">Talk to our team</a><a href="https://app.nexgenshift.com/portal/">Or build it yourself, free</a></p></div><div class="stack">{"".join(d["figs"])}</div></div></section>
<section class="sect tint"><div class="wrap"><h2 class="h2">What we can add</h2><dl class="makes" style="margin-top:26px">{dl}</dl></div></section>
<section class="sect"><div class="wrap asks"><h2 class="h2">Common questions</h2><div class="faq">{q}</div></div></section>
<section class="sect" style="padding-top:0"><div class="wrap"><div class="priced"><div><h2>What does it cost?</h2><p>Business websites start at $699 and booking sites at $1,799.<span class="launch"> Our first 10 customers get 90% off the build.</span></p></div><a class="btn btn-primary" href="/pricing/">See pricing</a></div><h2 class="h2" style="margin-top:56px;font-size:1.4rem">Other kinds of business</h2><ul class="others">{more}</ul></div></section>
</main>'''
    return re.sub(r"<main.*</main>", lambda m: body, shell, flags=re.S)
def head(t, path, title, desc):
    e = html.escape
    t = re.sub(r"<title>.*?</title>", lambda m: f"<title>{e(title, False)}</title>", t, count=1)
    t = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m[1] + e(desc), t, count=1)
    t = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m[1] + e(desc), t, count=1)
    t = re.sub(r'(<link rel="canonical" href="|<meta property="og:url" content=")[^"]*', lambda m: m[1] + SITE + "/" + path, t)
    return t
def facts(path, t, name):
    org = {"@type": "Organization", "@id": SITE + "/#business", "name": "NexGenShift", "url": SITE + "/", "logo": SITE + "/assets/brand/nexgenshift-mark-96.png", "image": SITE + "/assets/brand/nexgenshift-og.png",
           "description": ABOUT, "email": "contact@nexgenshift.com", "areaServed": {"@type": "Country", "name": "United States"}, "knowsAbout": ["Website design", "Online booking", "Business automation", "Custom web apps"]}
    if SOCIAL: org["sameAs"] = list(SOCIAL.values())
    g = [org] if not path else []
    if not path: g.append({"@type": "WebSite", "@id": SITE + "/#site", "url": SITE + "/", "name": "NexGenShift", "publisher": {"@id": SITE + "/#business"}})
    if path:
        trail, at = [("Home", "")], ""
        for part in path.strip("/").split("/"):
            at += part + "/"; trail.append((name if at == path else NAMES.get(at, part), at))
        g.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + "/" + p} for i, (n, p) in enumerate(trail)]})
    if path.startswith(("services/", "solutions/")) and path.count("/") > 1:
        g.append({"@type": "Service", "name": name, "url": SITE + "/" + path, "description": html.unescape(re.search(r'name="description" content="([^"]*)', t)[1]), "provider": {"@type": "Organization", "@id": SITE + "/#business", "name": "NexGenShift", "url": SITE + "/"}, "areaServed": {"@type": "Country", "name": "United States"}})
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False).replace("</", "<\\/") + "</script>"
NAMES = {}
def main():
    shell = open("solutions/index.html").read()
    for k, d in KINDS.items():
        open(f"solutions/{k}/index.html", "w").write(head(page(k, d, shell), f"solutions/{k}/", d["title"], d["desc"]))
    # the overview leads to each page
    s = shell
    for k, d in KINDS.items():
        s = re.sub(rf'(id="{d["anchor"]}".*?<p class="cr-go">)(?:<a class="btn btn-ghost" href="[^"]*">[^<]*</a>)(?:<a href="/start/">[^<]*</a>)?', lambda m: m[1] + f'<a class="btn btn-ghost" href="/solutions/{k}/">See more for {d["short"][0].lower() + d["short"][1:]}</a><a href="/start/">Talk about your business</a>', s, count=1, flags=re.S)
    open("solutions/index.html", "w").write(s)
    files = {f[:-10]: open(f).read() for f in glob.glob("**/index.html", recursive=True)}
    live = {p: t for p, t in files.items() if 'http-equiv="refresh"' not in t and "noindex" not in t}
    for p, t in live.items(): NAMES[p] = html.unescape(re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)[1])).strip()
    NAMES.update({"services/": "Services", "solutions/": "Who we help", "portfolio/": "Our work", "pricing/": "Pricing", "about/": "About", "start/": "Start a project", "services/websites-apps/": "Websites and apps", "services/automation/": "Automation", "services/business-systems/": "Business systems", "services/data-dashboards/": "Data and dashboards", "services/cloud-infrastructure/": "Cloud hosting", "services/security/": "Security"})
    NAMES.update({f"solutions/{k}/": d["short"] for k, d in KINDS.items()})
    for p, t in live.items():
        if p in WORDS: t = head(t, p, *WORDS[p])
        t = re.sub(r'\n?<script type="application/ld\+json">.*?</script>', "", t, flags=re.S).replace("</head>", facts(p, t, NAMES[p]) + "\n</head>", 1)
        links = "".join(f'<a href="{html.escape(u)}" target="_blank" rel="noopener me">{n}</a>' for n, u in SOCIAL.items())
        t = re.sub(r'\n?\s*<div class="foot-social">.*?</div>', "", t, flags=re.S)
        if links: t = t.replace('<div class="foot-base">', f'<div class="foot-social">{links}</div>\n    <div class="foot-base">', 1)
        t = re.sub(r"premium\.css\?v=\w+", "premium.css?v=20261227s", t)
        open(p + "index.html", "w").write(t)
    order = re.findall(r"<loc>https://nexgenshift.com/(.*?)</loc>", open("sitemap.xml").read()); order = [p for p in order if p in live] + sorted(p for p in live if p not in order)
    open("sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{SITE}/{p}</loc></url>\n" for p in order) + "</urlset>\n")
    print(len(order), "pages listed")
if __name__ == "__main__": main()
