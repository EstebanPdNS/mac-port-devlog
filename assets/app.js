// Menu-style keyboard navigation on the index, pager keys and a lightbox on posts.
(() => {
  const items = [...document.querySelectorAll(".menu .item")];
  if (items.length) {
    let i = 0;
    const select = (n) => {
      items[i]?.classList.remove("sel");
      i = (n + items.length) % items.length;
      items[i].classList.add("sel");
      items[i].scrollIntoView({ block: "nearest", behavior: "smooth" });
    };
    if (matchMedia("(min-width: 760px)").matches) items[0].classList.add("sel");
    items.forEach((el, n) => el.addEventListener("mouseenter", () => select(n)));
    addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { e.preventDefault(); select(i + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); select(i - 1); }
      else if (e.key === "Enter") location.href = items[i].href;
    });
  }

  const box = document.querySelector(".lightbox");
  if (box) {
    const img = box.querySelector("img");
    document.querySelectorAll("[data-lightbox]").forEach((a) => a.addEventListener("click", (e) => {
      e.preventDefault(); img.src = a.href; box.hidden = false;
    }));
    box.addEventListener("click", () => { box.hidden = true; img.removeAttribute("src"); });
  }

  addEventListener("keydown", (e) => {
    if (box && !box.hidden && e.key === "Escape") { box.hidden = true; return; }
    const pager = document.querySelectorAll(".pager a");
    if (!pager.length) return;
    if (e.key === "Escape") location.href = "../index.html";
    if (e.key === "ArrowLeft" && pager[0]) location.href = pager[0].href;
    if (e.key === "ArrowRight" && pager[1]) location.href = pager[1].href;
  });
})();
