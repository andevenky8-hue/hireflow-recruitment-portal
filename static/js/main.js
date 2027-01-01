document.addEventListener('DOMContentLoaded', () => {
  const search = document.getElementById('tableSearch');
  if (search) search.addEventListener('input', () => {
    const term = search.value.toLowerCase();
    document.querySelectorAll('#applicationsTable tbody tr').forEach(row => {
      row.hidden = !row.innerText.toLowerCase().includes(term);
    });
  });
  document.querySelectorAll('[data-confirm]').forEach(button => {
    button.addEventListener('click', event => {
      if (!window.confirm(button.dataset.confirm)) event.preventDefault();
    });
  });
});

document.addEventListener('DOMContentLoaded', () => {

    // 1. Get dashboard elements
    const search = document.getElementById('tableSearch');
    const statusFilter = document.getElementById('statusFilter');
    const table = document.getElementById('applicationsTable');
    const noResults = document.getElementById('noSearchResults');

    // 2. Apply search and status filters together
    function filterApplications() {

        if (!table) return;

        const term = search ? search.value.toLowerCase().trim() : '';
        const selectedStatus = statusFilter ? statusFilter.value.toLowerCase() : '';

        const rows = table.querySelectorAll('tbody tr');
        let visibleCount = 0;

        rows.forEach(row => {

            // Ignore the empty-table message row
            if (row.cells.length === 1) return;

            const rowText = row.innerText.toLowerCase();
            const rowStatus = (row.dataset.status || '').toLowerCase();

            const matchesSearch = rowText.includes(term);
            const matchesStatus = !selectedStatus || rowStatus === selectedStatus;

            const visible = matchesSearch && matchesStatus;

            row.hidden = !visible;

            if (visible) visibleCount++;
        });

        // 3. Show or hide no-results message
        if (noResults) {
            noResults.hidden = visibleCount !== 0;
        }
    }

    // 4. Listen for search input
    if (search) {
        search.addEventListener('input', filterApplications);
    }

    // 5. Listen for status changes
    if (statusFilter) {
        statusFilter.addEventListener('change', filterApplications);
    }

    // 6. Preserve existing confirmation popup
    document.querySelectorAll('[data-confirm]').forEach(button => {

        button.addEventListener('click', event => {

            if (!window.confirm(button.dataset.confirm)) {
                event.preventDefault();
            }

        });

    });

});
