const profile = document.querySelector('.profile');
const profileToggle = profile.querySelector('.profile-toggle');
const profileMenu = profile.querySelector('.profile-menu');

function setProfileOpen(open) {
    profileToggle.setAttribute('aria-expanded', String(open));
    profileMenu.inert = !open;
}

profileToggle.addEventListener('click', () => setProfileOpen(profileMenu.inert));

document.addEventListener('click', event => {
    if (!profile.contains(event.target)) setProfileOpen(false);
    if (event.target.matches('.modal')) event.target.querySelector('.close').click();
});

document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || deleteDialog.open) return;
    if (!profileMenu.inert) {
        setProfileOpen(false);
        profileToggle.focus({preventScroll: true});
    }
    document.querySelectorAll('.priority-menu').forEach(menu => menu.style.display = 'none');
    document.querySelector('.modal[style*="block"] .close')?.click();
});

const headers = {'X-Requested-With': 'XMLHttpRequest'};
let latestList = 0;

function toggleTasks(button, animate = true) {
    const extra = button.closest('.taskbar').querySelector('#extraTasks');
    const expand = button.getAttribute('aria-expanded') !== 'true';
    const height = extra.getBoundingClientRect().height;
    extra.getAnimations().forEach(animation => animation.cancel());
    button.setAttribute('aria-expanded', String(expand));
    extra.inert = !expand;
    extra.hidden = false;
    if (!animate || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        extra.hidden = !expand;
        return;
    }

    // Clip only during the transition so the last priority menu can open outside the list.
    const animation = extra.animate([
        {height: height + 'px', overflow: 'hidden'},
        {height: (expand ? extra.scrollHeight : 0) + 'px', overflow: 'hidden'}
    ], {duration: 300, easing: 'cubic-bezier(.25,.8,.25,1)'});
    animation.onfinish = () => {
        if (extra.inert) extra.hidden = true;
    };
}

async function refreshList(url = location.href, filterSelector = null) {
    const version = ++latestList;
    const response = await fetch(url, {headers, redirect: 'error', cache: 'no-store'});
    if (!response.ok) throw new Error();
    const template = document.createElement('template');
    template.innerHTML = await response.text();
    if (version !== latestList) return false;

    const selectors = ['.taskbar', '.recent', '.targets-grid', '.notes-grid', '.files-grid'];
    if (filterSelector) selectors.push(filterSelector);
    for (const selector of selectors) {
        const fragment = template.content.querySelector(selector);
        if (!fragment) continue;
        const current = document.querySelector(selector);
        if (selector === '.taskbar' && current.querySelector('.tasks-toggle[aria-expanded="true"]')) {
            const toggle = fragment.querySelector('.tasks-toggle');
            if (toggle) toggleTasks(toggle, false);
        }
        if (selector === '.notes-grid' && !filterSelector) {
            replaceNotebook(current, fragment);
        } else {
            current.replaceWith(fragment);
        }
        if (selector === '.notes-grid') restoreNoteDrafts(fragment);
        if (selector === '.targets-grid') setupGoals();
        if (selector === '.files-grid') setupFiles();
    }
    return true;
}

async function filterNotes(url, push = true, filterSelector = '.notes-controls') {
    try {
        if (await refreshList(url, filterSelector) && push) history.pushState(null, '', url);
    } catch {
        notify(gettext('Не удалось загрузить заметки.'), true);
    }
}

document.addEventListener('click', event => {
    const link = event.target.closest('.filter-btn, .reset-filter');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    filterNotes(link.href);
});

window.addEventListener('popstate', () => {
    if (document.querySelector('.notes-grid')) filterNotes(location.href, false);
});

const deleteDialog = document.getElementById('deleteDialog');
const acceptDelete = document.getElementById('acceptDelete');
let pendingDelete = null;

document.addEventListener('submit', event => {
    const form = event.target;
    if (event.defaultPrevented || !form.closest('main')) return;
    event.preventDefault();
    if (form.matches('.search-box')) {
        const url = new URL(form.action);
        url.search = new URLSearchParams(new FormData(form));
        filterNotes(url);
        return;
    }
    if (form.matches('.task-checkbox')) return;
    if (!form.hasAttribute('data-confirm')) {
        saveForm(form, event.submitter);
        return;
    }
    if (deleteDialog.open) return;
    pendingDelete = form;
    document.getElementById('deleteHeading').textContent = form.dataset.confirm;
    document.getElementById('deleteTitle').textContent = form.dataset.title || '';
    document.getElementById('deleteNotice').textContent = form.dataset.notice || gettext('Это действие нельзя отменить.');
    acceptDelete.disabled = false;
    deleteDialog.showModal();
});

document.getElementById('cancelDelete').onclick = () => deleteDialog.close();
document.getElementById('closeDelete').onclick = () => deleteDialog.close();
deleteDialog.onclick = event => {
    if (event.target === deleteDialog) deleteDialog.close();
};
deleteDialog.onclose = () => { pendingDelete = null; };
acceptDelete.onclick = () => {
    if (!pendingDelete?.isConnected) return;
    acceptDelete.disabled = true;
    saveForm(pendingDelete);
    deleteDialog.close();
};

async function saveForm(form, submitter) {
    if (form.hasAttribute('aria-busy')) return;
    const body = new FormData(form, submitter);
    const modal = form.closest('.modal');
    const buttons = form.querySelectorAll('button[type="submit"],button:not([type])');
    form.setAttribute('aria-busy', 'true');
    buttons.forEach(button => button.disabled = true);
    if (form.matches('.priority-menu')) form.style.display = 'none';
    let saved = false;
    try {
        const response = modal?.id === 'uploadModal'
            ? await sendUpload(form.action, body)
            : await fetch(form.action, {method: 'POST', headers, body, redirect: 'error'});
        if (!response) return;
        const data = await response.json();
        if (!response.ok) {
            if (modal?.id === 'uploadModal') {
                showUploadError(data.error, data.storage);
                return;
            }
            notify(data.error || gettext('Не удалось сохранить изменения.'), true);
            return;
        }
        saved = true;
        if (form.matches('.inline-note')) noteSaved(form);
        if (data.uploaded) resetFileFilters();
        if (modal && !form.hasAttribute('data-events')) {
            modal.style.display = 'none';
            form.reset();
        }
        if (typeof loadStreakInfo === 'function') loadStreakInfo();
        if (form.hasAttribute('data-events')) {
            if (await eventSaved(form) === false) return;
        } else {
            const url = new URL(location.href);
            if (modal?.id === 'uploadModal' && document.querySelector('.recent')) {
                url.searchParams.set('section', 'recent');
            }
            if (data.created_note) {
                showCreatedNoteIn(url.searchParams, data.created_note);
                if (await refreshList(url, '.notes-controls')) {
                    history.replaceState(null, '', url);
                    const preview = document.querySelector('[aria-controls="note-' + data.created_note.id + '"]');
                    if (preview) {
                        openNotePage(preview);
                        preview.scrollIntoView({block: 'nearest'});
                        editNote(document.getElementById('note-' + data.created_note.id));
                    }
                }
            } else if (data.category !== undefined) {
                if (url.searchParams.get('category') !== data.category) url.searchParams.delete('search');
                url.searchParams.set('category', data.category);
                if (await refreshList(url, '.notes-controls')) history.replaceState(null, '', url);
            } else {
                await refreshList(url);
                if (data.saved_goal) closeGoalEditor(data.saved_goal);
            }
        }
        notify(data.message);
    } catch {
        if (!saved && modal?.id === 'uploadModal') {
            showUploadError(gettext('Загрузка не подтверждена. Проверьте соединение и список файлов.'));
            return;
        }
        if (saved && form.id === 'goalForm') closeGoalEditor();
        notify(saved ? gettext('Сохранено, но список не обновился. Обновите страницу.')
                     : gettext('Не удалось подтвердить сохранение. Проверьте соединение и вход в аккаунт.'), true);
    } finally {
        form.removeAttribute('aria-busy');
        buttons.forEach(button => button.disabled = false);
    }
}
