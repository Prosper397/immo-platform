/*
 * Améliorations progressives : chaque page reste utilisable sans ce fichier.
 * JavaScript natif, sans bibliothèque ni compilation.
 */
"use strict";

/* Toasts : fermeture manuelle, ou automatique hors erreurs et hors lecture. */
function setupToasts() {
  for (const toast of document.querySelectorAll(".toast")) {
    const close = () => {
      toast.classList.add("is-leaving");
      setTimeout(() => toast.remove(), 350);
    };
    toast.querySelector(".toast__close").addEventListener("click", close);
    if (toast.getAttribute("role") === "alert") continue;

    let timer = setTimeout(close, 6000);
    const pause = () => clearTimeout(timer);
    const resume = () => {
      clearTimeout(timer);
      timer = setTimeout(close, 3000);
    };
    toast.addEventListener("pointerenter", pause);
    toast.addEventListener("focusin", pause);
    toast.addEventListener("pointerleave", resume);
    toast.addEventListener("focusout", resume);
  }
}

/* Menus : fermés par un clic à l'extérieur ou par Échap. */
function setupMenus() {
  const openMenus = () => document.querySelectorAll(".menu[open]");
  document.addEventListener("click", (event) => {
    for (const menu of openMenus()) {
      if (!menu.contains(event.target)) menu.open = false;
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    for (const menu of openMenus()) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
}

/* Suppression : confirmée dans une modale. Sans JavaScript, le lien mène à la
   page de confirmation, qui envoie le même formulaire POST. */
function setupConfirmations() {
  const modal = document.getElementById("confirm-modal");
  if (!modal) return;
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-confirm]");
    if (!link) return;
    event.preventDefault();
    modal.querySelector("[data-confirm-text]").textContent = link.dataset.confirm;
    modal.querySelector("form").action = link.href;
    modal.showModal();
  });
}

/* Boutons « fermer » et clic sur le fond de toute modale. */
function setupModals() {
  for (const modal of document.querySelectorAll("dialog")) {
    modal.addEventListener("click", (event) => {
      if (event.target === modal || event.target.closest("[data-close]")) modal.close();
    });
  }
}

/* Galerie : les vignettes changent la photo, qui s'ouvre en grand. */
function setupGallery() {
  const gallery = document.querySelector("[data-gallery]");
  if (!gallery) return;
  const main = gallery.querySelector(".gallery__main");
  const image = main.querySelector("img");
  const modal = document.getElementById("photo-modal");

  for (const thumb of gallery.querySelectorAll(".gallery__thumb")) {
    thumb.addEventListener("click", (event) => {
      event.preventDefault();
      image.src = thumb.href;
      image.alt = thumb.dataset.alt;
      main.href = thumb.href;
      gallery.querySelector('[aria-current="true"]')?.removeAttribute("aria-current");
      thumb.setAttribute("aria-current", "true");
    });
  }
  main.addEventListener("click", (event) => {
    event.preventDefault();
    const large = modal.querySelector("img");
    large.src = main.href;
    large.alt = image.alt;
    modal.showModal();
  });
}

/* Reflet d'attente, uniquement pour les photos pas encore reçues. */
function setupImageLoading() {
  for (const image of document.querySelectorAll(".media img")) {
    if (image.complete) continue;
    const frame = image.closest(".media");
    const done = () => frame.classList.remove("is-loading");
    frame.classList.add("is-loading");
    image.addEventListener("load", done, { once: true });
    image.addEventListener("error", done, { once: true });
  }
}

/* Aperçu d'une photo choisie, avant l'envoi. */
function setupPhotoPreviews() {
  for (const field of document.querySelectorAll(".photo-field")) {
    const input = field.querySelector('input[type="file"]');
    input.addEventListener("change", () => {
      const file = input.files[0];
      const frame = field.querySelector(".media");
      if (!file || !file.type.startsWith("image/")) return;
      const preview = new Image();
      preview.alt = "Aperçu de la photo choisie";
      preview.src = URL.createObjectURL(file);
      preview.addEventListener("load", () => URL.revokeObjectURL(preview.src), { once: true });
      frame.classList.remove("media--empty");
      frame.replaceChildren(preview);
    });
  }
}

/* Attente : le bouton utilisé tourne, les résultats filtrés se voilent. */
function setupLoadingStates() {
  document.addEventListener("submit", (event) => {
    if (event.defaultPrevented) return;
    (event.submitter ?? event.target.querySelector(".btn"))?.setAttribute("aria-busy", "true");
    if (event.target.matches("[data-filters]")) {
      document.getElementById("resultats")?.setAttribute("aria-busy", "true");
    }
  });
  /* Retour arrière : la page peut revenir telle quelle depuis le cache. */
  window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    for (const element of document.querySelectorAll('[aria-busy="true"]')) {
      element.removeAttribute("aria-busy");
    }
  });
}

setupToasts();
setupMenus();
setupConfirmations();
setupModals();
setupGallery();
setupImageLoading();
setupPhotoPreviews();
setupLoadingStates();
