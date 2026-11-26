// No browser packages needed: exercise the actual map event handlers and form state.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../../static/js/farm-location-picker.js'), 'utf8');

function fixture(pin = null, enabled = true) {
  const fields = {
    'farm-map-config': {textContent: JSON.stringify({center: [13.49667, 39.47528], zoom: 13, pin})},
    'farm-map': {hidden: false},
    id_latitude: {value: '', addEventListener(name, handler) { this[name] = handler; }},
    id_longitude: {value: '', addEventListener(name, handler) { this[name] = handler; }},
    id_confirm: {checked: true}
  };
  const handlers = {};
  let markers = 0;
  let point;
  let dragHandler;
  const marker = {
    addTo() { return this; }, on(event, fn) { dragHandler = fn; return this; },
    setLatLng(coords) { point = coords; }, getLatLng() { return {lat: point[0], lng: point[1]}; }
  };
  const map = {setView() { return this; }, removeLayer() {fields.tileRemoved=true;}, on(event, fn) { handlers[event] = fn; }};
  const L = {
    map: () => map, tileLayer: () => ({on(event, fn) {handlers[event]=fn;return this;},addTo() {}}),
    marker(coords) { markers++; point = coords; return marker; }
  };
  const context = {document: {getElementById: id => fields[id], addEventListener() {}}, window: enabled ? {L} : {}, L};
  vm.runInNewContext(source, context);
  return {fields, handlers, get markers() { return markers; },
    drag(coords) { point = coords; dragHandler(); }};
}

const draft = fixture();
assert.equal(draft.markers, 0, 'an approximate map center must not create a farm pin');
assert.equal(draft.fields.id_latitude.value, '');
draft.handlers.click({latlng: {lat: 13.48, lng: 39.45}});
assert.equal(draft.fields.id_latitude.value, '13.480000');
assert.equal(draft.fields.id_longitude.value, '39.450000');
assert.equal(draft.fields.id_confirm.checked, false, 'each point change needs fresh confirmation');
assert.equal(draft.markers, 1);
draft.fields.id_confirm.checked = true;
draft.drag([13.482, 39.456]);
assert.equal(draft.fields.id_latitude.value, '13.482000');
assert.equal(draft.fields.id_confirm.checked, false);
draft.fields.id_latitude.value = '';
draft.fields.id_longitude.change();
assert.equal(draft.markers, 1, 'blank manual coordinates must not become zero coordinates');
assert.equal(fixture([13.48, 39.45]).markers, 1, 'a confirmed stored pin can be displayed');
assert.equal(fixture(null, false).fields['farm-map'].hidden, true, 'offline map hides its empty frame, leaving the manual form');
draft.handlers.tileerror();
assert.equal(draft.fields.tileRemoved,true,'provider errors remove the failed layer instead of repeating blocked tiles');
console.log('Map picker: approximate center, click, drag, confirmation reset, blank input, stored pin, and unavailable map passed.');
