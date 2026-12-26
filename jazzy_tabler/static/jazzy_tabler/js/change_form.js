(function($) {
    'use strict';

    function fixSelectorHeight() {
        $('.selector .selector-chosen').each(function () {
            var selectorChosen = $(this);
            var selectorAvailable = selectorChosen.siblings('.selector-available');
            var selectorChosenSelect = selectorChosen.find('select').first();
            var selectorAvailableSelect = selectorAvailable.find('select').first();
            var selectorAvailableFilter = selectorAvailable.find('p.selector-filter').first();

            selectorChosenSelect.height(selectorAvailableSelect.height() + selectorAvailableFilter.outerHeight());
            selectorChosenSelect.css('border-top', selectorChosenSelect.css('border-bottom'));
        });
    }

    /** Show the tab or accordion section holding the first form error; returns whether there was one. */
    function revealFirstError() {
        var $pane = $('#content-main form .errorlist li').closest('.tab-pane, .accordion-collapse').first();
        // Tabler bundles Bootstrap without its jQuery plugins: $.fn.tab and $.fn.collapse are undefined.
        if ($pane.hasClass('tab-pane')) {
            tabler.Tab.getOrCreateInstance($('[data-bs-target="#' + $pane.attr('id') + '"]')[0]).show();
        } else if ($pane.length) {
            tabler.Collapse.getOrCreateInstance($pane[0], { toggle: false }).show();
        }
        return $pane.length > 0;
    }

    function handleTabs($tabs) {
        var hash = document.location.hash;

        if (!revealFirstError() && hash) {
            $('[data-bs-target="' + hash + '"]', $tabs).tab('show');
        }

        $('button[data-bs-toggle="tab"]', $tabs).on('shown.bs.tab', function (e) {
            fixSelectorHeight();
            window.dispatchEvent(new Event('resize'));
            e.preventDefault();
            var target = $(e.target).data('bs-target');
            if (target && history.pushState) {
                history.pushState(null, null, target);
            }
        });
    }

    function handleCollapsible($collapsible) {
        var hash = document.location.hash;

        if (!revealFirstError() && hash) {
            $('.accordion-collapse', $collapsible).collapse('hide');
            $(hash, $collapsible).collapse('show');
        }

        $collapsible.on('shown.bs.collapse', function (e) {
            fixSelectorHeight();
            window.dispatchEvent(new Event('resize'));
            if (history.pushState) {
                history.pushState(null, null, '#' + e.target.id);
            } else {
                location.hash = '#' + e.target.id;
            }
        });
    }

    function applySelect2() {
        var noSelect2 = '.empty-form select, .select2-hidden-accessible, .admin-autocomplete, .selectfilter, .selector-available select, .selector-chosen select, select[data-autocomplete-light-function=select2]';
        $('select').not(noSelect2).select2({ width: '100%' });
    }

    function styleInlineDeleteLinks() {
        $('.inline-deletelink:not(.jazzy-styled)')
            .addClass('jazzy-styled btn btn-sm btn-outline-danger ms-1')
            .html('<i class="fas fa-trash-alt fa-sm"></i>');
    }

    function applyExistingDeleteState() {
        $('input[type="checkbox"][name$="-DELETE"]:checked').each(function() {
            $(this).closest('tr.form-row, div.panel.inline-related').addClass('jazzy-deleted').hide();
        });
    }

    window.jazzyInitRegion(function (main) {
        if (!document.body.classList.contains('change-form')) return;
        var $tabs = $('form .nav-tabs', main).first();
        var $collapsible = $('form #changeform-accordion', main);

        $('.related-lookup', main).append('<i class="fa fa-search"></i>');
        // A tabular inline's "Add another" leaves the table: the start of the inline, outside the part that scrolls sideways.
        $('.tabular tr.add-row', main).each(function () {
            var $row = $(this);
            var hidden = $row.children('td').css('display') === 'none';
            $('<div class="add-row"></div>').append($row.find('a')).toggle(!hidden).insertAfter($row.closest('.table-responsive'));
            $row.remove();
        });
        $('div.add-row>a', main).addClass('btn btn-sm btn-outline-secondary');

        if ($tabs.length) { handleTabs($tabs); }
        else if ($collapsible.length) { handleCollapsible($collapsible); }
        else { revealFirstError(); }

        applySelect2();
        styleInlineDeleteLinks();
        applyExistingDeleteState();
        // A text box opens as high as its rows (main.css reads --jazzy-rows); an added line clones the style.
        $('textarea[rows]', main).each(function () { this.style.setProperty('--jazzy-rows', this.rows); });
    });
    // An htmx errors answer places errors into the form without a page load.
    document.addEventListener('admin-htmx:errors-placed', revealFirstError);

    $(function () {
        $('body').on('change', '.related-widget-wrapper select', function(e) {
            var event = $.Event('django:update-related');
            $(this).trigger(event);
            if (!event.isDefaultPrevented() && typeof(window.updateRelatedObjectLinks) !== 'undefined') {
                updateRelatedObjectLinks(this);
            }
        });

        $('body').on('click', '.jazzy-delete-btn', function() {
            var $row = $(this).closest('tr.form-row, div.panel.inline-related');
            $row.addClass('jazzy-deleted').hide();
            // A native bubbling event reaches addEventListener and every jQuery copy's .on() handlers.
            $row.find('input[type="checkbox"][name$="-DELETE"]').prop('checked', true).each(function() {
                this.dispatchEvent(new Event('change', { bubbles: true }));
            });
        });
    });

    django.jQuery(document).on('formset:added', function() {
        styleInlineDeleteLinks();
        applySelect2();
    });

})(jQuery);
