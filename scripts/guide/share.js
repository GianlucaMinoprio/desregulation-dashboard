function openStoryShare({url, title, description, image, alt}) {
  const trigger = document.activeElement;
  const dialog = document.createElement('dialog');
  dialog.id = 'friend-dialog';
  dialog.setAttribute('aria-labelledby', 'friend-heading');
  const get = id => dialog.querySelector('#friend-' + id);
  const icon = path => `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  // Static template and icon paths only. Story data goes through DOM properties below.
  dialog.innerHTML = `
    <div class="friend-head">
      <button id="friend-back" type="button" aria-label="Volver al mensaje" hidden>${icon('M20 12H4m7-7-7 7 7 7')}</button>
      <h2 id="friend-heading">¿A quién le puede servir?</h2>
      <button id="friend-close" type="button" aria-label="Cerrar" autofocus>${icon('M6 6l12 12M6 18 18 6')}</button>
    </div>
    <div id="friend-main">
      <a id="friend-link" target="_blank" rel="noopener noreferrer">
        <img id="friend-preview" width="1200" height="630" alt="">
        <strong id="friend-title"></strong><span id="friend-domain"></span>
      </a>
      <label for="friend-message">Tu mensaje</label>
      <textarea id="friend-message" rows="4" autocomplete="off" aria-describedby="friend-note"></textarea>
      <p id="friend-note">El enlace se agrega al final.</p>
      <button type="button" class="friend-primary" id="friend-whatsapp">Abrir WhatsApp ${icon('M6 18 18 6M7 6h11v11')}</button>
      <div class="friend-actions">
        <button type="button" id="friend-copy">${icon('M10 14a4.5 4.5 0 0 0 6.4 0l4-4a4.5 4.5 0 0 0-6.4-6.4L12 5.5M14 10a4.5 4.5 0 0 0-6.4 0l-4 4a4.5 4.5 0 0 0 6.4 6.4l2-1.9')}<span>Copiar enlace</span></button>
        <button type="button" id="friend-native">${icon('M12 15V3m-5 5 5-5 5 5M6 11H4v10h16V11h-2')}Más opciones</button>
      </div>
      <p id="friend-status" role="status"></p>
      <input id="friend-manual" aria-label="Enlace para copiar" readonly hidden>
      <button type="button" id="friend-story">${icon('M7 2h10q2 0 2 2v16q0 2-2 2H7q-2 0-2-2V4q0-2 2-2ZM10 18h4')}Ver historia para Instagram ${icon('M9 6l6 6-6 6')}</button>
    </div>
    <div id="friend-portrait" hidden>
      <p id="friend-progress" role="status"></p>
      <img id="friend-result" width="1080" height="1920" hidden alt="">
      <a id="friend-download" class="friend-primary" hidden>${icon('M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5')}Descargar historia</a>
    </div>`;
  language.bind(dialog);
  const cover = get('preview'), message = get('message'), status = get('status');
  const domain = new URL(url).hostname;
  cover.alt = alt;
  cover.src = image;
  get('link').href = url;
  get('title').textContent = title;
  get('domain').textContent = domain;
  message.value = description;
  get('whatsapp').onclick = () => {
    const text = [message.value.trim(), url].filter(Boolean).join('\n\n');
    window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener,noreferrer');
  };
  get('native').hidden = typeof navigator.share !== 'function';
  get('native').onclick = async () => {
    try {
      await navigator.share({title, text: message.value.trim(), url});
    } catch (error) {
      if (error.name !== 'AbortError') status.textContent = t('No se pudo compartir. Probá copiar el enlace.');
    }
  };
  let timer, portraitURL;
  get('copy').onclick = async () => {
    const field = get('manual'), label = get('copy').querySelector('span');
    clearTimeout(timer);
    try {
      await navigator.clipboard.writeText(url);
      field.hidden = true;
      status.textContent = label.textContent = t('Enlace copiado');
      status.className = 'friend-quiet';
      timer = setTimeout(() => {
        label.textContent = t('Copiar enlace');
        status.textContent = '';
        status.className = '';
      }, 1800);
    } catch {
      label.textContent = t('Copiar enlace');
      status.className = '';
      status.textContent = t('Copiá el enlace seleccionado:');
      field.value = url;
      field.hidden = false;
      field.focus();
      field.select();
    }
  };

  // Only the reviewed public fields enter the image, never the editable message.
  async function renderPortrait() {
    await Promise.all([cover.decode(), document.fonts.ready]);
    const canvas = document.createElement('canvas');
    canvas.width = 1080;
    canvas.height = 1920;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#fbfaf6';
    ctx.fillRect(0, 0, 1080, 1920);
    ctx.drawImage(cover, 0, 205, 1080, 567);
    ctx.textAlign = 'center';
    function block(text, size, weight, leading, height) {
      const words = text.trim().split(/\s+/);
      for (; size >= 28; size -= 2) {
        ctx.font = `${weight} ${size}px Instrument, Arial, sans-serif`;
        ctx.letterSpacing = `${-size * (weight === 700 ? .035 : .012)}px`;
        const wrap = width => {
          const lines = [];
          let line = '';
          for (const word of words) {
            const next = line ? line + ' ' + word : word;
            if (line && ctx.measureText(next).width > width) {
              lines.push(line);
              line = word;
            } else line = next;
          }
          return lines.concat(line);
        };
        let lines = wrap(920);
        const step = Math.round(size * leading);
        if (lines.length * step > height || lines.some(line => ctx.measureText(line).width > 920)) continue;
        // Balance lines without adding a row or dropping a qualifying clause.
        for (let width = 900; width >= 620; width -= 20) {
          const balanced = wrap(width);
          if (balanced.length > lines.length) break;
          lines = balanced;
        }
        return {lines, step, font:ctx.font, spacing:ctx.letterSpacing, height:step * lines.length};
      }
      throw new Error('Texto demasiado largo');
    }
    const headline = block(title, 88, 700, 1.08, 305);
    const body = block(description, 52, 500, 1.27, 660 - headline.height);
    let y = 807 + (660 - headline.height - body.height) / 3;
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#102846';
    for (const part of [headline, body]) {
      ctx.font = part.font;
      ctx.letterSpacing = part.spacing;
      for (const line of part.lines) {
        ctx.fillText(line, 540, y + part.step / 2);
        y += part.step;
      }
      y += 44;
    }
    ctx.fillStyle = '#f7c452';
    ctx.fillRect(470, 1562, 140, 9);
    ctx.fillStyle = '#102846';
    ctx.font = '650 45px Instrument, Arial, sans-serif';
    ctx.fillText(domain, 540, 1635);
    // Idle toBlob callbacks can stall behind the guide's animated canvas.
    return canvas.toDataURL('image/jpeg', .94);
  }
  function showPortrait(show) {
    get('main').hidden = show;
    get('portrait').hidden = get('back').hidden = !show;
    get('heading').textContent = show ? t('Historia para Instagram') : t('¿A quién le puede servir?');
    get(show ? 'back' : 'story').focus();
    if (show) dialog.scrollTop = 0;
  }
  get('back').onclick = () => showPortrait(false);
  get('story').onclick = async () => {
    showPortrait(true);
    const progress = get('progress');
    if (portraitURL || progress.dataset.busy) return;
    progress.dataset.busy = '1';
    progress.textContent = t('Preparando imagen…');
    try {
      portraitURL = await renderPortrait();
      if (!dialog.open) return;
      const result = get('result'), download = get('download');
      result.alt = `${alt} ${title}. ${description} ${domain}`;
      result.src = download.href = portraitURL;
      download.download = (new URL(url).pathname.split('/').filter(Boolean).pop() || 'historia') + '.jpg';
      progress.textContent = '';
      result.hidden = download.hidden = false;
    } catch {
      progress.textContent = t('No se pudo crear la imagen. Volvé al mensaje para compartir el enlace.');
    } finally {
      delete progress.dataset.busy;
    }
  };
  get('close').onclick = () => dialog.close();
  dialog.onclick = event => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  };
  dialog.onclose = () => {
    clearTimeout(timer);
    dialog.remove();
    if (trigger.isConnected) trigger.focus({preventScroll:true});
  };
  document.body.append(dialog);
  dialog.showModal();
  message.style.height = `${message.scrollHeight + 2}px`;
}