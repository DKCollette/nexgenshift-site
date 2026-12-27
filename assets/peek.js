/* Our work: opens a website's whole home page, growing out of its picture. */
(function () {
  "use strict";
  var d = document.getElementById("peek"); if (!d || !d.showModal) return;
  var box = d.querySelector(".pk-page"), from = null, still = matchMedia("(prefers-reduced-motion: reduce)");
  function grow(back) {
    var a = from.getBoundingClientRect(), b = d.getBoundingClientRect(), s = a.width / b.width;
    var small = { transform: "translate(" + (a.left + a.width / 2 - b.left - b.width / 2) + "px," + (a.top - b.top) + "px) scale(" + s + ")", clipPath: "inset(0 0 " + Math.max(0, 100 - a.height / s / b.height * 100) + "% 0 round 24px)" }, big = { transform: "none", clipPath: "inset(0 0 0% 0 round 20px)" };
    return d.animate(back ? [big, small] : [small, big], { duration: still.matches ? 0 : back ? 260 : 420, easing: "cubic-bezier(.2,.8,.2,1)" });
  }
  document.querySelectorAll(".peek").forEach(function (b) {
    b.addEventListener("click", function () {
      from = b.querySelector("img"); var n = b.getAttribute("data-name"), i = new Image();
      d.querySelector("#peekName").textContent = n; i.alt = "The whole home page of the " + n + " website"; i.src = "/assets/portfolio/pages/" + b.getAttribute("data-page") + ".webp";
      box.textContent = ""; box.append(i); d.showModal(); box.scrollTop = 0; grow();
    });
  });
  function shut() { if (!d.open) return; grow(true).finished.then(function () { d.close(); }); }
  document.getElementById("peekClose").addEventListener("click", shut);
  d.addEventListener("cancel", function (e) { e.preventDefault(); shut(); });
  d.addEventListener("click", function (e) { if (e.target === d) shut(); });
})();
