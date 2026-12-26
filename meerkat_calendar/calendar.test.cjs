const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function loadPage(name, overrides = {}) {
    const html = fs.readFileSync(path.join(__dirname, 'templates', 'meerkat_calendar', name + '.html'), 'utf8');
    const script = name === 'targets'
        ? fs.readFileSync(path.join(__dirname, 'static', 'meerkat_calendar', 'js', 'goals.js'), 'utf8')
        : html.split('<script>')[1].split('</script>')[0];
    const fields = {};
    const document = {
        addEventListener() {},
        createElement: () => ({}),
        head: {appendChild() {}},
        getElementById: id => fields[id] ??= {style: {}, addEventListener() {}},
        ...overrides,
    };
    const page = vm.createContext({document, window: {}, URLSearchParams, gettext: text => text});
    vm.runInContext(script, page);
    return {html, fields, page};
}

test('opening a note switches the reader and returning focuses the same preview', () => {
    const {page} = loadPage('notes');
    let reading = false, focus, selected;
    const first = {hidden: false}, second = {hidden: true};
    const back = {offsetWidth: 80, focus() {focus = 'back';}, closest: () => book};
    const book = {
        classList: {
            toggle(name, enabled) {reading = enabled;},
            remove() {reading = false;},
        },
        scrollIntoView() {},
        querySelector(selector) {
            if (selector === '.notes-back') return back;
            if (selector === '[aria-current="true"]') return selected;
            if (selector === '.note-page:not([hidden])') return first.hidden ? second : first;
            if (selector === '#note-2') return second;
        },
    };
    const preview = {
        closest: () => book,
        getAttribute: () => 'note-2',
        setAttribute(name, value) {if (value === 'true') selected = this;},
        focus() {focus = 'preview';},
    };
    selected = {setAttribute(name, value) {assert.equal(value, 'false');}};
    page.openNotePage(preview);
    assert.equal(first.hidden, true);
    assert.equal(second.hidden, false);
    assert.equal(reading, true);
    assert.equal(focus, 'back');
    page.backToNotes(back);
    assert.equal(reading, false);
    assert.equal(focus, 'preview');
});

test('clearing notes search returns focus and preserves the active group', () => {
    let onInput;
    const {page} = loadPage('notes', {
        addEventListener(type, handler) { if (type === 'input') onInput = handler; },
    });
    page.URL = URL;
    page.Event = Event;
    const form = {action: 'http://localhost/calendar/notes/', elements: {category: {value: '8'}}};
    const input = form.elements.search = {
        form, value: 'магазин', matches: () => true,
        focus() {this.focused = true;},
        dispatchEvent(event) {if (event.type === 'input') onInput({target: this});},
    };
    let refreshed;
    page.filterNotes = (url, push, selector) => refreshed = [url.search, selector];
    page.clearNoteSearch(form);
    assert.equal(input.value, '');
    assert.equal(input.focused, true);
    assert.deepEqual(refreshed, ['?category=8', '.filter-buttons']);
});

test('new notes stay visible after a search or a change of group or importance', () => {
    const {page} = loadPage('notes');
    for (const [current, group, important, expected] of [
        ['all', null, false, 'all'], ['all', 8, false, 'all'],
        ['important', null, true, 'important'], ['important', null, false, 'all'],
        ['important', 8, false, '8'], ['3', 8, false, '8'], ['3', null, true, 'all'],
        ['3', 3, true, '3'],
    ]) {
        const params = new URLSearchParams({category: current, search: 'магазин', sort: 'oldest'});
        page.showCreatedNoteIn(params, {group, important});
        assert.equal(params.toString(), 'category=' + expected);
    }
});

test('task status handles rapid clicks in order and rolls back a failed save', async () => {
    const {page} = loadPage('home');
    const error = {};
    const form = {
        querySelector: () => error,
        setAttribute(name, value) {this[name] = value;},
        getAttribute(name) {return this[name];},
        removeAttribute(name) {delete this[name];},
    };
    const box = {form, checked: true, defaultChecked: false};
    const requests = [];
    page.FormData = class extends Map { constructor() {super();} };
    page.fetch = async (_, {body}) => {
        const completed = body.get('completed') === 'true';
        requests.push(completed);
        return {ok: true, json: async () => ({completed})};
    };
    const first = page.saveTaskStatus(box);
    box.checked = false;
    await page.saveTaskStatus(box);
    await first;
    assert.deepEqual(requests, [true, false]);
    assert.equal(error.textContent, '');
    page.fetch = async () => ({ok: false});
    box.checked = true;
    await page.saveTaskStatus(box);
    assert.equal(box.checked, false);
    assert.match(error.textContent, /Не удалось сохранить/);
    assert.equal(form['aria-busy'], undefined);
});

test('month transitions on the 31st and across years', () => {
    const {page} = loadPage('home');
    page.generateCalendar = () => {};
    vm.runInContext('currentDate = new Date(2027, 0, 31)', page);
    for (const [step, expected] of [[1, '2027-2'], [-1, '2027-1'], [-1, '2026-12']]) {
        page.changeMonth(step);
        assert.equal(vm.runInContext("currentDate.getFullYear() + '-' + (currentDate.getMonth()+1)", page), expected);
    }
});

test('changing days keeps the draft and editing reuses the same form', () => {
    const {page, fields} = loadPage('home');
    const elements = {date: {}, title: {}, description: {}, color: {}};
    fields.eventForm = {elements, reset() {}};
    fields.eventTitle = {focus() {}};
    page.renderDay = () => {};
    page.generateCalendar = () => {};
    vm.runInContext('currentDate = new Date(2028, 1, 1)', page);
    page.openDayEventsModal(29, true);
    assert.equal(fields.eventDate.value, '2028-02-29');
    assert.equal(fields.eventModal.style.display, 'block');
    assert.equal(fields.allDay.checked, true);
    assert.equal(fields.eventTime.disabled, true);
    elements.title.value = 'Прогулка';
    page.shiftDay(1);
    assert.equal(fields.eventDate.value, '2028-03-01');
    assert.equal(elements.date.value, '2028-03-01');
    assert.equal(elements.title.value, 'Прогулка');
    page.startEvent({id: 42, title: 'Встреча', description: 'В парке',
        date: '2028-03-01', time: '18:00:00', color: '#ff6b6b'});
    assert.equal(fields.eventForm.action, '/calendar/events/update/42/');
    assert.equal(fields.eventTime.disabled, false);
    assert.equal(fields.timeOptions.inert, false);
    fields.allDay.checked = true;
    page.toggleEventTime();
    assert.equal(fields.timeOptions.inert, true);
    assert.equal(fields.eventTime.disabled, true);
    fields.allDay.checked = false;
    page.toggleEventTime();
    assert.equal(fields.timeOptions.inert, false);
    assert.equal(fields.eventTime.value, '18:00');
    assert.equal(fields.eventDetails.open, true);
    assert.equal(elements.color.value, '#ff6b6b');
    page.shiftDay(-1);
    page.cancelEvent();
    assert.equal(fields.eventDate.value, '2028-03-01');
    page.startEvent();
    assert.equal(elements.title.value, '');
    assert.equal(fields.eventTime.disabled, true);
    assert.equal(fields.eventDetails.open, false);
});

test('a failed schedule refresh distinguishes a saved event from a failed submission', async () => {
    const {page, fields} = loadPage('home');
    page.renderCalendarDays = () => {};
    page.fetch = async () => ({ok: false, status: 503});
    const messages = [];
    page.notify = (message, error) => messages.push({message, error});
    assert.equal(await page.eventSaved({id: 'eventForm'}), false);
    assert.equal(fields.calendarError.hidden, false);
    assert.equal(messages.length, 1);
    assert.equal(messages[0].error, true);
    assert.match(messages[0].message, /Изменения сохранены/);
});

test('calendar layout includes complete weeks and preserves all event titles', () => {
    function element() {
        return {
            children: [], style: {}, classList: {add() {}},
            append(...items) {this.children.push(...items);},
            replaceChildren() {this.children = [];},
            setAttribute(key, value) {this[key] = value;},
            addEventListener(name, callback) {this[name] = callback;},
        };
    }
    const nodes = {};
    const {page} = loadPage('home', {
        createElement: element,
        getElementById: id => nodes[id] ??= element(),
    });
    page.renderCalendarDays(2027, 1);
    assert.equal(nodes.calendarDays.children.length, 28);
    page.renderCalendarDays(2027, 4);
    assert.equal(nodes.calendarDays.children.length, 42);
    assert.equal(nodes.calendarDays.children[5]['aria-label'], '1 мая');
    const transitions = [];
    nodes.calendarViews = {
        getBoundingClientRect: () => ({height: 500}),
        getAnimations: () => [],
        offsetHeight: 180,
        animate: frames => transitions.push(frames),
    };
    nodes.agenda = element();
    nodes.agenda.inert = true;
    page.window.matchMedia = () => ({matches: false});
    page.setCalendarView(true);
    page.setCalendarView(true);
    assert.equal(transitions.length, 1);
    assert.equal(transitions[0][0].height, '500px');
    assert.equal(transitions[0][1].height, '180px');
    assert.equal(nodes.monthView.inert, true);
    assert.equal(nodes.agenda.inert, false);
    assert.equal(nodes.listView['aria-pressed'], true);
    page.renderAgenda([{date: '2027-05-01', title: 'Пробежка', time: '10:00:00', color: '#51cf66'}]);
    const row = nodes.agenda.children[0];
    assert.equal(row.children[1].textContent, 'Пробежка');
    let selected;
    page.openDayEventsModal = day => selected = day;
    row.click();
    assert.equal(selected, 1);
    page.generateCalendar = () => {};
    page.window.matchMedia = () => ({matches: true});
    page.goToToday();
    assert.equal(transitions.length, 1);
    assert.equal(nodes.monthView.inert, false);
    assert.equal(nodes.agenda.inert, true);
    assert.equal(nodes.gridView['aria-pressed'], true);
});

test('day count uses the Russian plural forms', () => {
    const {page} = loadPage('home');
    assert.deepEqual([0, 1, 2, 11, 21, 24].map(page.dayWord), ['дней', 'день', 'дня', 'дней', 'день', 'дня']);
});

test('goal date shortcuts use calendar days across month and year boundaries', () => {
    const {page} = loadPage('targets');
    assert.equal(page.dateAfter('2026-12-26', 7), '2027-01-02');
    assert.equal(page.dateAfter('2028-02-01', 30), '2028-03-02');
});

test('a slider change sends a single request and a failed change restores the saved progress', async () => {
    const slider = new EventTarget();
    slider.dataset = {url: '/calendar/goals/update-progress/4/'};
    slider.closest = () => ({dataset: {goalId: '4'}});
    const {page, html} = loadPage('targets', {
        querySelectorAll: () => [slider],
        querySelector: () => ({value: 'token'}),
    });
    assert.doesNotMatch(html, /<input[^>]*progress-slider[^>]*onchange/);
    let requests = 0;
    page.notify = () => {};
    page.updateGoalsStats = () => {};
    page.filterGoals = () => {};
    page.updateGoalUI = (_, value) => slider.value = value;
    page.fetch = async (_, options) => ({
        ok: ++requests === 1,
        json: async () => ({progress: Number(options.body.get('progress'))}),
    });
    page.setupProgressSliders();
    for (const progress of [40, 100]) {
        slider.value = progress;
        slider.dispatchEvent(new Event('input'));
        slider.dispatchEvent(new Event('change'));
        await new Promise(resolve => setImmediate(resolve));
        assert.equal(slider.value, 40);
        assert.equal(slider.disabled, false);
    }
    assert.equal(requests, 2);
    assert.deepEqual([0, 40, 100].map(page.statusFor), ['not_started', 'in_progress', 'completed']);
});

test('month slides follow direction and clean up on rapid navigation', () => {
    const {page, fields} = loadPage('home');
    const active = new Set();
    const animations = [];
    function animate(frames) {
        const animation = {frames, cancel() { this.cancelled = true; }};
        animations.push(animation);
        return animation;
    }
    page.window.matchMedia = () => ({matches: false});
    fields.currentMonth = {animate};
    fields.agenda = {inert: true, animate};
    fields.calendarDays = {
        animate, offsetHeight: 420,
        parentElement: {offsetHeight: 350, animate, append(node) { active.add(node); }},
        cloneNode: () => ({animate, removeAttribute() {}, classList: {add() {}},
            remove() { active.delete(this); }}),
    };
    assert.equal(page.prepareMonthSlide(12), undefined);
    page.prepareMonthSlide(13)();
    assert.equal(animations[2].frames[0].translate, '100%');
    assert.equal(animations[3].frames[1].height, '420px');
    page.prepareMonthSlide(12)();
    assert.equal(animations[6].frames[0].translate, '-100%');
    assert.equal(animations[2].cancelled, true);
    animations[3].onfinish();
    assert.equal(active.size, 1);
    animations[7].onfinish();
    assert.equal(active.size, 0);
    assert.equal(page.prepareMonthSlide(12), undefined);
    fields.agenda.inert = false;
    page.prepareMonthSlide(14)();
    assert.equal(animations.at(-1).frames[0].translate, '12%');
    page.window.matchMedia = () => ({matches: true});
    assert.equal(page.prepareMonthSlide(15), undefined);
});
