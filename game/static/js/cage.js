/* HamsterNest cage editor: drag placed items, place from the bag, pick up. */
(function () {
  'use strict';

  var HN = window.HN;
  var art = window.ItemArt;
  var hamsterArt = window.HamsterArt;
  var fmt = HN.t;
  var esc = HN.esc;
  var selectedCageId = null;
  var dragging = null;

  HN.isDragging = function () { return dragging !== null; };

  function cageList(state) {
    return state.cage_view || [];
  }

  function currentCage(state) {
    var cages = cageList(state);
    if (!cages.length) return null;
    var found = cages.find(function (c) { return c.id === selectedCageId; });
    if (!found) {
      found = cages[0];
      selectedCageId = found.id;
    }
    return found;
  }

  function clampX(value) { return Math.max(4, Math.min(96, value)); }
  function clampY(value) { return Math.max(8, Math.min(92, value)); }

  // -------------------------------------------------------------------------
  // Rendering
  // -------------------------------------------------------------------------
  function statsHtml(cage, state) {
    var rate = (window.APP_CONFIG && window.APP_CONFIG.comfortMoralePerHour) || 0.2;
    var value = Math.max(0, Math.min(100, Number(cage.cleanliness) || 0));
    var multiple = cageList(state).length > 1;
    var nameChip = multiple ? '' : '<span class="chip chip--cage-name">' + esc(cage.name) + '</span>';
    return nameChip +
      '<div class="cage-meter">' +
        '<span class="cage-meter__label">' + esc(fmt('cage.cleanliness')) + '</span>' +
        '<div class="stat__track cage-meter__track"><div class="stat__fill stat__fill--clean" style="width:' + value + '%"></div></div>' +
        '<span class="cage-meter__value">' + Math.round(value) + '</span>' +
      '</div>' +
      '<span class="chip chip--comfort" title="' + esc(fmt('cage.comfort_hint', { rate: rate })) + '">' +
        esc(fmt('cage.comfort', { value: cage.comfort })) + '</span>';
  }

  function placedItemHtml(item) {
    var pickupLabel = fmt('cage.pickup_aria', { name: item.name });
    return '<div class="cage-item" data-placed-id="' + item.id + '" data-slot="' + esc(item.slot || '') + '"' +
      ' style="left:' + item.x + '%; top:' + item.y + '%;" title="' + esc(item.name) + '">' +
      '<span class="cage-item__art">' + art.svg(item.icon) + '</span>' +
      '<button type="button" class="cage-item__remove" data-action="pickup" data-placed-id="' + item.id + '"' +
        ' aria-label="' + esc(pickupLabel) + '" title="' + esc(pickupLabel) + '">&times;</button>' +
    '</div>';
  }

  function renderStage(cage, state) {
    var itemsEl = document.getElementById('cage-items');
    var hamstersEl = document.getElementById('cage-hamsters');
    if (!itemsEl || !hamstersEl) return;

    if (!dragging) {
      itemsEl.innerHTML = cage.items.length
        ? cage.items.map(placedItemHtml).join('')
        : '<p class="cage__empty">' + esc(fmt('cage.empty_slot')) + '</p>';
    }

    var hamsters = (cage.hamster_ids || []).map(function (id) {
      return state.hamsters.find(function (h) { return h.id === id; });
    }).filter(Boolean);

    var signature = cage.id + '|' + hamsters.map(function (h) {
      return [h.id, h.coat, h.pattern, h.stage, h.sex, h.hat || '', h.accessory || ''].join(':');
    }).join(',');
    if (hamstersEl.dataset.signature !== signature) {
      if (!hamsters.length) {
        hamstersEl.innerHTML = '<p class="cage__empty cage__empty--hamsters">' + esc(fmt('cage.no_hamsters')) + '</p>';
      } else {
        hamstersEl.innerHTML = hamsters.map(function (h, index) {
          var left = hamsters.length === 1
            ? 50
            : 30 + (40 * index) / Math.max(1, hamsters.length - 1);
          return '<div class="cage-hamster" data-hamster-id="' + h.id + '" style="left:' + left + '%;">' +
            '<div class="hamster" data-role="hamster-anim">' + hamsterArt.svg(h, { suffix: 'cage' }) + '</div>' +
          '</div>';
        }).join('');
      }
      hamstersEl.dataset.signature = signature;
    }
    hamsters.forEach(function (h) {
      var holder = hamstersEl.querySelector('.cage-hamster[data-hamster-id="' + h.id + '"]');
      if (!holder) return;
      var anim = holder.querySelector('[data-role="hamster-anim"]');
      if (anim) HN.applyAnimation(anim, h);
    });
  }

  function renderTray(cage, state) {
    var tray = document.getElementById('cage-tray');
    if (!tray) return;
    var byId = {};
    var order = {};
    state.shop.forEach(function (item, index) {
      byId[item.id] = item;
      order[item.id] = index;
    });
    var ids = Object.keys(state.inventory).filter(function (id) {
      return state.inventory[id] > 0 && byId[id] && byId[id].kind === 'placeable';
    });
    ids.sort(function (a, b) { return order[a] - order[b]; });

    if (!ids.length) {
      tray.innerHTML = '<p class="empty">' + esc(fmt('cage.tray_empty')) +
        ' <a class="link" href="/shop">' + esc(fmt('cage.tray_shop_link')) + '</a></p>';
      return;
    }
    tray.innerHTML = '<div class="cage-tray__list">' + ids.map(function (id) {
      var item = byId[id];
      return '<div class="tray-item">' +
        '<span class="tray-item__art">' + art.svg(item.icon) + '</span>' +
        '<span class="tray-item__name">' + esc(item.name) + '</span>' +
        '<span class="tray-item__qty">' + esc(fmt('inventory.count', { count: state.inventory[id] })) + '</span>' +
        '<button type="button" class="btn btn--soft btn--small" data-action="place" data-item-id="' + esc(id) + '"' +
          ' aria-label="' + esc(fmt('cage.place_aria', { name: item.name })) + '"' +
          (HN.busy ? ' disabled' : '') + '>' + esc(fmt('cage.place')) + '</button>' +
      '</div>';
    }).join('') + '</div>';
  }

  function renderCage() {
    var state = HN.getState();
    if (!state) return;
    var cage = currentCage(state);
    var tabs = document.getElementById('cage-tabs');
    var statsEl = document.getElementById('cage-stats');
    if (!cage) {
      if (statsEl) statsEl.innerHTML = '';
      return;
    }
    var cages = cageList(state);
    if (tabs) {
      tabs.hidden = cages.length < 2;
      if (cages.length > 1) {
        tabs.innerHTML = cages.map(function (c) {
          var active = c.id === cage.id;
          return '<button type="button" class="tab' + (active ? ' is-active' : '') + '" role="tab"' +
            ' aria-selected="' + (active ? 'true' : 'false') + '" data-action="cage-tab" data-cage-id="' + c.id + '">' +
            esc(c.name) + '</button>';
        }).join('');
      } else {
        tabs.innerHTML = '';
      }
    }
    if (statsEl) statsEl.innerHTML = statsHtml(cage, state);
    renderStage(cage, state);
    renderTray(cage, state);
  }

  // -------------------------------------------------------------------------
  // Drag and drop
  // -------------------------------------------------------------------------
  function onPointerDown(event) {
    if (event.button !== undefined && event.button !== 0) return;
    if (event.target.closest('[data-action="pickup"]')) return;
    var el = event.target.closest('.cage-item');
    if (!el || dragging) return;
    var stage = document.getElementById('cage-stage');
    if (!stage) return;
    event.preventDefault();
    var rect = stage.getBoundingClientRect();
    dragging = {
      id: Number(el.dataset.placedId),
      el: el,
      stage: stage,
      rect: rect,
      pointerId: event.pointerId,
      moved: false,
      x: undefined,
      y: undefined
    };
    el.classList.add('is-dragging');
    if (el.setPointerCapture) {
      try { el.setPointerCapture(event.pointerId); } catch (err) { /* ignore */ }
    }
    el.addEventListener('pointermove', onPointerMove);
    el.addEventListener('pointerup', onPointerUp);
    el.addEventListener('pointercancel', onPointerCancel);
  }

  function onPointerMove(event) {
    if (!dragging || event.pointerId !== dragging.pointerId) return;
    var d = dragging;
    var x = clampX(((event.clientX - d.rect.left) / d.rect.width) * 100);
    var y = clampY(((event.clientY - d.rect.top) / d.rect.height) * 100);
    d.x = Math.round(x * 10) / 10;
    d.y = Math.round(y * 10) / 10;
    d.moved = true;
    d.el.style.left = d.x + '%';
    d.el.style.top = d.y + '%';
  }

  function endDrag() {
    var d = dragging;
    if (!d) return null;
    d.el.removeEventListener('pointermove', onPointerMove);
    d.el.removeEventListener('pointerup', onPointerUp);
    d.el.removeEventListener('pointercancel', onPointerCancel);
    d.el.classList.remove('is-dragging');
    dragging = null;
    return d;
  }

  async function onPointerUp(event) {
    if (!dragging || event.pointerId !== dragging.pointerId) return;
    var d = endDrag();
    if (!d.moved || d.x === undefined) return;
    try {
      var result = await HN.api('/api/cage-items/' + d.id, {
        method: 'PATCH',
        body: { x: d.x, y: d.y }
      });
      HN.setState(result.state);
      HN.render();
      HN.showToast(result.message);
    } catch (err) {
      HN.showToast(err.message || fmt('error.generic'), 'error');
      renderCage();
    }
  }

  function onPointerCancel(event) {
    if (!dragging || event.pointerId !== dragging.pointerId) return;
    endDrag();
    renderCage();
  }

  function setupDrag() {
    var container = document.getElementById('cage-items');
    if (container) {
      container.addEventListener('pointerdown', onPointerDown);
      container.addEventListener('dragstart', function (event) { event.preventDefault(); });
    }
  }

  // -------------------------------------------------------------------------
  // Actions
  // -------------------------------------------------------------------------
  HN.on('cage-tab', function (button) {
    selectedCageId = Number(button.dataset.cageId);
    renderCage();
  });

  HN.on('place', async function (button) {
    if (HN.busy || dragging) return;
    var state = HN.getState();
    var cage = currentCage(state);
    if (!cage) return;
    HN.busy = true;
    button.disabled = true;
    try {
      var result = await HN.api('/api/cages/' + cage.id + '/items', {
        method: 'POST',
        body: { item_id: button.dataset.itemId }
      });
      HN.busy = false;
      HN.setState(result.state);
      HN.render();
      HN.showToast(result.message);
    } catch (err) {
      HN.busy = false;
      HN.render();
      HN.showToast(err.message || fmt('error.generic'), 'error');
    }
  });

  HN.on('pickup', async function (button, event) {
    if (event) event.stopPropagation();
    if (HN.busy) return;
    HN.busy = true;
    try {
      var result = await HN.api('/api/cage-items/' + Number(button.dataset.placedId), {
        method: 'DELETE'
      });
      HN.busy = false;
      HN.setState(result.state);
      HN.render();
      HN.showToast(result.message);
    } catch (err) {
      HN.busy = false;
      HN.render();
      HN.showToast(err.message || fmt('error.generic'), 'error');
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', setupDrag);
  } else {
    setupDrag();
  }

  HN.page('cage', renderCage);
})();
