(function () {
  'use strict';

  var strings = window.I18N || {};

  window.t = function (key, params) {
    var text = Object.prototype.hasOwnProperty.call(strings, key) ? strings[key] : key;
    if (params) {
      text = text.replace(/\{(\w+)\}/g, function (match, name) {
        if (Object.prototype.hasOwnProperty.call(params, name) && params[name] !== null && params[name] !== undefined) {
          return String(params[name]);
        }
        return match;
      });
    }
    return text;
  };
})();
