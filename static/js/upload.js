/* One upload form: optional crop association, no device or profile location. */
(() => {
  const form = document.getElementById('uploadForm');
  if (!form) return;
  const input = form.querySelector('input[type=file]');
  const preview = document.getElementById('image-preview');
  const dropzone = document.getElementById('photo-dropzone');
  const actions = document.getElementById('photo-actions');
  const name = document.getElementById('photo-name');
  let photoURL;
  const clearPhoto = () => {
    if (photoURL) URL.revokeObjectURL(photoURL);
    photoURL = null;
    preview.removeAttribute('src');
    preview.hidden = true;
  };
  function showPhoto() {
    clearPhoto();
    const file = input.files[0];
    name.textContent = file ? file.name : '';
    actions.hidden = !file;
    // Server-side decoding, format and size validation remains authoritative.
    if (file && ['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      photoURL = URL.createObjectURL(file);
      preview.src = photoURL;
      preview.hidden = false;
    }
  }
  input.addEventListener('change', showPhoto);
  document.getElementById('replace-photo').addEventListener('click', () => input.click());
  document.getElementById('remove-photo').addEventListener('click', () => {
    input.value = '';
    showPhoto();
    input.focus();
  });
  ['dragenter', 'dragover'].forEach(type => dropzone.addEventListener(type, event => {
    event.preventDefault();
    dropzone.classList.add('drag-over');
  }));
  dropzone.addEventListener('dragleave', () => dropzone.classList.remove('drag-over'));
  dropzone.addEventListener('drop', event => {
    event.preventDefault();
    dropzone.classList.remove('drag-over');
    // Ignore multiple-file drops; this workflow accepts one leaf photograph.
    if (event.dataTransfer.files.length !== 1) return;
    input.files = event.dataTransfer.files;
    input.dispatchEvent(new Event('change', {bubbles: true}));
  });
  preview.addEventListener('error', clearPhoto);
  window.addEventListener('pagehide', clearPhoto);
  window.addEventListener('pageshow', showPhoto);
  const crop = document.getElementById('id_registered_crop');
  const locations = JSON.parse(document.getElementById('crop-locations').textContent);
  const standalone = document.getElementById('standalone-location');
  const registered = document.getElementById('registered-location');
  function synchronizeLocation() {
    const linked = Boolean(crop.value);
    registered.hidden = !linked;standalone.hidden = linked;
    standalone.querySelector('fieldset').disabled = linked;
    document.getElementById('registered-location-summary').textContent = locations[crop.value] || document.getElementById('upload-location-text').dataset.missing;
  }
  crop.addEventListener('change',synchronizeLocation);
  window.addEventListener('pageshow',synchronizeLocation);
  synchronizeLocation();
})();
