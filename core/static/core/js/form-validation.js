/**
 * Form Validation Module
 * Handles client-side form validation with real-time feedback
 */

document.addEventListener('DOMContentLoaded', function() {
    // Configuration for form validation rules
    const validationRules = {
        username: {
            minLength: 3,
            maxLength: 30,
            pattern: /^[a-zA-Z0-9_]+$/,
            errorMessages: {
                required: 'Username is required',
                minLength: 'Username must be at least 3 characters',
                maxLength: 'Username cannot exceed 30 characters',
                pattern: 'Username can only contain letters, numbers and underscores'
            }
        },
        email: {
            pattern: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
            errorMessages: {
                required: 'Email is required',
                pattern: 'Please enter a valid email address'
            }
        },
        password: {
            minLength: 8,
            requireUppercase: true,
            requireLowercase: true,
            requireNumbers: true,
            requireSpecialChars: true,
            specialChars: '!@#$%^&*()_+{}[]|:;\'"<>,.?/~`-',
            errorMessages: {
                required: 'Password is required',
                minLength: 'Password must be at least 8 characters',
                requireUppercase: 'Password must contain at least one uppercase letter',
                requireLowercase: 'Password must contain at least one lowercase letter',
                requireNumbers: 'Password must contain at least one number',
                requireSpecialChars: 'Password must contain at least one special character',
                mismatch: 'Passwords do not match'
            }
        },
        phone: {
            pattern: /^\+?[0-9]{10,15}$/,
            errorMessages: {
                required: 'Phone number is required',
                pattern: 'Please enter a valid phone number (10-15 digits, + prefix optional)'
            }
        }
    };

    // Initialize all forms
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        initializeFormValidation(form);
    });

    // Initialize password strength meters
    document.querySelectorAll('input[type="password"]').forEach(input => {
        if (input.name === 'password1' || input.name === 'newPassword') {
            initializePasswordStrengthMeter(input);
        }
    });

    // Toggle password visibility
    document.querySelectorAll('.toggle-password').forEach(button => {
        button.addEventListener('click', function() {
            const input = this.previousElementSibling;
            togglePasswordVisibility(input, this);
        });
    });

    /**
     * Initialize form validation
     * @param {HTMLFormElement} form - The form to initialize validation for
     */
    function initializeFormValidation(form) {
        // Real-time validation on input
        form.querySelectorAll('input').forEach(input => {
            // Skip hidden inputs
            if (input.type === 'hidden') return;

            // Add input event listener for real-time validation
            input.addEventListener('input', function() {
                validateField(this);
                
                // Special handling for password confirmation
                if (this.name === 'password2' || this.name === 'confirmNewPassword') {
                    const passwordField = form.querySelector('input[name="password1"], input[name="newPassword"]');
                    if (passwordField) {
                        validatePasswordConfirmation(this, passwordField.value);
                    }
                }
            });

            // Add blur event for final validation
            input.addEventListener('blur', function() {
                validateField(this, true);
            });
        });

        // Form submission handler
        form.addEventListener('submit', function(e) {
            if (!validateForm(this)) {
                e.preventDefault();
                // Scroll to first error
                const firstError = this.querySelector('.is-invalid');
                if (firstError) {
                    firstError.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
            }
        });
    }

    /**
     * Validate a single form field
     * @param {HTMLInputElement} field - The field to validate
     * @param {boolean} showAllErrors - Whether to show all errors or just the first one
     * @returns {boolean} - Whether the field is valid
     */
    function validateField(field, showAllErrors = false) {
        const value = field.value.trim();
        const fieldName = field.name;
        const fieldRules = validationRules[fieldName] || {};
        const errors = [];

        // Clear previous errors
        field.classList.remove('is-invalid');
        const errorElement = field.nextElementSibling?.classList?.contains('invalid-feedback') 
            ? field.nextElementSibling 
            : null;
        if (errorElement) {
            errorElement.remove();
        }

        // Required validation
        if (field.required && !value) {
            errors.push(fieldRules.errorMessages?.required || 'This field is required');
            if (!showAllErrors) return showFieldError(field, errors[0]);
        }

        // Skip further validation if field is empty and not required
        if (!value) return true;

        // Pattern validation
        if (fieldRules.pattern && !fieldRules.pattern.test(value)) {
            errors.push(fieldRules.errorMessages?.pattern || 'Invalid format');
            if (!showAllErrors) return showFieldError(field, errors[0]);
        }

        // Length validation
        if (fieldRules.minLength && value.length < fieldRules.minLength) {
            errors.push(fieldRules.errorMessages?.minLength || `Minimum length is ${fieldRules.minLength} characters`);
            if (!showAllErrors) return showFieldError(field, errors[0]);
        }

        if (fieldRules.maxLength && value.length > fieldRules.maxLength) {
            errors.push(fieldRules.errorMessages?.maxLength || `Maximum length is ${fieldRules.maxLength} characters`);
            if (!showAllErrors) return showFieldError(field, errors[0]);
        }

        // Password strength validation
        if ((fieldName === 'password1' || fieldName === 'newPassword') && value) {
            const passwordErrors = validatePassword(value);
            if (passwordErrors.length > 0) {
                errors.push(...passwordErrors);
                if (!showAllErrors) return showFieldError(field, passwordErrors[0]);
            }
        }

        // Show all errors if any
        if (errors.length > 0) {
            showFieldError(field, showAllErrors ? errors.join('<br>') : errors[0]);
            return false;
        }

        // If we get here, the field is valid
        field.classList.add('is-valid');
        return true;
    }

    /**
     * Validate password against requirements
     * @param {string} password - The password to validate
     * @returns {string[]} - Array of error messages
     */
    function validatePassword(password) {
        const errors = [];
        const rules = validationRules.password;

        if (password.length < rules.minLength) {
            errors.push(rules.errorMessages.minLength);
        }
        if (rules.requireUppercase && !/[A-Z]/.test(password)) {
            errors.push(rules.errorMessages.requireUppercase);
        }
        if (rules.requireLowercase && !/[a-z]/.test(password)) {
            errors.push(rules.errorMessages.requireLowercase);
        }
        if (rules.requireNumbers && !/\d/.test(password)) {
            errors.push(rules.errorMessages.requireNumbers);
        }
        if (rules.requireSpecialChars && !new RegExp(`[${rules.specialChars.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}]`).test(password)) {
            errors.push(rules.errorMessages.requireSpecialChars);
        }

        return errors;
    }

    /**
     * Validate password confirmation field
     * @param {HTMLInputElement} confirmField - The password confirmation field
     * @param {string} password - The original password
     */
    function validatePasswordConfirmation(confirmField, password) {
        if (confirmField.value && confirmField.value !== password) {
            showFieldError(confirmField, validationRules.password.errorMessages.mismatch);
            return false;
        }
        return true;
    }

    /**
     * Show error message for a field
     * @param {HTMLElement} field - The field to show error for
     * @param {string} message - The error message to display
     */
    function showFieldError(field, message) {
        field.classList.remove('is-valid');
        field.classList.add('is-invalid');
        
        // Create or update error message
        let errorElement = field.nextElementSibling?.classList?.contains('invalid-feedback') 
            ? field.nextElementSibling 
            : document.createElement('div');
            
        errorElement.className = 'invalid-feedback';
        errorElement.innerHTML = message;
        
        if (!field.nextElementSibling || !field.nextElementSibling.classList.contains('invalid-feedback')) {
            field.parentNode.insertBefore(errorElement, field.nextSibling);
        }
        
        return false;
    }

    /**
     * Validate entire form
     * @param {HTMLFormElement} form - The form to validate
     * @returns {boolean} - Whether the form is valid
     */
    function validateForm(form) {
        let isValid = true;
        const fields = form.querySelectorAll('input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"])');
        
        fields.forEach(field => {
            if (!validateField(field, true)) {
                isValid = false;
            }
        });

        // Special case: Check password confirmation
        const passwordFields = {
            'password1': 'password2',
            'newPassword': 'confirmNewPassword'
        };

        for (const [pwdField, confirmField] of Object.entries(passwordFields)) {
            const pwdInput = form.querySelector(`[name="${pwdField}"]`);
            const confirmInput = form.querySelector(`[name="${confirmField}"]`);
            
            if (pwdInput && confirmInput && confirmInput.value) {
                if (pwdInput.value !== confirmInput.value) {
                    showFieldError(confirmInput, validationRules.password.errorMessages.mismatch);
                    isValid = false;
                }
            }
        }

        return isValid;
    }

    /**
     * Toggle password visibility
     * @param {HTMLInputElement} input - The password input element
     * @param {HTMLElement} button - The toggle button element
     */
    function togglePasswordVisibility(input, button) {
        const type = input.getAttribute('type') === 'password' ? 'text' : 'password';
        input.setAttribute('type', type);
        const icon = button.querySelector('i');
        icon.classList.toggle('fa-eye');
        icon.classList.toggle('fa-eye-slash');
    }

    /**
     * Initialize password strength meter
     * @param {HTMLInputElement} passwordInput - The password input element
     */
    function initializePasswordStrengthMeter(passwordInput) {
        const strengthMeter = document.createElement('div');
        strengthMeter.className = 'password-strength-meter mt-2';
        strengthMeter.innerHTML = `
            <div class="progress" style="height: 5px;">
                <div class="progress-bar" role="progressbar" style="width: 0%" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100"></div>
            </div>
            <div class="password-strength-text small mt-1"></div>
            <div class="password-requirements mt-2">
                <div class="requirement" data-requirement="length">At least 8 characters</div>
                <div class="requirement" data-requirement="uppercase">At least one uppercase letter</div>
                <div class="requirement" data-requirement="lowercase">At least one lowercase letter</div>
                <div class="requirement" data-requirement="number">At least one number</div>
                <div class="requirement" data-requirement="special">At least one special character</div>
            </div>
        `;
        
        passwordInput.parentNode.insertBefore(strengthMeter, passwordInput.nextSibling);
        
        passwordInput.addEventListener('input', function() {
            updatePasswordStrength(this.value, strengthMeter);
        });
    }

    /**
     * Update password strength meter
     * @param {string} password - The password to evaluate
     * @param {HTMLElement} container - The container element for the strength meter
     */
    function updatePasswordStrength(password, container) {
        const progressBar = container.querySelector('.progress-bar');
        const strengthText = container.querySelector('.password-strength-text');
        const requirements = container.querySelectorAll('.requirement');
        
        // Reset all requirements
        requirements.forEach(req => {
            req.classList.remove('text-success');
            req.innerHTML = req.getAttribute('data-requirement-text') || req.textContent;
        });
        
        if (!password) {
            progressBar.style.width = '0%';
            progressBar.className = 'progress-bar';
            strengthText.textContent = '';
            return;
        }
        
        let score = 0;
        const requirementsMet = {
            length: password.length >= 8,
            uppercase: /[A-Z]/.test(password),
            lowercase: /[a-z]/.test(password),
            number: /\d/.test(password),
            special: /[!@#$%^&*()_+{}[\]|:;'"<>,.?/~`-]/.test(password)
        };
        
        // Update requirement indicators
        Object.entries(requirementsMet).forEach(([key, isMet]) => {
            const reqElement = container.querySelector(`[data-requirement="${key}"]`);
            if (reqElement) {
                if (isMet) {
                    reqElement.classList.add('text-success');
                    reqElement.innerHTML = `✓ ${reqElement.textContent}`;
                    score++;
                }
            }
        });
        
        // Calculate score (0-100)
        const totalRequirements = Object.keys(requirementsMet).length;
        const percentage = Math.round((score / totalRequirements) * 100);
        
        // Update progress bar
        progressBar.style.width = `${percentage}%`;
        
        // Set color based on score
        let strength, color;
        if (percentage < 25) {
            strength = 'Very Weak';
            color = 'bg-danger';
        } else if (percentage < 50) {
            strength = 'Weak';
            color = 'bg-warning';
        } else if (percentage < 75) {
            strength = 'Good';
            color = 'bg-info';
        } else {
            strength = 'Strong';
            color = 'bg-success';
        }
        
        progressBar.className = `progress-bar ${color}`;
        strengthText.textContent = `Password Strength: ${strength}`;
        strengthText.className = `password-strength-text small mt-1 text-${color.replace('bg-', '')}`;
    }
});
