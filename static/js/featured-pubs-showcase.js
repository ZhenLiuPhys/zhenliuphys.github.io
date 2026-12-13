(() => {
  const gallery = document.getElementById("featured-pub-showcase");
  const dialog = document.getElementById("pub-figure-lightbox");
  if (!gallery || !dialog) return;

  const image = dialog.querySelector("#pub-figure-lightbox-img");
  const caption = dialog.querySelector("figcaption");
  const original = dialog.querySelector(".selected-figure-original");
  let opener;
  gallery.addEventListener("click", event => {
    const trigger = event.target.closest("[data-pub-figure-img]");
    if (!trigger) return;

    opener = trigger;
    const entry = trigger.closest("article");
    const paperName = entry.querySelector(".pub-gallery-title a");
    const title = dialog.querySelector("h2");
    title.replaceChildren(...Array.from(paperName.childNodes, node => node.cloneNode(true)));
    image.src = trigger.dataset.fullSrc;
    image.alt = trigger.querySelector("img").alt;
    const figureCaption = entry.querySelector("figcaption");
    caption.replaceChildren();
    if (figureCaption) caption.append(...Array.from(figureCaption.childNodes, node => node.cloneNode(true)));
    original.href = trigger.dataset.fullSrc;
    dialog.showModal();
  });

  dialog.querySelector("#pub-figure-lightbox-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  });
  dialog.addEventListener("close", () => opener?.focus({preventScroll: true}));
})();
