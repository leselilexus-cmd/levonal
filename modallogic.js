// update DAU numbers & chart
      function updateDAU() {
  const dauDownloaders = document.getElementById('dauDownloaders');
  const dauDevelopers = document.getElementById('dauDevelopers');
  const devDownloads = document.getElementById('devDownloads');
  const devActive = document.getElementById('devActive');
  
  if (dauDownloaders) dauDownloaders.innerText = Math.floor(Math.random() * 90) + 40;
  if (dauDevelopers) dauDevelopers.innerText = Math.floor(Math.random() * 20) + 5;
  if (devDownloads) devDownloads.innerText = (Math.random() * 2 + 0.8).toFixed(1) + 'k';
  if (devActive) devActive.innerText = Math.floor(Math.random() * 15) + 4;
  
  // update chart
  const chartDiv = document.getElementById('dailyChart');
  if (chartDiv) {
    let barsHtml = '';
    for (let i = 0; i < 7; i++) {
      const height = Math.floor(Math.random() * 80) + 25;
      barsHtml += `<div style="display: flex; flex-direction: column; align-items: center; flex:1;"><div class="bar" style="height: ${height}px;"></div><div class="bar-label">${['M','T','W','T','F','S','S'][i]}</div></div>`;
    }
    chartDiv.innerHTML = barsHtml;
  }
}
    setInterval(updateDAU, 7000);
    
// modal logic
    let currentDownloadBtn = null;
    let currentSecurity = 100;
    const modal = document.getElementById('securityModal');
    const modalMsg = document.getElementById('modalMessage');

    window.handleDownload = function(btn, security) {
      currentDownloadBtn = btn;
      currentSecurity = security;
      if (security < 70) {
        modalMsg.innerText = `This app has a low security rating (${security}%). Potential risks: adware, unstable behavior. Do you want to continue?`;
        modal.classList.add('active');
      } else {
        alert('✅ Download started || app is safe.');
      }
    }

    window.closeModal = function(proceed) {
      modal.classList.remove('active');
      if (proceed && currentDownloadBtn) {
        alert('⚠️ Download started (you accepted the risk).');
      } else if (!proceed) {
        alert('Download cancelled.');
      }
    }

    modal.addEventListener('click', function(e) {
      if (e.target === modal) closeModal(false);
    });

    // initial chart load
    updateDAU();

    // update DAU numbers & chart
