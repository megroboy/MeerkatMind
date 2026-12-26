const goalForm = document.getElementById('goalForm');
const goalBoard = document.getElementById('goalBoard');
const overview = document.getElementById('goalOverview');
const addGoal = document.getElementById('addGoal');
const goalRange = document.getElementById('goalRange');
const goalPercent = document.getElementById('goalPercent');
const goalTitle = document.getElementById('goalTitle');
const goalDate = document.getElementById('goalDate');
const goalCards = () => [...document.querySelectorAll('.target-card')];
const today = () => document.getElementById('goalsGrid').dataset.today;
let currentFilter = 'all';
let editingCard = null;

function dateAfter(date, days) {
    const value = new Date(date + 'T00:00:00Z');
    value.setUTCDate(value.getUTCDate() + days);
    return value.toISOString().slice(0, 10);
}

function statusFor(progress) {
    if (Number(progress) === 100) return 'completed';
    return Number(progress) > 0 ? 'in_progress' : 'not_started';
}

function filterGoals(filter = currentFilter) {
    const cards = goalCards();
    currentFilter = filter;
    document.querySelectorAll('[data-filter]').forEach(button => {
        button.setAttribute('aria-pressed', String(button.dataset.filter === filter));
    });
    for (const card of cards) card.hidden = filter !== 'all' && card.dataset.status !== filter;
    document.getElementById('noMatches').hidden = !cards.length || cards.some(card => !card.hidden);
}

function sortGoals() {
    const order = document.getElementById('goalOrder').value;
    const rank = {high: 0, medium: 1, low: 2};
    const cards = goalCards().sort((a, b) => {
        if (order === 'date') return a.dataset.date.localeCompare(b.dataset.date);
        if (order === 'priority') return rank[a.dataset.priority] - rank[b.dataset.priority];
        return b.dataset.goalId - a.dataset.goalId;
    });
    document.getElementById('goalsGrid').append(...cards);
}

function revealGoal(card) {
    if (card.hidden) filterGoals('all');
    card.focus({preventScroll: true});
    card.scrollIntoView({block: 'nearest'});
    if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        card.animate([{backgroundColor: '#dcf4df'}, {backgroundColor: 'white'}], {duration: 950});
    }
}

function updateGoalsStats() {
    const cards = goalCards();
    const unfinished = cards.filter(card => card.dataset.status !== 'completed');
    const sum = cards.reduce((total, card) => total + Number(card.querySelector('.progress-slider').value), 0);
    document.getElementById('totalGoalsCount').textContent = cards.length;
    document.getElementById('activeGoalsCount').textContent = cards.filter(card => card.dataset.status === 'in_progress').length;
    document.getElementById('completedGoalsCount').textContent = cards.length - unfinished.length;
    document.getElementById('goalAverage').textContent = (cards.length ? Math.round(sum / cards.length) : 0) + '%';

    const deadlines = document.getElementById('goalDeadlines');
    deadlines.replaceChildren();
    if (!unfinished.length) {
        deadlines.textContent = cards.length ? gettext('Все цели достигнуты!') : gettext('Здесь появятся сроки ваших целей.');
    }
    const now = today();
    unfinished.sort((a, b) => a.dataset.date.localeCompare(b.dataset.date));
    for (const card of unfinished.slice(0, 3)) {
        const date = card.dataset.date;
        const button = document.createElement('button');
        const label = document.createElement('span');
        const due = document.createElement('time');
        label.textContent = card.querySelector('h3').textContent;
        due.dateTime = date;
        due.textContent = date === now ? gettext('Сегодня') : date === dateAfter(now, 1) ? gettext('Завтра')
            : new Date(date + 'T00:00:00Z').toLocaleDateString(document.documentElement?.lang || 'ru', {
                timeZone: 'UTC', day: 'numeric', month: 'short',
                year: date.slice(0, 4) === now.slice(0, 4) ? undefined : 'numeric'
            });
        button.classList.toggle('overdue', date < now);
        button.append(label, due);
        button.onclick = () => revealGoal(card);
        deadlines.append(button);
    }
}

function updateGoalUI(goalId, progress) {
    const card = document.getElementById('goal-' + goalId);
    const slider = card.querySelector('.progress-slider');
    slider.value = progress;
    slider.style.setProperty('--progress', progress + '%');
    slider.setAttribute('aria-valuetext', progress + '%');
    card.querySelector('.slider-value').textContent = progress + '%';
    const status = statusFor(progress);
    card.dataset.status = status;
    card.querySelector('.goal-state').textContent = {
        completed: gettext('Завершено'), in_progress: gettext('В процессе'), not_started: gettext('Не начато')
    }[status];
    card.querySelector('.goal-finish').disabled = status === 'completed';
    card.classList.toggle('overdue', status !== 'completed' && card.dataset.date < today());
}

async function saveGoalProgress(slider, goalId) {
    slider.disabled = true;
    try {
        const response = await fetch(slider.dataset.url, {
            method: 'POST', redirect: 'error',
            body: new URLSearchParams({progress: slider.value}),
            headers: {'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value}
        });
        if (!response.ok) throw new Error();
        const {progress} = await response.json();
        slider.defaultValue = progress;
        updateGoalUI(goalId, progress);
        if (progress === 100) notify(gettext('Цель достигнута!'));
    } catch {
        updateGoalUI(goalId, slider.defaultValue);
        notify(gettext('Не удалось сохранить прогресс. Попробуйте ещё раз.'), true);
    } finally {
        slider.disabled = false;
        updateGoalsStats();
        filterGoals();
    }
}

function setupProgressSliders() {
    document.querySelectorAll('.target-card .progress-slider').forEach(slider => {
        const id = slider.closest('.target-card').dataset.goalId;
        slider.addEventListener('input', () => updateGoalUI(id, slider.value));
        slider.addEventListener('change', () => saveGoalProgress(slider, id));
    });
}

function setupGoals() {
    const cards = goalCards();
    document.getElementById('goalToolbar').hidden = !cards.length;
    for (const card of cards) {
        const slider = card.querySelector('.progress-slider');
        updateGoalUI(card.dataset.goalId, slider.value);
        card.querySelector('[data-edit]').onclick = () => openGoalEditor(card);
        card.querySelector('.goal-finish').onclick = () => {
            if (slider.disabled) return;
            slider.value = 100;
            updateGoalUI(card.dataset.goalId, 100);
            saveGoalProgress(slider, card.dataset.goalId);
        };
    }
    setupProgressSliders();
    sortGoals();
    filterGoals(cards.length ? currentFilter : 'all');
    updateGoalsStats();
}

function setFormProgress(value) {
    goalRange.value = value;
    goalRange.style.setProperty('--progress', goalRange.value + '%');
    goalRange.setAttribute('aria-valuetext', goalRange.value + '%');
}

function updateTitleCount() {
    document.getElementById('goalCounter').textContent = goalTitle.value.length + '/' + goalTitle.maxLength;
}

function openGoalEditor(card = null) {
    if (!goalForm.hidden || goalBoard.querySelector(':disabled.progress-slider, form[aria-busy]')) return;
    editingCard = card;
    goalForm.reset();
    goalForm.action = card ? card.dataset.update : goalForm.dataset.create;
    document.getElementById('goalFormTitle').textContent = card ? gettext('Изменить цель') : gettext('Новая цель');
    goalForm.querySelector('.submit-btn').textContent = card ? gettext('Сохранить') : gettext('Создать цель');
    goalDate.min = card ? '' : today();
    if (card) {
        goalTitle.value = card.querySelector('h3').textContent;
        document.getElementById('goalDescription').value = card.querySelector('.goal-description').textContent;
        goalDate.value = card.dataset.date;
        goalForm.elements.priority.value = card.dataset.priority;
        goalPercent.value = card.querySelector('.progress-slider').value;
    }
    updateTitleCount();
    setFormProgress(goalPercent.value);
    goalBoard.hidden = true;
    goalForm.hidden = false;
    overview.inert = true;
    addGoal.disabled = true;
    goalForm.scrollIntoView({block: 'start'});
    goalTitle.focus({preventScroll: true});
}

function closeGoalEditor(savedId) {
    goalForm.hidden = true;
    goalBoard.hidden = false;
    overview.inert = false;
    addGoal.disabled = false;
    const card = savedId ? document.getElementById('goal-' + savedId) : editingCard;
    if (card?.isConnected) revealGoal(card);
    else addGoal.focus();
    editingCard = null;
}

document.addEventListener('DOMContentLoaded', () => {
    goalForm.dataset.create = goalForm.action;
    document.querySelectorAll('[data-filter]').forEach(button => {
        button.onclick = () => filterGoals(button.dataset.filter);
    });
    document.getElementById('goalOrder').onchange = sortGoals;
    document.querySelectorAll('[data-days]').forEach(button => {
        button.onclick = () => goalDate.value = dateAfter(today(), Number(button.dataset.days));
    });
    goalTitle.oninput = updateTitleCount;
    goalRange.oninput = () => {
        goalPercent.value = goalRange.value;
        setFormProgress(goalRange.value);
    };
    goalPercent.oninput = () => setFormProgress(goalPercent.value || 0);
    goalForm.addEventListener('keydown', event => {
        if (goalForm.hasAttribute('aria-busy')) return;
        if (event.key === 'Escape') closeGoalEditor();
        if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
            event.preventDefault();
            goalForm.requestSubmit();
        }
    });
    setupGoals();
});
