// Runs only in the lab automation harness, against React's real controls.
async step => {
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
  if (step === 'register') {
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
