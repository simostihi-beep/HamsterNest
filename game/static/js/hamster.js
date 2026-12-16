(function () {
  'use strict';

  // Original hamster artwork drawn with inline SVG. Colours match the coat genes.
  var COATS = {
    golden: { body: '#E7A24E', shade: '#C47F2E', belly: '#FFF0D4', ear: '#F6B99A' },
    cinnamon: { body: '#C98052', shade: '#A25F36', belly: '#FBE4CF', ear: '#E9A98A' },
    sable: { body: '#8D6C5C', shade: '#6C5042', belly: '#EBD9CB', ear: '#C9A08E' },
    cream: { body: '#F2D9A6', shade: '#D2B47A', belly: '#FFFAEE', ear: '#F7C4B6' }
  };

  function escAttr(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
    });
  }

  function patternLayer(pattern, belly) {
    var dots, blobs;
    if (pattern === 'banded') {
      return '<rect x="28" y="96" width="164" height="26" fill="' + belly + '" opacity=".85"/>' +
        '<circle cx="72" cy="109" r="5" fill="' + belly + '"/>' +
        '<circle cx="148" cy="109" r="5" fill="' + belly + '"/>';
    }
    if (pattern === 'spotted') {
      dots = [[76, 88, 9], [128, 80, 7], [160, 108, 10], [98, 136, 6], [168, 146, 7], [140, 162, 6], [58, 150, 7]];
      return dots.map(function (d) {
        return '<circle cx="' + d[0] + '" cy="' + d[1] + '" r="' + d[2] + '" fill="' + belly + '" opacity=".9"/>';
      }).join('');
    }
    if (pattern === 'mottled') {
      blobs = [[62, 92, 26, 18], [166, 116, 22, 26], [84, 164, 24, 12], [134, 80, 16, 11]];
      return blobs.map(function (d) {
        return '<ellipse cx="' + d[0] + '" cy="' + d[1] + '" rx="' + d[2] + '" ry="' + d[3] + '" fill="' + belly + '" opacity=".8"/>';
      }).join('');
    }
    return '';
  }

  function eyesLayer(sleeping, sick) {
    if (sleeping) {
      return '<path d="M68 106 q12 10 24 0" fill="none" stroke="#3D2B22" stroke-width="5" stroke-linecap="round"/>' +
        '<path d="M128 106 q12 10 24 0" fill="none" stroke="#3D2B22" stroke-width="5" stroke-linecap="round"/>';
    }
    if (sick) {
      return '<path d="M68 101 q12 7 24 0" fill="none" stroke="#3D2B22" stroke-width="6" stroke-linecap="round"/>' +
        '<path d="M128 101 q12 7 24 0" fill="none" stroke="#3D2B22" stroke-width="6" stroke-linecap="round"/>' +
        '<rect x="97" y="58" width="26" height="10" rx="5" fill="#FFF7EC" stroke="#E58C8C" stroke-width="2" transform="rotate(-8 110 63)"/>';
    }
    return '<circle cx="80" cy="104" r="10" fill="#3D2B22"/><circle cx="84" cy="100" r="3.4" fill="#FFFFFF"/>' +
      '<circle cx="140" cy="104" r="10" fill="#3D2B22"/><circle cx="144" cy="100" r="3.4" fill="#FFFFFF"/>';
  }

  function hatLayer(hat) {
    if (hat === 'straw_hat') {
      return '<ellipse cx="110" cy="60" rx="64" ry="14" fill="#F2D28B" stroke="#C9A45C" stroke-width="3"/>' +
        '<path d="M76 60 Q78 26 110 26 Q142 26 144 60 Z" fill="#F7DE9E" stroke="#C9A45C" stroke-width="3"/>' +
        '<rect x="78" y="48" width="64" height="10" rx="4" fill="#E58C8C"/>';
    }
    if (hat === 'acorn_cap') {
      return '<path d="M76 60 Q80 20 110 20 Q140 20 144 60 Z" fill="#A9744A" stroke="#7C5334" stroke-width="3"/>' +
        '<rect x="106" y="6" width="8" height="20" rx="4" fill="#7C5334"/>' +
        '<path d="M88 42 h44 M84 52 h52" stroke="#7C5334" stroke-width="3" stroke-linecap="round" opacity=".55"/>';
    }
    if (hat === 'crown') {
      return '<path d="M76 60 L70 28 L92 44 L110 20 L128 44 L150 28 L144 60 Z" fill="#FFD45C" stroke="#D9A520" stroke-width="3" stroke-linejoin="round"/>' +
        '<circle cx="110" cy="48" r="5" fill="#F58F8F"/><circle cx="90" cy="50" r="4" fill="#7EC4E8"/><circle cx="130" cy="50" r="4" fill="#7EC4E8"/>';
    }
    return '';
  }

  function accessoryLayer(accessory) {
    if (accessory === 'bow_tie') {
      return '<path d="M110 152 L86 138 L86 166 Z" fill="#E76F6F" stroke="#C45555" stroke-width="2.5" stroke-linejoin="round"/>' +
        '<path d="M110 152 L134 138 L134 166 Z" fill="#E76F6F" stroke="#C45555" stroke-width="2.5" stroke-linejoin="round"/>' +
        '<circle cx="110" cy="152" r="7" fill="#F58F8F" stroke="#C45555" stroke-width="2.5"/>';
    }
    if (accessory === 'flower_clip') {
      var petals = [[58, 58], [70, 50], [82, 58], [82, 72], [70, 80], [58, 72]];
      return '<g>' + petals.map(function (p) {
        return '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="8" fill="#F7A8C4"/>';
      }).join('') + '<circle cx="70" cy="65" r="7" fill="#FFD45C"/></g>';
    }
    if (accessory === 'glasses') {
      return '<g fill="rgba(255,255,255,.3)" stroke="#5A4638" stroke-width="3.5">' +
        '<circle cx="80" cy="104" r="17"/><circle cx="140" cy="104" r="17"/>' +
        '<path d="M97 104 h26 M63 102 L40 96 M157 102 L180 96" fill="none" stroke-linecap="round"/></g>';
    }
    if (accessory === 'scarf') {
      return '<path d="M50 142 Q110 168 170 142 L170 160 Q110 188 50 160 Z" fill="#7EC4E8" stroke="#5AA5CC" stroke-width="3"/>' +
        '<path d="M146 162 L162 164 L158 192 L142 188 Z" fill="#7EC4E8" stroke="#5AA5CC" stroke-width="3" stroke-linejoin="round"/>' +
        '<path d="M64 156 h92" stroke="#FFFFFF" stroke-width="3" stroke-dasharray="8 7" opacity=".7" fill="none"/>';
    }
    return '';
  }

  function svg(hamster, options) {
    options = options || {};
    var coat = COATS[hamster.coat] || COATS.golden;
    var baseKey = (hamster.id !== undefined && hamster.id !== null) ? 'h' + hamster.id : 's' + hamster.slot;
    var clipId = 'hn-body-' + baseKey + (options.suffix || '');
    var sleeping = !!hamster.sleeping;
    var sick = !!hamster.sick && !sleeping;
    var stroke = 'stroke="' + coat.shade + '" stroke-width="3"';

    var body = '' +
      '<ellipse cx="62" cy="64" rx="23" ry="23" fill="' + coat.body + '" ' + stroke + '/>' +
      '<circle cx="62" cy="66" r="12" fill="' + coat.ear + '"/>' +
      '<ellipse cx="158" cy="64" rx="23" ry="23" fill="' + coat.body + '" ' + stroke + '/>' +
      '<circle cx="158" cy="66" r="12" fill="' + coat.ear + '"/>' +
      '<ellipse cx="110" cy="120" rx="74" ry="64" fill="' + coat.body + '" ' + stroke + '/>' +
      '<ellipse cx="110" cy="146" rx="44" ry="36" fill="' + coat.belly + '"/>' +
      '<g clip-path="url(#' + clipId + ')">' + patternLayer(hamster.pattern, coat.belly) + '</g>' +
      '<ellipse cx="64" cy="131" rx="14" ry="10" fill="#F58F8F" opacity=".45"/>' +
      '<ellipse cx="156" cy="131" rx="14" ry="10" fill="#F58F8F" opacity=".45"/>' +
      eyesLayer(sleeping, sick) +
      '<ellipse cx="110" cy="119" rx="6.5" ry="5" fill="#E8788A"/>' +
      '<path d="M110 124 q-6 8 -13 2 M110 124 q6 8 13 2" fill="none" stroke="#6B4A3A" stroke-width="2.6" stroke-linecap="round"/>' +
      '<path d="M48 124 L22 117 M48 131 L22 136 M172 124 L198 117 M172 131 L198 136" stroke="#6B4A3A" stroke-width="2.4" stroke-linecap="round" opacity=".5"/>' +
      '<ellipse cx="86" cy="176" rx="13" ry="8" fill="' + coat.belly + '" ' + stroke + '/>' +
      '<ellipse cx="134" cy="176" rx="13" ry="8" fill="' + coat.belly + '" ' + stroke + '/>' +
      hatLayer(hamster.hat) +
      accessoryLayer(hamster.accessory);

    return '<svg class="hamster-svg" viewBox="0 0 220 200" role="img" aria-label="' + escAttr(hamster.name || '') + '" xmlns="http://www.w3.org/2000/svg">' +
      '<defs><clipPath id="' + clipId + '"><ellipse cx="110" cy="120" rx="74" ry="64"/></clipPath></defs>' +
      '<ellipse cx="110" cy="187" rx="66" ry="8" fill="#7A5A3A" opacity=".14"/>' +
      body +
      '</svg>';
  }

  window.HamsterArt = { svg: svg, coats: COATS };
})();
