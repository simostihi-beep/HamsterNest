/* HamsterNest item icons: original inline SVG drawings, no external files. */
(function () {
  'use strict';

  function sunflowerPetals() {
    var out = '';
    for (var i = 0; i < 8; i += 1) {
      out += '<ellipse cx="32" cy="13" rx="6" ry="10" fill="#F5C95B" transform="rotate(' + (i * 45) + ' 32 32)"/>';
    }
    return out;
  }

  var ICONS = {
    sunflower: sunflowerPetals() +
      '<circle cx="32" cy="32" r="10" fill="#7A5230"/><circle cx="32" cy="32" r="6" fill="#9A6B42"/>',
    carrot:
      '<ellipse cx="23" cy="12" rx="4" ry="9" fill="#7FBF7A" transform="rotate(-25 23 14)"/>' +
      '<ellipse cx="32" cy="10" rx="4" ry="9" fill="#8FCF8A"/>' +
      '<ellipse cx="41" cy="12" rx="4" ry="9" fill="#7FBF7A" transform="rotate(25 41 14)"/>' +
      '<path d="M18 20 L46 20 L35 58 Q33 60 31 58 Z" fill="#F29B4B"/>' +
      '<path d="M24 29 H37 M26 39 H35 M29 48 H33" stroke="#D97E2B" stroke-width="2.5" stroke-linecap="round"/>',
    nut:
      '<path d="M17 30 Q17 56 32 58 Q47 56 47 30 Z" fill="#C98A4B"/>' +
      '<path d="M15 30 Q32 10 49 30 Z" fill="#8B5A2B"/>' +
      '<path d="M32 10 Q34 15 32 19" stroke="#5F3D1E" stroke-width="3" fill="none" stroke-linecap="round"/>' +
      '<ellipse cx="26" cy="40" rx="4" ry="7" fill="#DDA468" opacity=".7"/>',
    honey:
      '<rect x="27" y="26" width="10" height="32" rx="5" fill="#D9A05B" transform="rotate(18 32 42)"/>' +
      '<ellipse cx="32" cy="18" rx="12" ry="11" fill="#F5C95B"/>' +
      '<ellipse cx="27" cy="14" rx="4" ry="3" fill="#FBE3A1"/>' +
      '<path d="M41 24 q4 6 0 10 q-4 -4 0 -10z" fill="#F5C95B"/>',
    bath:
      '<path d="M10 34 H54 Q52 52 32 54 Q12 52 10 34 Z" fill="#9BD4D0"/>' +
      '<rect x="8" y="29" width="48" height="8" rx="4" fill="#6FB7E9"/>' +
      '<circle cx="21" cy="21" r="7" fill="#FFFFFF" stroke="#BFE0F5" stroke-width="2"/>' +
      '<circle cx="34" cy="13" r="5" fill="#FFFFFF" stroke="#BFE0F5" stroke-width="2"/>' +
      '<circle cx="43" cy="23" r="6" fill="#FFFFFF" stroke="#BFE0F5" stroke-width="2"/>',
    vitamin:
      '<g transform="rotate(-35 32 32)">' +
      '<rect x="12" y="24" width="40" height="16" rx="8" fill="#F29B4B"/>' +
      '<path d="M32 24 H44 A8 8 0 0 1 44 40 H32 Z" fill="#F7D24D"/>' +
      '</g><circle cx="39" cy="20" r="3" fill="#FFE9B0"/>',
    medicine:
      '<rect x="22" y="22" width="20" height="34" rx="6" fill="#FFFFFF" stroke="#E4CDAE" stroke-width="3"/>' +
      '<rect x="24" y="13" width="16" height="9" rx="3" fill="#E76F6F"/>' +
      '<path d="M32 33 V47 M25 40 H39" stroke="#E76F6F" stroke-width="5" stroke-linecap="round"/>',
    bedding:
      '<ellipse cx="20" cy="44" rx="14" ry="10" fill="#F2D9A8"/>' +
      '<ellipse cx="44" cy="44" rx="14" ry="10" fill="#EBCB90"/>' +
      '<ellipse cx="32" cy="34" rx="15" ry="11" fill="#F7E3BC"/>' +
      '<path d="M20 41 q6 -5 12 0 M34 47 q6 -5 12 0" stroke="#D9B67A" stroke-width="2.5" fill="none" stroke-linecap="round"/>',
    bed:
      '<ellipse cx="32" cy="30" rx="22" ry="10" fill="#F59CA9"/>' +
      '<ellipse cx="22" cy="27" rx="8" ry="4" fill="#FFE3E8"/>' +
      '<path d="M10 32 Q12 54 32 56 Q52 54 54 32 Q32 42 10 32 Z" fill="#C98A4B"/>' +
      '<path d="M18 38 q5 8 12 10 M46 38 q-5 8 -12 10" stroke="#A8713B" stroke-width="2.5" fill="none" stroke-linecap="round"/>',
    wheel:
      '<circle cx="32" cy="30" r="20" fill="none" stroke="#6FB7E9" stroke-width="6"/>' +
      '<path d="M32 30 L32 10 M32 30 L46 41 M32 30 L18 41 M32 30 L14 22 M32 30 L50 22" stroke="#BFE0F5" stroke-width="3" stroke-linecap="round"/>' +
      '<circle cx="32" cy="30" r="5" fill="#4A3527"/>' +
      '<path d="M23 46 L18 58 M41 46 L46 58 M12 58 H52" stroke="#B9783F" stroke-width="5" stroke-linecap="round" fill="none"/>',
    house:
      '<path d="M10 30 L32 11 L54 30 Z" fill="#E76F6F"/>' +
      '<rect x="16" y="30" width="32" height="26" rx="4" fill="#F2C98A"/>' +
      '<path d="M27 56 V41 A5 5 0 0 1 37 41 V56 Z" fill="#8B5A2B"/>' +
      '<circle cx="32" cy="24" r="4" fill="#FFE3E8"/>',
    nest:
      '<ellipse cx="32" cy="46" rx="24" ry="10" fill="#B9783F"/>' +
      '<ellipse cx="32" cy="41" rx="20" ry="8" fill="#D9A05B"/>' +
      '<circle cx="24" cy="35" r="6" fill="#FFF3DF" stroke="#F0DFC8" stroke-width="2"/>' +
      '<circle cx="38" cy="35" r="6" fill="#FFF3DF" stroke="#F0DFC8" stroke-width="2"/>' +
      '<circle cx="31" cy="29" r="6" fill="#FFF3DF" stroke="#F0DFC8" stroke-width="2"/>',
    lamp:
      '<path d="M12 16 L8 10 M52 16 L56 10 M32 10 V4" stroke="#F5C95B" stroke-width="3" stroke-linecap="round"/>' +
      '<path d="M20 28 H44 L38 13 H26 Z" fill="#F5C95B"/>' +
      '<rect x="29" y="28" width="6" height="20" fill="#B9783F"/>' +
      '<rect x="20" y="48" width="24" height="8" rx="4" fill="#8B5A2B"/>',
    flowerpot:
      '<path d="M32 32 V18" stroke="#7FBF7A" stroke-width="4"/>' +
      '<circle cx="22" cy="21" r="6" fill="#7FBF7A"/><circle cx="42" cy="21" r="6" fill="#7FBF7A"/>' +
      '<circle cx="32" cy="13" r="7" fill="#F59CA9"/><circle cx="32" cy="13" r="3" fill="#F5C95B"/>' +
      '<path d="M18 34 H46 L42 56 H22 Z" fill="#F29B4B"/>' +
      '<rect x="16" y="30" width="32" height="7" rx="3" fill="#D97E2B"/>',
    bunting:
      '<path d="M6 15 Q32 30 58 15" fill="none" stroke="#B9783F" stroke-width="3"/>' +
      '<path d="M11 18 L21 21 L15 32 Z" fill="#F29B4B"/>' +
      '<path d="M23 22 L33 24 L27 35 Z" fill="#6FB7E9"/>' +
      '<path d="M35 24 L45 22 L39 35 Z" fill="#F59CA9"/>' +
      '<path d="M47 21 L57 17 L51 30 Z" fill="#7FBF7A"/>',
    mobile:
      '<path d="M32 6 V18 M14 24 H50 M20 24 V34 M44 24 V34 M32 18 V30" stroke="#B9783F" stroke-width="2.5" fill="none" stroke-linecap="round"/>' +
      '<path d="M20 34 L25 41 L20 48 L15 41 Z" fill="#F5C95B"/>' +
      '<path d="M44 34 L49 42 L44 50 L39 42 Z" fill="#6FB7E9"/>' +
      '<circle cx="32" cy="38" r="8" fill="#F59CA9"/><circle cx="30" cy="36" r="2.5" fill="#FFE3E8"/>',
    blocks:
      '<rect x="10" y="34" width="20" height="20" rx="4" fill="#F29B4B"/>' +
      '<rect x="34" y="34" width="20" height="20" rx="4" fill="#6FB7E9"/>' +
      '<rect x="22" y="13" width="20" height="20" rx="4" fill="#7FBF7A"/>' +
      '<path d="M38 44 H50 M44 38 V50 M28 23 H36 M32 19 V27" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>',
    ball:
      '<circle cx="32" cy="32" r="22" fill="#F59CA9"/>' +
      '<path d="M10 32 Q32 20 54 32" stroke="#FFFFFF" stroke-width="5" fill="none"/>' +
      '<path d="M22 14 Q34 32 22 50 M42 14 Q30 32 42 50" stroke="#FFE3E8" stroke-width="4" fill="none"/>' +
      '<circle cx="23" cy="22" r="4" fill="#FFFFFF" opacity=".6"/>',
    tunnel:
      '<path d="M8 54 V34 A24 24 0 0 1 56 34 V54 Z" fill="#B79CE8"/>' +
      '<path d="M20 54 V36 A12 12 0 0 1 44 36 V54 Z" fill="#5D4796"/>' +
      '<path d="M8 46 H20 M44 46 H56" stroke="#FFFFFF" stroke-width="4"/>' +
      '<path d="M26 22 Q32 16 38 22" stroke="#D9CCF5" stroke-width="4" fill="none" stroke-linecap="round"/>',
    seesaw:
      '<path d="M25 56 L32 36 L39 56 Z" fill="#8B5A2B"/>' +
      '<g transform="rotate(-10 32 34)">' +
      '<rect x="8" y="30" width="48" height="8" rx="4" fill="#F29B4B"/>' +
      '<circle cx="13" cy="27" r="6" fill="#6FB7E9"/>' +
      '<circle cx="51" cy="27" r="6" fill="#F59CA9"/>' +
      '</g>',
    swing:
      '<path d="M12 56 L22 12 M52 56 L42 12 M18 14 H46" stroke="#B9783F" stroke-width="5" fill="none" stroke-linecap="round"/>' +
      '<path d="M23 16 V36 M41 16 V36" stroke="#B9783F" stroke-width="3"/>' +
      '<rect x="18" y="35" width="28" height="9" rx="4.5" fill="#7FBF7A"/>',
    bowtie:
      '<path d="M30 32 L10 20 V44 Z" fill="#E76F6F"/>' +
      '<path d="M34 32 L54 20 V44 Z" fill="#E76F6F"/>' +
      '<circle cx="32" cy="32" r="6" fill="#C95050"/>',
    flowerclip:
      '<circle cx="32" cy="18" r="8" fill="#F59CA9"/>' +
      '<circle cx="18" cy="28" r="8" fill="#F59CA9"/>' +
      '<circle cx="46" cy="28" r="8" fill="#F59CA9"/>' +
      '<circle cx="24" cy="44" r="8" fill="#F59CA9"/>' +
      '<circle cx="40" cy="44" r="8" fill="#F59CA9"/>' +
      '<circle cx="32" cy="32" r="8" fill="#F5C95B"/>',
    scarf:
      '<path d="M10 22 Q32 34 54 22 L54 34 Q32 46 10 34 Z" fill="#6FB7E9"/>' +
      '<path d="M40 40 L48 56 L38 58 L33 43 Z" fill="#6FB7E9"/>' +
      '<path d="M13 29 Q32 40 51 29" stroke="#FFE3E8" stroke-width="3" fill="none" stroke-dasharray="4 5"/>',
    glasses:
      '<circle cx="20" cy="32" r="11" fill="#FFFFFF" fill-opacity=".55" stroke="#4A3527" stroke-width="3.5"/>' +
      '<circle cx="44" cy="32" r="11" fill="#FFFFFF" fill-opacity=".55" stroke="#4A3527" stroke-width="3.5"/>' +
      '<path d="M31 32 H33 M9 29 L4 25 M55 29 L60 25" stroke="#4A3527" stroke-width="3.5" stroke-linecap="round"/>',
    strawhat:
      '<ellipse cx="32" cy="40" rx="26" ry="10" fill="#F2D08A"/>' +
      '<path d="M18 40 Q18 17 32 17 Q46 17 46 40 Z" fill="#F5DFA6"/>' +
      '<path d="M18 37 Q32 45 46 37 L46 42 Q32 50 18 42 Z" fill="#E76F6F"/>',
    acorncap:
      '<path d="M12 30 Q32 8 52 30 Z" fill="#8B5A2B"/>' +
      '<path d="M18 30 Q18 54 32 58 Q46 54 46 30 Z" fill="#D9A05B"/>' +
      '<path d="M32 10 Q34 14 32 18 M22 22 l3 4 M30 16 l2 5 M40 20 l-3 4" stroke="#5F3D1E" stroke-width="2.5" stroke-linecap="round" fill="none"/>',
    crown:
      '<path d="M10 46 L8 22 L22 34 L32 14 L42 34 L56 22 L54 46 Z" fill="#F5C95B"/>' +
      '<rect x="10" y="46" width="44" height="8" rx="4" fill="#E8A93A"/>' +
      '<circle cx="32" cy="34" r="4" fill="#E76F6F"/>' +
      '<circle cx="20" cy="40" r="3" fill="#6FB7E9"/>' +
      '<circle cx="44" cy="40" r="3" fill="#6FB7E9"/>'
  };

  var FALLBACK = '<rect x="12" y="12" width="40" height="40" rx="10" fill="#FFE4C7"/>';

  function svg(icon, extraClass) {
    var body = ICONS[icon] || FALLBACK;
    return '<svg class="item-icon' + (extraClass ? ' ' + extraClass : '') +
      '" viewBox="0 0 64 64" aria-hidden="true" focusable="false">' + body + '</svg>';
  }

  window.ItemArt = {
    svg: svg,
    has: function (icon) { return Object.prototype.hasOwnProperty.call(ICONS, icon); }
  };
})();
