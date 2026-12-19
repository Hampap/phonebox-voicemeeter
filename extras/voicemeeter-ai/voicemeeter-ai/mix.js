(function () {
  const panel = window.phonebox;
  const live = document.getElementById('live');
  const advice = document.getElementById('advice');
  const channels = document.getElementById('channels');
  const messages = ['empty', 'offline', 'thinking', 'modelError', 'agentError',
    'vmMissing', 'vmLibrary', 'vmStopped', 'vmReadError', 'vmUnknown'];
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
    if (hasReading) live.textContent = [data.edition, panel.t('live')].filter(Boolean).join(' · ');
    advice.textContent = data.status === 'ready' && typeof data.advice === 'string'
      ? data.advice : panel.t(messages.includes(data.status) ? data.status : 'waiting');
    const rows = data.rows.slice(0, 64).filter(row => row && typeof row.label === 'string');
    for (const group of ['input', 'output', 'legacy']) {
      const members = rows.filter(row => (row.group || 'legacy') === group);
      if (!members.length) continue;
      if (group !== 'legacy') {
        const heading = document.createElement('h2');
        heading.textContent = panel.t(group === 'input' ? 'inputs' : 'outputs') + ' (' + members.length + ')';
        channels.appendChild(heading);
      }
      const list = document.createElement('dl');
      for (const row of members) list.appendChild(channelRow(row));
      channels.appendChild(list);
    }
  }

  function channelRow(row) {
    const item = document.createElement('div');
    item.className = 'row';
    const label = document.createElement('dt');
    label.textContent = row.slot && row.slot !== row.label ? row.slot + ' · ' + row.label : row.label;
    if (row.device) {
      const device = document.createElement('small');
      device.textContent = row.device;
      label.appendChild(device);
    }
    const value = document.createElement('dd');
    if (!Number.isFinite(row.value)) value.textContent = panel.t('unknown');
    else if (row.kind === 'gain') value.textContent = row.value.toLocaleString(panel.lang) + ' dB';
    else value.textContent = panel.t(row.value ? 'on' : 'off');
    if (row.mute === 1) {
      const muted = document.createElement('small');
      muted.textContent = panel.t('muted');
      value.appendChild(muted);
    }
    item.append(label, value);
    return item;
  }

  panel.on('lang', render);
  panel.on('push', function (values) {
    latest = values['voicemeeter-ai.mix'];
    render();
  });
}());
