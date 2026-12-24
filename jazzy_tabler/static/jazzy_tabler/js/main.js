(function($) {
    'use strict';

    function setCookie(key, value) {
        var expires = new Date();
        expires.setTime(expires.getTime() + (365 * 24 * 60 * 60 * 1000));
        document.cookie = key + '=' + value + ';expires=' + expires.toUTCString() + ';SameSite=Strict;path=/';
    }

    function getCookie(key) {
        var keyValue = document.cookie.match('(^|;) ?' + key + '=([^;]*)(;|$)');
        return keyValue ? keyValue[2] : null;
    }

    function handleSidebarToggle() {
        var $toggle = $('#jazzy-sidebar-toggle');
        var $sidebar = $('#jazzy-sidebar');
        var $page = $('.page');

        $toggle.on('click', function(e) {
            e.preventDefault();
            var isCollapsed = $page.hasClass('sidebar-collapsed');
            if (isCollapsed) {
                $page.removeClass('sidebar-collapsed');
                setCookie('jazzy_menu', 'open');
            } else {
                $page.addClass('sidebar-collapsed');
                setCookie('jazzy_menu', 'closed');
            }
        });

        // Restore sidebar state from cookie
        if (getCookie('jazzy_menu') === 'closed') {
            $page.addClass('sidebar-collapsed');
        }
    }

    var $markedLinks = $();

    function setActiveLinks() {
        // An htmx page move keeps the sidebar: unmark the links the previous page marked.
        $markedLinks.removeClass('active');
        var url = window.location.pathname;
        var $breadcrumb = $('.breadcrumb a').last();
        var $link = $('a[href="' + url + '"]').not('.jazzy-sidebar-add');
        var $parentLink = $('a[href="' + $breadcrumb.attr('href') + '"]');

        // Mark menu entries only: a success message and the avatar link to the current page too.
        var $menus = $('#jazzy-navigation, header.navbar .navbar-nav:not(.order-md-last)');
        var $active = $menus.find($link);
        $active = ($active.length ? $active : $parentLink).addClass('active');

        // Open parent dropdown if active link is inside one
        var $activeLink = $('a.nav-link.active, a.dropdown-item.active');
        var $toggles = $activeLink.closest('.dropdown').children('.nav-link.dropdown-toggle').addClass('active');
        $activeLink.closest('#jazzy-navigation .dropdown-menu').addClass('show');
        $markedLinks = $active.add($toggles);
    }

    /** Run init(contentMain) at page load and after each htmx swap of #content-start or #content-main, once per element. */
    window.jazzyInitRegion = function (init) {
        var done = new WeakSet();
        function run(region) {
            var main = region.id === 'content-main' ? region : region.querySelector('#content-main');
            if (main && !done.has(main)) {
                done.add(main);
                init(main);
            }
        }
        $(function () { run(document); });
        document.addEventListener('htmx:load', function (event) {
            if (event.target.id === 'content-start' || event.target.id === 'content-main') run(event.target);
        });
    };

    function initDarkModeToggle() {
        var $toggle = $('.jazzy-mode-toggle');
        var $iconDark = $('.jazzy-mode-icon-dark');
        var $iconLight = $('.jazzy-mode-icon-light');

        function updateIcons() {
            var current = document.documentElement.getAttribute('data-bs-theme');
            if (current === 'dark') {
                $iconDark.hide();
                $iconLight.show();
            } else {
                $iconDark.show();
                $iconLight.hide();
            }
        }

        updateIcons();
        document.addEventListener('jazzy:theme-mode', updateIcons);

        $toggle.on('click', function(e) {
            e.preventDefault();
            var current = document.documentElement.getAttribute('data-bs-theme');
            var next = current === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-bs-theme', next);
            var schemeMeta = document.querySelector('meta[name=color-scheme]');
            if (schemeMeta) schemeMeta.setAttribute('content', next);
            localStorage.setItem('jazzy-theme-mode', next);
            updateIcons();
        });
    }

    // Light, dark or auto: theme_head.html stores the choice and marks it on <html>.
    function initThemeChooser() {
        var $choices = $('[data-jazzy-theme-choice]');
        if (!$choices.length) return;

        function markActive() {
            var current = document.documentElement.getAttribute('data-jazzy-theme-mode');
            $choices.each(function() {
                var active = this.getAttribute('data-jazzy-theme-choice') === current;
                $(this).toggleClass('active', active).attr('aria-pressed', active ? 'true' : 'false');
            });
        }

        markActive();
        document.addEventListener('jazzy:theme-mode', markActive);
        $choices.on('click', function() {
            window.jazzyChooseThemeMode(this.getAttribute('data-jazzy-theme-choice'));
        });
    }

    // Same mechanism as the mode toggle: an attribute on <html> that the head script stores and restores.
    function initSkinChooser() {
        var $choices = $('[data-jazzy-skin-choice]');
        if (!$choices.length || !window.jazzyChooseSkin) return;

        function markActive() {
            var current = document.documentElement.getAttribute('data-jazzy-skin') || '';
            $choices.each(function() {
                var active = $(this).attr('data-jazzy-skin-choice') === current;
                $(this).toggleClass('active', active).attr('aria-pressed', active ? 'true' : 'false');
            });
        }

        markActive();

        $choices.on('click', function() {
            if (window.jazzyChooseSkin($(this).attr('data-jazzy-skin-choice'))) markActive();
        });
    }

    // A link that acts as a button opens on Space as a button does; the browser only gives links Enter.
    $(document).on('keydown', 'a[role="button"], a[data-bs-toggle]', function (e) {
        if (e.key === ' ') {
            e.preventDefault();
            this.click();
        }
    });

    $(document).ready(function() {
        setActiveLinks();
        handleSidebarToggle();
        initDarkModeToggle();
        initThemeChooser();
        initSkinChooser();
        // An override that replaced {% block content %} skipped the scripts printed there: run the copy at the end of body.
        $('template[data-jazzy-unless]').each(function () {
            if (!document.getElementById(this.dataset.jazzyUnless)) document.body.append(document.importNode(this.content, true));
        });
    });
    document.addEventListener('htmx:load', function (event) {
        if (event.target.id !== 'content-start') return;
        // A page move ends as a page load: app menus and the phone menu shut, then the page's app menu opens.
        $('#jazzy-navigation .dropdown-menu.show').prev('.dropdown-toggle').each(function () {
            tabler.Dropdown.getOrCreateInstance(this).hide();
        });
        var phoneMenu = document.getElementById('sidebar-menu');
        if (phoneMenu) tabler.Collapse.getOrCreateInstance(phoneMenu, { toggle: false }).hide();
        setActiveLinks();
    });

    window.jazzyInitRegion(function (main) {
        // Add table styling to changelist tables that weren't styled
        var $changeListTable = $('#changelist .results table', main);
        if ($changeListTable.length && !$changeListTable.hasClass('table')) {
            $changeListTable.addClass('table table-striped table-vcenter');
        }
    });

})(jQuery);
