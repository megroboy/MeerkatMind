(() => {
    const picker = document.querySelector('.language-picker');
    const trigger = picker.querySelector('.language-trigger');
    const menu = picker.querySelector('form');

    function toggle(open) {
        trigger.setAttribute('aria-expanded', String(open));
        menu.inert = !open;
    }

    trigger.addEventListener('click', () => toggle(menu.inert));
    document.addEventListener('click', event => {
        if (!picker.contains(event.target)) toggle(false);
    });
    document.addEventListener('focusin', event => {
        if (!picker.contains(event.target)) toggle(false);
    });
    picker.addEventListener('keydown', event => {
        if (event.key === 'Escape' && !menu.inert) {
            toggle(false);
            trigger.focus({preventScroll: true});
        }
    });
    menu.addEventListener('submit', event => {
        if (event.submitter?.hasAttribute('aria-current')) {
            event.preventDefault();
            trigger.focus({preventScroll: true});
        }
        menu.elements.next.value = location.pathname + location.search + location.hash;
        toggle(false);
    });
})();
