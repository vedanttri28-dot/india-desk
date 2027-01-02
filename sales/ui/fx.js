// One thing only: the line under the open tab slides to the tab that was clicked. It answers a click and nothing else moves.
(() => {
  if (window.__plfx) return;
  window.__plfx = 1;
  const doc = document;
  function tabs() {
    const nav = doc.querySelector(".st-key-top_nav");
    if (!nav) return;
    let bar = nav.querySelector(":scope > .dk-ind");
    if (!bar) { bar = doc.createElement("i"); bar.className = "dk-ind"; nav.appendChild(bar); }
    const act = nav.querySelector('button[data-testid="stBaseButton-primary"]');
    if (!act) return;
    const nr = nav.getBoundingClientRect(), ar = act.getBoundingClientRect();
    bar.style.transform = `translate(${ar.left - nr.left}px, ${ar.bottom - nr.top - 2}px) scaleX(${ar.width})`;
  }
  let timer = 0;
  const tick = () => { clearTimeout(timer); timer = setTimeout(() => requestAnimationFrame(tabs), 120); };
  new MutationObserver(tick).observe(doc.body, { childList: true, subtree: true });
  addEventListener("resize", tick, { passive: true });
  tick();
})();
