/* The builder at work: real builds, sped up. Each picture is what our builder made at that step.
   Everything on screen is worked out from one clock, t, so it can be paused, replayed and tested. */
(function () {
  "use strict";
  var S = {"salon":{"name":"Willow & Comb","site":"willow-and-comb","idea":"A website for my hair salon, with our services, prices and photos","ask":"Add a price list, grouped by service","h":2342,"sec":[710,869],"hero":572,"parts":[[0,0,1000,59],[15,115,459,307],[15,78,459,24],[15,442,434,56],[15,521,127,47],[159,521,161,47],[502,73,483,499]]},"restaurant":{"name":"Marlow Street Kitchen","site":"marlow-street-kitchen","idea":"A restaurant website with our menu, opening hours and catering","ask":"Add a catering section that explains group sizes","h":4319,"sec":[2717,840],"hero":628,"parts":[[0,0,1000,63],[50,162,447,273],[50,122,172,26],[50,452,384,51],[50,523,172,44],[233,523,170,44],[525,132,425,425]]},"plumber":{"name":"Northline Plumbing","site":"northline-plumbing","idea":"A website for my plumbing business where people can ask for a quote","ask":"Add a section where people can ask for a quote","h":2849,"sec":[1294,792],"hero":688,"parts":[[0,0,1000,64],[17,144,421,347],[17,105,213,24],[17,537,421,54],[17,610,173,44],[200,610,151,44],[469,140,514,481]]},"cleaner":{"name":"Brightside Cleaning","site":"brightside-cleaning","idea":"A website for my cleaning business, with our services, areas and how to get a quote","ask":"Add a comparison of the three cleans","h":2953,"sec":[1365,825],"hero":579,"parts":[[0,0,1000,61],[60,140,469,252],[60,102,469,25],[60,412,461,54],[60,490,181,47],[258,490,157,47],[556,134,384,371]]}};
  var box = document.getElementById("live"); if (!box) return;
  var $ = function (q) { return box.querySelector(q); }, W = 1000, END = 13.6;
  var still = matchMedia("(prefers-reduced-motion: reduce)");
  var view = $(".lv-view"), page = $(".lv-page"), light = $(".lv-light"), dark = $(".lv-dark"), svg = $("svg"), chat = $(".lv-chat ol"), btn = $(".lv-btn"), addr = $(".lv-addr"), sum = $(".lv-sum b");
  var cur = null, t = 0, last = 0, run = false, raf = 0, parts = [], lines = [], says = [], a, s, b, seen = false, turn = 0;
  var clamp = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; }, at = function (from, to) { return clamp((t - from) / (to - from)); };
  var ease = function (x) { return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }, out = function (x) { return 1 - Math.pow(1 - x, 3); };
  function div(img, y, h) { var d = document.createElement("div"); d.style.cssText = "height:" + h + "px;background:url(" + img + ") 0 -" + y + "px/1000px auto no-repeat"; return d; }
  function load(name) {
    var d = S[name], img = "/assets/live/" + name + ".webp", mine = ++turn;
    var get = function (src) { return new Promise(function (ok, no) { var i = new Image(); i.onload = ok; i.onerror = no; i.src = src; }); };
    return Promise.all([get(img), get("/assets/live/" + name + "-dark.webp")]).then(function () {
      if (mine !== turn) return;
      cur = d; light.textContent = dark.textContent = svg.textContent = chat.textContent = ""; parts = []; lines = []; says = [];
      a = div(img, 0, d.sec[0]); s = div(img, d.sec[0], d.sec[1]); b = div(img, d.sec[0] + d.sec[1], d.h - d.sec[0] - d.sec[1]); light.append(a, s, b);
      dark.append(div("/assets/live/" + name + "-dark.webp", 0, d.h));
      svg.setAttribute("viewBox", "0 0 1000 " + d.hero); svg.style.height = d.hero + "px";
      d.parts.forEach(function (r) {
        var p = document.createElement("div"); p.className = "lv-part"; p.style.cssText = "left:" + r[0] + "px;top:" + r[1] + "px;width:" + r[2] + "px;height:" + r[3] + "px;background:url(" + img + ") -" + r[0] + "px -" + r[1] + "px/1000px auto no-repeat"; $(".lv-parts").append(p); parts.push(p);
        var l = document.createElementNS("http://www.w3.org/2000/svg", "rect"); [["x", r[0] + 3], ["y", r[1] + 3], ["width", Math.max(4, r[2] - 6)], ["height", Math.max(4, r[3] - 6)], ["rx", 10], ["pathLength", 1]].forEach(function (k) { l.setAttribute(k[0], k[1]); }); svg.append(l); lines.push(l);
      });
      [[.1, 1, d.idea], [3.7, 0, "Here’s your first version.", 10], [5, 1, d.ask], [8, 0, "Added, in the same style.", 3], [9.2, 1, "Make the site darker"], [11.2, 0, "Done, on every page.", 1]].forEach(function (m) {
        var li = document.createElement("li"); li.className = m[1] ? "me" : ""; li.textContent = m[2];
        if (m[3]) { var c = document.createElement("span"); c.textContent = m[3] + (m[3] === 1 ? " credit" : " credits"); li.append(c); }
        chat.append(li); says.push([m[0], li, m[3] || 0]);
      });
      addr.textContent = d.site + ".sites.nexgenshift.com"; box.setAttribute("data-ready", "");
      t = END; draw(); fit();   // the finished site shows until the build plays
    });
  }
  var scale = 1;
  function fit() { scale = view.clientWidth / W; page.style.transform = "scale(" + scale + ")"; svg.style.strokeWidth = 2.5 / scale; draw(); }
  function draw() {
    if (!cur) return;
    var high = view.clientHeight / scale, open = ease(at(6.8, 7.9)), full = at(3.5, 3.6) === 1;
    parts.forEach(function (p, i) { var x = out(at(2.2 + i * .14, 2.8 + i * .14)); p.style.opacity = full ? 0 : x; p.style.clipPath = "inset(0 0 " + (100 - 100 * x) + "% 0)"; });
    lines.forEach(function (l, i) { l.style.strokeDashoffset = 1 - ease(at(1 + i * .13, 1.7 + i * .13)); l.style.opacity = t < 1 + i * .13 ? 0 : 1 - at(2.6 + i * .14, 3 + i * .14); });
    light.style.opacity = full ? 1 : 0; s.style.height = cur.sec[1] * open + "px";
    var to = Math.max(0, cur.sec[0] - Math.max(40, (high - cur.sec[1]) / 2)), y = to * ease(at(5.7, 6.9)) * (1 - ease(at(12, 13.4)));
    page.style.top = -y * scale + "px";
    var w = ease(at(9.9, 11.1)); dark.style.clipPath = w === 1 ? "none" : "circle(" + w * 1250 + "px at 0px " + (y + high * .5) + "px)"; dark.style.visibility = w ? "visible" : "hidden";
    var used = 0; says.forEach(function (m) { var x = out(at(m[0], m[0] + .35)); m[1].style.opacity = x; m[1].style.transform = "translateY(" + (1 - x) * 14 + "px)"; m[1].style.display = t < m[0] ? "none" : ""; if (t >= m[0]) used += m[2]; });
    sum.textContent = used; chat.scrollTop = chat.scrollHeight;
    btn.textContent = run ? "Pause" : t >= END && (seen || still.matches) ? "Play again" : "Play"; box.setAttribute("data-t", t.toFixed(2));
  }
  function tick(now) { if (!run) return; t = Math.min(END, t + Math.min(.05, (now - last) / 1000)); last = now; if (t >= END) run = false; draw(); if (run) raf = requestAnimationFrame(tick); }
  function play() { if (!cur || still.matches && t < END) return; if (t >= END) t = 0; cancelAnimationFrame(raf); run = true; last = performance.now(); raf = requestAnimationFrame(tick); draw(); }
  function stop() { run = false; draw(); }
  btn.addEventListener("click", function () { if (run) return stop(); if (t >= END) t = 0; run = true; last = performance.now(); raf = requestAnimationFrame(tick); draw(); });
  document.querySelectorAll("#ideaChips [data-live]").forEach(function (c) { c.addEventListener("click", function () { run = false; $(".lv-parts").textContent = ""; load(c.getAttribute("data-live")).then(function () { if (!still.matches) { t = 0; play(); } }, function () {}); }); });
  addEventListener("resize", fit);
  document.addEventListener("visibilitychange", function () { last = performance.now(); });
  var near = new IntersectionObserver(function (e) { if (e[0].isIntersecting) { near.disconnect(); load(box.getAttribute("data-first")).then(function () { go.observe(view); }, function () {}); } }, { rootMargin: "500px" });
  var go = new IntersectionObserver(function (e) { if (e[0].isIntersecting && !seen && !still.matches) { seen = true; play(); } else if (!e[0].isIntersecting && run) stop(); }, { threshold: .35 });
  near.observe(box);
  window.ngsLive = { seek: function (x) { run = false; t = x; draw(); }, load: load };
})();
