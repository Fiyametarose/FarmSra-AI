(() => {
  const sidebar=document.getElementById('appSidebar'),backdrop=document.getElementById('sidebarBackdrop'),toggle=document.getElementById('sidebarToggle');
  if(!sidebar||!toggle||!backdrop)return;
  const mobile=window.matchMedia('(max-width: 900px)');
  const setOpen=open=>{
    const expanded=mobile.matches&&open;
    sidebar.inert=mobile.matches&&!expanded;
    sidebar.classList.toggle('open',expanded);backdrop.classList.toggle('active',expanded);
    toggle.setAttribute('aria-expanded',String(expanded));
    toggle.setAttribute('aria-label',expanded?toggle.dataset.closeLabel:toggle.dataset.openLabel);
    if(!expanded&&sidebar.contains(document.activeElement))toggle.focus();
  };
  sidebar.querySelectorAll('nav a.active').forEach(link=>link.setAttribute('aria-current','page'));
  toggle.addEventListener('click',()=>{const open=toggle.getAttribute('aria-expanded')!=='true';setOpen(open);if(open)sidebar.querySelector('nav a')?.focus();});
  backdrop.addEventListener('click',()=>setOpen(false));
  sidebar.addEventListener('click',event=>{if(event.target.closest('a')&&mobile.matches)setOpen(false);});
  document.addEventListener('keydown',event=>{
    if(!mobile.matches||toggle.getAttribute('aria-expanded')!=='true')return;
    if(event.key==='Escape'){setOpen(false);toggle.focus();}
    if(event.key==='Tab'){
      const fields=[toggle,...sidebar.querySelectorAll('a[href],button:not([disabled])')];
      if(event.shiftKey&&document.activeElement===fields[0]){event.preventDefault();fields.at(-1).focus();}
      else if(!event.shiftKey&&document.activeElement===fields.at(-1)){event.preventDefault();toggle.focus();}
    }
  });
  mobile.addEventListener('change',()=>setOpen(false));setOpen(false);
})();
