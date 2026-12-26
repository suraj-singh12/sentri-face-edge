// Acceptance only. Evaluated in the real React interface against synthetic fixtures.
// Adapted from the W0 journey (c5cc246f) without its fixed credentials.
async (step, arg) => {
  const one = selector => document.querySelector(selector);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const text = () => document.body.innerText;
  const wait = async (check, name, limit = 20000) => {
    const start = performance.now();
    for (;;) {
      const found = check();
      if (found) return found;
      if (performance.now() - start > limit) throw Error('wait:' + name);
      await new Promise(resolve => setTimeout(resolve, 40));
    }
  };
  const button = name => all('button').find(b => b.textContent.trim() === name && !b.disabled);
  const click = async (name, scope = 'button') => (await wait(() => all(scope).find(
    el => !el.disabled && el.textContent.trim() === name), name)).click();
  const type = (input, value) => {
    input.focus();
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(input), 'value').set.call(input, value);
    input.dispatchEvent(new Event('input', { bubbles: true }));
  };
  const paint = () => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const nav = label => click(label, '#shell-navigation button').catch(async () => {
    (await wait(() => one(`#shell-navigation button[aria-label="${label}"]`), label)).click();
  });
  if (step === 'gate') {
    // Both fields and the form's own submit button, so a half-rendered gate is never misread.
    await wait(() => one('input[autocomplete=username]') && (button('Create account') || button('Sign in') || button('Unlock')), 'account');
    await paint();
    return { screen: button('Create account') ? 'setup' : 'login', text: text().slice(0, 400) };
  }
  if (step === 'login') {
    const setup = Boolean(button('Create account'));
    for (const input of all('input[autocomplete]')) {
      if (input.autocomplete === 'name') continue;
      type(input, input.autocomplete === 'username' ? arg.username : arg.password);
    }
    await paint();
    button(setup ? 'Create account' : button('Unlock') ? 'Unlock' : 'Sign in').click();
    const offered = () => text().includes('Restore unfinished work?');
    await wait(() => one('#shell-navigation') || one('input[type=checkbox]') || offered(), 'admission');
    if (!one('#shell-navigation') && !offered()) {
      // First administrator sign-in: acknowledge the recovery notice and continue.
      const box = one('input[type=checkbox]');
      if (box && !box.checked) box.click();
      (await wait(() => button('Skip for now'), 'acknowledge')).click();
    }
    await wait(() => one('#shell-navigation') || text().includes('Restore unfinished work?'), 'workspace');
    await paint();
    return text().includes('Restore unfinished work?') ? 'restore-offered' : 'signed-in';
  }
  if (step === 'workspace') {
    await wait(() => one('#shell-navigation'), 'workspace');
    await paint();
    return true;
  }
  if (step === 'upload') {
    const start = performance.now();
    performance.clearResourceTimings();
    const files = new DataTransfer();
    files.items.add(new File([Uint8Array.from(atob(arg), c => c.charCodeAt(0))], 'synthetic.png', { type: 'image/png' }));
    const input = one('input.hidden-file');
    input.files = files.files;
    input.dispatchEvent(new Event('change', { bubbles: true }));
    await wait(() => one('[aria-label="Recognition results"]') && button('Save as an Event…'), 'synthetic result');
    await paint();
    const total = performance.now() - start;
    // Server and transport time, separated from rendering, from Resource Timing.
    const api = performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname.startsWith('/api/'));
    const network = api.reduce((sum, entry) => sum + (entry.responseEnd - entry.requestStart), 0);
    return { total: Math.round(total), api: Math.round(network), calls: api.map(entry => new URL(entry.name).pathname) };
  }
  if (step === 'clear') {
    await click('Check another photo');
    await wait(() => one('.identify-choose'), 'clear');
    return true;
  }
  if (step === 'draft') {
    await click('Save as an Event…');
    const input = await wait(() => all('label').find(l => l.textContent.startsWith('Event / occasion'))?.control, 'event field');
    type(input, arg);
    await wait(() => localStorage.getItem('sentriface.recognize.eventDraft')?.includes(arg), 'local draft');
    return true;
  }
  if (step === 'state') {
    const field = all('label').find(l => l.textContent.startsWith('Event / occasion'))?.control;
    return {
      local: Boolean(localStorage.getItem('sentriface.recognize.eventDraft')?.includes(arg)),
      field: field?.value === arg,
      review: Boolean(JSON.parse(localStorage.getItem('sentriface.recognize.result') || 'null')),
      restoreOffered: text().includes('Restore unfinished work?'),
    };
  }
  if (step === 'restore') {
    await click('Restore');
    await wait(() => one('#shell-navigation'), 'restored workspace');
    const local = await wait(() => localStorage.getItem('sentriface.recognize.eventDraft')?.includes(arg), 'restored copy', 5000).catch(() => false);
    // The workspace reopens on the operator's last view. The draft lives in Check a photo,
    // and the Event form reopens there through its usual entry point.
    const field = () => all('label').find(l => l.textContent.startsWith('Event / occasion'))?.control;
    if (!field()) await nav('Check a photo');
    await wait(() => field() || button('Save as an Event…'), 'event entry', 6000).catch(() => null);
    if (!field() && button('Save as an Event…')) button('Save as an Event…').click();
    const shown = await wait(() => field()?.value === arg, 'restored field', 8000).then(() => true, () => false);
    return { local: Boolean(local), field: shown };
  }
  if (step === 'resume') {
    await click('Restore');
    await wait(() => one('#shell-navigation'), 'resumed workspace');
    return true;
  }
  if (step === 'views') {
    const reached = {};
    for (const [label, ready] of [['Review photos', () => one('input[webkitdirectory]')], ['People', () => text().includes('People')],
      ['Events', () => text().includes('Events')], ['World', () => text().includes('World')], ['Check a photo', () => one('#shell-navigation')]]) {
      await nav(label);
      reached[label] = await wait(ready, label, 8000).then(() => true, () => false);
      await paint();
    }
    return reached;
  }
  if (step === 'findOpen') {
    return Boolean(await wait(() => document.activeElement?.getAttribute('aria-label') === 'Find a person, Event or place', 'find', 5000).catch(() => null));
  }
  if (step === 'findClosed') {
    return await wait(() => !one('[aria-label="Find a person, Event or place"]'), 'find closed', 5000).then(() => true, () => false);
  }
  if (step === 'export') {
    await nav('Settings');
    await click('Activity log', 'button, a, [role=tab]');
    await click('Export…');
    return true;
  }
  if (step === 'discard') {
    await click('Discard…');
    await click('Discard unfinished work');
    await wait(() => one('#shell-navigation'), 'workspace after discard');
    return true;
  }
  if (step === 'checkpointed') {
    const response = await fetch('/api/drafts', { headers: {
      'X-SentriFace-Session': one('meta[name="sentriface-session-token"]').content, 'X-SentriFace-Activity': 'background' } });
    return response.ok && JSON.stringify(await response.json()).includes(arg);
  }
  if (step === 'lock') {
    await nav('Settings');
    await click('Lock SentriFace');
    await wait(() => text().includes('Locked to protect'), 'locked');
    return true;
  }
  if (step === 'signedOut') {
    await wait(() => one('input[autocomplete=username]') && !one('#shell-navigation'), 'sign-in screen', arg || 20000);
    return text().slice(0, 600);
  }
  if (step === 'logout') {
    (await wait(() => one('.shell-account') || one('[aria-label="Open account menu"]'), 'account menu')).click();
    await click('Sign out', '[role=menuitem]');
    await wait(() => one('input[autocomplete=username]') && !one('#shell-navigation'), 'signed out');
    return true;
  }
  if (step === 'people') {
    await nav('People');
    await wait(() => text().includes('People'), 'people');
    await paint();
    return true;
  }
  if (step === 'isolation') {
    return {
      node: typeof require !== 'undefined' || typeof process !== 'undefined',
      popup: Boolean(window.open('about:blank')),
      notification: await Notification.requestPermission(),
      foreign: await fetch('http://127.0.0.1:9/probe').then(() => 'reached', () => 'blocked'),
      mediaToken: all('img').some(img => /[?&]session=/.test(img.getAttribute('src') || '')),
      shell: one('meta[name="sentriface-shell"]')?.content || null,
    };
  }
  return null;
}
