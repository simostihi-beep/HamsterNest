/* HamsterNest shop page: categories, item cards, purchases and bag list. */
(function () {
  'use strict';

  var HN = window.HN;
  var art = window.ItemArt;
  var t = HN.t;
  var esc = HN.esc;
  var fmt = HN.t;
  var category = 'food';

  function categories() {
    return (window.APP_CONFIG && window.APP_CONFIG.shopCategories) ||
      ['food', 'cage', 'toys', 'accessories', 'care'];
  }

  function effectChips(item) {
    var chips = [];
    if (item.kind === 'placeable') {
      chips.push(fmt('shop.effect.comfort', { value: item.comfort }));
      chips.push(fmt('shop.slot.' + item.slot));
    } else if (item.kind === 'wearable') {
      chips.push(fmt('shop.slot.' + item.slot));
    } else {
      Object.keys(item.effects || {}).forEach(function (key) {
        var value = item.effects[key];
        if (!value) return;
        if (key === 'affection') chips.push(fmt('shop.effect.affection', { value: Math.round(value) }));
        else chips.push('+' + Math.round(value) + ' ' + fmt('stat.' + key));
      });
    }
    return chips.map(function (chip) { return '<span class="tag">' + esc(chip) + '</span>'; }).join('');
  }

  function itemCard(item, seeds) {
    var disabled = false;
    var label;
    if (!item.unlocked) {
      label = fmt('shop.locked', { level: item.level });
      disabled = true;
    } else if (seeds < item.price) {
      label = fmt('shop.need_seeds', { cost: item.price });
      disabled = true;
    } else {
      label = fmt('shop.buy');
    }
    return '<article class="card item-card' + (item.unlocked ? '' : ' item-card--locked') + '" data-item-id="' + esc(item.id) + '">' +
      '<div class="item-card__art">' + art.svg(item.icon) + '</div>' +
      '<div class="item-card__body">' +
        '<div class="item-card__head">' +
          '<h3>' + esc(item.name) + '</h3>' +
          '<span class="price">' + HN.SEED_ICON + '<span>' + item.price + '</span></span>' +
        '</div>' +
        '<p class="item-card__desc">' + esc(item.desc) + '</p>' +
        '<p class="tags tags--chips">' + effectChips(item) + '</p>' +
        '<div class="item-card__foot">' +
          '<span class="owned">' + esc(fmt('shop.owned', { count: item.owned })) + '</span>' +
          '<button type="button" class="btn btn--primary btn--small" data-action="buy" data-item-id="' + esc(item.id) + '"' +
            ' aria-label="' + esc(fmt('shop.buy_aria', { name: item.name, cost: item.price })) + '"' +
            (disabled ? ' disabled' : '') + '>' + esc(label) + '</button>' +
        '</div>' +
      '</div>' +
    '</article>';
  }

  function renderTabs(container) {
    var list = categories();
    var signature = list.join(',') + '|' + category;
    if (container.dataset.signature === signature) return;
    container.innerHTML = list.map(function (cat) {
      var active = cat === category;
      return '<button type="button" class="tab' + (active ? ' is-active' : '') + '" role="tab"' +
        ' aria-selected="' + (active ? 'true' : 'false') + '" data-action="shop-tab" data-category="' + esc(cat) + '">' +
        esc(fmt('shop.category.' + cat)) + '</button>';
    }).join('');
    container.dataset.signature = signature;
  }

  function renderInventory(container, state) {
    var order = {};
    state.shop.forEach(function (item, index) { order[item.id] = index; });
    var ids = Object.keys(state.inventory).filter(function (id) {
      return state.inventory[id] > 0 && order[id] !== undefined;
    });
    ids.sort(function (a, b) { return order[a] - order[b]; });

    if (!ids.length) {
      container.innerHTML = '<p class="empty">' + esc(fmt('inventory.empty')) + '</p>';
      return;
    }
    var byId = {};
    state.shop.forEach(function (item) { byId[item.id] = item; });
    container.innerHTML = '<div class="inventory-list">' + ids.map(function (id) {
      var item = byId[id];
      var placed = item.placed > 0
        ? '<span class="inventory-item__placed">' + esc(fmt('inventory.placed', { count: item.placed })) + '</span>'
        : '';
      return '<div class="inventory-item">' +
        '<span class="inventory-item__art">' + art.svg(item.icon) + '</span>' +
        '<span class="inventory-item__name">' + esc(item.name) + '</span>' +
        placed +
        '<span class="inventory-item__qty">' + esc(fmt('inventory.count', { count: state.inventory[id] })) + '</span>' +
      '</div>';
    }).join('') + '</div>';
  }

  function renderShop() {
    var state = HN.getState();
    if (!state) return;
    var tabs = document.getElementById('shop-tabs');
    var grid = document.getElementById('shop-grid');
    var inventory = document.getElementById('inventory-panel');
    if (!tabs || !grid || !inventory) return;

    renderTabs(tabs);
    var items = state.shop.filter(function (item) { return item.category === category; });
    grid.innerHTML = items.map(function (item) { return itemCard(item, state.player.seeds); }).join('');
    renderInventory(inventory, state);
  }

  HN.on('shop-tab', function (button) {
    category = button.dataset.category;
    renderShop();
  });

  HN.on('buy', async function (button) {
    if (HN.busy) return;
    HN.busy = true;
    button.disabled = true;
    try {
      var result = await HN.api('/api/shop/buy', {
        method: 'POST',
        body: { item_id: button.dataset.itemId, quantity: 1 }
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

  HN.page('shop', renderShop);
})();
