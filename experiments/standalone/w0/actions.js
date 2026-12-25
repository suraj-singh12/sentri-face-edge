// Runs only in the lab automation harness, against React's real controls.
async (step, png) => {
  const one = s => document.querySelector(s);
  const all = s => Array.from(document.querySelectorAll(s));
  const wait = async fn => {
    for (let i = 0; i < 150; i++) {
      const node = fn();
      if (node) return node;
      await new Promise(resolve => setTimeout(resolve, 40));
    }
    throw Error(step);
  };
  const click = async (selector, text) => (await wait(() => all(selector).find(
    el => !el.disabled && (!text || el.textContent.trim() === text)))).click();
  const nav = label => click('#shell-navigation button[aria-label="' + label + '"]');
  if (step === 'setupReady') {
    await wait(() => one('input[autocomplete=name]') &&
      all('button').some(el => el.textContent.trim() === 'Create account' && !el.disabled));
  } else if (step === 'register') {
    await nav('People');
    await click('button', 'Add person');
    await click('[role=menuitem]', 'Add without photo');
    for (const [name, value] of Object.entries({
      Rank: 'Inspector', Name: 'Synthetic Example', Country: 'India',
      'Place seen': 'Test room', 'Event or occasion': 'Test meeting'
    })) {
      const input = await wait(() => all('[role=dialog] label').find(l =>
        l.textContent.replace('*', '').trim() === name)?.control);
      input.focus();
      Object.getOwnPropertyDescriptor(Object.getPrototypeOf(input), 'value').set.call(input, value);
      input.dispatchEvent(new Event('input', { bubbles: true }));
      if (name === 'Country') await click('[role=option]', value);
      await new Promise(resolve => setTimeout(resolve, 80));
    }
    await click('[role=dialog] button[type=submit]', 'Add person');
    await wait(() => !one('[role=dialog]') && document.body.innerText.includes('Synthetic Example'));
  } else if (step === 'persist') {
    await nav('People');
    await wait(() => document.body.innerText.includes('Synthetic Example'));
  } else if (step === 'openPerson') {
    await nav('People');
    const name = await wait(() => all('*').find(x => !x.children.length && x.textContent.trim() === 'Synthetic Example' && x.offsetWidth));
    name.click();
    await click('button[aria-label="More"]');
    await click('[role=menuitem]', 'Reference photos…');
    await wait(() => one('[role=dialog] .sf-ref-heading'));
  } else if (step === 'reference') {
    await click('[role=dialog] button', 'Add reference photo…');
    await click('[role=dialog] input[type=checkbox]');
    const input = await wait(() => one('[role=dialog] input[type=file]:enabled'));
    const dt = new DataTransfer();
    dt.items.add(new File([Uint8Array.from(atob(png), c => c.charCodeAt(0))], 'warn.png', {type:'image/png'}));
    input.files = dt.files;
    input.dispatchEvent(new Event('change', { bubbles: true }));
    await wait(() => document.body.innerText.includes('Some facial features are hard to see.'));
  } else if (step === 'confirm') {
    await click('[role=dialog] button', 'Confirm Reference Only');
    await wait(() => document.body.innerText.includes('Reference photo added.'));
  } else if (step === 'referencePresent') {
    await wait(() => one('.sf-ref-tile[data-active] img')?.naturalWidth);
  } else if (step === 'lock') {
    await nav('Settings');
    await click('button', 'Lock SentriFace');
    await wait(() => document.body.innerText.includes('Locked to protect'));
  } else if (step === 'logout') {
    await click('.shell-account');
    await click('[role=menuitem]', 'Sign out');
    await wait(() => one('input[autocomplete=username]') && !one('#shell-navigation'));
  } else if (step === 'again') {
    await nav('Check a photo');
    await wait(() => one('.identify-choose'));
  } else if (step === 'clear') {
    await click('button', 'Check another photo');
    await wait(() => one('.identify-choose'));
  } else if (step === 'draft') {
    await click('button', 'Save as an Event…');
    const input = await wait(() => all('label').find(l => l.textContent.startsWith('Event / occasion'))?.control);
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(input), 'value').set.call(input, 'W0 unfinished');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    await wait(() => localStorage.getItem('sentriface.recognize.eventDraft')?.includes('W0 unfinished'));
  } else if (step === 'state') {
    return {
      draft: !!localStorage.getItem('sentriface.recognize.eventDraft')?.includes('W0 unfinished'),
      review: !!JSON.parse(localStorage.getItem('sentriface.recognize.result')),
      view: !!localStorage.getItem('sentriface.activeView')
    };
  } else if (step === 'permission') {
    return await Notification.requestPermission();
  } else if (step === 'cancelled') {
    return await wait(() => document.body.dataset.picker === 'cancel');
  }
  return true;
}
