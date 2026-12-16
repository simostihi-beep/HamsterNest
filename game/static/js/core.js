/* HamsterNest shared browser core: state, API, actions, toast and animations. */
(function () {
  'use strict';

  var HN = window.HN || {};
  HN.pages = HN.pages || {};
  HN.actions = HN.actions || {};
  HN.state = null;
  HN.busy = false;
  HN.transient = new Map();
  HN.STAT_KEYS = ['hunger', 'thirst', 'energy', 'hygiene', 'morale', 'health'];
  HN.SEED_ICON = '<svg class="chip__icon" viewBox="0 0 24 24" aria-hidden="true">' +
    '<path d="M12 2c4.2 3.2 7 7.2 7 11.2A7 7 0 0 1 5 13.2C5 9.2 7.8 5.2 12 2z" fill="#B9783F"/>' +
    '<path d="M12 6.2c2.3 2.4 3.8 5 3.8 7.2a3.8 3.8 0 0 1-7.6 0c0-2.2 1.5-4.8 3.8-7.2z" fill="#E7B475"/></svg>';

  HN.esc = function (value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
    });
  };

  HN.t = function (key, params) {
    return window.t(key, params);
  };

  HN.api = async function (path, options) {
    var opts = Object.assign({ headers: {} }, options || {});
    if (opts.body !== undefined && typeof opts.body !== 'string') {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(opts.body);
    }
    var response;
    try {
      response = await fetch(path, opts);
    } catch (err) {
      throw { message: HN.t('error.network') };
    }
    var data = null;
    try {
      data = await response.json();
    } catch (err) {
      data = null;
    }
    if (!response.ok) {
      throw (data && data.error) ? data.error : { message: HN.t('error.generic') };
    }
    return data;
  };

  HN.showToast = function (message, kind) {
    var el = document.getElementById('toast');
    if (!el) return;
    el.textContent = message;
    el.className = 'toast is-visible' + (kind === 'error' ? ' toast--error' : '');
    clearTimeout(HN.showToast.timer);
    HN.showToast.timer = setTimeout(function () {
      el.className = 'toast';
    }, 3200);
  };

  HN.getState = function () { return HN.state; };
  HN.setState = function (next) { HN.state = next; };
  HN.isDragging = function () { return false; };
  HN.render = function () {};
  HN.on = function (action, handler) { HN.actions[action] = handler; };
  HN.page = function (name, renderFn) { HN.pages[name] = renderFn; };

  // -------------------------------------------------------------------------
  // Animations (shared by every page)
  // -------------------------------------------------------------------------
  HN.desiredAnimation = function (h) {
    var tr = HN.transient.get(h.id);
    if (tr) {
      if (tr.until > Date.now()) return tr.animation;
      HN.transient.delete(h.id);
    }
    if (h.sleeping) return 'sleeping';
    if (h.sick) return 'sick';
    return 'idle';
  };

  HN.animationName = function (h) {
    return 'hamster hamster--' + HN.desiredAnimation(h);
  };

  HN.applyAnimation = function (el, h) {
    var name = HN.animationName(h);
    if (el.className !== name) el.className = name;
  };

  HN.setTransient = function (h, animation, ms) {
    HN.transient.set(h.id, { animation: animation, until: Date.now() + ms });
    setTimeout(function () {
      var current = HN.transient.get(h.id);
      if (current && current.until <= Date.now()) {
        HN.transient.delete(h.id);
        HN.updateAllAnimations();
      }
    }, ms + 80);
  };

  HN.updateAllAnimations = function () {
    if (!HN.state) return;
    document.querySelectorAll('[data-role="hamster-anim"]').forEach(function (el) {
      var holder = el.closest('[data-hamster-id]');
      if (!holder) return;
      var id = Number(holder.dataset.hamsterId);
      var hamster = HN.state.hamsters.find(function (h) { return h.id === id; });
      if (hamster) HN.applyAnimation(el, hamster);
    });
  };

  document.addEventListener('click', function (event) {
    var el = event.target.closest('[data-action]');
    if (!el || el.disabled) return;
    var handler = HN.actions[el.dataset.action];
    if (handler) handler(el, event);
  });

  window.HN = HN;
})();
