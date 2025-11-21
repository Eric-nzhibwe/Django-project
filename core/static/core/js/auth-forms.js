/**
 * Authentication Form Handler
 * Handles form switching and submission for login, signup, and password reset forms
 */

document.addEventListener('DOMContentLoaded', function() {
    // Form elements
    const loginForm = document.getElementById('loginForm');
    const signupForm = document.getElementById('signupForm');
    const forgotPasswordForm = document.getElementById('forgotPasswordForm');
    
    // Form toggle links
    const showSignupLink = document.getElementById('showSignup');
    const showLoginLink = document.getElementById('showLogin');
    const showForgotPasswordLink = document.getElementById('showForgotPassword');
    const backToLoginLink = document.getElementById('backToLogin');

    // Initialize forms
    if (loginForm || signupForm || forgotPasswordForm) {
        // Show login form by default
        showForm('login');
        
        // Add event listeners for form toggles
        if (showSignupLink) {
            showSignupLink.addEventListener('click', (e) => {
                e.preventDefault();
                showForm('signup');
            });
        }

        if (showLoginLink) {
            showLoginLink.addEventListener('click', (e) => {
                e.preventDefault();
                showForm('login');
            });
        }

        if (showForgotPasswordLink) {
            showForgotPasswordLink.addEventListener('click', (e) => {
                e.preventDefault();
                showForm('forgot-password');
            });
        }

        if (backToLoginLink) {
            backToLoginLink.addEventListener('click', (e) => {
                e.preventDefault();
                showForm('login');
            });
        }

        // Handle form submissions
        setupFormHandlers();
    }
});

/**
 * Show the specified form and hide others
 * @param {string} formType - The type of form to show ('login', 'signup', 'forgot-password')
 */
function showForm(formType) {
    // Hide all forms first
    const forms = {
        'login': document.getElementById('loginForm'),
        'signup': document.getElementById('signupForm'),
        'forgot-password': document.getElementById('forgotPasswordForm')
    };

    // Hide all forms and remove active class from all tabs
    Object.values(forms).forEach(form => {
        if (form) form.style.display = 'none';
    });

    // Show the selected form
    if (forms[formType]) {
        forms[formType].style.display = 'block';
        
        // Focus on the first input field
        const firstInput = forms[formType].querySelector('input');
        if (firstInput) firstInput.focus();
    }

    // Update URL without page reload
    const newUrl = `${window.location.pathname}?form=${formType}`;
    window.history.pushState({ form: formType }, '', newUrl);
}

/**
 * Set up form submission handlers
 */
function setupFormHandlers() {
    // Handle login form submission
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            await handleFormSubmit(loginForm, '/api/login/', 'login');
        });
    }

    // Handle signup form submission
    const signupForm = document.getElementById('signupForm');
    if (signupForm) {
        signupForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            await handleFormSubmit(signupForm, '/api/register/', 'signup');
        });
    }

    // Handle forgot password form submission
    const forgotPasswordForm = document.getElementById('forgotPasswordForm');
    if (forgotPasswordForm) {
        forgotPasswordForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            await handleFormSubmit(forgotPasswordForm, '/api/password-reset/', 'forgot-password');
        });
    }
}

/**
 * Handle form submission
 * @param {HTMLFormElement} form - The form element
 * @param {string} endpoint - The API endpoint to submit to
 * @param {string} formType - The type of form ('login', 'signup', 'forgot-password')
 */
/**
 * Handle form submission with comprehensive validation and error handling
 * @param {HTMLFormElement} form - The form element to submit
 * @param {string} endpoint - The API endpoint URL
 * @param {string} formType - Type of form ('login', 'signup', 'forgot-password')
 */
async function handleFormSubmit(form, endpoint, formType) {
    // Get all form fields and create data object
    const formData = new FormData(form);
    const data = {};
    
    // Convert FormData to plain object and trim string values
    for (let [key, value] of formData.entries()) {
        data[key] = typeof value === 'string' ? value.trim() : value;
    }
    
    // Client-side validation
    if (!validateFormData(form, formType, data)) {
        return; // Validation failed, errors are shown to user
    }
    
    // Clear previous errors and show loading state
    clearFormErrors(form);
    const { submitButton, originalButtonText } = setFormLoadingState(form, true);
    
    try {
        const response = await submitFormData(endpoint, data);
        const result = await parseResponse(response);
        
        if (response.status === 429) {
            // Handle rate limiting
            handleRateLimitExceeded(form, result);
            return;
        }
        
        if (!response.ok) {
            handleApiErrors(form, response, result);
            return;
        }
        
        // Handle successful submission
        handleFormSuccess(formType, result);
    } catch (error) {
        console.error('Form submission error:', error);
        showFormError(form, 'An unexpected error occurred. Please try again.');
    } finally {
        setFormLoadingState(form, false, submitButton, originalButtonText);
    }
}

/**
 * Validate form data before submission
 * @param {HTMLFormElement} form - The form element
 * @param {string} formType - Type of form
 * @param {Object} data - Form data to validate
 * @returns {boolean} - Whether validation passed
 */
function validateFormData(form, formType, data) {
    if (formType !== 'signup') return true;
    
    // Required fields for registration
    const requiredFields = {
        'username': 'Username',
        'email': 'Email',
        'password1': 'Password',
        'password2': 'Confirm Password',
        'first_name': 'First Name',
        'last_name': 'Last Name',
        'phone': 'Phone Number'
    };
    
    // Check for missing required fields
    const missingFields = [];
    for (const [field, label] of Object.entries(requiredFields)) {
        if (!data[field]) {
            missingFields.push(label);
        }
    }
    
    if (missingFields.length > 0) {
        showFormError(form, `Please fill in all required fields: ${missingFields.join(', ')}`);
        return false;
    }
    
    // Validate email format
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email)) {
        showFieldError(form.querySelector('[name="email"]'), 'Please enter a valid email address');
        return false;
    }
    
    // Validate password match
    if (data.password1 !== data.password2) {
        showFieldError(form.querySelector('[name="password2"]', 'Passwords do not match'));
        return false;
    }
    
    // Validate password strength
    const passwordValidation = validatePassword(data.password1);
    if (!passwordValidation.isValid) {
        showFieldError(form.querySelector('[name="password1"]'), passwordValidation.message);
        return false;
    }
    
    return true;
}

/**
 * Set form loading state
 * @param {HTMLFormElement} form - The form element
 * @param {boolean} isLoading - Whether to show loading state
 * @param {HTMLElement} submitButton - The submit button (optional)
 * @param {string} originalButtonText - Original button text (optional)
 * @returns {Object} - Button state for cleanup
 */
function setFormLoadingState(form, isLoading, submitButton = null, originalButtonText = '') {
    const button = submitButton || form.querySelector('button[type="submit"]');
    const original = originalButtonText || button.innerHTML;
    
    if (isLoading) {
        button.disabled = true;
        button.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Processing...';
    } else {
        button.disabled = false;
        button.innerHTML = original;
    }
    
    return { submitButton: button, originalButtonText: original };
}

/**
 * Submit form data to the server
 * @param {string} endpoint - API endpoint URL
 * @param {Object} data - Form data to submit
 * @returns {Promise<Response>} - Fetch response
 */
async function submitFormData(endpoint, data) {
    return await fetch(endpoint, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCSRFToken(),
            'X-Requested-With': 'XMLHttpRequest'
        },
        body: JSON.stringify(data),
        credentials: 'same-origin'
    });
}

/**
 * Parse API response
 * @param {Response} response - Fetch response
 * @returns {Promise<Object>} - Parsed JSON response
 */
async function parseResponse(response) {
    try {
        return await response.json();
    } catch (e) {
        console.error('Error parsing response:', e);
        throw new Error('Invalid response from server');
    }
}

/**
 * Handle rate limiting errors
 * @param {HTMLFormElement} form - The form element
 * @param {Object} result - API response
 */
function handleRateLimitExceeded(form, result) {
    const message = result.message || 'Too many attempts. Please wait a few minutes before trying again.';
    showFormError(form, message);
    
    // Disable form for 30 seconds
    const submitButton = form.querySelector('button[type="submit"]');
    const originalText = submitButton.textContent;
    let seconds = 30;
    
    submitButton.disabled = true;
    const countdown = setInterval(() => {
        submitButton.textContent = `Try again in ${seconds}s`;
        seconds--;
        
        if (seconds < 0) {
            clearInterval(countdown);
            submitButton.disabled = false;
            submitButton.textContent = originalText;
        }
    }, 1000);
}

/**
 * Handle API errors
 * @param {HTMLFormElement} form - The form element
 * @param {Response} response - Fetch response
 * @param {Object} result - Parsed response data
 */
function handleApiErrors(form, response, result) {
    // Handle field-specific errors
    if (response.status === 400 && result.errors) {
        Object.entries(result.errors).forEach(([field, messages]) => {
            const input = form.querySelector(`[name="${field}"]`);
            if (input) {
                const errorMessage = Array.isArray(messages) ? messages[0] : messages;
                showFieldError(input, errorMessage);
            }
        });
        
        // Show general error if no field-specific errors were shown
        if (Object.keys(result.errors).length === 0 && result.message) {
            showFormError(form, result.message);
        }
    } else {
        // Show general error message
        const defaultMessages = {
            400: 'Invalid request. Please check your input.',
            403: 'Permission denied. Please try again.',
            404: 'The requested resource was not found.',
            500: 'A server error occurred. Please try again later.'
        };
        
        const message = result.message || defaultMessages[response.status] || 'An error occurred. Please try again.';
        showFormError(form, message);
    }
}

/**
 * Handle successful form submission
 * @param {string} formType - The type of form
 * @param {Object} result - The API response
 */
function handleFormSuccess(formType, result) {
    // Show success message
    const messageContainer = document.getElementById('formMessages');
    if (messageContainer) {
        messageContainer.innerHTML = `
            <div class="alert alert-success">
                ${result.message || 'Success! Redirecting...'}
            </div>
        `;
    }
    
    // Redirect or handle success based on form type
    switch (formType) {
        case 'login':
            // Redirect to dashboard on successful login
            window.location.href = '/dashboard/';
            break;
            
        case 'signup':
            // Show login form after successful signup
            showForm('login');
            // Show success message in login form
            const loginMessage = document.createElement('div');
            loginMessage.className = 'alert alert-success mt-3';
            loginMessage.textContent = 'Registration successful! Please log in.';
            const loginForm = document.getElementById('loginForm');
            if (loginForm) {
                loginForm.prepend(loginMessage);
            }
            break;
            
        case 'forgot-password':
            // Show success message
            const forgotPasswordMessage = document.createElement('div');
            forgotPasswordMessage.className = 'alert alert-success mt-3';
            forgotPasswordMessage.textContent = 'If an account exists with this email, you will receive password reset instructions.';
            const forgotPasswordForm = document.getElementById('forgotPasswordForm');
            if (forgotPasswordForm) {
                forgotPasswordForm.prepend(forgotPasswordMessage);
            }
            break;
    }
}

/**
 * Handle form errors
 * @param {HTMLFormElement} form - The form element
 * @param {Object} errors - The error object from the API
 */
function handleFormErrors(form, errors) {
    // Handle field-specific errors
    if (errors.errors) {
        Object.entries(errors.errors).forEach(([field, messages]) => {
            const input = form.querySelector(`[name="${field}"]`);
            if (input) {
                // Add error class to input
                input.classList.add('is-invalid');
                
                // Create error message element
                const errorDiv = document.createElement('div');
                errorDiv.className = 'invalid-feedback';
                errorDiv.textContent = Array.isArray(messages) ? messages[0] : messages;
                
                // Insert error message after input
                input.parentNode.insertBefore(errorDiv, input.nextSibling);
            }
        });
    }
}
    
    // Handle non-field errors
    if (errors.message) {
function clearFormErrors(form) {
    // Clear field errors
    form.querySelectorAll('.is-invalid').forEach(field => {
        field.classList.remove('is-invalid');
        field.removeAttribute('aria-invalid');
        field.removeAttribute('aria-describedby');
        
        // Remove error messages
        const errorElement = field.nextElementSibling;
        if (errorElement && errorElement.classList.contains('invalid-feedback')) {
            errorElement.remove();
        }
    });
}
    
    // Remove error messages
    form.querySelectorAll('.invalid-feedback, .alert').forEach(el => {
        el.remove();
    });
}

/**
 * Get CSRF token from cookies
 * @returns {string} The CSRF token
 */
function getCSRFToken() {
    const cookieValue = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken='))
        ?.split('=')[1];
    return cookieValue || '';
}

// Handle browser back/forward buttons
window.addEventListener('popstate', (event) => {
    if (event.state && event.state.form) {
        showForm(event.state.form);
    }
});
