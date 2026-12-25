// Test-only function, run unchanged in both engines against generated fixtures.
async (step, png) => {
  const wait = async (check, name) => {
    const start = performance.now();
    for (;;) {
      const found = check();
      if (found) return found;
      if (performance.now() - start > 12000) throw Error(name);
      await new Promise(r => setTimeout(r, 20));
    }
  };
  const find = selector => document.querySelector(selector);
  const button = name => [...document.querySelectorAll('button')]
    .find(b => b.textContent.trim() === name && !b.disabled);
  const paint = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  if (step === 'gate') {
    await wait(() => find('input[autocomplete=username]'), 'account');
    await paint();
    return button('Create account') ? 'setup' : 'login';
  }
  if (step === 'login') {
    const setup = Boolean(button('Create account'));
    for (const input of document.querySelectorAll('input[autocomplete]')) {
      if (input.autocomplete === 'name') continue;
      const value = input.autocomplete === 'username' ? 'lab-owner' : 'Fictional-lab-only-379!';
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(input, value);
      input.dispatchEvent(new Event('input', { bubbles: true }));
    }
    await paint();
    button(setup ? 'Create account' : 'Sign in').click();
    await wait(() => find('input[type=checkbox]') || find('#shell-navigation'), 'admission');
    if (!find('#shell-navigation')) {
      find('input[type=checkbox]').click();
      (await wait(() => button('Skip for now'), 'acknowledge')).click();
    }
    await wait(() => find('.identify-choose'), 'check');
    await paint();
    return 'signed-in';
  }
  if (step === 'navigate') {
    const start = performance.now();
    find('#shell-navigation button[aria-label="Review photos"]').click();
    await wait(() => find('input[webkitdirectory]'), 'queue');
    await paint();
    const elapsed = performance.now() - start;
    find('#shell-navigation button[aria-label="Check a photo"]').click();
    await wait(() => find('.identify-choose'), 'return');
    await paint();
    return Math.round(elapsed);
  }
  if (step === 'picker') {
    const input = find('input.hidden-file');
    for (const ev of ['change', 'cancel'])
      input.addEventListener(ev, () => { document.body.dataset.picker = ev; }, { once: true });
    const rect = find('.identify-choose').getBoundingClientRect();
    return { x: Math.round(rect.x + rect.width/2), y: Math.round(rect.y + rect.height/2) };
  }
  if (step === 'upload' || step === 'picked') {
    const start = performance.now();
    if (step === 'upload') {
      const dt = new DataTransfer();
      const bytes = Uint8Array.from(atob(png), c => c.charCodeAt(0));
      dt.items.add(new File([bytes], 'test.png', { type: 'image/png' }));
      const input = find('input.hidden-file');
      input.files = dt.files;
      input.dispatchEvent(new Event('change', { bubbles: true }));
    }
    await wait(() => find('[aria-label="Recognition results"]') &&
      button('Save as an Event…'), 'synthetic result');
    await paint();
    return Math.round(performance.now() - start);
  }
}
