(function () {
  const panel = window.phonebox;
  const live = document.getElementById('live');
  const advice = document.getElementById('advice');
  const channels = document.getElementById('channels');
  const messages = ['empty', 'offline', 'thinking', 'modelError', 'agentError'];
  let latest;
  let expiry;

  function render() {
    clearTimeout(expiry);
    channels.textContent = '';
    live.textContent = '';
    const data = latest && latest.data;
    if (!data || !Array.isArray(data.rows)) {
      advice.textContent = panel.t('waiting');
      return;
    }
    const remaining = latest.at + 30000 - Date.now();
    if (!Number.isFinite(remaining) || remaining <= 0) {
      advice.textContent = panel.t('stale');
      return;
    }
    expiry = setTimeout(render, Math.min(30000, remaining));
    const hasReading = data.rows.some(row => row && Number.isFinite(row.value));
    if (hasReading) live.textContent = panel.t('live');
    advice.textContent = data.status === 'ready' && typeof data.advice === 'string'
      ? data.advice : panel.t(messages.includes(data.status) ? data.status : 'waiting');
    for (const row of data.rows.slice(0, 64)) {
      if (!row || typeof row.label !== 'string') continue;
      const item = document.createElement('div');
      item.className = 'row';
      const label = document.createElement('dt');
      label.textContent = row.label;
      const value = document.createElement('dd');
      if (!Number.isFinite(row.value)) value.textContent = panel.t('unknown');
      else if (row.kind === 'gain') value.textContent = row.value.toLocaleString(panel.lang) + ' dB';
      else value.textContent = panel.t(row.value ? 'on' : 'off');
      item.append(label, value);
      channels.appendChild(item);
    }
  }

  panel.on('lang', render);
  panel.on('push', function (values) {
    latest = values['voicemeeter-ai.mix'];
    render();
  });
}());
