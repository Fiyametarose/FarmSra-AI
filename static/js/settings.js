(() => {
  const reset = () => document.querySelectorAll('[data-settings-form] button[data-saving]').forEach(button => {
    button.disabled=false;button.textContent=button.dataset.original;button.removeAttribute('data-saving');
    button.closest('form').setAttribute('aria-busy','false');
  });
  window.addEventListener('pageshow', reset);
  document.querySelectorAll('[data-settings-form]').forEach(form => form.addEventListener('submit', () => {
    if(!form.checkValidity())return;
    const button=form.querySelector('button[type="submit"]');
    if(button){button.dataset.original=button.textContent;button.dataset.saving='1';button.textContent=form.dataset.saving;button.disabled=true;}
    form.setAttribute('aria-busy','true');
  }));
})();
