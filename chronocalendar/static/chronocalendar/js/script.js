let currentNoteId = null;
let noteToDelete = null;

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

function openUploadModal() {
    document.getElementById('uploadModal').style.display = 'block';
}

function closeUploadModal() {
    document.getElementById('uploadModal').style.display = 'none';
}

function openTargetModal() {
    document.getElementById('targetModal').style.display = 'block';
}

function closeTargetModal() {
    document.getElementById('targetModal').style.display = 'none';
}

function openNoteModal(noteElement = null) {
    const modal = document.getElementById('noteModal');
    const form = document.getElementById('noteForm');
    const title = document.getElementById('noteModalTitle');
    
    if (noteElement) {
        title.textContent = 'Редактировать заметку';
        currentNoteId = noteElement.closest('.note-card').dataset.id;
        
        const noteTitle = noteElement.closest('.note-card').querySelector('h3').textContent;
        const noteContent = noteElement.closest('.note-card').querySelector('.note-content').innerHTML;
        const category = noteElement.closest('.note-card').dataset.category;
        const isImportant = noteElement.closest('.note-card').dataset.important === 'true';
        
        document.getElementById('noteTitle').value = noteTitle;
        document.getElementById('noteContent').value = noteContent.replace(/<br>/g, '\n');
        document.getElementById('noteCategory').value = category;
        document.getElementById('noteImportant').checked = isImportant;
    } else {
        title.textContent = 'Новая заметка';
        currentNoteId = null;
        form.reset();
    }
    
    modal.style.display = 'block';
}

function closeNoteModal() {
    document.getElementById('noteModal').style.display = 'none';
    currentNoteId = null;
}

function openDeleteModal(noteElement) {
    noteToDelete = noteElement;
    document.getElementById('deleteModal').style.display = 'block';
}

function closeDeleteModal() {
    document.getElementById('deleteModal').style.display = 'none';
    noteToDelete = null;
}

document.getElementById('registrationForm')?.addEventListener('submit', function(e) {
    e.preventDefault();
    submitForm(this, 'registration');
});

document.getElementById('loginForm')?.addEventListener('submit', function(e) {
    e.preventDefault();
    submitForm(this, 'login');
});

document.getElementById('uploadForm')?.addEventListener('submit', function(e) {
    e.preventDefault();
    alert('Функция загрузки файла будет реализована позже');
    closeUploadModal();
});

document.getElementById('targetForm')?.addEventListener('submit', function(e) {
    e.preventDefault();
    alert('Функция создания цели будет реализована позже');
    closeTargetModal();
});

document.getElementById('noteForm')?.addEventListener('submit', function(e) {
    e.preventDefault();
    
    const title = document.getElementById('noteTitle').value;
    const content = document.getElementById('noteContent').value;
    const category = document.getElementById('noteCategory').value;
    const important = document.getElementById('noteImportant').checked;
    
    if (currentNoteId) {
        showNotification('Заметка обновлена', 'success');
    } else {
        showNotification('Заметка создана', 'success');
    }
    
    closeNoteModal();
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
        const fieldName = field.replace('username', 'email');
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

function confirmDelete() {
    if (noteToDelete) {
        const noteCard = noteToDelete.closest('.note-card');
        noteCard.style.opacity = '0';
        noteCard.style.transform = 'scale(0.8)';
        
        setTimeout(() => {
            noteCard.remove();
            showNotification('Заметка удалена', 'success');
        }, 300);
    }
    closeDeleteModal();
}

function toggleImportant(button) {
    const noteCard = button.closest('.note-card');
    const isImportant = noteCard.dataset.important === 'true';
    
    if (isImportant) {
        noteCard.dataset.important = 'false';
        button.textContent = '☆';
        noteCard.classList.remove('important');
    } else {
        noteCard.dataset.important = 'true';
        button.textContent = '⭐';
        noteCard.classList.add('important');
    }
    
    showNotification('Заметка обновлена', 'success');
}

function editNote(button) {
    openNoteModal(button);
}

function deleteNote(button) {
    openDeleteModal(button);
}

function searchNotes() {
    const searchTerm = document.getElementById('noteSearch').value.toLowerCase();
    const notes = document.querySelectorAll('.note-card:not(.add-note)');
    
    notes.forEach(note => {
        const title = note.querySelector('h3').textContent.toLowerCase();
        const content = note.querySelector('.note-content').textContent.toLowerCase();
        
        if (title.includes(searchTerm) || content.includes(searchTerm)) {
            note.style.display = 'block';
        } else {
            note.style.display = 'none';
        }
    });
}

function filterNotes(category) {
    const filterButtons = document.querySelectorAll('.filter-btn');
    filterButtons.forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');
    
    const notes = document.querySelectorAll('.note-card:not(.add-note)');
    
    notes.forEach(note => {
        if (category === 'all' || note.dataset.category === category) {
            note.style.display = 'block';
        } else {
            note.style.display = 'none';
        }
    });
}

function sortNotes() {
    const sortBy = document.getElementById('sortNotes').value;
    const notesGrid = document.getElementById('notesGrid');
    const notes = Array.from(document.querySelectorAll('.note-card:not(.add-note)'));
    const addNote = document.querySelector('.add-note');
    
    notes.sort((a, b) => {
        switch (sortBy) {
            case 'newest':
                return new Date(b.dataset.date) - new Date(a.dataset.date);
            case 'oldest':
                return new Date(a.dataset.date) - new Date(b.dataset.date);
            case 'title':
                return a.querySelector('h3').textContent.localeCompare(b.querySelector('h3').textContent);
            default:
                return 0;
        }
    });
    
    notes.forEach(note => notesGrid.removeChild(note));
    notes.forEach(note => notesGrid.insertBefore(note, addNote));
}

function scrollToTop() {
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function showNotification(message, type) {
    alert(message);
}

window.onclick = function(event) {
    const modals = document.querySelectorAll('.modal');
    modals.forEach(modal => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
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
    const cards = document.querySelectorAll('.card, .file-card, .target-card, .note-card');
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        
        setTimeout(() => {
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });
    
    setTimeout(() => {
        const messages = document.querySelectorAll('.message');
        messages.forEach(message => {
            message.style.display = 'none';
        });
    }, 5000);
    
    document.querySelectorAll('.card').forEach(card => {
        observer.observe(card);
    });
});

document.addEventListener('DOMContentLoaded', function() {
    setTimeout(() => {
        const messages = document.querySelectorAll('.global-messages-container .message');
        messages.forEach(message => {
            message.style.opacity = '0';
            message.style.transform = 'translateY(-20px)';
            message.style.transition = 'all 0.5s ease';
            setTimeout(() => {
                if (message.parentElement) {
                    message.remove();
                }
            }, 500);
        });
    }, 5000);
    
    const messagesContainer = document.querySelector('.global-messages-container');
    if (messagesContainer && messagesContainer.children.length === 1) {
        setTimeout(() => {
            if (messagesContainer.children.length === 1) {
                messagesContainer.remove();
            }
        }, 6000);
    }
});

