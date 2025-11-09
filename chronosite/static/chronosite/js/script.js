function openModal() {
    document.getElementById('registrationModal').style.display = 'block';
}

function closeModal() {
    document.getElementById('registrationModal').style.display = 'none';
}

function openLoginModal() {
    closeModal();
    document.getElementById('loginModal').style.display = 'block';
}

function closeLoginModal() {
    document.getElementById('loginModal').style.display = 'none';
}

function openRegisterModal() {
    closeLoginModal();
    document.getElementById('registrationModal').style.display = 'block';
}

function scrollToTop() {
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

document.getElementById('registrationForm')?.addEventListener('submit', function(e) {
    e.preventDefault();
    submitForm(this, 'registration');
});

document.getElementById('loginForm')?.addEventListener('submit', function(e) {
    e.preventDefault();
    submitForm(this, 'login');
});

function submitForm(form, formType) {
    const formData = new FormData(form);
    const submitBtn = form.querySelector('.submit-btn');
    const originalText = submitBtn.textContent;
    
    submitBtn.textContent = formType === 'registration' ? 'Регистрация...' : 'Вход...';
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
            if (formType === 'registration') {
                closeModal();
            } else {
                closeLoginModal();
            }
            alert(data.message);
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        } else {
            showFormErrors(form, data.errors);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Произошла ошибка. Попробуйте еще раз.');
    })
    .finally(() => {
        submitBtn.textContent = originalText;
        submitBtn.disabled = false;
    });
}

function showFormErrors(form, errors) {
    const existingErrors = form.querySelectorAll('.error-message');
    existingErrors.forEach(error => error.remove());
    
    for (const field in errors) {
        const fieldName = field.replace('username', 'email'); // Для логина
        const fieldElement = form.querySelector(`[name="${fieldName}"]`);
        if (fieldElement) {
            const errorDiv = document.createElement('div');
            errorDiv.className = 'error-message';
            errorDiv.style.color = 'red';
            errorDiv.style.fontSize = '0.9rem';
            errorDiv.style.marginTop = '0.5rem';
            errorDiv.textContent = errors[field][0];
            fieldElement.parentNode.appendChild(errorDiv);
            
            fieldElement.style.borderColor = 'red';
        }
    }
}

document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth'
            });
        }
    });
});

const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.opacity = '1';
            entry.target.style.transform = 'translateY(0)';
        }
    });
}, observerOptions);

document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.card').forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        observer.observe(card);
    });
    
    setTimeout(() => {
        const messages = document.querySelectorAll('.message');
        messages.forEach(message => {
            message.style.display = 'none';
        });
    }, 5000);
});