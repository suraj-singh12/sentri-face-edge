// Acceptance only (#238). Product workflows in the real desktop window, synthetic data only.
// Selectors follow the qualified browser suites (tests/test_browser_operator_flows.py).
async (step, arg) => {
  const one = selector => document.querySelector(selector);
  const all = (selector, scope = document) => Array.from(scope.querySelectorAll(selector));
  const text = () => document.body.innerText;
  const clean = value => String(value || '').replace(/\s+/g, ' ').replace(/\s*\*\s*$/, '').trim();
  const visible = el => Boolean(el && (el.offsetWidth || el.offsetHeight || el.getClientRects().length));
  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
  const paint = () => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const wait = async (check, name, limit = 20000) => {
    const start = performance.now();
    for (;;) {
      let found;
      try { found = check(); } catch { found = null; }
      if (found) return found;
      if (performance.now() - start > limit) throw Error('wait:' + name);
      await sleep(50);
    }
  };
  // Accessible-name approximation: aria-label, else text without aria-hidden parts (keyboard hints).
  const textOf = el => Array.from(el.childNodes).map(node => node.nodeType === 3 ? node.textContent
    : node.nodeType === 1 && node.getAttribute('aria-hidden') !== 'true' ? textOf(node) : '').join('');
  const named = el => clean(el.getAttribute('aria-label') || textOf(el));
  const button = (name, scope = document) => all('button, [role=menuitem], [role=menuitemradio], [role=tab], [role=option], a', scope)
    .find(el => visible(el) && !el.disabled && el.getAttribute('aria-disabled') !== 'true' &&
      (typeof name === 'string' ? named(el) === name : name.test(named(el))));
  const click = async (name, scope, limit) => {
    const el = await wait(() => button(name, typeof scope === 'function' ? scope() : scope || document), String(name), limit);
    el.scrollIntoView({ block: 'center' });
    el.click();
    await paint();
    return el;
  };
  const dialog = name => all('[role=dialog]').find(el => visible(el) && (!name ||
    clean(el.getAttribute('aria-label')) === name || clean(document.getElementById(el.getAttribute('aria-labelledby'))?.textContent) === name));
  // Retained workspaces keep hidden copies of some regions, so only a visible one counts.
  const region = name => all(`[aria-label="${name}"]`).find(visible);
  const field = (label, scope = document) => {
    const found = all('label', scope).find(el => visible(el) && clean(el.textContent) === label);
    return found && (found.control || (found.htmlFor && document.getElementById(found.htmlFor)));
  };
  const setValue = (input, value) => {
    input.focus();
    const proto = input instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(input, value);
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
  };
  const fill = async (label, value, scope) => setValue(await wait(() => field(label, typeof scope === 'function' ? scope() : scope || document), label), value);
  const select = async (label, option, scope, { search = false } = {}) => {
    const input = await wait(() => field(label, typeof scope === 'function' ? scope() : scope || document), label);
    input.focus();
    input.click();
    if (search) setValue(input, option);
    await click(option, () => document, 8000);
    await paint();
  };
  const nav = async label => {
    const target = await wait(() => all('#shell-navigation button').find(el => visible(el) &&
      (clean(el.getAttribute('aria-label')) === label || clean(el.textContent).startsWith(label))), 'nav ' + label);
    target.click();
    await paint();
  };
  const settings = async section => {
    await nav('Settings');
    await click(section, () => one('[aria-label="Settings sections"]') || document);
  };
  const session = () => one('meta[name="sentriface-session-token"]').content;
  const api = async (path, init = {}) => {
    const response = await fetch(path, { ...init, headers: { 'X-SentriFace-Session': session(), 'X-SentriFace-Activity': 'background',
      ...(init.body ? { 'Content-Type': 'application/json' } : {}), ...(init.headers || {}) } });
    return { status: response.status, body: await response.json().catch(() => null) };
  };
  const filesFrom = list => {
    const transfer = new DataTransfer();
    for (const { name, data } of list) transfer.items.add(new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], name, { type: 'image/png' }));
    return transfer.files;
  };
  const putFiles = (input, list) => {
    input.files = filesFrom(list);
    input.dispatchEvent(new Event('change', { bubbles: true }));
  };
  const people = async () => {
    const body = (await api('/api/persons')).body;
    const list = Array.isArray(body) ? body : body?.persons || body?.items || [];
    return list.map(person => person.display_name || person.name);
  };

  if (step === 'profile') {
    const status = (await api('/api/license/status')).body || {};
    return { profile: status.development_profile || null, rankCountry: status.rank_country ?? null, status: status.status || null,
      notice: /simulated|development profile/i.test(text()) };
  }
  if (step === 'register') {
    await nav('People');
    await click('Add person');
    await click('Add without photo');
    const scope = () => dialog('Add a person without a photo') || dialog();
    await wait(scope, 'register dialog');
    const rank = Boolean(field('Rank', scope()));
    await fill('Name', arg.name, scope);
    if (rank) {
      await fill('Rank', 'Inspector', scope);
      await select('Country', 'India', scope, { search: true });
    }
    await fill('Event or occasion', 'Synthetic intake', scope);
    await fill('Place seen', 'Test room', scope);
    await click('Add person', scope);
    await wait(() => !dialog('Add a person without a photo') && text().includes(arg.name), 'registered');
    return { rankField: rank, people: await people() };
  }
  if (step === 'reference') {
    await nav('People');
    await click('Open ' + arg.name);
    await click('More');
    await click('Reference photos…');
    await wait(() => one('.sf-ref-heading'), 'reference list');
    await click(/^(Add reference photo…|Resume staged photo…)$/);
    const box = await wait(() => all('[role=dialog] input[type=checkbox]').find(visible), 'acknowledge');
    if (!box.checked) box.click();
    const input = await wait(() => all('[role=dialog] input[type=file]').find(el => !el.disabled), 'reference input');
    putFiles(input, [{ name: 'reference.png', data: arg.png }]);
    const confirm = await wait(() => button('Confirm Reference Only'), 'confirm reference', 30000);
    confirm.click();
    await wait(() => text().includes('Reference photo added.'), 'reference added', 20000);
    const active = await wait(() => one('.sf-ref-tile[data-active] img')?.naturalWidth || one('.sf-ref-grid img')?.naturalWidth, 'reference tile', 10000);
    return { added: true, imageWidth: active };
  }
  if (step === 'closeDialog') {
    const close = all('[role=dialog] button').find(el => visible(el) && /^Close/.test(clean(el.getAttribute('aria-label'))));
    if (close) close.click();
    await wait(() => !dialog(), 'dialog closed', 8000).catch(() => null);
    return true;
  }
  if (step === 'find') {
    const input = await wait(() => one('[aria-label="Find a person, Event or place"]'), 'find input');
    setValue(input, arg.query);
    const option = await wait(() => all('[role=listbox][aria-label="Find results"] [role=option]').find(el => el.textContent.includes(arg.query)), 'find result');
    return { found: true, option: clean(option.textContent).slice(0, 80) };
  }
  if (step === 'filter') {
    await nav('People');
    const main = () => one('main[aria-label="People"]') || document;
    await click(/^Filter/, main);
    await click(arg.value, () => document, 8000);
    await wait(() => /Showing \d+ of \d+ (person|people)/.test(main().innerText), 'filtered count');
    const summary = main().innerText.match(/Showing \d+ of \d+ (person|people)/)[0];
    const shown = Boolean(button('Open ' + arg.name, main()));
    return { summary, shown, filterButton: Boolean(button(/^Filter \(\d+\)$/, main())) };
  }
  if (step === 'pickerArm') {
    await nav('Check a photo');
    const input = await wait(() => one('input.hidden-file'), 'picker input');
    delete document.body.dataset.picker;
    for (const name of ['change', 'cancel']) input.addEventListener(name, () => { document.body.dataset.picker = name; }, { once: true });
    return true;
  }
  if (step === 'pickerResult') {
    // The orchestrator waits up to 30 s for the OS dialog, then answers it.
    const result = await wait(() => document.body.dataset.picker, 'picker ' + arg, 45000).catch(() => null);
    if (arg === 'select' && result === 'change') {
      await wait(() => one('[aria-label="Recognition results"]') && button('Save as an Event…'), 'picked result', 30000);
    }
    return result;
  }
  if (step === 'backupExport') {
    await settings('Backups & restore');
    const rows = () => all('button').filter(el => visible(el) && /^Actions for the backup made/.test(el.getAttribute('aria-label') || ''));
    const before = rows().length;
    await click('Create Backup');
    // Settings creates the backup directly. The shell's reminder asks first.
    const confirm = await wait(() => dialog() && button('Create backup', dialog()), 'confirm', 3000).catch(() => null);
    if (confirm) confirm.click();
    // Wait until the new row exists and creation has finished re-rendering the list.
    await wait(() => rows().length > before && !all('button').some(el => visible(el) && /^Creating/.test(clean(el.textContent))), 'backup row', 60000);
    await sleep(700);
    const openMenu = async () => {
      const target = rows()[0];
      target.scrollIntoView({ block: 'center' });
      await paint();
      target.click();
      return wait(() => button(/^Download backup /), 'download menu item', 6000);
    };
    // One bounded retry: a list re-render can close the menu as it opens.
    const item = await openMenu().catch(async () => {
      document.activeElement?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      await sleep(800);
      return openMenu();
    }).catch(() => {
      const seen = all('[role=menuitem], button').filter(visible).map(named).filter(name => /backup/i.test(name)).slice(0, 12);
      throw Error('wait:download menu item; visible: ' + JSON.stringify(seen));
    });
    item.click();
    await paint();
    const scope = () => dialog('Export encrypted backup') || dialog();
    await fill('Passphrase', arg.passphrase, scope);
    await fill('Confirm passphrase', arg.passphrase, scope);
    await click('Download encrypted backup', scope);
    await wait(() => text().includes('Encrypted backup exported'), 'export toast', 60000);
    return true;
  }
  if (step === 'queueStart') {
    await nav('Review photos');
    await wait(() => one('input[type=file][webkitdirectory]'), 'folder input');
    return true;
  }
  if (step === 'queueFallback') {
    putFiles(one('input[type=file][webkitdirectory]'), arg);
    return true;
  }
  if (step === 'queueReview') {
    const occasionLabel = 'Event / occasion';
    await wait(() => button('Confirm Event grouping'), 'grouping', 60000);
    const photos = (text().match(/(\d+) photos?/) || [])[1] || null;
    const single = button('One Event');
    if (single && single.getAttribute('aria-pressed') !== 'true') single.click();
    await click('Confirm Event grouping');
    const details = () => region('Event details') || document;
    await fill(occasionLabel, 'Desktop folder review', details);
    await fill('Location', 'Dock 7', details);
    await click('Confirm Event', details);
    const decided = () => { const m = text().match(/(\d+) of (\d+) decided/); return m ? [Number(m[1]), Number(m[2])] : null; };
    const total = (await wait(decided, 'decision count', 30000))[1];
    const before = await people();
    const photoAt = () => (text().match(/Photo (\d+) of \d+/) || [])[1];
    let lastPhoto = photoAt();
    await click('Create new person');
    if (field('Rank')) {
      await fill('Rank', 'Rgr');
      await select('Country', 'India', null, { search: true });
    }
    await fill('Name', arg.name);
    const tag = field('Tag');
    if (tag && !tag.value) await select('Tag', 'Regular');
    await click('Confirm');
    await wait(() => decided()?.[0] >= 1, 'first decision', 20000);
    // Every other face is discarded. The review moves to the next undecided face itself.
    while (decided()[0] < total) {
      const count = decided()[0];
      // The review moves to the next photo after a short transition. Act only once it has.
      await wait(() => photoAt() && photoAt() !== lastPhoto, 'next photo after ' + lastPhoto, 10000).catch(() => null);
      await sleep(600);
      lastPhoto = photoAt();
      await click(/^Discard (\d+ selected faces?|Face)$/, document, 15000);
      const confirm = await wait(() => dialog() && button('Discard selected', dialog()), 'confirm discard', 3000).catch(() => null);
      if (confirm) confirm.click();
      await wait(() => decided()?.[0] > count, 'discarded ' + (count + 1), 15000);
    }
    let summary = null;
    for (let attempt = 0; attempt < 8 && !button('Complete Review'); attempt += 1) {
      const next = button('Continue to Relations') || button('Review decisions') || button('Check and finish');
      if (next) next.click();
      await sleep(900);
    }
    summary = (text().match(/\d+ accepted[^\n]*/) || [null])[0];
    await click('Complete Review', document, 15000);
    await wait(() => button('Back to Review photos') || button('Continue to next Event') || /Review complete/.test(text()), 'review receipt', 30000);
    return { photos, faces: total, summary, peopleBefore: before.length, peopleAfter: (await people()).length };
  }
  if (step === 'events') {
    await nav('Events');
    await wait(() => text().includes(arg), 'event listed', 15000);
    const response = await api('/api/encounters');
    const events = response.body?.events || response.body?.items || [];
    return { listed: true, count: Array.isArray(events) ? events.length : null, status: response.status };
  }
  if (step === 'addAccount') {
    await settings('User accounts');
    await click('New account');
    const scope = () => dialog('New account') || dialog();
    await fill('Full name', 'Synthetic Operator', scope);
    await fill('Sign-in name', arg.username, scope);
    await fill('Temporary password', arg.password, scope);
    const roles = await wait(() => one('[role=dialog] [role=group][aria-label="Roles"]'), 'roles');
    for (const box of all('input[type=checkbox]', roles)) {
      if (box.checked !== (box.getAttribute('aria-label') === 'Operator')) box.click();
    }
    await click('Create account', scope);
    await wait(() => /Account created for/.test(text()), 'account created', 15000);
    return true;
  }
  if (step === 'signIn') {
    await wait(() => one('input[autocomplete=username]'), 'sign-in form');
    for (const input of all('input[autocomplete]')) {
      if (input.autocomplete === 'username') setValue(input, arg.username);
      if (input.autocomplete === 'current-password') setValue(input, arg.password);
    }
    await paint();
    await click(/^(Sign in|Unlock)$/);
    return true;
  }
  if (step === 'ownPassword') {
    await wait(() => text().includes('Choose a new password'), 'forced password', 15000);
    await fill('New password', arg);
    await fill('Confirm new password', arg);
    await click('Save and continue');
    await wait(() => one('#shell-navigation') || text().includes('Restore unfinished work?'), 'operator workspace', 20000);
    return true;
  }
  if (step === 'isolation') {
    const drafts = (await api('/api/drafts')).body;
    return {
      restoreOffered: text().includes('Restore unfinished work?'),
      local: Object.keys(localStorage).filter(key => key.startsWith('sentriface.') && (localStorage.getItem(key) || '').includes(arg)).length,
      server: JSON.stringify(drafts || {}).includes(arg),
      serverEntries: Object.keys(drafts?.entries || {}).length,
    };
  }
  if (step === 'noPhotoRankField') {
    await nav('People');
    await click('Add person');
    await click('Add without photo');
    const scope = await wait(() => dialog('Add a person without a photo') || dialog(), 'register dialog');
    await wait(() => field('Name', scope), 'name field');
    const rank = Boolean(field('Rank', scope));
    const country = Boolean(field('Country', scope));
    return { rank, country };
  }
  if (step === 'licencePanel') {
    await settings('License & activation');
    await wait(() => /Profile/.test(text()), 'profile row', 10000);
    return (text().match(/Profile[^\n]*\n?[^\n]*/) || [''])[0].slice(0, 160);
  }
  if (step === 'people') return people();
  return null;
}
