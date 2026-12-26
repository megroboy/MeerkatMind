const notices = document.querySelector('.messages-container');

function showNotice(message, duration) {
    const timer = setTimeout(dismiss, duration);
    message.querySelector('.message-close')?.addEventListener('click', dismiss, {once: true});

    function dismiss() {
        clearTimeout(timer);
        message.classList.add('is-leaving');
        // Reduced motion disables CSS animations, so the list can be empty.
        const animations = message.getAnimations();
        Promise.allSettled(animations.map(animation => animation.finished))
            .then(() => message.remove());
    }
}

notices?.querySelectorAll('.message').forEach(message => showNotice(message, 5500));

function notify(text, error = false) {
    if (!text || !notices) return;
    const message = document.createElement('div');
    message.className = error ? 'message error' : 'message success';
    message.textContent = text;
    notices.append(message);
    showNotice(message, 3500);
}
