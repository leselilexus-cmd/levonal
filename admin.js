// --- Simulated real-time updates ---
    function randomInt(min, max) { return Math.floor(Math.random() * (max - min + 1)) + min; }

    // Update DAU numbers every 6 seconds
    function updateDAU() {
      const down = randomInt(35, 95);
      const dev = randomInt(5, 25);
      document.getElementById('dauDownloaders').innerText = down;
      document.getElementById('dauDevelopers').innerText = dev;
      document.getElementById('dauTotal').innerText = down + dev;
    }
    setInterval(updateDAU, 6000);

    // Draw bar chart for last 7 days (random heights)
    function drawChart() {
      const chart = document.getElementById('dailyChart');
      const days = ['M', 'T', 'W', 'T', 'F', 'S', 'S'];
      let html = '';
      for (let i = 0; i < 7; i++) {
        const height = randomInt(30, 120);
        html += `<div class="bar-wrapper"><div class="bar" style="height: ${height}px;"></div><div class="bar-label">${days[i]}</div></div>`;
      }
      chart.innerHTML = html;
    }
    drawChart();
    // redraw chart occasionally (simulate new data)
    setInterval(drawChart, 15000);

    // --- Pending apps data (initial) ---
    let pendingApps = [
      { id: 1, name: 'NotionBoost.apk', dev: 'alex_dev', uploaded: '2026-02-17', scan: 'clean', scanLabel: 'clean', scanClass: 'clean' },
      { id: 2, name: 'ColorPuzzle', dev: 'puzzleMaker', uploaded: '2026-02-18', scan: 'suspicious', scanLabel: 'suspicious', scanClass: 'suspicious' },
      { id: 3, name: 'VPN Lite', dev: 'freevpn', uploaded: '2026-02-18', scan: 'malware', scanLabel: '⚠️ malware', scanClass: 'malware' },
      { id: 4, name: 'SkyMusic', dev: 'audioLabs', uploaded: '2026-02-16', scan: 'clean', scanLabel: 'clean', scanClass: 'clean' },
      { id: 5, name: 'SuperLauncher', dev: 'launcherPro', uploaded: '2026-02-17', scan: 'clean', scanLabel: 'clean', scanClass: 'clean' },
      { id: 6, name: 'QuickNotes', dev: 'noteTaker', uploaded: '2026-02-18', scan: 'suspicious', scanLabel: 'suspicious', scanClass: 'suspicious' }
    ];

    function renderPendingTable() {
      const tbody = document.querySelector('#pendingTable tbody');
      tbody.innerHTML = '';
      pendingApps.forEach(app => {
        const row = document.createElement('tr');
        row.setAttribute('data-id', app.id);
        row.innerHTML = `
          <td><strong>${app.name}</strong></td>
          <td>${app.dev}</td>
          <td>${app.uploaded}</td>
          <td><span class="badge ${app.scanClass}">${app.scanLabel}</span></td>
          <td class="action-buttons">
            <button class="btn btn-success btn-sm" onclick="approveApp(${app.id})">✓ Approve</button>
            <button class="btn btn-danger btn-sm" onclick="rejectApp(${app.id})">✗ Reject</button>
          </td>
        `;
        tbody.appendChild(row);
      });
      document.getElementById('pendingCount').innerText = pendingApps.length;
      document.getElementById('pendingBadge').innerText = pendingApps.length + ' waiting';
    }

    window.approveApp = function(id) {
      pendingApps = pendingApps.filter(app => app.id !== id);
      renderPendingTable();
      alert(`App ${id} approved (simulated). In production it would be published.`);
    };

    window.rejectApp = function(id) {
      pendingApps = pendingApps.filter(app => app.id !== id);
      renderPendingTable();
      alert(`App ${id} rejected (simulated). Developer would be notified.`);
    };

    // --- Takedown requests data ---
    let takedowns = [
      { id: 1, app: 'HackedSpotify', type: 'DMCA', date: '2026-02-17', status: 'pending' },
      { id: 2, app: 'FakeWhatsApp', type: 'Impersonation', date: '2026-02-18', status: 'pending' },
      { id: 3, app: 'MaliciousAdBlocker', type: 'Malware', date: '2026-02-16', status: 'resolved' },
    ];

    function renderTakedownTable() {
      const tbody = document.getElementById('takedownTable');
      tbody.innerHTML = '';
      takedowns.forEach(req => {
        const row = document.createElement('tr');
        row.innerHTML = `
          <td>${req.app}</td>
          <td>${req.type}</td>
          <td>${req.date}</td>
          <td><span class="badge ${req.status === 'pending' ? 'suspicious' : 'clean'}">${req.status}</span></td>
          <td>
            ${req.status === 'pending' ? '<button class="btn btn-sm btn-outline" onclick="resolveTakedown('+req.id+')">Mark resolved</button>' : ''}
          </td>
        `;
        tbody.appendChild(row);
      });
    }

    window.resolveTakedown = function(id) {
      takedowns = takedowns.map(t => t.id === id ? { ...t, status: 'resolved' } : t);
      renderTakedownTable();
      alert('Request marked as resolved.');
    };

    // initial render
    renderPendingTable();
    renderTakedownTable();

    // Simulate a new pending app arriving after 20 seconds (to show dynamic updates)
    setTimeout(() => {
      const newApp = {
        id: Date.now(),
        name: 'NewUpload_' + Math.floor(Math.random()*100),
        dev: 'randomDev',
        uploaded: new Date().toISOString().slice(0,10),
        scan: Math.random() > 0.6 ? 'suspicious' : 'clean',
        scanLabel: Math.random() > 0.6 ? 'suspicious' : 'clean',
        scanClass: Math.random() > 0.6 ? 'suspicious' : 'clean'
      };
      pendingApps.push(newApp);
      renderPendingTable();
      // flash update notification (optional)
      const badge = document.getElementById('pendingBadge');
      badge.style.backgroundColor = '#facc15';
      setTimeout(() => badge.style.backgroundColor = '', 1000);
    }, 20000);
// script.js (global functions used across pages)
// Update live DAU counters (simulated)
function updateDAU() {
  const dauDownloaders = document.getElementById('dauDownloaders');
  const dauDevelopers = document.getElementById('dauDevelopers');
  const devDownloads = document.getElementById('devDownloads');
  const devActive = document.getElementById('devActive');
  if (dauDownloaders) dauDownloaders.innerText = Math.floor(Math.random() * 90) + 40;
  if (dauDevelopers) dauDevelopers.innerText = Math.floor(Math.random() * 20) + 5;
  if (devDownloads) devDownloads.innerText = (Math.random() * 2 + 0.8).toFixed(1) + 'k';
  if (devActive) devActive.innerText = Math.floor(Math.random() * 15) + 4;
}
setInterval(updateDAU, 8000);

// Security modal logic
let currentDownloadBtn = null;
let currentSecurity = 100;
const modal = document.getElementById('securityModal');
const modalMsg = document.getElementById('modalMessage');

window.handleDownload = function(btn, security) {
  currentDownloadBtn = btn;
  currentSecurity = security;
  if (security < 70) {
    if (modalMsg) modalMsg.innerText = `This app has a low security rating (${security}%). Potential risks: adware, unstable behavior. Do you want to continue?`;
    if (modal) modal.classList.add('active');
  } else {
    alert('✅ Download started (simulated) – app is safe.');
  }
};

window.closeModal = function(proceed) {
  if (modal) modal.classList.remove('active');
  if (proceed && currentDownloadBtn) {
    alert('⚠️ Download started (you accepted the risk).');
  } else if (!proceed) {
    alert('Download cancelled.');
  }
};

// Close modal if click outside
if (modal) {
  modal.addEventListener('click', function(e) {
    if (e.target === modal) closeModal(false);
  });
}

// Fetch latest apps for debugging
fetch('/api/apps/latest')
  .then(response => response.json())
  .then(data => {
    console.log('Latest apps:', data);
  })
  .catch(err => console.error('Failed to fetch apps:', err));

// Check developer apps
fetch('/api/developer/myapps', {
  credentials: 'include'
})
  .then(response => response.json())
  .then(data => {
    console.log('Developer apps:', data);
  })
  .catch(err => console.error('Failed to fetch developer apps:', err));