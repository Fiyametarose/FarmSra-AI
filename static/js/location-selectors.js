(() => {
  const root = document.getElementById('location-selector');
  if (!root) return;
  const config = JSON.parse((document.getElementById('location-selector-config') || document.getElementById('farm-map-config')).textContent);
  const administrativeOnly = root.dataset.mode === 'administrative';
  const country = document.getElementById('id_country');
  const chosen = document.getElementById('id_area_id');
  const status = document.getElementById('geography-status');
  const holder = document.getElementById('administrative-selectors');
  const controls = [];
  let revision = 0;
  let centerCountry = false;
  const countryCombo = new FarmSearchCombo(country, root.querySelector('label[for="id_country"]'));
  function clearPin() {
    if (administrativeOnly) return;
    document.getElementById('id_latitude').value = '';
    document.getElementById('id_longitude').value = '';
    document.getElementById('id_confirm').checked = false;
    document.dispatchEvent(new CustomEvent('farm-map-clear'));
  }
  function moveMap(center, zoom = 10) {
    if (administrativeOnly) return;
    if (center) document.dispatchEvent(new CustomEvent('farm-map-center', {detail:{center, zoom}}));
  }
  function labels() {
    if (country.value === 'ET') return [root.dataset.region, root.dataset.zone, root.dataset.woreda, root.dataset.locality];
    if (country.value === 'KE') return [root.dataset.county, root.dataset.subcounty, root.dataset.ward, root.dataset.village];
    return config.hierarchies?.[country.value] || [root.dataset.area, root.dataset.area, root.dataset.area, root.dataset.area];
  }
  function resetAfter(index) {
    controls.slice(index).forEach((control, offset) => {
      clearTimeout(control.timer);control.request++;
      control.select.replaceChildren(new Option(prompt(index+offset), ''));
      control.select.disabled = true;
      control.combo.sync(); control.combo.close(); control.div.hidden = true;
    });
  }
  function prompt(index) {
    if (country.value === 'ET') return [root.dataset.chooseRegion,root.dataset.chooseZone,root.dataset.chooseWoreda,root.dataset.chooseKebele][index] || root.dataset.choose;
    if (country.value === 'KE') return [root.dataset.chooseCounty,root.dataset.chooseSubcounty,root.dataset.chooseWard,root.dataset.chooseLocality][index] || root.dataset.choose;
    return root.dataset.choose;
  }
  async function load(index, parent, q = '', expected = '', token = revision, restore = false) {
    if (!parent || index >= controls.length) return;
    const control = controls[index];
    const request = ++control.request;
    const selectedOption = control.select.selectedOptions[0]?.cloneNode(true);
    const params = new URLSearchParams({parent, q, selected:expected});
    if (administrativeOnly) params.set('centers', '0');
    try {
      // Consume every page of the same query. A stale parent/search must never
      // append another branch's children or replace the committed geographic ID.
      let data, page = 1;
      const options = new Map();
      do {
        params.set('page', page);
        const response = await fetch(root.dataset.areasUrl+'?'+params, {credentials:'same-origin'});
        if (!response.ok) throw new Error('geography');
        data = await response.json();
        if (token !== revision || request !== control.request) return;
        data.options.forEach(area => options.set(area.id, area));
        page = data.next_page;
      } while (data.has_more && page);
      data.options = [...options.values()];
      if (token !== revision || request !== control.request) return;
      if (index === 0 && centerCountry) {moveMap(data.parent_center, 5); centerCountry = false;}
      control.select.replaceChildren(new Option(prompt(index), ''));
      data.options.forEach(area => {
        const option = new Option(area.display_name || area.name, area.id);
        option.dataset.center = area.center ? JSON.stringify(area.center) : '';
        option.dataset.source = area.source;
        option.dataset.searchQuery = q;
        control.select.add(option);
      });
      // Filtering suggestions must not erase the committed native value/hidden ID.
      if (expected && selectedOption?.value === expected && ![...control.select.options].some(o=>o.value===expected)) {
        control.select.add(selectedOption);
      }
      if (expected) control.select.value = expected;
      if (data.options[0]?.division && data.options[0].division !== 'Unknown') {
        const division = data.options[0].division;
        const divisions = new Set(data.options.map(area => area.division));
        control.label.textContent = divisions.size > 1 ? root.dataset.area :
          (data.options[0].division_label || (/region/i.test(division) ? root.dataset.region : (/district/i.test(division) ? root.dataset.district : (/count(y|ies)/i.test(division) ? root.dataset.county : division))));
        if (control.label.textContent !== (labels()[index] || root.dataset.area)) {
          control.select.options[0].text = root.dataset.choose;
        }
      }
      control.select.disabled = !data.options.length && !q;
      control.div.hidden = !data.options.length && !q;
      control.meta.textContent = control.label.textContent+': '+[...new Set(data.options.map(area => area.year).filter(Boolean))].join(', ');
      control.combo.input.setAttribute('aria-label', control.label.textContent);
      if (!restore && document.activeElement === control.combo.input && control.combo.query === q) control.combo.render(q);
      else control.combo.sync();
      status.textContent = administrativeOnly ? (data.options.length ? '' : root.dataset.unavailable) : (data.message || '');
      if (expected && [...control.select.options].some(option => option.value === expected)) {
        control.select.value = expected;
        if (restore && config.chain[index+1]) await load(index+1, expected, '', config.chain[index+1], token, true);
      } else if (expected && !q) {
        // The selected ID may be outside the first result page; query its known name.
        status.textContent = root.dataset.unavailable;
      }
    } catch (error) { if (token === revision && request === control.request) status.textContent = root.dataset.failed; }
  }
  // Administrative depth varies: a Kenyan administrative branch can continue
  // through division, location and sublocation independently of electoral wards.
  Array.from({length:6}, (_, index) => labels()[index] || root.dataset.area).forEach((text, index) => {
    const div = document.createElement('div');
    const label = document.createElement('label');
    const select = document.createElement('select');
    const meta = document.createElement('small');
    meta.className = 'help-text';
    label.textContent = text; label.htmlFor = 'area-level-'+index;
    select.id = label.htmlFor; select.className = 'weather-selector';
    div.append(label, select); holder.append(div);
    if (administrativeOnly) document.getElementById('geography-provenance').append(meta);
    else div.append(meta);
    const control = {label,select,meta,div,request:0};
    const combo = new FarmSearchCombo(select, label, query => {
      clearTimeout(control.timer);control.request++;
      const token = revision;
      control.timer = setTimeout(() => {
        if (token !== revision) return;
        const parent = index ? controls[index-1].select.value : 'iso3166:'+country.value;
        load(index, parent, query, select.value, token);
      }, 250);
    });
    control.combo=combo;controls.push(control);
    select.addEventListener('change', () => {
      clearTimeout(control.timer);control.request++;
      revision++; resetAfter(index+1); clearPin();
      chosen.value = select.value || (index ? controls[index-1].select.value : '');
      const option = select.selectedOptions[0];
      if (option?.dataset.center) moveMap(JSON.parse(option.dataset.center), 7+index);
      load(index+1, select.value);
    });
  });
  country.addEventListener('change', () => {
    countryCombo.sync();
    if (administrativeOnly && country.value) root.querySelector('#id_country_error')?.remove();
    revision++; chosen.value = ''; resetAfter(0); clearPin(); centerCountry = true;
    document.getElementById('place-search-results')?.replaceChildren();
    labels().forEach((text,index) => {controls[index].label.textContent = text;});
    load(0, country.value ? 'iso3166:'+country.value : '');
  });
  resetAfter(0);
  if (country.value) load(0, 'iso3166:'+country.value, '', config.chain[0] || '', revision, true);
  const mode = document.getElementById('id_growing_location_mode');
  if (mode) {
    const show = () => {root.hidden = mode.value === 'farm';};
    mode.addEventListener('change', show); show();
  }
  document.getElementById('place-search-button')?.addEventListener('click', async () => {
    const searchRevision = revision;
    const results = document.getElementById('place-search-results');
    results.replaceChildren();
    const params = new URLSearchParams({country:country.value, area:chosen.value, q:document.getElementById('place-search').value});
    try {
      const response = await fetch(root.dataset.suggestionsUrl+'?'+params, {credentials:'same-origin'});
      const data = await response.json();
      if (searchRevision !== revision) return;
      status.textContent = data.message || root.dataset.failed;
      (data.options || []).forEach(place => {
        const button = document.createElement('button');
        button.type = 'button'; button.className = 'weather-refresh';
        button.textContent = [...new Set([place.name, place.city].filter(Boolean))].join(' · ');
        button.addEventListener('click', () => moveMap([place.latitude, place.longitude], 16));
        results.append(button);
      });
    } catch (error) {status.textContent = root.dataset.failed;}
  });
})();
