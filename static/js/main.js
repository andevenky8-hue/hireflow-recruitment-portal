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
