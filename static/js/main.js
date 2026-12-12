(function () {
  'use strict';

  // ---- Home: topic filters + search ---------------------------------------
  var grid = document.getElementById('grid');
  if (grid) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.card'));
    var chips = Array.prototype.slice.call(document.querySelectorAll('.filter[data-filter]'));
    var search = document.getElementById('search');
    var count = document.getElementById('post-count');
    var empty = document.getElementById('empty');
    var params = new URLSearchParams(location.search);
    var topic = params.get('topic') || 'all';
    if (!chips.some(function (c) { return c.dataset.filter === topic; })) topic = 'all';

    var apply = function () {
      var q = search ? (search.value || '').trim().toLowerCase() : '';
      var shown = 0;
      cards.forEach(function (card) {
        var ok = (topic === 'all' || card.dataset.topic === topic) &&
                 (!q || card.dataset.search.indexOf(q) !== -1);
        card.classList.toggle('is-hidden', !ok);
        if (ok) shown++;
      });
      chips.forEach(function (c) { c.classList.toggle('is-active', c.dataset.filter === topic); });
      if (count) count.textContent = shown;
      if (empty) empty.hidden = shown !== 0;
    };

    chips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        topic = chip.dataset.filter;
        var url = new URL(location.href);
        if (topic === 'all') url.searchParams.delete('topic'); else url.searchParams.set('topic', topic);
        history.replaceState(null, '', url);
        apply();
      });
    });
    if (search) search.addEventListener('input', apply);
    apply();
  }

  // ---- Animated covers: play on hover (desktop) or when in view (touch) ----
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var canHover = window.matchMedia('(hover: hover)').matches;
  // reduced motion only stops videos that start on their own (autoplay, scrolling
  // into view); hovering a card is the reader asking for it, so that still plays
  var play = function (v) {
    var p = v.play();
    if (p && p.then) p.then(function () { v.classList.add('is-playing'); }).catch(function () {});
    else v.classList.add('is-playing');
  };
  var pause = function (v) { v.pause(); v.classList.remove('is-playing'); };
  // hover/scroll videos always start from the beginning, and rewind when stopped
  var start = function (v) {
    if (!v.paused) return;                 // e.g. focusin right after mouseenter
    v.currentTime = 0;
    play(v);
  };
  var stop = function (v) { pause(v); v.currentTime = 0; };

  document.querySelectorAll('.card__video').forEach(function (v) {
    if (v.hasAttribute('data-autoplay') && !reduceMotion) {
      v.addEventListener('playing', function () { v.classList.add('is-playing'); });
      play(v);
      // if the browser blocked autoplay (e.g. power saving), hovering starts it
      v.closest('.feature').addEventListener('mouseenter', function () { if (v.paused) play(v); });
      return;
    }
    if (v.hasAttribute('data-autoplay')) { v.removeAttribute('autoplay'); v.pause(); }
    var card = v.closest('.card, .feature');
    if (canHover) {
      card.addEventListener('mouseenter', function () { start(v); });
      card.addEventListener('mouseleave', function () { stop(v); });
      card.addEventListener('focusin', function () { start(v); });
      card.addEventListener('focusout', function () { stop(v); });
    } else if (!reduceMotion && 'IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (e) { e.intersectionRatio > 0.6 ? start(v) : stop(v); });
      }, { threshold: [0, 0.6, 1] }).observe(card);
    }
  });

  // coming back with the Back button restores the page as it was (bfcache):
  // reset the hover videos so the next hover starts over
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    document.querySelectorAll('.card__video:not([data-autoplay])').forEach(stop);
  });

  if (reduceMotion) {
    document.querySelectorAll('.article__cover video').forEach(function (v) { v.pause(); });
  }

  // ---- Copy link ------------------------------------------------------------
  document.querySelectorAll('.share__copy').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!navigator.clipboard) return;
      navigator.clipboard.writeText(btn.dataset.url).then(function () {
        var status = btn.parentNode.querySelector('.share__status');
        btn.classList.add('is-copied');
        btn.title = 'Copied!';
        if (status) status.textContent = 'Link copied';
        setTimeout(function () {
          btn.classList.remove('is-copied');
          btn.title = 'Copy link';
          if (status) status.textContent = '';
        }, 1600);
      });
    });
  });

})();
