        /* ================================
        SEARCH & PAGINATION
        ================================= */
        document.addEventListener("DOMContentLoaded", () => {
            const searchInput = document.getElementById("userSearch");
            const tableBody = document.getElementById("usersTableBody");
            const paginationDiv = document.getElementById("pagination");

            const rows = Array.from(tableBody.querySelectorAll("tr"));
            const rowsPerPage = 5;
            let currentPage = 1;
            let filteredRows = rows;

            function renderTable() {
                tableBody.innerHTML = "";
                const start = (currentPage - 1) * rowsPerPage;
                const end = start + rowsPerPage;
                const pageRows = filteredRows.slice(start, end);

                pageRows.forEach(row => tableBody.appendChild(row));
                renderPagination();
            }

            function renderPagination() {
                paginationDiv.innerHTML = "";
                const pageCount = Math.ceil(filteredRows.length / rowsPerPage);
                if (pageCount <= 1) return;

                for (let i = 1; i <= pageCount; i++) {
                    const btn = document.createElement("button");
                    btn.className = "btn btn-sm btn-outline-primary mx-1";
                    btn.textContent = i;
                    if (i === currentPage) btn.classList.add("active");
                    btn.addEventListener("click", () => {
                        currentPage = i;
                        renderTable();
                    });
                    paginationDiv.appendChild(btn);
                }
            }

            searchInput.addEventListener("input", () => {
                const query = searchInput.value.toLowerCase();
                filteredRows = rows.filter(row => {
                    return row.textContent.toLowerCase().includes(query);
                });
                currentPage = 1; // reset to first page
                renderTable();
            });

            // initial render
            renderTable();
        });
