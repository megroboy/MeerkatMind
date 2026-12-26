document.querySelectorAll('input[type="tel"][name="phone"]').forEach(input => {
    const {getCountries, getCountryCallingCode, AsYouType} = window.libphonenumber;
    const names = new Intl.DisplayNames([document.documentElement.lang], {type: 'region'});
    const blocked = new Set(input.dataset.blocked.split(','));
    const control = document.createElement('div');
    control.className = 'phone-control';
    const picker = document.createElement('div');
    picker.className = 'country-picker';
    const code = document.createElement('span');
    code.className = 'country-code';
    code.setAttribute('aria-hidden', 'true');
    const flags = new URL('../vendor/flags/', document.currentScript.src);
    const flag = document.createElement('img');
    flag.alt = '';
    code.append(flag);
    const select = document.createElement('select');
    select.name = 'phone_country';
    select.setAttribute('aria-label', gettext('Страна и телефонный код'));
    const regions = getCountries().filter(region => !blocked.has(region));
    regions.sort((a, b) => names.of(a).localeCompare(names.of(b), document.documentElement.lang));
    for (const region of regions) {
        const label = names.of(region) + ' (+' + getCountryCallingCode(region) + ')';
        select.add(new Option(label, region, region === 'RU', region === 'RU'));
    }
    input.before(control);
    picker.append(code, select);
    control.append(picker, input);
    input.inputMode = 'tel';
    input.autocomplete = 'tel';

    function showCountry(region) {
        select.value = region;
        const src = new URL(region.toLowerCase() + '.svg', flags).href;
        if (flag.src !== src) flag.src = src;
        select.title = names.of(region);
        input.placeholder = region === 'RU' ? '+7 (XXX) XXX-XX-XX' : '+' + getCountryCallingCode(region) + ' …';
    }

    function format(event) {
        let raw = input.value;
        const prefixText = '+' + getCountryCallingCode(select.value);
        // A pasted international number replaces the suggested prefix.
        if (raw.startsWith(prefixText)) {
            const rest = raw.slice(prefixText.length).trimStart();
            if (rest.startsWith('+') || (event?.inputType === 'insertFromPaste' && rest.startsWith('00'))) {
                raw = rest;
            }
        }
        const clean = raw.replace(/[^\d+]/g, '').replace(/(?!^)\+/g, '');
        const after = raw.slice(input.selectionStart).replace(/\D/g, '').length;
        input.setCustomValidity('');
        if (clean === '+' && event?.inputType?.startsWith('delete')) {
            input.value = '';
            return;
        }
        if (!clean || clean === '0') {
            input.value = clean;
            return;
        }

        let number = clean.replace(/^00/, '+');
        // Wait for the calling code before treating 8 or 9 as a Russian prefix.
        if (select.value === 'RU' && /^[89]/.test(number)) {
            const probe = new AsYouType();
            probe.input('+' + number);
            if (/^89/.test(number) || !probe.getCallingCode()) {
                if (number.length < 3 && !number.startsWith('89')) {
                    input.value = number;
                    return;
                }
                number = '+7' + number.replace(/^8/, '');
            }
        }
        if (!number.startsWith('+')) number = '+' + number;

        const parser = new AsYouType();
        const formatted = parser.input(number);
        const prefix = parser.getCallingCode();
        const current = getCountryCallingCode(select.value) === prefix ? select.value : null;
        // Allocated +7 ranges include prefixes not yet recognized by libphonenumber.
        let region = parser.getCountry();
        if (prefix === '7') {
            if (/^\+7[067]/.test(number)) region = 'KZ';
            if (/^\+7[23459]/.test(number)) region = 'RU';
        }
        region = region || current || ({7: 'RU', 1: 'US', 44: 'GB'})[prefix]
            || regions.find(r => getCountryCallingCode(r) === prefix);
        if (!prefix || !regions.includes(region)) {
            input.value = number;
            input.setCustomValidity(prefix ? gettext('Номера этой страны недоступны.') : gettext('Проверьте код страны.'));
            return;
        }

        showCountry(region);
        input.value = formatted;
        if (prefix === '7') {
            const digits = number.slice(2);
            input.value = '+7' + digits.replace(/^(\d{1,3})(\d{0,3})(\d{0,2})(\d*)$/,
                (_, area, a, b, c) => ' (' + area + (a ? ') ' + a : '') + (b ? '-' + b : '') + (c ? '-' + c : ''));
        }
        let cursor = input.value.length;
        for (let left = after; left && cursor; ) {
            if (/\d/.test(input.value[--cursor])) left--;
        }
        input.setSelectionRange(cursor, cursor);
    }

    input.addEventListener('beforeinput', event => {
        if (event.inputType === 'insertText' && event.data && !/[\d+]/.test(event.data)) {
            event.preventDefault();
        }
        let start = input.selectionStart, end = input.selectionEnd;
        if (start !== end) return;
        if (event.inputType === 'deleteContentBackward') {
            while (start && !/\d/.test(input.value[start - 1])) start--;
            if (start) input.setSelectionRange(start - 1, end);
        } else if (event.inputType === 'deleteContentForward') {
            while (end < input.value.length && !/\d/.test(input.value[end])) end++;
            input.setSelectionRange(start, end + 1);
        }
    });
    input.addEventListener('input', format);
    select.addEventListener('change', () => {
        showCountry(select.value);
        input.value = '+' + getCountryCallingCode(select.value);
        input.setCustomValidity('');
        input.focus();
    });
    // A selected prefix alone is still an empty optional phone field.
    input.form.addEventListener('formdata', event => {
        if (input.value === '+' + getCountryCallingCode(select.value)) {
            event.formData.set(input.name, '');
        }
    });
    function browserRegion() {
        if (!navigator.language) return null;
        try {
            const locale = new Intl.Locale(navigator.language);
            // Intl canonicalizes the legacy Moldovan language tag to Romanian.
            const region = locale.region || (navigator.language.toLowerCase() === 'mo'
                ? 'MD' : locale.maximize().region);
            return regions.includes(region) ? region : null;
        } catch {
            return null;
        }
    }

    function reset() {
        const region = input.value ? null : browserRegion();
        showCountry(region || 'RU');
        if (region) {
            input.value = '+' + getCountryCallingCode(region);
            input.setCustomValidity('');
            return;
        }
        format();
    }
    input.form.addEventListener('reset', () => queueMicrotask(reset));
    reset();
});
