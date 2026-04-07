/* vidcreate web panel — minimal JS */

// Auto-refresh dashboard every 30s if on the dashboard page
if (window.location.pathname === '/') {
    setTimeout(() => location.reload(), 30000);
}
