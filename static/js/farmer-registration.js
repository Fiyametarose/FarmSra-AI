/* Registration presentation only; Django remains the password/consent validator. */
(() => {
  const form=document.getElementById('farmer-registration-form');
  if (!form) return;
  const submit=form.querySelector('button[type=submit]');
  const original=submit.textContent;
  const status=form.querySelector('.signup-status');
  const toggles=form.querySelectorAll('.signup-password-toggle');
  toggles.forEach(button => {
    button.hidden=false;
    button.addEventListener('click', () => {
      const input=document.getElementById(button.getAttribute('aria-controls'));
      const visible=input.type==='password';
      input.type=visible ? 'text' : 'password';
      button.setAttribute('aria-pressed',String(visible));
      button.textContent=visible ? button.dataset.hide : button.dataset.show;
    });
  });
  form.addEventListener('submit', event => {
    if (form.dataset.submitting==='true') {event.preventDefault();return;}
    if (!form.checkValidity()) return;
    form.dataset.submitting='true';form.setAttribute('aria-busy','true');
    submit.disabled=true;submit.textContent=form.dataset.creating;status.textContent=form.dataset.creating;
  });
  window.addEventListener('pageshow', () => {
    form.dataset.submitting='false';form.removeAttribute('aria-busy');
    submit.disabled=false;submit.textContent=original;status.textContent='';
    toggles.forEach(button => {
      document.getElementById(button.getAttribute('aria-controls')).type='password';
      button.setAttribute('aria-pressed','false');button.textContent=button.dataset.show;
    });
  });
})();
