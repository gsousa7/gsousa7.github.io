document.addEventListener('DOMContentLoaded', function(){
    const themeToggle = document.getElementById('theme-toggle');

    // The browser's own bar follows the system theme; once the visitor picks
    // a theme here, it has to follow that choice instead.
    function syncBrowserBar(){
        if (!document.documentElement.hasAttribute('data-theme')) return;
        const color = getComputedStyle(document.documentElement).getPropertyValue('--color-background').trim();
        document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => { meta.content = color; });
    }
    syncBrowserBar();

    themeToggle.addEventListener('click', function(){
        var current = document.documentElement.getAttribute('data-theme');

        if (!current) {
            current = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
        }

        var next = current === 'dark' ? 'light' : 'dark';

        document.documentElement.setAttribute('data-theme', next);
        localStorage.setItem('theme', next);
        syncBrowserBar();

        // Swap only the file name so the site's baseurl prefix (set by
        // Jekyll in the <head> script) is kept.
        var favicon = document.getElementById('theme-favicon');
        if (favicon) {
            favicon.href = favicon.href.replace(/favicon-(dark|light)\.svg/, 'favicon-' + next + '.svg');
        }
    });

    // Skill logos: show each tool's name (the image title) under its logo.
    // AWS has one logo per theme, so both go into the same entry.
    document.querySelectorAll('img[alt="devicon"][title]').forEach((icon) => {
        const name = icon.title;
        const previous = icon.previousElementSibling;
        icon.removeAttribute('title');
        icon.setAttribute('aria-hidden', 'true');

        if (previous && previous.dataset.skill === name) {
            previous.prepend(icon);
            return;
        }

        const skill = document.createElement('span');
        skill.className = 'skill';
        skill.dataset.skill = name;
        const label = document.createElement('span');
        label.className = 'skill-name';
        label.textContent = name;
        icon.replaceWith(skill);
        skill.append(icon, label);
    });

    // The menu bar shows the photo and name once the profile is out of sight.
    const barProfile = document.getElementById('bar-profile');
    new IntersectionObserver(([profile]) => {
        barProfile.classList.toggle('visible', !profile.isIntersecting);
    }, { rootMargin: '-56px 0px 0px' }).observe(document.querySelector('.name-zone'));

    const tocbox = document.querySelector('.toc-box');
    var headers = document.querySelectorAll('.subject-name');

    // Section picked in the menu: stays highlighted until the visitor moves
    // on. The last sections are short and may not reach the top of a tall
    // window, so the scroll position alone would highlight the wrong one.
    var pickedHead = null;
    var pickedAt = 0;
    var lastScrollAt = 0;
    ['wheel', 'touchmove', 'keydown', 'pointerdown'].forEach((type) => {
        window.addEventListener(type, () => { pickedHead = null; }, { passive: true });
    });
    // Dragging the scrollbar sends none of those: a scroll that starts after
    // the click's own smooth scroll has stopped also counts as moving on.
    window.addEventListener('scroll', () => {
        const now = performance.now();
        if (now - pickedAt > 500 && now - lastScrollAt > 200) pickedHead = null;
        lastScrollAt = now;
    }, { passive: true });

    // Real in-page anchors, so the TOC works with the keyboard and
    // Ctrl/middle-click; smooth scrolling comes from CSS (and is skipped
    // under prefers-reduced-motion).
    headers.forEach((h) => {
        const sectionId = h.parentElement.id;

        let tocItem = document.createElement("li");
        tocItem.id = "toc-id-" + sectionId;

        let itemLink = document.createElement("a");
        itemLink.classList.add("content-link");
        itemLink.href = "#" + sectionId;
        itemLink.textContent = h.textContent.trim();
        itemLink.addEventListener('click', () => {
            pickedHead = h;
            pickedAt = performance.now();
            scheduleScrollState();
        });

        tocItem.append(itemLink);
        tocbox.append(tocItem);
    });

    function updateScrollState(){
        var scrollPos = document.documentElement.scrollTop;
        var wh = window.innerHeight;
        var maxScroll = document.documentElement.scrollHeight - wh;

        document.getElementById('topbar').classList.toggle('scrolled', scrollPos > 0);

        Array.from(tocbox.querySelectorAll('li')).forEach(function(tocItem){
            tocItem.classList.remove('active');
            tocItem.firstElementChild.removeAttribute('aria-current');
        });

        Array.from(headers).forEach(function(h){
            h.classList.remove('active');
        });

        var currHead;
        // A section becomes current once its title is this close to the top.
        // Half the window is too low: the short Introduction would already
        // give way to the next section.
        var activeLine = Math.min(wh / 2, 240);

        Array.from(headers).forEach(function(h){
            let headPos = h.getBoundingClientRect().top + window.scrollY - activeLine;

            if (scrollPos > headPos) currHead = h;
        });

        // The check above can leave the very first or very last
        // section unreachable (a short section's own threshold can fall
        // before the page even loads, or past the page's actual max
        // scroll) — pin them explicitly at the scroll extremes instead.
        if (scrollPos <= 0) {
            currHead = headers[0];
        } else if (scrollPos >= maxScroll - 1) {
            currHead = headers[headers.length - 1];
        }

        if (pickedHead) currHead = pickedHead;

        if (currHead != undefined){
            let tocLink = document.getElementById("toc-id-" + currHead.parentElement.id);
            tocLink.classList.add('active');
            tocLink.firstElementChild.setAttribute('aria-current', 'true');
            // Narrow screens: the menu scrolls sideways, keep the active item visible.
            const bar = document.getElementById('topbar');
            if (bar.scrollWidth > bar.clientWidth) bar.scrollLeft = tocLink.offsetLeft - 16;
            // Mirrors the menu's highlight onto the section's own dot.
            currHead.classList.add('active');
        }
    }

    // Recompute only when the page actually scrolls or changes size (window
    // resize, or a "Show details" entry expanding), at most once per frame,
    // instead of polling on a timer forever.
    var scrollStatePending = false;

    function scheduleScrollState(){
        if (scrollStatePending) return;
        scrollStatePending = true;
        requestAnimationFrame(function(){
            scrollStatePending = false;
            updateScrollState();
        });
    }

    updateScrollState();
    window.addEventListener('scroll', scheduleScrollState, { passive: true });
    new ResizeObserver(scheduleScrollState).observe(document.body);

    // A closed <details> renders no content at all when printed (Chromium's
    // internal ::details-content wrapper can't be overridden by author CSS)
    // — force every collapsible entry open for the duration of the print,
    // then restore whatever state each one was actually in.
    var collapsedBeforePrint = [];

    window.addEventListener('beforeprint', function(){
        collapsedBeforePrint = Array.from(document.querySelectorAll('.collapsible-entry:not([open])'));
        collapsedBeforePrint.forEach((el) => { el.open = true; });
    });

    window.addEventListener('afterprint', function(){
        collapsedBeforePrint.forEach((el) => { el.open = false; });
        collapsedBeforePrint = [];
    });
});