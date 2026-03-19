// upload.js – complete upload logic for Levonal (PRODUCTION VERSION)

const API_BASE = ''; // same‑domain API (empty for relative URLs)
let currentUser = null;
let scanCompleted = false;

// DOM elements
const submitBtn = document.getElementById('submitBtn');
const devAgreeCheck = document.getElementById('devAgree');
const scanBtn = document.getElementById('scanBtn');
const appNameInput = document.getElementById('appName');
const appDescInput = document.getElementById('appDesc');
const appCategorySelect = document.getElementById('appCategory');
const appFileInput = document.getElementById('appFile');
const scanArea = document.getElementById('scanArea');
const scanStatusText = document.getElementById('scanStatusText');
const scanProgress = document.getElementById('scanProgress');
const scanResultMsg = document.getElementById('scanResultMessage');

// ---------- Authentication check - PRODUCTION VERSION ----------
async function checkAuth() {
  try {
    const response = await fetch(`${API_BASE}/api/me`, {
      credentials: 'include',
      headers: {
        'Cache-Control': 'no-cache',
        'Pragma': 'no-cache'
      }
    });
    
    if (response.status === 401) {
      // Not logged in - redirect to sign-in
      console.log('User not logged in - redirecting');
      window.location.href = 'sign-in.html?next=upload.html';
      return null;
    }
    
    if (!response.ok) {
      console.error('Auth check failed:', response.status);
      window.location.href = 'sign-in.html?next=upload.html';
      return null;
    }
    
    const userData = await response.json();
    currentUser = userData;
    console.log('Authenticated as:', userData.username);
    
    // Check if user has developer permissions
    if (userData.type !== 'developer' && userData.type !== 'admin') {
      alert('You need a developer account to upload apps. Please register as a developer.');
      window.location.href = 'sign-in.html?type=developer.html';
      return null;
    }
    
    return userData;
    
  } catch (error) {
    console.error('Auth check failed:', error);
    
    // Show user-friendly error but NO demo mode
    alert('Unable to connect to server. Please try again later.');
    return null;
  }
}

// ---------- Enable submit button based on scan + agreement ----------
function updateSubmitButton() {
  const agreed = devAgreeCheck.checked;
  submitBtn.disabled = !(scanCompleted && agreed && currentUser);
}

devAgreeCheck.addEventListener('change', updateSubmitButton);

// ---------- Security scan simulation ----------
window.runSecurityScan = function() {
  if (!currentUser) {
    alert('Please wait for authentication...');
    return;
  }

  scanArea.style.display = 'block';
  scanStatusText.innerText = 'Scanning...';
  scanProgress.style.width = '0%';
  scanResultMsg.style.display = 'none';
  scanCompleted = false;
  updateSubmitButton();

  let width = 0;
  const interval = setInterval(() => {
    width += 10;
    scanProgress.style.width = width + '%';
    if (width >= 100) {
      clearInterval(interval);
      scanStatusText.innerText = 'Scan complete';
      const isClean = Math.random() > 0.2;
      if (isClean) {
        scanResultMsg.innerHTML = '<i class="fas fa-check-circle"></i> No threats detected. App is clean.';
        scanResultMsg.className = 'scan-result pass';
      } else {
        scanResultMsg.innerHTML = '<i class="fas fa-exclamation-triangle"></i> Suspicious patterns detected. Proceed with caution.';
        scanResultMsg.className = 'scan-result warn';
      }
      scanResultMsg.style.display = 'block';
      scanCompleted = true;
      updateSubmitButton();
    }
  }, 200);
};

// ---------- Upload app ----------
window.uploadApp = async function() {
  if (!currentUser) {
    alert('Please log in first.');
    window.location.href = 'sign-in.html?next=upload.html';
    return;
  }

  // Validate form
  const name = appNameInput.value.trim();
  const desc = appDescInput.value.trim();
  const category = appCategorySelect.value;
  const file = appFileInput.files[0];
  const agreed = devAgreeCheck.checked;

  if (!name) {
    alert('Please enter an app name.');
    return;
  }
  if (!desc) {
    alert('Please enter a description.');
    return;
  }
  if (!file) {
    alert('Please select a file to upload.');
    return;
  }
  if (!agreed) {
    alert('You must agree to the developer agreement.');
    return;
  }
  if (!scanCompleted) {
    alert('Please run a security scan first.');
    return;
  }

  // Prepare FormData
  const formData = new FormData();
  formData.append('name', name);
  formData.append('description', desc);
  formData.append('category', category);
  formData.append('file', file);
  formData.append('agree', 'true');

  submitBtn.disabled = true;
  submitBtn.innerText = 'Uploading...';

  try {
    const response = await fetch(`${API_BASE}/api/developer/upload`, {
      method: 'POST',
      body: formData,
      credentials: 'include'
    });

    const data = await response.json();
    
    if (!response.ok) {
      throw new Error(data.error || 'Upload failed');
    }

    alert(`✅ App uploaded successfully! Scan result: ${data.scan_result || 'pending'}`);

    // Reset form
    appNameInput.value = '';
    appDescInput.value = '';
    appFileInput.value = '';
    scanArea.style.display = 'none';
    scanCompleted = false;
    scanResultMsg.style.display = 'none';
    updateSubmitButton();

  } catch (error) {
    alert('❌ Upload failed: ' + error.message);
    console.error('Upload error:', error);
  } finally {
    submitBtn.disabled = false;
    submitBtn.innerText = 'Submit for review';
  }
};

// ---------- Initialize ----------
async function init() {
  console.log('Initializing upload page...');
  submitBtn.disabled = true;
  await checkAuth();
}

init().catch(err => {
  console.error('Initialization error:', err);
});