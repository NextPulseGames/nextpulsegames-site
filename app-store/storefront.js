(() => {
  'use strict';
  // Storefronts listed on Apple's region picker; the account's actual region is private to Apple.
  const regions = new Set(["dz","ao","am","az","bh","bj","bw","bf","cm","cv","td","ci","cd","eg","sz","ga","gm","gh","gw","in","iq","il","jo","ke","kw","lb","lr","ly","mg","mw","ml","mr","mu","ma","mz","na","ne","ng","om","qa","cg","rw","st","sa","sn","sc","sl","za","lk","tj","tz","tn","tm","ae","ug","ye","zm","zw","af","au","bt","bn","kh","cn","fj","hk","id","jp","kz","kr","kg","la","mo","my","mv","fm","mn","mm","nr","np","nz","pk","pw","pg","ph","sg","sb","tw","th","to","uz","vu","vn","al","at","by","be","ba","bg","hr","cy","cz","dk","ee","fi","fr","ge","de","gr","hu","is","ie","it","xk","lv","lt","lu","mt","md","me","nl","mk","no","pl","pt","ro","ru","rs","sk","si","es","se","ch","tr","ua","gb","ai","ag","ar","bs","bb","bz","bm","bo","br","vg","ky","cl","co","cr","dm","do","ec","sv","gd","gt","gy","hn","jm","mx","ms","ni","pa","py","pe","kn","lc","vc","sr","tt","tc","uy","ve","ca","us"]);
  const url = region => 'https://apps.apple.com/' + region + '/app/wolf-and-eggs-3d/id6837368744';
  const regionCode = value => String(value || '').toLowerCase();
  function detect(languages, zone) {
    // Polish users of the English site may have an en-US browser.
    if (zone === 'Europe/Warsaw') return 'pl';
    for (const language of languages) {
      const match = String(language).match(/^[a-z]{2,3}(?:-[a-z]{4})?-([a-z]{2})(?:-|$)/i);
      const region = regionCode(match && match[1]);
      if (regions.has(region)) return region;
      if (/^pl(?:-|$)/i.test(language)) return 'pl';
    }
    return '';
  }
  const query = new URLSearchParams(location.search);
  const requested = regionCode(query.get('country'));
  const langs = navigator.languages?.length ? navigator.languages : [navigator.language];
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
  const selected = regions.has(requested) ? requested : detect(langs, zone);
  // A user can choose the Apple Account's country explicitly when locale differs.
  if (selected && query.get('choose') !== '1') {
    location.replace(url(selected));
    return;
  }
  const select = document.getElementById('store-region');
  const go = document.getElementById('store-go');
  const names = typeof Intl.DisplayNames === 'function' ? new Intl.DisplayNames(['en'], {type: 'region'}) : null;
  const entries = Array.from(regions, code => [code, names?.of(code.toUpperCase()) || code.toUpperCase()]);
  entries.sort((a,b) => a[1].localeCompare(b[1], 'en'));
  for (const [code, name] of entries) {
    const option = document.createElement('option');
    option.value = code;
    option.textContent = name;
    select.append(option);
  }
  select.value = selected;
  select.addEventListener('change', () => { go.disabled = !regions.has(select.value); });
  go.disabled = !regions.has(select.value);
  document.getElementById('store-form').addEventListener('submit', event => {
    event.preventDefault();
    if (regions.has(select.value)) location.assign(url(select.value));
  });
})();