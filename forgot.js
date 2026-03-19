
    document.getElementById('forgotForm').addEventListener('submit', function(e) {
      e.preventDefault();
      const email = document.getElementById('email').value.trim();
      const msgDiv = document.getElementById('message');
      if (email) {
        msgDiv.style.color = '#2563eb';
        msgDiv.innerText = `✅ If an account exists for ${email}, you will receive a reset link shortly. (simulated)`;
      } else {
        msgDiv.style.color = '#dc2626';
        msgDiv.innerText = 'Please enter your email.';
      }
    });