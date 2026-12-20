
const fabricRows = document.getElementById('fabricRows');

let futureSensors = [];
let plotData = {};
let activeStart = null;
let elapsedTimer = null;

const fabricChoices = [
    'Cotton', 'Polyester', 'Denim', 'Silk', 'Wool',
    'Linen', 'Nylon', 'Spandex', 'Rayon', 'Acrylic', 'Other'
];

function addFabricRow(type = 'Cotton', kg = '') {
    const row = document.createElement('div');
    row.className = 'fabric-row';

    row.innerHTML = `
        <select class="fabricType">
            ${fabricChoices.map(f =>
                `<option ${f === type ? 'selected' : ''}>${f}</option>`
            ).join('')}
            <option value="custom">Custom fabric...</option>
        </select>
        <input class="fabricKg" type="number" min="0" step="0.01"
               placeholder="kg" value="${kg}">
        <button class="remove" title="Remove">×</button>
    `;

    fabricRows.appendChild(row);

    const sel = row.querySelector('select');

    sel.addEventListener('change', () => {
        if (sel.value === 'custom') {
            const val = prompt('Enter fabric type:');

            if (val) {
                const option = document.createElement('option');
                option.text = val;
                option.value = val;
                option.selected = true;
                sel.insertBefore(option, sel.lastElementChild);
            } else {
                sel.value = 'Cotton';
            }
        }

        updatePreview();
    });

    row.querySelector('.fabricKg').addEventListener('input', updatePreview);

    row.querySelector('.remove').onclick = () => {
        row.remove();
        updatePreview();
    };

    updatePreview();
}


function getFabrics() {
    return [...document.querySelectorAll('.fabric-row')]
        .map(r => ({
            type: r.querySelector('.fabricType').value,
            kg: parseFloat(r.querySelector('.fabricKg').value || 0)
        }))
        .filter(f => f.type && f.kg > 0);
}


function selectedSensors() {
    return [...document.querySelectorAll('.sensor input:checked')]
        .map(x => x.value);
}


function updatePreview() {
    const dut = document.getElementById('dut').value;
    const doeSel = document.getElementById('doe');

    const doe = doeSel.value === 'custom'
        ? document.getElementById('customDoe').value
        : doeSel.value;

    const fabrics = getFabrics();

    const fabricCode = fabrics.length > 1
        ? 'MIXED'
        : (fabrics[0]?.type || 'FABRIC')
            .replace(/[^a-z0-9]/gi, '')
            .toUpperCase();

    const totalKg = fabrics.reduce((a, b) => a + b.kg, 0);

    document.getElementById('totalKg').textContent =
        `${totalKg.toFixed(2).replace(/\.00$/, '').replace(/0$/, '')} kg`;

    document.getElementById('runPreview').textContent = doe
        ? `${dut}_${doe.toUpperCase()}_${fabricCode}_${totalKg.toFixed(2).replace(/\.00$/, '').replace(/0$/, '')}KG`
        : 'Select experiment details';
}


function getConfig() {
    const doeSelect = document.getElementById('doe');

    return {
        title: document.getElementById('title').value,
        dut: document.getElementById('dut').value,
        doe: doeSelect.value === 'custom'
            ? document.getElementById('customDoe').value
            : doeSelect.value,
        fabrics: getFabrics(),
        sensors: selectedSensors(),
        device: document.getElementById('deviceName').value,
        device_ip: document.getElementById('deviceIp').value,
        sampling_rate: Number(document.getElementById('rate').value || 10)
    };
}


function setStatus(s) {
    document.getElementById('statusText').textContent = s;

    const recording = s === 'RECORDING';
    const paused = s === 'PAUSED';
    const active = recording || paused;

    document.getElementById('startBtn').disabled = active;
    document.getElementById('pauseBtn').disabled = !recording;
    document.getElementById('resumeBtn').disabled = !paused;
    document.getElementById('stopBtn').disabled = !active;
    document.getElementById('cancelBtn').disabled = !active;
}


async function post(endpoint, body) {
    const response = await fetch('/api/' + endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: body ? JSON.stringify(body) : '{}'
    });

    return response.json();
}


function startElapsed() {
    clearInterval(elapsedTimer);
    activeStart = Date.now();

    elapsedTimer = setInterval(() => {
        if (activeStart) {
            const sec = Math.floor((Date.now() - activeStart) / 1000);

            document.getElementById('elapsed').textContent = [
                Math.floor(sec / 3600),
                Math.floor(sec % 3600 / 60),
                sec % 60
            ].map(x => String(x).padStart(2, '0')).join(':');
        }
    }, 1000);
}


function resetElapsed() {
    clearInterval(elapsedTimer);
    activeStart = null;
    document.getElementById('elapsed').textContent = '00:00:00';
}


// Display sensor values.
function renderValues(vals) {
    const labels = {
        accel_x: 'Accelerometer X',
        accel_y: 'Accelerometer Y',
        accel_z: 'Accelerometer Z',
        pressure: 'Pressure',
        current: 'Current',
        hall: 'Hall Sensor'
    };

    const units = {
        accel_x: 'g',
        accel_y: 'g',
        accel_z: 'g',
        pressure: '',
        current: 'A',
        hall: 'state'
    };

    const el = document.getElementById('valueCards');

    const keys = Object.keys(vals).filter(
        k => k !== 'timestamp' && k !== 'elapsed_s'
    );

    if (!keys.length) {
        el.innerHTML = '<div class="empty">Waiting for sensor samples...</div>';
        return;
    }

    el.innerHTML = keys.map(k => `
        <div class="value-card">
            <small>${labels[k] || k}</small>
            <strong>${vals[k]}</strong>
            <small>${units[k] || ''}</small>
        </div>
    `).join('');
}


// Plot sensor values.
function updatePlots(vals) {
    if (!document.getElementById('plotToggle').checked) return;

    const keys = Object.keys(vals).filter(
        k => k !== 'timestamp' && k !== 'elapsed_s'
    );

    const plots = document.getElementById('plots');
    plots.innerHTML = '';

    keys.forEach(k => {
        plotData[k] ??= { x: [], y: [] };

        plotData[k].x.push(vals.elapsed_s);
        plotData[k].y.push(vals[k]);

        if (plotData[k].x.length > 100) {
            plotData[k].x.shift();
            plotData[k].y.shift();
        }

        const div = document.createElement('div');
        div.className = 'plot';
        div.id = 'plot_' + k;
        plots.appendChild(div);

        Plotly.newPlot(div, [{
            x: plotData[k].x,
            y: plotData[k].y,
            type: 'scatter',
            mode: 'lines',
            name: k,
            line: { width: 1.5 }
        }], {
            margin: { l: 40, r: 10, t: 26, b: 32 },
            title: { text: labelsForPlot(k), font: { size: 12 } },
            xaxis: { title: 'Elapsed (s)', tickfont: { size: 9 } },
            yaxis: { tickfont: { size: 9 } },
            height: 230,
            showlegend: false
        }, {
            displayModeBar: false,
            responsive: true
        });
    });
}


function labelsForPlot(k) {
    const names = {
        accel_x: 'Accelerometer X',
        accel_y: 'Accelerometer Y',
        accel_z: 'Accelerometer Z',
        pressure: 'Pressure',
        current: 'Current',
        hall: 'Hall Sensor'
    };

    return names[k] || k;
}


async function refreshStatus() {
    try {
        const s = await (await fetch('/api/status')).json();

        if (s.status === 'RECORDING' || s.status === 'PAUSED') {
            setStatus(s.status);

            document.getElementById('runId').textContent = s.run_id;
            document.getElementById('sampleCount').textContent = s.sample_count;

            if (s.values && Object.keys(s.values).length) {
                renderValues(s.values);
                updatePlots(s.values);
            }
        }
    } catch (e) {
        // Dashboard will retry automatically.
    }
}


async function loadHistory() {
    const list = document.getElementById('historyList');
    list.innerHTML = 'Loading...';

    try {
        const data = await (await fetch('/api/runs')).json();

        if (!data.length) {
            list.innerHTML =
                '<p class="empty">No saved runs yet. Runs are created automatically when you start recording.</p>';
            return;
        }

        list.innerHTML = data.map(r => `
            <div class="history-item">
                <div>
                    <strong>${r.run_id}</strong>
                    <small>${r.status} · ${r.sample_count || 0} samples · ${r.start_time || ''}</small>
                </div>
                <div class="history-actions">
                    <a href="/api/run/${encodeURIComponent(r.run_id)}/csv">CSV</a>
                    <button onclick="showMeta('${r.run_id.replace(/'/g, "\\'")}')">Details</button>
                </div>
            </div>
        `).join('');

    } catch (e) {
        list.textContent = 'Could not load run history.';
    }
}


window.showMeta = async id => {
    const m = await (
        await fetch('/api/run/' + encodeURIComponent(id) + '/metadata')
    ).json();

    alert(JSON.stringify(m, null, 2));
};


// Interface events.
document.getElementById('addFabric').onclick = () => addFabricRow();

document.getElementById('doe').onchange = () => {
    document.getElementById('customDoe').classList.toggle(
        'hidden',
        document.getElementById('doe').value !== 'custom'
    );

    updatePreview();
};

document.getElementById('customDoe').oninput = updatePreview;
document.getElementById('dut').onchange = updatePreview;
document.getElementById('title').oninput = updatePreview;


document.getElementById('addSensorBtn').onclick = () => {
    const name = prompt('Name the sensor you want to add for future support:');

    if (!name || !name.trim()) return;

    futureSensors.push({ name: name.trim() });

    const box = document.getElementById('futureSensors');
    box.innerHTML = '';

    futureSensors.forEach(x => {
        const tag = document.createElement('span');
        tag.className = 'future-tag';
        tag.textContent = x.name + ' · not connected yet';
        box.appendChild(tag);
    });
};


document.getElementById('startBtn').onclick = async () => {
    const config = getConfig();

    if (!config.title.trim()) {
        alert('Enter an experiment title.');
        return;
    }

    if (!config.doe.trim()) {
        alert('Select/enter a DOE.');
        return;
    }

    if (!config.fabrics.length) {
        alert('Add a fabric and enter its quantity in kg.');
        return;
    }

    if (!config.sensors.length) {
        alert('Select at least one sensor.');
        return;
    }

    const r = await post('start', config);

    if (r.error) {
        alert(r.error);
        return;
    }

    plotData = {};

    document.getElementById('runId').textContent = r.run_id;
    document.getElementById('sampleCount').textContent = '0';

    setStatus('RECORDING');
    startElapsed();
};


document.getElementById('pauseBtn').onclick = async () => {
    const r = await post('pause');

    if (r.status) {
        setStatus(r.status);
        activeStart = null;
        clearInterval(elapsedTimer);
    } else {
        alert(r.error || 'Pause failed');
    }
};


document.getElementById('resumeBtn').onclick = async () => {
    const r = await post('resume');

    if (r.status) {
        setStatus(r.status);
        startElapsed();
    } else {
        alert(r.error || 'Resume failed');
    }
};


document.getElementById('stopBtn').onclick = async () => {
    if (!confirm('Stop this run and finalize its files?')) return;

    const r = await post('stop');

    setStatus(r.status || 'COMPLETED');
    resetElapsed();
    loadHistory();
};


document.getElementById('cancelBtn').onclick = async () => {
    if (!confirm('Cancel the run? Samples already captured will be retained.')) return;

    const r = await post('cancel');

    setStatus(r.status || 'CANCELLED');
    resetElapsed();
    loadHistory();
};


document.getElementById('plotToggle').onchange = () => {
    const shown = document.getElementById('plotToggle').checked;

    document.getElementById('plotWrap').classList.toggle('hidden', !shown);

    if (!shown) {
        document.getElementById('plots').innerHTML = '';
    }
};


document.getElementById('refreshHistory').onclick = loadHistory;


document.querySelectorAll('.nav').forEach(b => {
    b.onclick = () => {
        document.querySelectorAll('.nav').forEach(x =>
            x.classList.remove('active')
        );

        b.classList.add('active');

        document.querySelectorAll('.page').forEach(p =>
            p.classList.add('hidden')
        );

        document.getElementById(b.dataset.page).classList.remove('hidden');

        if (b.dataset.page === 'history') {
            loadHistory();
        }
    };
});


addFabricRow();

document.getElementById('plotWrap').classList.toggle(
    'hidden',
    !document.getElementById('plotToggle').checked
);

setInterval(refreshStatus, 500);
setStatus('IDLE');
