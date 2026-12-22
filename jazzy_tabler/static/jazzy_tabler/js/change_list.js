(function($) {
    'use strict';

    $.fn.search_filters = function () {
        $(this).change(function () {
            var $field = $(this);
            var $option = $field.find('option:selected');
            var select_name = $option.data('name');
            if (select_name) {
                $field.attr('name', select_name);
            } else {
                $field.removeAttr('name');
            }
        });
        $(this).trigger('change');
    };

    function getMinimumInputLength(element) {
        return (window.filterInputLength || {})[element.data('name')] ?? window.filterInputLengthDefault;
    }

    function searchFilters(main) {
        var $ele = $('.search-filter', main);
        $ele.search_filters();
        $ele.each(function () {
            var $this = $(this);
            $this.select2({ minimumInputLength: getMinimumInputLength($this) });
        });

        var $mptt = $('.search-filter-mptt', main);
        if ($mptt.length) {
            $mptt.search_filters();
            $mptt.select2({
                minimumInputLength: getMinimumInputLength($mptt),
                templateResult: function (data) {
                    if (!data.element) {
                        return data.text;
                    }
                    var $element = $(data.element);
                    var $wrapper = $('<span></span>');
                    $wrapper.attr('style', $($element[0]).attr('style'));
                    $wrapper.text(data.text);
                    return $wrapper;
                },
            });
        }
    }

    /** Initialise the changelist widgets: lookup icons, action select, filters. */
    window.jazzyInitRegion(function (main) {
        if (!document.body.classList.contains('change-list')) return;
        $('.related-lookup', main).append('<i class="fa fa-search"></i>');
        $('.actions select', main).addClass('form-select').select2({ width: 'element' });
        searchFilters(main);
    });

})(jQuery);
