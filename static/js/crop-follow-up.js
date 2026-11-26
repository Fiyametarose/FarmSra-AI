/* Presentation only: local photo preview; submit still uses the Django form. */
(() => {
  document.querySelectorAll('[data-follow-up-form]').forEach(form => {
    const input=form.querySelector('input[type=file]');
    const preview=form.querySelector('.follow-up-preview');
    const image=preview.querySelector('img');
    let objectURL;
    function clearPreview() {
      if(objectURL)URL.revokeObjectURL(objectURL);
      objectURL=null;image.removeAttribute('src');preview.hidden=true;
    }
    input.addEventListener('change',() => {
      clearPreview();
      const file=input.files[0];
      if(!file || !['image/jpeg','image/png','image/webp'].includes(file.type))return;
      objectURL=URL.createObjectURL(file);image.src=objectURL;preview.hidden=false;
    });
    image.addEventListener('error',clearPreview);
    form.addEventListener('reset',clearPreview);
    window.addEventListener('pagehide',clearPreview);
    const submit=form.querySelector('button[type=submit]');
    const original=submit.textContent;
    form.addEventListener('submit',() => {
      submit.disabled=true;submit.textContent=submit.dataset.savingLabel;
      form.querySelector('[data-follow-up-status]').textContent=submit.dataset.savingLabel;
    });
    window.addEventListener('pageshow',() => {
      submit.disabled=false;submit.textContent=original;
      form.querySelector('[data-follow-up-status]').textContent='';
    });
  });
})();
