/* HamsterNest app: HUD, home, hamster care, daily gift and polling. */
(function () {
  'use strict';

  var HN = window.HN;
  var t = HN.t;
  var esc = HN.esc;
  var fmt = HN.t;
  var art = window.HamsterArt;
  var STAT_KEYS = HN.STAT_KEYS;
  var CARE_ACTIONS = ['water', 'pet', 'play', 'sleep', 'clean'];
  var CATEGORY_ORDER = { food: 0, care: 1, cage: 2, toys: 3, accessories: 4 };
  var page = document.body.dataset.page;
  var pollMs = ((window.APP_CONFIG && window.APP_CONFIG.pollSeconds) || 5) * 1000;

  // -------------------------------------------------------------------------
  // HTML builders
  // -------------------------------------------------------------------------
  function lookSignature(h) {
    return [h.coat, h.pattern, h.stage, h.sex, h.sick ? 1 : 0, h.sleeping ? 1 : 0, h.hat || '', h.accessory || ''].join('|');
  }

  function tagsHtml(h, showStage) {
    var parts = [];
    parts.push('<span class="tag tag--sex tag--' + esc(h.sex) + '">' + esc(fmt('hamster.sex.' + h.sex)) + '</span>');
    parts.push('<span class="tag">' + esc(fmt('hamster.coat.' + h.coat)) + '</span>');
    parts.push('<span class="tag">' + esc(fmt('hamster.pattern.' + h.pattern)) + '</span>');
    parts.push('<span class="tag tag--personality" title="' + esc(fmt('personality.' + h.personality + '.desc')) + '">' +
      esc(fmt('hamster.personality.' + h.personality)) + '</span>');
    if (showStage) {
      parts.push('<span class="tag tag--stage">' + esc(fmt('hamster.stage.' + h.stage)) + '</span>');
    }
    return parts.join('');
  }

  function statRowsHtml(stats) {
    return STAT_KEYS.map(function (key) {
      var value = Math.max(0, Math.min(100, Number(stats[key]) || 0));
      return '<div class="stat stat--' + key + '" data-stat="' + key + '">' +
        '<div class="stat__head"><span class="stat__name">' + esc(fmt('stat.' + key)) + '</span>' +
        '<span class="stat__value" data-role="stat-value">' + Math.round(value) + '</span></div>' +
        '<div class="stat__track"><div class="stat__fill" data-role="stat-fill" style="width:' + value + '%"></div></div>' +
        '</div>';
    }).join('');
  }

  function updateStatRows(scope, stats) {
    STAT_KEYS.forEach(function (key) {
      var row = scope.querySelector('.stat[data-stat="' + key + '"]');
      if (!row) return;
      var value = Math.max(0, Math.min(100, Number(stats[key]) || 0));
      var fill = row.querySelector('[data-role="stat-fill"]');
      var label = row.querySelector('[data-role="stat-value"]');
      if (fill) fill.style.width = value + '%';
      if (label) label.textContent = Math.round(value);
      row.classList.toggle('is-low', value < 25);
    });
  }

  function shelterCardHtml(offer, player) {
    var canAdopt = player.space_left > 0 && player.seeds >= offer.cost;
    var free = offer.cost === 0;
    var label;
    if (player.space_left <= 0) label = fmt('adopt.no_space');
    else if (!canAdopt) label = fmt('adopt.cannot_afford', { cost: offer.cost });
    else if (free) label = fmt('adopt.button_free');
    else label = fmt('adopt.button_paid', { cost: offer.cost });

    return '<article class="card pet-card shelter-card" data-slot="' + offer.slot + '">' +
      '<div class="pet-card__stage">' +
        '<div class="hamster hamster--idle">' + art.svg(offer) + '</div>' +
        (free ? '<span class="ribbon">' + esc(fmt('adopt.free_tag')) + '</span>' : '') +
      '</div>' +
      '<div class="pet-card__body">' +
        '<h3 class="pet-card__name">' + esc(offer.name) + '</h3>' +
        '<p class="tags">' + tagsHtml(offer, false) + '</p>' +
        '<p class="pet-card__desc">' + esc(fmt('personality.' + offer.personality + '.desc')) + '</p>' +
        '<button class="btn btn--primary btn--block" data-action="adopt" data-slot="' + offer.slot + '"' +
          (canAdopt ? '' : ' disabled') + '>' + esc(label) + '</button>' +
      '</div>' +
    '</article>';
  }

  function miniCardHtml(h) {
    return '<article class="card pet-card mini-card" data-hamster-id="' + h.id + '">' +
      '<div class="pet-card__stage pet-card__stage--mini">' +
        '<div class="' + HN.animationName(h) + '" data-role="hamster-anim">' + art.svg(h) + '</div>' +
      '</div>' +
      '<div class="pet-card__body">' +
        '<h3 class="pet-card__name">' + esc(h.name) + '</h3>' +
        '<p class="tags">' + tagsHtml(h, true) + '</p>' +
        '<div class="stats stats--mini">' + statRowsHtml(h.stats) + '</div>' +
        '<a class="btn btn--soft btn--block" href="/hamsters">' + esc(fmt('home.go_to_hamsters')) + '</a>' +
      '</div>' +
    '</article>';
  }

  function careCardHtml(h) {
    return '<article class="card pet-card care-card" data-hamster-id="' + h.id + '">' +
      '<div class="pet-card__stage">' +
        '<div class="hamster" data-role="hamster-anim"></div>' +
        '<div class="pet-card__status" data-role="status"></div>' +
      '</div>' +
      '<div class="pet-card__body">' +
        '<div class="pet-card__head">' +
          '<h2 class="pet-card__name" data-role="name"></h2>' +
          '<button class="btn btn--small btn--ghost" data-action="rename" data-hamster-id="' + h.id + '">' +
            esc(fmt('hamster.rename_button')) + '</button>' +
        '</div>' +
        '<p class="tags" data-role="tags"></p>' +
        '<div class="stats" data-role="stats">' + statRowsHtml(h.stats) + '</div>' +
        '<div class="affection" data-role="affection">' +
          '<div class="affection__head"><span>' + esc(fmt('hamster.affection')) + '</span>' +
            '<span data-role="affection-value"></span></div>' +
          '<div class="stat__track"><div class="stat__fill stat__fill--affection" data-role="affection-fill"></div></div>' +
        '</div>' +
        '<div class="care">' +
          '<div class="care__row care__row--item">' +
            '<label class="sr-only" data-role="item-label">' + esc(fmt('care.item_label')) + '</label>' +
            '<select class="select" data-role="item-select"></select>' +
            '<button class="btn btn--primary" data-action="care" data-care="use_item" data-hamster-id="' + h.id + '">' +
              esc(fmt('care.give')) + '</button>' +
          '</div>' +
          '<div class="care__row care__row--buttons">' +
            CARE_ACTIONS.map(function (action) {
              return '<button class="btn btn--care btn--' + action + '" data-action="care" data-care="' + action +
                '" data-hamster-id="' + h.id + '">' + esc(fmt('care.' + action)) + '</button>';
            }).join('') +
          '</div>' +
        '</div>' +
      '</div>' +
    '</article>';
  }

  // -------------------------------------------------------------------------
  // Rendering
  // -------------------------------------------------------------------------
  function renderHud() {
    var player = HN.state.player;
    var seedsEl = document.getElementById('hud-seeds');
    var levelEl = document.getElementById('hud-level');
    if (seedsEl) {
      seedsEl.innerHTML = HN.SEED_ICON + '<span>' + esc(fmt('hud.seeds', { count: player.seeds })) + '</span>';
    }
    if (levelEl) levelEl.textContent = fmt('hud.level', { level: player.level });

    var bonusButton = document.getElementById('daily-bonus-btn');
    if (bonusButton) {
      var bonus = player.daily_bonus || { available: false, amount: 0 };
      bonusButton.hidden = !bonus.available;
      if (bonus.available) {
        bonusButton.textContent = fmt('hud.daily_bonus', { amount: bonus.amount });
        bonusButton.disabled = HN.busy;
      }
    }

    var devSelect = document.getElementById('dev-time-scale');
    if (devSelect) {
      if (!devSelect.options.length) {
        player.time_scale_options.forEach(function (scale) {
          var option = document.createElement('option');
          option.value = String(scale);
          option.textContent = fmt('dev.time_scale_option', { scale: scale });
          devSelect.appendChild(option);
        });
      }
      devSelect.value = String(player.time_scale);
    }
  }

  function renderHome() {
    var state = HN.state;
    var player = state.player;
    var shelterGrid = document.getElementById('shelter-grid');
    var subtitle = document.getElementById('shelter-subtitle');

    if (subtitle) {
      if (player.space_left <= 0) subtitle.textContent = fmt('home.shelter_full');
      else if (player.owned_count === 0) subtitle.textContent = fmt('home.shelter_subtitle_free');
      else subtitle.textContent = fmt('home.shelter_subtitle_paid', { cost: player.next_adoption_cost });
    }

    if (shelterGrid) {
      var shelterSignature = JSON.stringify([state.shelter, player.seeds, player.space_left]);
      if (shelterGrid.dataset.signature !== shelterSignature) {
        shelterGrid.innerHTML = state.shelter.length
          ? state.shelter.map(function (offer) { return shelterCardHtml(offer, player); }).join('')
          : '<p class="empty">' + esc(fmt('shelter.empty')) + '</p>';
        shelterGrid.dataset.signature = shelterSignature;
      }
    }

    var mine = document.getElementById('home-hamsters');
    if (mine) renderMiniList(mine);
  }

  function renderMiniList(container) {
    var hamsters = HN.state.hamsters;
    if (!hamsters.length) {
      if (container.dataset.signature !== 'empty') {
        container.innerHTML = '<p class="empty">' + esc(fmt('home.no_hamsters')) + '</p>';
        container.dataset.signature = 'empty';
      }
      return;
    }
    var signature = hamsters.map(function (h) { return h.id + ':' + lookSignature(h); }).join(',');
    if (container.dataset.signature !== signature) {
      container.innerHTML = hamsters.map(miniCardHtml).join('');
      container.dataset.signature = signature;
    }
    hamsters.forEach(function (h) {
      var card = container.querySelector('.mini-card[data-hamster-id="' + h.id + '"]');
      if (!card) return;
      updateStatRows(card, h.stats);
      var anim = card.querySelector('[data-role="hamster-anim"]');
      if (anim) HN.applyAnimation(anim, h);
    });
  }

  function itemOptions(state) {
    var entries = Object.keys(state.inventory).filter(function (id) {
      return state.inventory[id] > 0 && state.items[id] && state.items[id].kind === 'consumable';
    });
    entries.sort(function (a, b) {
      var ca = CATEGORY_ORDER[state.items[a].category];
      var cb = CATEGORY_ORDER[state.items[b].category];
      if (ca !== cb) return ca - cb;
      return state.items[a].price - state.items[b].price;
    });
    return entries;
  }

  function renderHamstersPage() {
    var container = document.getElementById('hamsters-list');
    if (!container) return;
    var hamsters = HN.state.hamsters;

    if (!hamsters.length) {
      if (container.dataset.signature !== 'empty') {
        container.innerHTML = '<div class="card empty-card"><p>' + esc(fmt('hamsters.empty')) + '</p>' +
          '<a class="btn btn--primary" href="/">' + esc(fmt('hamsters.empty_button')) + '</a></div>';
        container.dataset.signature = 'empty';
      }
      return;
    }

    var signature = hamsters.map(function (h) { return h.id + ':' + lookSignature(h); }).join(',');
    if (container.dataset.signature !== signature) {
      container.innerHTML = hamsters.map(careCardHtml).join('');
      container.dataset.signature = signature;
    }
    var inventorySignature = JSON.stringify(HN.state.inventory) + '|' + HN.busy;
    hamsters.forEach(function (h) {
      var card = container.querySelector('.care-card[data-hamster-id="' + h.id + '"]');
      if (card) updateCareCard(card, h, inventorySignature);
    });
  }

  function updateCareCard(card, h, inventorySignature) {
    card.querySelector('[data-role="name"]').textContent = h.name;
    card.querySelector('[data-role="tags"]').innerHTML = tagsHtml(h, false);
    updateStatRows(card, h.stats);

    var affectionValue = card.querySelector('[data-role="affection-value"]');
    var affectionFill = card.querySelector('[data-role="affection-fill"]');
    if (affectionValue) affectionValue.textContent = Math.round(h.affection);
    if (affectionFill) affectionFill.style.width = Math.max(0, Math.min(100, h.affection)) + '%';

    var status = card.querySelector('[data-role="status"]');
    if (status) {
      var html = '<span class="pill pill--stage">' + esc(fmt('hamster.stage.' + h.stage)) + '</span>';
      if (h.sleeping) html += '<span class="pill pill--sleep">' + esc(fmt('hamster.sleeping')) + '</span>';
      if (h.sick) html += '<span class="pill pill--sick">' + esc(fmt('hamster.sick')) + '</span>';
      status.innerHTML = html;
    }

    var anim = card.querySelector('[data-role="hamster-anim"]');
    if (anim) {
      var look = lookSignature(h);
      if (card.dataset.look !== look) {
        anim.innerHTML = art.svg(h);
        card.dataset.look = look;
      }
      HN.applyAnimation(anim, h);
    }

    var select = card.querySelector('[data-role="item-select"]');
    var giveButton = card.querySelector('[data-care="use_item"]');
    var available = itemOptions(HN.state);
    if (select) {
      if (select.dataset.options !== inventorySignature) {
        var previous = select.value;
        select.innerHTML = available.length
          ? available.map(function (id) {
              return '<option value="' + esc(id) + '">' + esc(fmt('item.' + id + '.name')) +
                ' x' + HN.state.inventory[id] + '</option>';
            }).join('')
          : '<option value="">' + esc(fmt('care.no_items')) + '</option>';
        select.dataset.options = inventorySignature;
        if (previous && available.indexOf(previous) !== -1) select.value = previous;
      }
      select.disabled = HN.busy || h.sleeping || !available.length;
    }
    if (giveButton) giveButton.disabled = HN.busy || h.sleeping || !available.length;

    var cage = HN.state.player.cages.find(function (c) { return c.id === h.cage_id; });
    card.querySelectorAll('[data-action="care"]').forEach(function (button) {
      var action = button.dataset.care;
      if (action === 'use_item') return;
      var remaining = (h.cooldowns && h.cooldowns[action]) || 0;
      if (action === 'clean' && cage && cage.cooldowns && cage.cooldowns.clean) {
        remaining = cage.cooldowns.clean;
      }
      var baseLabel = fmt('care.' + action);
      if (remaining > 0) {
        button.textContent = fmt('care.cooldown_button', { label: baseLabel, seconds: Math.ceil(remaining) });
        button.disabled = true;
      } else {
        button.textContent = baseLabel;
        button.disabled = HN.busy || h.sleeping;
      }
    });
  }

  function render() {
    if (!HN.state) return;
    renderHud();
    var pageRenderer = HN.pages[page];
    if (pageRenderer) pageRenderer();
  }

  HN.render = render;
  HN.page('home', renderHome);
  HN.page('hamsters', renderHamstersPage);

  // -------------------------------------------------------------------------
  // Actions
  // -------------------------------------------------------------------------
  HN.on('adopt', async function (button) {
    if (HN.busy) return;
    HN.busy = true;
    button.disabled = true;
    try {
      var result = await HN.api('/api/adopt', { method: 'POST', body: { slot: Number(button.dataset.slot) } });
      HN.busy = false;
      HN.setState(result.state);
      if (result.hamster) HN.setTransient(result.hamster, 'happy', 2600);
      render();
      HN.showToast(result.message);
    } catch (err) {
      HN.busy = false;
      render();
      HN.showToast(err.message || fmt('error.generic'), 'error');
    }
  });

  HN.on('care', async function (button) {
    if (HN.busy) return;
    var hamsterId = Number(button.dataset.hamsterId);
    var action = button.dataset.care;
    var itemId = null;
    var card = button.closest('.care-card');
    if (action === 'use_item') {
      var select = card ? card.querySelector('[data-role="item-select"]') : null;
      itemId = select ? select.value : '';
      if (!itemId) {
        HN.showToast(fmt('care.no_items'), 'error');
        return;
      }
    }
    HN.busy = true;
    button.disabled = true;
    try {
      var result = await HN.api('/api/hamsters/' + hamsterId + '/care', {
        method: 'POST',
        body: { action: action, item_id: itemId }
      });
      HN.busy = false;
      HN.setState(result.state);
      if (result.hamster) {
        var ms = result.animation === 'happy' ? 2400 : 3600;
        HN.setTransient(result.hamster, result.animation, ms);
      }
      render();
      HN.showToast(result.message);
    } catch (err) {
      HN.busy = false;
      render();
      HN.showToast(err.message || fmt('error.generic'), 'error');
    }
  });

  HN.on('rename', async function (button) {
    if (HN.busy) return;
    var hamsterId = Number(button.dataset.hamsterId);
    var hamster = HN.state.hamsters.find(function (h) { return h.id === hamsterId; });
    if (!hamster) return;
    var proposed = window.prompt(fmt('hamster.rename_prompt', { name: hamster.name }), hamster.name);
    if (proposed === null) return;
    try {
      var result = await HN.api('/api/hamsters/' + hamsterId, { method: 'PATCH', body: { name: proposed } });
      HN.setState(result.state);
      render();
      HN.showToast(result.message);
    } catch (err) {
      HN.showToast(err.message || fmt('error.generic'), 'error');
    }
  });

  HN.on('daily-bonus', async function (button) {
    if (HN.busy) return;
    HN.busy = true;
    button.disabled = true;
    try {
      var result = await HN.api('/api/daily-bonus', { method: 'POST', body: {} });
      HN.busy = false;
      HN.setState(result.state);
      render();
      HN.showToast(result.message);
    } catch (err) {
      HN.busy = false;
      render();
      HN.showToast(err.message || fmt('error.generic'), 'error');
    }
  });

  async function handleTimeScaleChange(event) {
    var select = event.target;
    try {
      var result = await HN.api('/api/dev/time-scale', { method: 'POST', body: { scale: Number(select.value) } });
      HN.setState(result.state);
      render();
      HN.showToast(result.message);
    } catch (err) {
      HN.showToast(err.message || fmt('error.generic'), 'error');
      render();
    }
  }

  async function refresh() {
    if (HN.busy || HN.isDragging()) return;
    try {
      HN.setState(await HN.api('/api/state'));
      render();
    } catch (err) {
      // Keep the last good state on screen; the next poll may recover.
    }
  }

  function init() {
    var devSelect = document.getElementById('dev-time-scale');
    if (devSelect) devSelect.addEventListener('change', handleTimeScaleChange);

    refresh();
    setInterval(function () {
      if (!document.hidden) refresh();
    }, pollMs);
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) refresh();
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
