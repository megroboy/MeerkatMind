function formatPhone(digits, prefix) {
    if (!digits) return '';
    const local = prefix ? digits.slice(1) : digits;
    let result = '+7';
    if (local) result += ' (' + local.slice(0, 3);
    if (local.length > 3) result += ') ' + local.slice(3, 6);
    if (local.length > 6) result += '-' + local.slice(6, 8);
    if (local.length > 8) result += '-' + local.slice(8, 10);
    return result;
}

document.querySelectorAll('input[type="tel"][name="phone"]').forEach(input => {
    input.inputMode = 'numeric';
    input.autocomplete = 'tel';
    input.addEventListener('beforeinput', event => {
        if (event.inputType === 'insertText' && event.data && !/\d/.test(event.data)) {
            event.preventDefault();
            return;
        }
        // Skip separators when deleting a digit in the middle of the number.
        const pos = input.selectionStart;
        if (input.value.startsWith('+7') && pos === input.selectionEnd && pos < 2
            && event.inputType.startsWith('insert')) input.setSelectionRange(2, 2);
        if (event.inputType === 'deleteContentBackward' && pos === input.selectionEnd
            && pos <= 2 && input.value.length > 2) {
            event.preventDefault();
            return;
        }
        if (pos !== input.selectionEnd) return;
        if (event.inputType === 'deleteContentBackward' && pos > 2) {
            let start = pos - 1;
            while (start > 2 && !/\d/.test(input.value[start])) start--;
            if (start > 2) input.setSelectionRange(start, pos);
        } else if (event.inputType === 'deleteContentForward') {
            let end = Math.max(pos, 2);
            while (end < input.value.length && !/\d/.test(input.value[end])) end++;
            if (end < input.value.length) input.setSelectionRange(Math.max(pos, 2), end + 1);
            else if (input.value === '+7') input.select();
        }
    });
    input.addEventListener('input', () => {
        const raw = input.value;
        const digits = raw.replace(/\D/g, '');
        const prefix = raw.startsWith('+7') || (/^[78]/.test(digits) && digits.length !== 10);
        const before = raw.slice(0, input.selectionStart).replace(/\D/g, '').length;
        let remaining = before + (prefix ? 0 : 1);
        input.value = formatPhone(digits, prefix);
        let cursor = 0;
        while (cursor < input.value.length && remaining > 0) {
            if (/\d/.test(input.value[cursor])) remaining--;
            cursor++;
        }
        input.setSelectionRange(cursor, cursor);
    });
});
