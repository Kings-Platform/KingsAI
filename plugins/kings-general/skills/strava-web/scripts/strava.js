// Strava website helpers. Run the whole file once in a logged-in www.strava.com tab; it defines
// window.strava. Calls go through the page's own session: no token, no API app.
window.strava = (() => {
  const HEADERS = { 'X-Requested-With': 'XMLHttpRequest', Accept: 'application/json' };
  // Tags come back as numeric ids but are saved by name. Only confirmed pairs go here.
  const TAG_NAMES = { 2: 'Workout', 3: 'Commute', 13: 'WithPet' };
  // Set by Strava itself (4 virtual ride, 5 run, 6 ride, 8 hike), never ticked in the editor, kept by a save that doesn't mention them.
  const AUTOMATIC_TAGS = ['4', '5', '6', '8'];
  const ALL_TAGS = ['Race', 'Workout', 'LongRun', 'Commute', 'ForACause', 'Recovery', 'WithKid', 'WithPet', 'Competition'];

  const wait = ms => new Promise(done => setTimeout(done, ms));
  const idOf = m => String(m.id_str || m.id);
  const localTime = m => new Date(m.start_date_local_raw * 1000).toISOString().slice(0, 16);
  const text = value => (value || '').replace(/\r/g, '');
  const tagIds = m => Object.keys(m.tags || {}).filter(k => m.tags[k] && !AUTOMATIC_TAGS.includes(k));
  const tagsOf = m => tagIds(m).map(k => TAG_NAMES[k] || `unknown:${k}`);

  async function page(number) {
    const response = await fetch(`/athlete/training_activities?page=${number}&per_page=20`, { headers: HEADERS });
    if (!response.ok) throw new Error(`list page ${number}: HTTP ${response.status}`);
    return (await response.json()).models;
  }

  // Newest first, every activity whose local start is on or after `since` (YYYY-MM-DD).
  // Pages are only fetched until `since` is reached, so a high cap costs nothing for recent dates.
  async function models(since, maxPages = 60) {
    const found = [];
    for (let number = 1; number <= maxPages; number++) {
      const batch = await page(number);
      found.push(...batch.filter(m => localTime(m) >= since));
      if (batch.length < 20 || localTime(batch[batch.length - 1]) < since) return found;
      await wait(250);
    }
    throw new Error(`more than ${maxPages} pages since ${since}: use a later date`);
  }

  const summary = m => ({
    id: idOf(m), start: localTime(m), sport: m.sport_type, name: m.name, description: text(m.description),
    meters: Math.round(m.distance_raw), moving: m.moving_time, indoor: !!m.trainer, tags: tagsOf(m),
    url: `https://www.strava.com/activities/${idOf(m)}`,
  });

  const list = async since => (await models(since)).map(summary);

  // changes: { name?, description?, tags? }. What isn't given stays as it is.
  // since: a date on or before the activity's. expectName: refuse when the title changed meanwhile.
  async function save(id, changes, { since, expectName, dryRun = false }) {
    const extra = Object.keys(changes).filter(k => !['name', 'description', 'tags'].includes(k));
    if (extra.length) throw new Error(`field not supported: ${extra}`);
    const find = async () => (await models(since)).find(m => idOf(m) === String(id));
    const before = await find();
    if (!before) throw new Error(`activity ${id} not found since ${since}`);
    if (expectName !== undefined && before.name !== expectName) throw new Error(`title is now "${before.name}"`);

    const tags = changes.tags || tagsOf(before);
    const bad = [...tags, ...tagsOf(before)].filter(t => !ALL_TAGS.includes(t));
    if (bad.length) throw new Error(`tag not mapped, saving could erase it: ${bad}`);

    const fields = {};
    if (changes.name !== undefined) fields.name = changes.name;
    if (changes.description !== undefined) fields.description = changes.description;
    if (dryRun) return { dryRun: true, before: summary(before), fields, tags };

    // The list's model lacks these two form fields; without them Strava clears the tags and the indoor flag.
    const body = { ...before, id: String(id), ...fields, 'activity[tags][]': ['', ...tags], 'activity[trainer]': before.trainer ? '1' : '0' };
    const response = await fetch(`/athlete/training_activities/${id}`, {
      method: 'PUT',
      headers: { ...HEADERS, 'Content-Type': 'application/json', 'X-CSRF-Token': document.querySelector('meta[name=csrf-token]').content },
      body: JSON.stringify(body),
    });
    if (!response.ok) throw new Error(`save: HTTP ${response.status}`);
    await wait(1500);

    const after = await find();
    if (!after) throw new Error('saved, but the activity was not found when reading back');
    const allowed = ['name', 'description', ...(changes.tags ? ['tags', 'selected_tag_type', 'commute'] : [])];
    const changed = Object.keys(before).filter(k => JSON.stringify(before[k]) !== JSON.stringify(after[k]));
    const unexpected = changed.filter(k => !allowed.includes(k));
    const matches = Object.keys(fields).every(k => text(after[k]) === text(fields[k]))
      && JSON.stringify([...tags].sort()) === JSON.stringify(tagsOf(after).sort());
    return { ok: matches && !unexpected.length, changed, unexpected, before: summary(before), after: summary(after) };
  }

  // Seconds between distance updates. In a pool each update is one length, so slow lengths and
  // long gaps show how the session was built.
  async function lengths(id) {
    const response = await fetch(`/activities/${id}/streams?stream_types[]=time&stream_types[]=distance`, { headers: HEADERS });
    if (!response.ok) throw new Error(`streams: HTTP ${response.status}`);
    const { time = [], distance = [] } = await response.json();
    const result = [];
    let last = 0;
    for (let i = 1; i < distance.length; i++) {
      if (distance[i] > distance[last]) { result.push(`${Math.round(distance[i])}:${time[i] - time[last]}`); last = i; }
    }
    return result.join(' ');
  }

  // Long results are cut by the browser tool: show them on the page, then read the page's text.
  function show(value) {
    const box = document.createElement('article');
    box.style.whiteSpace = 'pre';
    box.textContent = JSON.stringify(value, null, 1);
    document.body.replaceChildren(box);
    return `${box.textContent.length} characters on the page`;
  }

  return { list, save, lengths, show };
})();
'strava ready'
