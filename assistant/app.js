const byId = id => document.getElementById(id);
const make = (tag, text) => {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
};
const examples = [
    ['Traffic queues', 'Show the five most congested intersections'],
    ['Signal policies', 'Compare fixed and AI signals'],
    ['Heavy rain', 'Show heavy rain at 18:30'],
    ['Demand +40%', 'Increase demand by 40%'],
    ['Lane closure', 'Close this lane for two hours'],
    ['Pedestrian street', 'Pedestrianize this street'],
    ['Sunset tour', 'Create a sunset tour'],
    ['Barceloneta', 'Follow a tourist to Barceloneta'],
    ['Forecast model', 'Show the forecast model']
];
for (const [label, text] of examples) {
    const button = make('button', label);
    button.type = 'button';
    button.onclick = () => { byId('query').value = text; byId('query').form.requestSubmit(); };
    byId('examples').append(button);
}
async function refresh() {
    const data = await (await fetch('/state')).json();
    byId('clock').textContent = data.day + ' · Europe/Madrid';
    if (byId('lane').options.length === 1) byId('lane').add(new Option('Aragó · Lane 0', data.lane));
    const labels = {
        rain: s => 'Heavy rain · ' + s.utc.slice(11,16) + ' UTC',
        close: s => 'Lane 0 restricted · ' + s.duration_s/3600 + ' hours',
        demand: s => 'Demand +' + s.percent + '% · ' + s.added + ' extra trips',
        pedestrian: s => s.street + ' · Visual proposal',
        tour: s => 'Dusk walk · ' + s.markers.length + ' markers'
    };
    const changes = Object.entries(data.state).map(([k,v]) => make('div', labels[k](v)));
    byId('changes').replaceChildren(...(changes.length ? changes : ['Baseline scenario']));
    byId('undo').disabled = !changes.length;
    byId('history').replaceChildren(...data.history.map(h => make('li', h.time + ' UTC · ' + h.status)));
}
let busy = false;
async function send(payload, title) {
    if (busy) return;
    busy = true;
    document.querySelectorAll('article button').forEach(b => b.remove());
    const card = document.createElement('article');
    card.append(make('strong',title));
    byId('answers').prepend(card);
    try {
        const res = await fetch('/ask', {method:'POST', headers:{'Content-Type':'application/json'},
            body:JSON.stringify({rid:crypto.randomUUID(), ...payload})});
        const result = await res.json();
        card.className = result.status || 'rejected';
        card.append(make('p', result.message));
        if (result.token) {
            const apply = make('button','Apply preview');
            apply.onclick = () => send({action:'apply', token:result.token}, 'Confirm · ' + title);
            card.append(apply);
        }
        for (const path of result.sources || []) {
            const link = make('a',path.split('/').pop());
            link.href = 'https://github.com/ompatil279/spain/blob/main/' + path;
            link.target = '_blank';
            link.rel = 'noreferrer';
            card.append(link);
        }
        await refresh();
    } catch {
        card.append(make('p','Connection interrupted. Reload to check the journal before retrying.'));
    } finally {
        busy = false;
    }
}
byId('query').form.onsubmit = event => {
    event.preventDefault();
    const text = byId('query').value;
    send({text, street:byId('street').value, lane:byId('lane').value}, text);
};
byId('undo').onclick = () => send({action:'undo'},'Undo');
refresh();
