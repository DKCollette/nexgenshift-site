/* Home, pricing and start pages: carries the visitor's idea to the website builder, and sends requests to the intake. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var KEY = "ngs_idea", KIND = "ngs_kind";
  function keep(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }
  function take(k) { try { return sessionStorage.getItem(k) || ""; } catch (e) { return ""; } }
  function drop() { try { sessionStorage.removeItem(KEY); sessionStorage.removeItem(KIND); } catch (e) {} }
  function okEmail(v) { return /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(v); }
  function list(a) { return a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1]; }

  /* Home: the idea box */
  var idea = $("idea"), form = $("ideaForm");
  if (form) {
    idea.value = take(KEY);
    $("ideaChips").addEventListener("click", function (e) {
      var b = e.target.closest("[data-idea]");
      if (b) { idea.value = b.getAttribute("data-idea"); hint(false); idea.focus(); }
    });
    idea.addEventListener("input", function () { hint(false); });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var v = idea.value.trim();
      if (!v) { hint(true); idea.focus(); return; }
      keep(KEY, v); keep(KIND, "");
      location.href = form.getAttribute("action") + "#idea=" + encodeURIComponent(v); // after a #, so it is never sent to a server on the way
    });
  }
  function hint(bad) {
    var p = $("ideaHint");
    p.className = bad ? "bad" : "";
    p.textContent = bad ? "Tell us what you want to build first." : "Free to start. No card needed.";
  }

  /* "Talk to us" buttons remember which project was chosen */
  document.addEventListener("click", function (e) {
    var a = e.target.closest("a[data-kind]");
    if (a) keep(KIND, a.getAttribute("data-kind"));
  });

  /* Chat builder plans: monthly or yearly, and which plan someone is interested in */
  var plan = "";
  document.addEventListener("click", function (e) {
    var t = e.target.closest("[data-bill]"), p = e.target.closest("[data-plan]");
    if (p) plan = p.getAttribute("data-plan");
    if (!t) return;
    document.querySelectorAll("[data-bill]").forEach(function (b) { b.setAttribute("aria-pressed", b === t); });
    document.querySelectorAll("[data-m]").forEach(function (x) { x.textContent = x.getAttribute("data-" + t.getAttribute("data-bill")); });
  });

  /* Told when paid plans open */
  var early = $("earlyForm");
  if (early) early.addEventListener("submit", function (e) {
    e.preventDefault();
    if ($("ea-web").value) return;
    var name = $("ea-name").value.trim(), email = $("ea-email").value.trim(), need = [];
    if (name.length < 2) need.push("your name");
    if (!okEmail(email)) need.push("a valid email");
    if (need.length) return say("ea-msg", "Add " + list(need) + ".", true);
    send(early, "Saving…", {
      kind: "contact", subject: "Paid plans: tell me when they open | " + name, name: name, email: email,
      message: "Topic: Website builder paid plans" + (plan ? "\nPlan of interest: " + plan : "") + "\n\nPlease tell me when paid plans open.", source: "early-access"
    }, function () { early.querySelector(".join").hidden = true; say("ea-msg", "You’re on the list. We’ll email you when paid plans open.", false); },
       function (t) { say("ea-msg", t, true); });
  });
  function say(id, text, bad) { var m = $(id); m.textContent = text; m.className = "msg " + (bad ? "bad" : "good"); m.hidden = false; }

  /* Start page */
  var pf = $("projectForm");
  if (pf) {
    $("pf-idea").value = take(KEY);
    var k = take(KIND);
    try { k = k || { websites: "website", webapps: "custom", webapp: "custom", mobileapps: "custom", automation: "automation", data: "other", cloud: "other", business: "other", systems: "other", security: "other" }[(new URLSearchParams(location.search).get("service") || "").toLowerCase()] || ""; } catch (e) {}
    if (k) $("pf-kind").value = k;
    if (!$("pf-kind").value) $("pf-kind").value = "unsure";
    pf.addEventListener("submit", function (e) {
      e.preventDefault();
      if ($("pf-web").value) return;
      var v = function (id) { return $(id).value.trim(); }, sel = $("pf-kind"), type = sel.options[sel.selectedIndex].text;
      var need = [], first = null;
      function miss(id, text) { need.push(text); $(id).setAttribute("aria-invalid", "true"); first = first || $(id); }
      ["pf-idea", "pf-name", "pf-email"].forEach(function (id) { $(id).removeAttribute("aria-invalid"); });
      if (v("pf-idea").length < 10) miss("pf-idea", "a sentence about what you need");
      if (v("pf-name").length < 2) miss("pf-name", "your name");
      if (!okEmail(v("pf-email"))) miss("pf-email", "a valid email");
      if (need.length) { fail("Add " + list(need) + "."); first.focus(); return; }
      $("pf-err").hidden = true;
      var offer = window.NGS_LAUNCH_OFFER && !/custom|other|unsure/.test(sel.value) ? "\nLaunch price shown: yes" : "";
      send(pf, "Sending…", {
        kind: "consultation", subject: "Consultation Request: " + type + " | " + v("pf-name"), name: v("pf-name"), email: v("pf-email"),
        message: "Project: " + type + "\nBusiness: " + (v("pf-business") || "Not given") + "\nPhone: " + (v("pf-phone") || "Not given") + offer + "\n\n" + v("pf-idea"),
        source: "contact-form"
      }, function (d) {
        drop(); pf.hidden = true;
        $("pf-ref").textContent = "We’ll reply within 2 business days" + (d.trackingId ? ". Your reference is " + d.trackingId : "") + ".";
        $("pf-sent").hidden = false; $("pf-sent").focus();
      }, fail);
    });
  }
  function fail(t) { var p = $("pf-err"); p.textContent = t; p.hidden = false; }

  function send(f, busy, body, done, bad) {
    var b = f.querySelector("[type=submit]"), was = b.textContent;
    f.idem = f.idem || (window.NGSIntake ? NGSIntake.uuid() : "");
    b.disabled = true; b.textContent = busy;
    (window.NGSIntake ? NGSIntake.send(body, f.idem) : Promise.reject(new Error("offline"))).then(done, function (err) {
      var why = err && err.details && err.details.length ? " (" + err.details.join("; ") + ")" : "";
      f.idem = "";
      bad("Your message didn’t send" + why + ". Try again, or email contact@nexgenshift.com.");
    }).then(function () { b.disabled = false; b.textContent = was; });
  }

  /* The AI guide loads only when asked for */
  var g = $("openGuide");
  if (g) g.addEventListener("click", function () {
    var url = "https://api.nexgenshift.com/guided.html", box = $("guideBox");
    if (!box.firstChild) {
      var i = document.createElement("iframe");
      i.src = url; i.title = "AI project guide"; i.allow = "clipboard-write";
      i.style.cssText = "width:100%;height:78vh;min-height:620px;border:1px solid var(--line);border-radius:18px;background:#fff";
      var p = document.createElement("p"), a = document.createElement("a");
      p.style.marginTop = "10px"; a.href = url; a.target = "_blank"; a.rel = "noopener"; a.textContent = "Open the guide in a new tab";
      p.appendChild(a); box.appendChild(i); box.appendChild(p);
    }
    box.hidden = false; g.hidden = true;
  });
})();
