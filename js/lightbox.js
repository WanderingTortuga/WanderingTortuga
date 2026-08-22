/* Wandering Tortuga Studio — specimen photo viewer.
   Small, dependency-free: swaps the main photo when a thumbnail is clicked,
   and opens a full-screen lightbox for a closer look. Click the lightbox
   image once to view it at full resolution with scroll/pinch zoom. */

document.addEventListener('DOMContentLoaded', function () {
  var mainPhoto = document.querySelector('.specimen-main-photo img');
  var mainWrap = document.querySelector('.specimen-main-photo');
  var thumbs = document.querySelectorAll('.thumb-strip button');
  var lightbox = document.querySelector('.lightbox');
  if (!mainPhoto || !lightbox) return;

  var lbImg = lightbox.querySelector('img');
  var closeBtn = lightbox.querySelector('.lightbox-close');

  function setActiveThumb(src) {
    thumbs.forEach(function (t) {
      t.classList.toggle('active', t.dataset.full === src);
    });
  }

  thumbs.forEach(function (btn) {
    btn.addEventListener('click', function () {
      mainPhoto.src = btn.dataset.full;
      mainPhoto.alt = btn.dataset.alt || mainPhoto.alt;
      setActiveThumb(btn.dataset.full);
    });
  });

  function openLightbox(src, alt) {
    lbImg.src = src;
    lbImg.alt = alt || '';
    lbImg.classList.remove('zoomed');
    lightbox.classList.add('open');
    document.body.style.overflow = 'hidden';
  }

  function closeLightbox() {
    lightbox.classList.remove('open');
    document.body.style.overflow = '';
    lbImg.classList.remove('zoomed');
  }

  mainWrap.addEventListener('click', function () {
    openLightbox(mainPhoto.src, mainPhoto.alt);
  });

  lbImg.addEventListener('click', function (e) {
    e.stopPropagation();
    lbImg.classList.toggle('zoomed');
  });

  closeBtn.addEventListener('click', closeLightbox);

  lightbox.addEventListener('click', function (e) {
    if (e.target === lightbox) closeLightbox();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && lightbox.classList.contains('open')) closeLightbox();
  });
});
