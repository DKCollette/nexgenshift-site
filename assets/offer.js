/* The launch offer: 90% off a team build for the first 10 customers who approve a quote.
   When the 10th customer has approved, change true to false. Every page then shows the regular prices. */
window.NGS_LAUNCH_OFFER = true;
if (!window.NGS_LAUNCH_OFFER) document.documentElement.classList.add("offer-over");
