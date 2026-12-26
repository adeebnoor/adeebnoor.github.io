// All links remain usable without JavaScript. Filter only this site's public text.
(() => {
  const ar = document.documentElement.lang === 'ar';
  if (location.hash === '#posts-archive' && !document.getElementById('posts-archive')) {
    location.replace((ar ? '/ar/' : '/') + 'linkedin.html#posts-archive');
    return;
  }
  const normalize = text => text.normalize('NFKD').replace(/[\u0640\u064b-\u065f\u0300-\u036f]/gu, '').toLowerCase();
  // Share the direct link to one story; copy it where the device has no share sheet.
  for (const button of document.querySelectorAll('.story-share')) {
    const label = button.textContent;
    button.hidden = false;
    button.addEventListener('click', async () => {
      const url = location.origin + location.pathname + '#' + button.dataset.story;
      const title = button.closest('details').querySelector('summary').textContent;
      try {
        if (navigator.share) return await navigator.share({title, url});
        await navigator.clipboard.writeText(url);
        button.textContent = ar ? 'نُسخ الرابط' : 'Link copied';
        setTimeout(() => { button.textContent = label; }, 2500);
      } catch (error) {
        if (error.name !== 'AbortError') window.prompt(ar ? 'انسخ الرابط' : 'Copy the link', url);
      }
    });
  }
  for (const section of document.querySelectorAll('[data-catalog]')) {
    const controls = section.querySelector('.catalog-filter');
    const more = section.querySelector('.more-records');
    const input = controls.querySelector('input');
    const filter = controls.querySelector('select');
    const counter = controls.querySelector('output');
    const list = Array.from(section.querySelectorAll('[data-entry]'), node => ({
      node, type: node.dataset.entry, text: normalize(node.textContent),
    }));
    const size = 8;
    let limit = size;
    function update() {
      const words = normalize(input.value).split(/\s+/).filter(Boolean);
      let n = 0;
      for (const {node, type, text} of list) {
        const match = (!filter.value || type === filter.value) && words.every(w => text.includes(w));
        node.hidden = !match || ++n > limit;
      }
      counter.textContent = n ? (ar ? 'عرض ' : 'Showing ') + Math.min(n,limit) + (ar ? ' من ' : ' of ') + n : (ar ? 'لا توجد نتائج' : 'No matches');
      more.hidden = limit >= n;
    }
    function reveal() {
      const target = document.getElementById(location.hash.slice(1));
      if (!target || !section.contains(target)) return;
      if (section.tagName === 'DETAILS') section.open = true;
      const pos = list.findIndex(item => item.node === target);
      if (pos < 0) return;
      filter.value = input.value = '';
      limit = Math.max(pos + 1, size);
      update();
      target.querySelector('details')?.setAttribute('open', '');
      target.scrollIntoView();
    }
    controls.hidden = false;
    controls.addEventListener('input', () => { limit = size; update(); });
    more.addEventListener('click', () => {
      const first = list.find(item => item.node.hidden && (!filter.value || item.type===filter.value) &&
        normalize(input.value).split(/\s+/).every(w=>item.text.includes(w)));
      limit += size;
      update();
      first?.node.querySelector('a')?.focus({preventScroll:true});
    });
    update();
    reveal();
    window.addEventListener('hashchange',reveal);
  }
})();
