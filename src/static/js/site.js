/* Giuseppe Coluccio — slideshow + gallery lightbox. No dependencies. */
(() => {
	"use strict";

	const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

	/* ------------------------------------------------------------------ */
	/* Home slideshow                                                      */
	/* ------------------------------------------------------------------ */
	const slideshow = document.querySelector("[data-slideshow]");
	if (slideshow) {
		const slides = Array.from(slideshow.querySelectorAll("[data-slide]"));
		const dots = Array.from(slideshow.querySelectorAll(".slideshow__dot"));
		const delay = 4500;
		let index = 0;
		let timer = null;
		let paused = false;

		const show = (next) => {
			index = (next + slides.length) % slides.length;
			slides.forEach((slide, i) => {
				slide.classList.toggle("is-active", i === index);
				slide.setAttribute("aria-hidden", i === index ? "false" : "true");
			});
			dots.forEach((dot, i) => {
				dot.classList.toggle("is-active", i === index);
				dot.setAttribute("aria-current", i === index ? "true" : "false");
			});
		};

		const stop = () => {
			if (timer) window.clearTimeout(timer);
			timer = null;
		};

		const schedule = () => {
			stop();
			if (paused || reduceMotion || document.hidden) return;
			timer = window.setTimeout(() => {
				show(index + 1);
				schedule();
			}, delay);
		};

		const pause = () => {
			paused = true;
			stop();
		};

		const resume = () => {
			paused = false;
			schedule();
		};

		show(0);
		schedule();

		dots.forEach((dot, i) => {
			dot.addEventListener("click", () => {
				show(i);
				schedule();
			});
		});

		slideshow.addEventListener("pointerenter", pause);
		slideshow.addEventListener("pointerleave", resume);
		slideshow.addEventListener("focusin", pause);
		slideshow.addEventListener("focusout", resume);
		document.addEventListener("visibilitychange", () => {
			if (document.hidden) stop();
			else schedule();
		});
	}

	/* ------------------------------------------------------------------ */
	/* Gallery lightbox                                                    */
	/* ------------------------------------------------------------------ */
	const dialog = document.getElementById("lightbox");
	const links = Array.from(document.querySelectorAll(".tile__link"));
	if (!dialog || !links.length) return;

	const image = dialog.querySelector("[data-lightbox-image]");
	const title = dialog.querySelector("[data-lightbox-title]");
	const counter = dialog.querySelector("[data-lightbox-counter]");
	const btnPrev = dialog.querySelector("[data-lightbox-prev]");
	const btnNext = dialog.querySelector("[data-lightbox-next]");
	const btnClose = dialog.querySelector("[data-lightbox-close]");

	let current = 0;

	const preload = (i) => {
		const link = links[(i + links.length) % links.length];
		if (!link) return;
		const img = new Image();
		img.src = link.dataset["800"] || link.href;
	};

	const show = (i) => {
		current = (i + links.length) % links.length;
		const link = links[current];
		const full = link.dataset["1600"] || link.href;
		const medium = link.dataset["800"] || full;

		image.classList.remove("is-ready");
		image.width = Number(link.dataset.w) || image.width;
		image.height = Number(link.dataset.h) || image.height;
		image.alt = link.getAttribute("aria-label").replace(/: ingrandisci$/, "");
		image.sizes = "min(96vw, 82vh)";
		image.srcset = `${medium} 800w, ${full} 1600w`;
		image.src = medium;

		title.textContent = link.dataset.title || "";
		counter.textContent = `${current + 1} / ${links.length}`;

		preload(current + 1);
		preload(current - 1);
	};

	const open = (i) => {
		show(i);
		if (typeof dialog.showModal === "function") dialog.showModal();
		else dialog.setAttribute("open", "");
		btnClose.focus({ preventScroll: true });
	};

	const close = () => {
		if (typeof dialog.close === "function") dialog.close();
		else dialog.removeAttribute("open");
	};

	links.forEach((link, i) => {
		link.addEventListener("click", (event) => {
			event.preventDefault();
			open(i);
		});
	});

	image.addEventListener("load", () => image.classList.add("is-ready"));
	image.addEventListener("error", () => image.classList.remove("is-ready"));

	btnPrev.addEventListener("click", () => show(current - 1));
	btnNext.addEventListener("click", () => show(current + 1));
	btnClose.addEventListener("click", close);

	dialog.addEventListener("click", (event) => {
		if (event.target.closest("img, button, .lightbox__bar")) return;
		close();
	});

	dialog.addEventListener("keydown", (event) => {
		if (event.key === "ArrowLeft") {
			event.preventDefault();
			show(current - 1);
		} else if (event.key === "ArrowRight") {
			event.preventDefault();
			show(current + 1);
		}
	});

	// Swipe on touch devices
	let touchX = null;
	let touchY = null;
	dialog.addEventListener(
		"touchstart",
		(event) => {
			if (event.touches.length !== 1) return;
			touchX = event.touches[0].clientX;
			touchY = event.touches[0].clientY;
		},
		{ passive: true }
	);
	dialog.addEventListener(
		"touchend",
		(event) => {
			if (touchX === null) return;
			const dx = event.changedTouches[0].clientX - touchX;
			const dy = event.changedTouches[0].clientY - touchY;
			touchX = touchY = null;
			if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) {
				show(current + (dx < 0 ? 1 : -1));
			}
		},
		{ passive: true }
	);
})();
