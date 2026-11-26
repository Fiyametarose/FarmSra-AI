(() => {
  const configNode = document.getElementById('farm-map-config');
  if (!configNode) return;
  const config = JSON.parse(configNode.textContent);
  const status = document.getElementById('map-status');
  const fail = () => {if(status)status.textContent=status.dataset.failed;};
  let map;
  if (window.L) {
    map = L.map('farm-map').setView(config.center, config.zoom);
    const tiles = L.tileLayer(config.tiles || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: config.maxZoom || 19,
      referrerPolicy: 'strict-origin-when-cross-origin',
      updateWhenIdle: true, keepBuffer: 1,
      attribution: config.attribution || '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    });
    tiles.on('tileerror', () => {map.removeLayer(tiles);fail();});
    tiles.addTo(map);
  } else {
    document.getElementById('farm-map').hidden = true;
    fail();
  }
  const lat = document.getElementById('id_latitude');
  const lon = document.getElementById('id_longitude');
  const confirmation = document.getElementById('id_confirm');
  let marker;
  function pin(latitude, longitude, writeInputs) {
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude) || Math.abs(latitude) > 90 || Math.abs(longitude) > 180) return;
    if (marker) marker.setLatLng([latitude, longitude]);
    else if(map) marker = L.marker([latitude, longitude], {draggable: true}).addTo(map).on('dragend', () => {
      const point = marker.getLatLng();
      pin(point.lat, point.lng, true);
    });
    if (writeInputs) {
      lat.value = latitude.toFixed(6);
      lon.value = longitude.toFixed(6);
      confirmation.checked = false;
    }
  }
  if (config.pin) pin(config.pin[0], config.pin[1], false);
  if(map)map.on('click', event => pin(event.latlng.lat, event.latlng.lng, true));
  document.addEventListener('farm-map-center', event => {if(map)map.setView(event.detail.center, event.detail.zoom);});
  document.addEventListener('farm-map-clear', () => {
    if (marker) { map.removeLayer(marker); marker = undefined; }
    lat.value = ''; lon.value = ''; confirmation.checked = false;
  });
  [lat, lon].forEach(input => input.addEventListener('change', () => {
    confirmation.checked = false;
    if (!lat.value.trim() || !lon.value.trim()) return;
    pin(Number(lat.value), Number(lon.value), false);
  }));
  document.getElementById('locate-farm')?.addEventListener('click', () => {
    if (!navigator.geolocation) {if(status)status.textContent=status.dataset.denied;return;}
    navigator.geolocation.getCurrentPosition(position => {
      pin(position.coords.latitude,position.coords.longitude,true);
      if(map)map.setView([position.coords.latitude,position.coords.longitude],17);
      if(status)status.textContent=status.dataset.located;
    },()=>{if(status)status.textContent=status.dataset.denied;},{enableHighAccuracy:true,timeout:12000,maximumAge:0});
  });
})();
