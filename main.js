$(document).ready(function() {
    // Sidebar Collapse
    $('#sidebarCollapse').on('click', function() {
        $('#sidebar').toggleClass('active');
    });

    // Dark Mode Toggle
    const darkModeToggle = $('#darkModeToggle');
    const isDarkMode = localStorage.getItem('darkMode') === 'true';

    if (isDarkMode) {
        $('body').addClass('dark-mode');
        darkModeToggle.prop('checked', true);
    }

    darkModeToggle.on('change', function() {
        if (this.checked) {
            $('body').addClass('dark-mode');
            localStorage.setItem('darkMode', 'true');
        } else {
            $('body').removeClass('dark-mode');
            localStorage.setItem('darkMode', 'false');
        }
    });

    // Mobile Responsiveness
    if ($(window).width() < 768) {
        $('#sidebar').addClass('active');
    }
});
