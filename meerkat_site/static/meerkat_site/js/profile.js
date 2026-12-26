(() => {
    const form = document.getElementById('profileForm');
    const fields = form.elements;
    const portrait = form.querySelector('.portrait');
    const remove = document.getElementById('removePhoto');
    const pickerLabel = portrait.querySelector('.photo-picker span');
    const submit = form.querySelector('[type=submit]');
    const savedImage = document.querySelector('.profile .avatar img');
    let previewUrl = null;

    document.querySelectorAll('.account-actions button').forEach(button => {
        const dialog = document.getElementById(button.getAttribute('aria-controls'));
        const action = dialog.querySelector('form');
        const error = action.querySelector('.field-error');
        button.onclick = () => dialog.showModal();
        dialog.querySelectorAll('button[type=button]').forEach(cancel => {
            cancel.onclick = () => dialog.close();
        });
        dialog.oncancel = event => {
            if (action.inert) event.preventDefault();
        };
        dialog.onclose = () => {
            action.reset();
            error.textContent = '';
        };
        action.addEventListener('submit', async event => {
            event.preventDefault();
            if (action.inert) return;
            const body = new FormData(action);
            action.inert = true;
            error.textContent = '';
            try {
                const response = await fetch(action.action, {method: 'POST', body, redirect: 'error'});
                const data = await response.json();
                if (data.errors) {
                    error.textContent = Object.values(data.errors).flat().join(' ');
                    action.inert = false;
                    action.elements.namedItem(Object.keys(data.errors)[0])?.focus();
                    return;
                }
                if (!response.ok) throw new Error();
                dialog.close();
                if (data.redirect) {
                    location.replace(data.redirect);
                    return;
                }
                fields.password.value = '';
                notify(data.message);
            } catch {
                error.textContent = gettext('Не удалось подтвердить результат. Проверьте соединение и вход в аккаунт.');
            } finally {
                action.inert = false;
            }
        });
    });

    function showPhoto(container, url) {
        const image = container.querySelector('.avatar img');
        if (url) image.src = url;
        else image.removeAttribute('src');
        image.hidden = !url;
        container.querySelector('.avatar span').hidden = !!url;
    }

    function preview(file) {
        if (previewUrl) URL.revokeObjectURL(previewUrl);
        previewUrl = file ? URL.createObjectURL(file) : null;
        const url = previewUrl || (fields.remove_avatar.value ? '' : savedImage.getAttribute('src'));
        showPhoto(portrait, url);
        remove.hidden = !url;
        pickerLabel.textContent = url ? gettext('Заменить фото') : gettext('Загрузить фото');
    }

    function showError(name, message) {
        const error = document.getElementById('error-' + name);
        if (!error) return notify(message, true);
        error.textContent = message;
        fields[name].setAttribute('aria-invalid', String(!!message));
        fields[name].setAttribute('aria-describedby', (name === 'avatar' ? 'photoHint ' : '') + error.id);
    }

    function clearErrors() {
        form.querySelectorAll('.field-error').forEach(error => error.textContent = '');
        form.querySelectorAll('[aria-invalid]').forEach(input => input.removeAttribute('aria-invalid'));
    }

    fields.avatar.addEventListener('change', () => {
        const file = fields.avatar.files[0];
        fields.remove_avatar.value = '';
        showError('avatar', '');
        if (file && (file.size > 5 * 1024 * 1024 || !['image/jpeg', 'image/png', 'image/webp'].includes(file.type))) {
            fields.avatar.value = '';
            showError('avatar', gettext('Выберите JPG, PNG или WebP до 5 МБ.'));
        }
        preview(fields.avatar.files[0]);
    });

    remove.addEventListener('click', () => {
        fields.avatar.value = '';
        fields.remove_avatar.value = '1';
        showError('avatar', '');
        preview();
    });

    form.addEventListener('reset', () => {
        fields.remove_avatar.value = '';
        clearErrors();
        preview();
    });

    function updateProfile(data) {
        for (const name of ['first_name', 'last_name', 'email', 'phone']) {
            fields[name].defaultValue = data[name];
        }
        const fullName = [data.first_name, data.last_name].join(' ').trim();
        document.querySelector('.profile-name').textContent = data.first_name;
        document.querySelector('.profile-menu strong').textContent = portrait.querySelector('h2').textContent = fullName;
        document.querySelector('.profile-menu p').textContent = portrait.querySelector('.account-email').textContent = data.email;
        const initials = (data.first_name.charAt(0) + data.last_name.charAt(0)).toUpperCase();
        document.querySelectorAll('.avatar span').forEach(span => span.textContent = initials);
        showPhoto(document.querySelector('.profile'), data.has_avatar ? form.dataset.avatarUrl + '?v=' + Date.now() : '');
        form.reset();
    }

    form.addEventListener('submit', async event => {
        event.preventDefault();
        if (form.inert) return;
        const body = new FormData(form);
        clearErrors();
        fields.password.value = '';
        form.inert = true;
        submit.textContent = gettext('Сохраняем…');
        try {
            const response = await fetch(form.action, {
                method: 'POST', body, redirect: 'error',
                headers: {'X-Requested-With': 'XMLHttpRequest'}
            });
            const data = await response.json();
            if (data.errors) {
                for (const [name, errors] of Object.entries(data.errors)) showError(name, errors.join(' '));
                return;
            }
            if (!response.ok) throw new Error();
            updateProfile(data);
            notify(gettext('Изменения сохранены'));
        } catch {
            notify(gettext('Не удалось подтвердить сохранение. Проверьте подключение и вход в аккаунт.'), true);
        } finally {
            form.inert = false;
            submit.textContent = gettext('Сохранить изменения');
            form.querySelector('[aria-invalid=true]')?.focus();
        }
    });
})();
