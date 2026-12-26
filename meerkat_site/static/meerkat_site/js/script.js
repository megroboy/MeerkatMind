const registration = document.getElementById('registrationModal');
const login = document.getElementById('loginModal');

function closeModal() {
    registration.style.display = 'none';
    login.style.display = 'none';
}

function openLoginModal() {
    closeModal();
    login.style.display = 'block';
}

function openRegisterModal() {
    closeModal();
    registration.style.display = 'block';
}

document.querySelectorAll('#registrationForm, #loginForm').forEach(form => {
    form.addEventListener('submit', event => {
        event.preventDefault();
        submitForm(form);
    });
});

function submitForm(form) {
    const formData = new FormData(form);
    const submitBtn = form.querySelector('.submit-btn');
    const originalText = submitBtn.textContent;
    
    submitBtn.textContent = form.id === 'registrationForm' ? gettext('Регистрация...') : gettext('Вход...');
    submitBtn.disabled = true;

    fetch(form.action, {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.assign(data.redirect);
        } else {
            showFormErrors(form, data.errors);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert(gettext('Произошла ошибка. Попробуйте еще раз.'));
    })
    .finally(() => {
        submitBtn.textContent = originalText;
        submitBtn.disabled = false;
    });
}

function showFormErrors(form, errors) {
    const existingErrors = form.querySelectorAll('.error-message');
    existingErrors.forEach(error => error.remove());
    
    form.querySelectorAll('input').forEach(input => input.style.borderColor = '');
    for (const [field, messages] of Object.entries(errors)) {
        const input = form.elements.namedItem(field);
        const error = document.createElement('div');
        error.className = 'error-message';
        error.setAttribute('role', 'alert');
        error.style.color = '#b42318';
        error.textContent = messages.join(' ');
        if (input) {
            input.style.borderColor = '#b42318';
            input.after(error);
        } else {
            form.prepend(error);
        }
    }
}

document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
        closeModal();
    }
});

document.addEventListener('click', event => {
    if (event.target.classList.contains('modal')) event.target.style.display = 'none';
});
