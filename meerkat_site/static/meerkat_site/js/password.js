(() => {
    const meter = document.getElementById('passwordHint');
    const input = meter.previousElementSibling;
    const label = meter.querySelector('strong');
    const hint = meter.querySelector('[role="status"] span');

    function rate(value) {
        const length = Array.from(value).length;
        if (!length) return [0, gettext('Минимум 8 символов')];
        if (length < input.minLength) return [1, gettext('Нужно минимум 8 символов')];
        if (/^\p{N}+$/u.test(value)) return [1, gettext('Добавьте буквы. Одни цифры не подходят.')];
        if (new Set(value).size < 5 || /^(.{1,8})\1+$/u.test(value) ||
            /password|qwerty|123456|пароль|йцукен/i.test(value)) {
            return [1, gettext('Избегайте повторов и простых сочетаний')];
        }
        const groups = [/\p{Ll}/u, /\p{Lu}/u, /\p{N}/u, /[^\p{L}\p{N}\s]/u]
            .filter(pattern => pattern.test(value)).length;
        if (length >= 12 && groups >= 3 || length >= 16 && groups >= 2) return [3, ''];
        if (groups >= 2 || length >= 12) return [2, gettext('Удлините пароль или добавьте спецсимволы')];
        return [1, gettext('Добавьте цифры или заглавные буквы')];
    }

    function update() {
        const [level, advice] = rate(input.value);
        input.setCustomValidity(input.value && Array.from(input.value).length < input.minLength
            ? gettext('Введите минимум 8 символов.') : '');
        if (meter.dataset.level === String(level) && hint.textContent === advice) return;
        meter.dataset.level = level;
        label.textContent = ['', gettext('Слабый'), gettext('Средний'), gettext('Сильный')][level];
        hint.textContent = advice;
    }

    input.addEventListener('input', update);
    input.addEventListener('change', update);
    input.form.addEventListener('reset', () => queueMicrotask(update));
    update();
})();
