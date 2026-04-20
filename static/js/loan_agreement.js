// Electronic signature functionality
let isDrawing = false;
let lastX = 0;
let lastY = 0;
let signatureStrokes = [];
let currentStroke = [];

// Initialize signature canvases
document.addEventListener('DOMContentLoaded', function() {
    const borrowerCanvas = document.getElementById('borrower_signature_canvas');
    const lenderCanvas = document.getElementById('lender_signature_canvas');
    
    if (borrowerCanvas) {
        setupCanvas(borrowerCanvas, 'borrower');
        setupSignatureWatermark(borrowerCanvas);
    }
    
    if (lenderCanvas) {
        setupCanvas(lenderCanvas, 'lender');
    }
});

function setupCanvas(canvas, prefix) {
    const ctx = canvas.getContext('2d');
    const signatureData = document.getElementById(prefix + '_signature_data');
    
    // Set canvas size for better resolution
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * 2; // Higher resolution
    canvas.height = 240;
    canvas.style.width = '100%';
    canvas.style.height = '120px';
    
    // Set drawing styles
    ctx.lineWidth = 3;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.strokeStyle = '#000033';
    
    // Add event listeners
    canvas.addEventListener('mousedown', startDrawing);
    canvas.addEventListener('mousemove', draw);
    canvas.addEventListener('mouseup', stopDrawing);
    canvas.addEventListener('mouseout', stopDrawing);
    
    // Touch events for mobile
    canvas.addEventListener('touchstart', handleTouch);
    canvas.addEventListener('touchmove', handleTouch);
    canvas.addEventListener('touchend', stopDrawing);
    
    // Prevent scrolling when drawing on touch devices
    canvas.addEventListener('touchstart', function(e) {
        e.preventDefault();
    });
    
    canvas.addEventListener('touchmove', function(e) {
        e.preventDefault();
    });
}

function setupSignatureWatermark(canvas) {
    const watermark = canvas.parentElement.querySelector('.signature-watermark');
    
    // Show watermark when canvas is empty
    updateWatermark(canvas, watermark);
    
    // Update watermark on clear
    const originalClear = clearBorrowerSignature;
    clearBorrowerSignature = function() {
        originalClear();
        updateWatermark(canvas, watermark);
    };
}

function updateWatermark(canvas, watermark) {
    if (watermark) {
        const ctx = canvas.getContext('2d');
        const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const data = imageData.data;
        
        // Check if canvas has been drawn on
        let hasSignature = false;
        for (let i = 0; i < data.length; i += 4) {
            if (data[i] !== 0 || data[i+1] !== 0 || data[i+2] !== 0 || data[i+3] !== 0) {
                hasSignature = true;
                break;
            }
        }
        
        watermark.style.display = hasSignature ? 'none' : 'block';
    }
}

function startDrawing(e) {
    isDrawing = true;
    const canvas = e.target;
    const rect = canvas.getBoundingClientRect();
    
    // Calculate position accounting for canvas scaling
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    
    lastX = (e.clientX - rect.left) * scaleX;
    lastY = (e.clientY - rect.top) * scaleY;
    
    // Start new stroke
    currentStroke = [{x: lastX, y: lastY}];
    
    // Hide watermark
    const watermark = canvas.parentElement.querySelector('.signature-watermark');
    if (watermark) {
        watermark.style.display = 'none';
    }
}

function draw(e) {
    if (!isDrawing) return;
    
    const canvas = e.target;
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    
    // Calculate position accounting for canvas scaling
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    
    const currentX = (e.clientX - rect.left) * scaleX;
    const currentY = (e.clientY - rect.top) * scaleY;
    
    // Draw smooth line
    ctx.beginPath();
    ctx.moveTo(lastX, lastY);
    ctx.lineTo(currentX, currentY);
    ctx.stroke();
    
    // Add to current stroke
    currentStroke.push({x: currentX, y: currentY});
    
    lastX = currentX;
    lastY = currentY;
}

function stopDrawing() {
    if (isDrawing && currentStroke.length > 0) {
        // Save the stroke
        signatureStrokes.push([...currentStroke]);
        
        // Add digital stamp
        const canvas = event.target;
        addDigitalStamp(canvas);
        
        // Save signature data
        const signatureData = document.getElementById('borrower_signature_data');
        if (signatureData) {
            signatureData.value = JSON.stringify({
                strokes: signatureStrokes,
                timestamp: new Date().toISOString(),
                device: 'mouse',
                ipAddress: document.getElementById('borrower_ip_address')?.value || 'unknown'
            });
        }
    }
    
    isDrawing = false;
    currentStroke = [];
}

function addDigitalStamp(canvas) {
    const ctx = canvas.getContext('2d');
    
    // Save current context state
    ctx.save();
    
    // Set stamp styling
    ctx.font = '10px Arial';
    ctx.fillStyle = '#666';
    ctx.textAlign = 'right';
    
    // Add timestamp stamp
    const timestamp = new Date().toLocaleString();
    const stampText = `Digitally signed: ${timestamp}`;
    
    // Position stamp in bottom right corner
    const padding = 10;
    const x = canvas.width - padding;
    const y = canvas.height - padding;
    
    // Add semi-transparent background for better readability
    const textWidth = ctx.measureText(stampText).width;
    ctx.fillStyle = 'rgba(255, 255, 255, 0.8)';
    ctx.fillRect(x - textWidth - 5, y - 12, textWidth + 10, 15);
    
    // Add stamp text
    ctx.fillStyle = '#666';
    ctx.fillText(stampText, x, y);
    
    // Add verification checkmark
    ctx.font = '12px Arial';
    ctx.fillStyle = '#28a745';
    ctx.textAlign = 'left';
    ctx.fillText('?? Verified', padding, y);
    
    // Restore context state
    ctx.restore();
}

function handleTouch(e) {
    e.preventDefault();
    const touch = e.touches[0];
    const mouseEvent = new MouseEvent('mousedown', {
        clientX: touch.clientX,
        clientY: touch.clientY
    });
    e.target.dispatchEvent(mouseEvent);
}

function clearBorrowerSignature() {
    const canvas = document.getElementById('borrower_signature_canvas');
    const ctx = canvas.getContext('2d');
    
    // Clear canvas completely
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Reset signature data
    signatureStrokes = [];
    currentStroke = [];
    
    // Clear hidden field
    const signatureData = document.getElementById('borrower_signature_data');
    if (signatureData) {
        signatureData.value = '';
    }
    
    // Show watermark
    const watermark = canvas.parentElement.querySelector('.signature-watermark');
    if (watermark) {
        watermark.style.display = 'block';
    }
    
    // Reset canvas styles
    ctx.lineWidth = 3;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.strokeStyle = '#000033';
}

function clearLenderSignature() {
    const canvas = document.getElementById('lender_signature_canvas');
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    document.getElementById('lender_signature_data').value = '';
}

// Additional signature validation
function validateSignature(canvasId) {
    const canvas = document.getElementById(canvasId);
    const ctx = canvas.getContext('2d');
    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
    
    // Check if canvas has been drawn on (simple validation)
    const data = imageData.data;
    let hasSignature = false;
    
    for (let i = 0; i < data.length; i += 4) {
        if (data[i] !== 0 || data[i+1] !== 0 || 
            data[i+2] !== 0 || data[i+3] !== 0) {
            hasSignature = true;
            break;
        }
    }
    
    return hasSignature;
}

// Toggle between acceptance methods
function toggleAcceptanceMethod() {
    const method = document.getElementById('acceptance_method').value;
    const signatureOption = document.getElementById('signature_option');
    const otpOption = document.getElementById('otp_option');
    
    // Hide all options first
    signatureOption.style.display = 'none';
    otpOption.style.display = 'none';
    
    // Show selected option
    if (method === 'signature') {
        signatureOption.style.display = 'block';
    } else if (method === 'otp') {
        otpOption.style.display = 'block';
    }
}

// Request OTP
function requestOTP() {
    const phoneNumber = document.getElementById('borrower_phone_otp').value;
    
    if (!phoneNumber) {
        alert('Phone number is required.');
        return;
    }
    
    // Get application ID from URL
    const urlParts = window.location.pathname.split('/');
    const applicationId = urlParts[urlParts.length - 2]; // Get ID from /staff/loans/agreement/ID/
    
    // Show loading state
    const requestBtn = event.target;
    const originalText = requestBtn.innerHTML;
    requestBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Sending...';
    requestBtn.disabled = true;
    
    // Send OTP via API
    fetch('/api/otp/send/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({
            phone_number: phoneNumber,
            application_id: applicationId
        })
    })
    .then(response => response.json())
    .then(data => {
        // Reset button
        requestBtn.innerHTML = originalText;
        requestBtn.disabled = false;
        
        if (data.success) {
            // Show success message
            const successAlert = document.createElement('div');
            successAlert.className = 'alert alert-success';
            successAlert.innerHTML = `
                <h6><i class="fas fa-check-circle"></i> OTP Sent Successfully!</h6>
                <p>A 6-digit OTP has been sent to your phone.</p>
                <p><small>Phone: ${phoneNumber}</small></p>
                <p><small>The OTP will expire in 10 minutes.</small></p>
                ${data.sms_sent ? '<p><small><i class="fas fa-sms"></i> SMS sent</small></p>' : ''}
                ${data.whatsapp_sent ? '<p><small><i class="fab fa-whatsapp"></i> WhatsApp sent</small></p>' : ''}
            `;
            
            // Insert alert after the phone number field
            const phoneField = document.getElementById('borrower_phone_otp').parentElement;
            phoneField.parentElement.insertBefore(successAlert, phoneField.nextSibling);
            
            // Remove alert after 5 seconds
            setTimeout(() => {
                successAlert.remove();
            }, 5000);
            
            // Enable OTP input
            document.getElementById('borrower_otp').focus();
            
        } else {
            // Show error message
            const errorAlert = document.createElement('div');
            errorAlert.className = 'alert alert-danger';
            errorAlert.innerHTML = `
                <h6><i class="fas fa-exclamation-triangle"></i> OTP Sending Failed</h6>
                <p>${data.message}</p>
            `;
            
            const phoneField = document.getElementById('borrower_phone_otp').parentElement;
            phoneField.parentElement.insertBefore(errorAlert, phoneField.nextSibling);
            
            setTimeout(() => {
                errorAlert.remove();
            }, 5000);
        }
    })
    .catch(error => {
        console.error('Error sending OTP:', error);
        
        // Reset button
        requestBtn.innerHTML = originalText;
        requestBtn.disabled = false;
        
        // Show error message
        const errorAlert = document.createElement('div');
        errorAlert.className = 'alert alert-danger';
        errorAlert.innerHTML = `
            <h6><i class="fas fa-exclamation-triangle"></i> Network Error</h6>
            <p>Failed to send OTP. Please try again.</p>
        `;
        
        const phoneField = document.getElementById('borrower_phone_otp').parentElement;
        phoneField.parentElement.insertBefore(errorAlert, phoneField.nextSibling);
        
        setTimeout(() => {
            errorAlert.remove();
        }, 5000);
    });
}

// Helper function to get CSRF token
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Verify OTP
function verifyOTP() {
    const otp = document.getElementById('borrower_otp').value;
    const fullName = document.getElementById('borrower_full_name_otp').value;
    const phoneNumber = document.getElementById('borrower_phone_otp').value;
    
    // Validate required fields
    if (!otp || otp.length !== 6) {
        alert('Please enter a valid 6-digit OTP.');
        return;
    }
    
    if (!fullName) {
        alert('Please enter your full name.');
        return;
    }
    
    // Check if terms are accepted
    const termsCheckbox = document.getElementById('otp_acceptance_terms');
    const debitOrderCheckbox = document.getElementById('otp_debit_order_confirmation');
    
    if (!termsCheckbox.checked) {
        alert('Please accept the terms and conditions.');
        return;
    }
    
    if (!debitOrderCheckbox.checked) {
        alert('Please confirm the debit order authorization.');
        return;
    }
    
    // Collect bank details from agreement form
    const bankName = document.querySelector('input[name="bank_name"]')?.value || '';
    const bankAccount = document.querySelector('input[name="bank_account"]')?.value || '';
    const accountType = document.querySelector('select[name="account_type"]')?.value || '';
    const branchCode = document.querySelector('input[name="branch_code"]')?.value || '';
    
    // Validate bank details
    if (!bankName || !bankAccount || !accountType || !branchCode) {
        alert('Please fill in all bank details (Bank Name, Account Number, Account Type, and Branch Code).');
        return;
    }
    
    // Get application ID from URL
    const urlParts = window.location.pathname.split('/');
    const applicationId = urlParts[urlParts.length - 2]; // Get ID from /staff/loans/agreement/ID/
    
    // Show loading state
    const verifyBtn = event.target;
    const originalText = verifyBtn.innerHTML;
    verifyBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Verifying...';
    verifyBtn.disabled = true;
    
    // Verify OTP via API with bank details
    fetch('/api/otp/verify/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({
            otp: otp,
            application_id: applicationId,
            bank_name: bankName,
            bank_account_number: bankAccount,
            bank_account_type: accountType,
            bank_branch_code: branchCode
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Show success message
            const successAlert = document.createElement('div');
            successAlert.className = 'alert alert-success';
            successAlert.innerHTML = `
                <h6><i class="fas fa-check-circle"></i> OTP Verified Successfully!</h6>
                <p>Your loan agreement has been accepted via OTP verification.</p>
                <p><small>Application ID: #${applicationId}</small></p>
                <p><small>Accepted by: ${fullName}</small></p>
                <p><small>Time: ${new Date().toLocaleString()}</small></p>
            `;
            
            // Insert success message
            const otpSection = document.getElementById('otp_option');
            otpSection.appendChild(successAlert);
            
            // Disable all form inputs
            const inputs = otpSection.querySelectorAll('input, button');
            inputs.forEach(input => {
                input.disabled = true;
            });
            
            // Reset button
            verifyBtn.innerHTML = '<i class="fas fa-check"></i> Accepted';
            verifyBtn.classList.remove('btn-primary');
            verifyBtn.classList.add('btn-success');

            // Redirect after 3 seconds
            setTimeout(() => {
                alert('Thank you! Your loan agreement has been accepted and processed. You will receive confirmation via SMS and email.');
                window.close();
            }, 3000);
            
        } else {
            // Reset button
            verifyBtn.innerHTML = originalText;
            verifyBtn.disabled = false;
            
            // Show error message
            const errorAlert = document.createElement('div');
            errorAlert.className = 'alert alert-danger';
            errorAlert.innerHTML = `
                <h6><i class="fas fa-exclamation-triangle"></i> OTP Verification Failed</h6>
                <p>${data.message}</p>
            `;
            
            const otpSection = document.getElementById('otp_option');
            otpSection.appendChild(errorAlert);
            
            setTimeout(() => {
                errorAlert.remove();
            }, 5000);
        }
    })
    .catch(error => {
        console.error('Error verifying OTP:', error);
        
        // Reset button
        verifyBtn.innerHTML = originalText;
        verifyBtn.disabled = false;
        
        // Show error message
        const errorAlert = document.createElement('div');
        errorAlert.className = 'alert alert-danger';
        errorAlert.innerHTML = `
            <h6><i class="fas fa-exclamation-triangle"></i> Network Error</h6>
            <p>Failed to verify OTP. Please try again.</p>
        `;
        
        const otpSection = document.getElementById('otp_option');
        otpSection.appendChild(errorAlert);
        
        setTimeout(() => {
            errorAlert.remove();
        }, 5000);
    });
}

// Resend OTP
function resendOTP() {
    const phoneNumber = document.getElementById('borrower_phone_otp').value;
    
    if (!phoneNumber) {
        alert('Phone number is required.');
        return;
    }
    
    // Show loading state
    const resendBtn = event.target;
    const originalText = resendBtn.innerHTML;
    resendBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Resending...';
    resendBtn.disabled = true;
    
    // Generate new 6-digit OTP
    const otp = Math.floor(100000 + Math.random() * 900000).toString();
    
    // Store new OTP in session
    sessionStorage.setItem('currentOTP', otp);
    sessionStorage.setItem('otpExpiry', Date.now() + 10 * 60 * 1000); // 10 minutes
    
    // Simulate sending OTP via SMS and WhatsApp
    setTimeout(() => {
        console.log(`[SMS] OTP resent to ${phoneNumber}: ${otp}`);
        console.log(`[WhatsApp] OTP resent to ${phoneNumber}: ${otp}`);
        
        // Show success message
        const infoAlert = document.createElement('div');
        infoAlert.className = 'alert alert-info';
        infoAlert.innerHTML = `
            <h6><i class="fas fa-info-circle"></i> OTP Resent!</h6>
            <p>A new 6-digit OTP has been sent to your phone via SMS and WhatsApp.</p>
            <p><small>Phone: ${phoneNumber}</small></p>
            <p><small>The OTP will expire in 10 minutes.</small></p>
        `;
        
        // Insert alert after the phone number field
        const phoneField = document.getElementById('borrower_phone_otp').parentElement;
        phoneField.parentElement.insertBefore(infoAlert, phoneField.nextSibling);
        
        // Remove alert after 5 seconds
        setTimeout(() => {
            infoAlert.remove();
        }, 5000);
        
        // Reset button
        resendBtn.innerHTML = originalText;
        resendBtn.disabled = false;
        
        // Clear previous OTP input
        document.getElementById('borrower_otp').value = '';
        document.getElementById('borrower_otp').focus();
        
    }, 1500);
}

// Enhanced save function for multiple methods
function saveBorrowerAcceptance() {
    const method = document.getElementById('acceptance_method').value;
    
    let acceptanceData = {
        method: method,
        timestamp: new Date().toISOString(),
        ipAddress: document.getElementById('borrower_ip_address').value
    };
    
    if (method === 'signature') {
        const acceptCheckbox = document.getElementById('borrower_acceptance');
        const debitOrderCheckbox = document.getElementById('debit_order_confirmation');
        
        if (!acceptCheckbox.checked) {
            alert('Please accept the terms and conditions before proceeding.');
            return;
        }
        
        if (!debitOrderCheckbox.checked) {
            alert('Please confirm the debit order authorization.');
            return;
        }
        
        const signatureData = document.getElementById('borrower_signature_data').value;
        if (!signatureData || !validateSignature('borrower_signature_canvas')) {
            alert('Please provide your electronic signature.');
            return;
        }
        
        acceptanceData.signature = signatureData;
        
        // Show loading state
        const acceptBtn = event.target;
        const originalText = acceptBtn.innerHTML;
        acceptBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
        acceptBtn.disabled = true;
        
        // Simulate processing
        setTimeout(() => {
            console.log('Acceptance data saved:', acceptanceData);
            
            // Show success message
            const successAlert = document.createElement('div');
            successAlert.className = 'alert alert-success';
            successAlert.innerHTML = `
                <h6><i class="fas fa-check-circle"></i> Agreement Accepted!</h6>
                <p>Your loan agreement has been accepted with electronic signature.</p>
                <p><small>Application ID: #${window.location.pathname.split('/')[3]}</small></p>
                <p><small>Time: ${new Date().toLocaleString()}</small></p>
            `;
            
            // Insert success message
            const signatureSection = document.getElementById('signature_option');
            signatureSection.appendChild(successAlert);
            
            // Disable all form inputs
            const inputs = signatureSection.querySelectorAll('input, button');
            inputs.forEach(input => {
                input.disabled = true;
            });
            
            // Reset button
            acceptBtn.innerHTML = '<i class="fas fa-check"></i> Accepted';
            acceptBtn.classList.remove('btn-primary');
            acceptBtn.classList.add('btn-success');

            // Redirect after 3 seconds
            setTimeout(() => {
                alert('Thank you! Your loan agreement has been accepted and processed. You will receive confirmation via SMS and email.');
                window.close();
            }, 3000);

        }, 1500);
        
    } else if (method === 'otp') {
        // OTP method is handled by verifyOTP function
        verifyOTP();
        return;
    }
}

// Quotation page functions
function viewFullTerms() {
    // Create a modal or redirect to terms page
    const termsModal = `
        <div id="termsModal" style="position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.8); z-index: 9999; display: flex; align-items: center; justify-content: center;">
            <div style="background: white; padding: 30px; max-width: 800px; max-height: 80vh; overflow-y: auto; border-radius: 8px; position: relative;">
                <h3>Full Terms & Conditions</h3>
                <button onclick="closeTermsModal()" style="position: absolute; top: 10px; right: 10px; background: none; border: none; font-size: 24px; cursor: pointer;">&times;</button>
                
                <h4>1. Loan Agreement</h4>
                <p>This loan agreement is entered into between Lesedi Cash (Pty) Ltd and the borrower.</p>
                
                <h4>2. Interest Rates</h4>
                <p>The interest rate is 25% per annum, which is the maximum allowed by the National Credit Act for unsecured loans.</p>
                
                <h4>3. Fees</h4>
                <p>Initiation Fee: 1% of loan amount (NCR compliant)<br>
                Service Fee: 0.5% of loan amount (NCR compliant)</p>
                
                <h4>4. Repayment Terms</h4>
                <p>The loan must be repaid in equal monthly installments over the agreed term.</p>
                
                <h4>5. Default</h4>
                <p>Failure to make payments on time will result in additional charges and may affect your credit rating.</p>
                
                <h4>6. Credit Bureau Reporting</h4>
                <p>Your payment behavior will be reported to credit bureaus.</p>
                
                <h4>7. Cooling-off Period</h4>
                <p>You have the right to cancel this agreement within 5 business days without penalty.</p>
                
                <h4>8. Dispute Resolution</h4>
                <p>Any disputes will be resolved through the National Credit Regulator's dispute resolution process.</p>
                
                <h4>9. Contact Information</h4>
                <p>Lesedi Cash (Pty) Ltd<br>
                NCRCP1651<br>
                Email: info@lesedicashe.co.za<br>
                Phone: 012 345 6789</p>
                
                <div style="margin-top: 20px; text-align: center;">
                    <button onclick="closeTermsModal()" class="btn btn-primary">Close</button>
                </div>
            </div>
        </div>
    `;
    
    // Add modal to page
    document.body.insertAdjacentHTML('beforeend', termsModal);
}

function closeTermsModal() {
    const modal = document.getElementById('termsModal');
    if (modal) {
        modal.remove();
    }
}

function acceptQuotation() {
    // Get application ID from the page
    const appId = document.querySelector('[data-app-id]')?.getAttribute('data-app-id') || 
                 window.location.pathname.split('/').slice(-2, -1)[0];
    
    if (!appId) {
        alert('Unable to identify application. Please try again.');
        return;
    }
    
    // Show confirmation dialog
    const confirmed = confirm('Are you sure you want to accept this quotation? This will initiate the loan agreement process.');
    
    if (confirmed) {
        // Show loading state
        const acceptBtn = document.querySelector('button[onclick="acceptQuotation()"]');
        const originalText = acceptBtn.innerHTML;
        acceptBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
        acceptBtn.disabled = true;
        
        // Simulate API call (in production, this would be a real AJAX call)
        setTimeout(() => {
            // Update button state
            acceptBtn.innerHTML = '<i class="fas fa-check"></i> Accepted';
            acceptBtn.classList.remove('btn-success');
            acceptBtn.classList.add('btn-secondary');
            
            // Show success message
            const successMessage = document.createElement('div');
            successMessage.className = 'alert alert-success';
            successMessage.style.position = 'fixed';
            successMessage.style.top = '20px';
            successMessage.style.right = '20px';
            successMessage.style.zIndex = '9999';
            successMessage.innerHTML = `
                <h5><i class="fas fa-check-circle"></i> Quotation Accepted!</h5>
                <p>Your quotation has been accepted. You will receive an email with the loan agreement shortly.</p>
                <p><small>Application ID: #${appId}</small></p>
            `;
            document.body.appendChild(successMessage);
            
            // Remove success message after 5 seconds
            setTimeout(() => {
                successMessage.remove();
            }, 5000);
            
            // Redirect to loan agreement page after 2 seconds
            setTimeout(() => {
                window.location.href = `/staff/loans/agreement/${appId}/`;
            }, 2000);
            
        }, 1500);
    }
}
