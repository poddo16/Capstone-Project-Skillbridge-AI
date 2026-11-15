const API_BASE = "http://127.0.0.1:5000";

const defaultHeaders = {
    "Accept": "application/json",
    "Content-Type": "application/json"
};

// Safe error extractor matching Standard Error Envelope[cite: 10]
function getSafeErrorMessage(data, fallback) {
    if (data && data.error && data.error.message) {
        return data.error.message;
    }
    if (data && data.message) {
        return data.message;
    }
    return fallback;
}

// 1. User Management (Connects to /users)
const createUserForm = document.getElementById("create-user-form");
const createUserBtn = document.getElementById("create-user-btn");
const userStatus = document.getElementById("user-status");
const usersList = document.getElementById("users-list");
const refreshUsersBtn = document.getElementById("refresh-users-btn");

async function loadUsers() {
    usersList.innerHTML = "<li>Loading users...</li>";
    try {
        const res = await fetch(`${API_BASE}/users`, { headers: { "Accept": "application/json" } }); const data = await res.json(); if (!res.ok) throw new Error(getSafeErrorMessage(data, "Could not load users."));  usersList.innerHTML = ""; if (data.length === 0) { usersList.innerHTML = "<li>No users registered yet.</li>"; return; } data.forEach(user => { const li = document.createElement("li"); li.textContent = `${user.email} (${user.role}) — ID:${user.id}`;
            usersList.appendChild(li);
        });
    } catch (err) {
        usersList.innerHTML = `<li class="error">${err.message}</li>`; } }  createUserForm.addEventListener("submit", async (e) => { e.preventDefault(); createUserBtn.disabled = true; userStatus.textContent = "Creating account..."; userStatus.className = "status-msg";  const email = document.getElementById("user-email").value.trim(); const role = document.getElementById("user-role").value;  try { const res = await fetch(`${API_BASE}/users`, {
            method: "POST",
            headers: defaultHeaders,
            body: JSON.stringify({ email, role })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(getSafeErrorMessage(data, "Account creation failed."));

        userStatus.textContent = `Account created (ID: ${data.id})`;
        userStatus.classList.add("success");
        createUserForm.reset();
        await loadUsers();
    } catch (err) {
        userStatus.textContent = err.message;
        userStatus.classList.add("error");
    } finally {
        createUserBtn.disabled = false;
    }
});

refreshUsersBtn.addEventListener("click", loadUsers);

// 2. Debounced Skill Search (Minimum 2 chars, 250ms debounce)[cite: 5]
const skillSearchInput = document.getElementById("skill-search");
const skillResults = document.getElementById("skill-results");
let searchTimeout = null;

skillSearchInput.addEventListener("input", () => {
    clearTimeout(searchTimeout);
    const query = skillSearchInput.value.trim();

    if (query.length < 2) {
        skillResults.innerHTML = "";
        return;
    }

    searchTimeout = setTimeout(async () => {
        skillResults.innerHTML = "<li>Searching skills...</li>";
        try {
            const res = await fetch(`${API_BASE}/skills?query=${encodeURIComponent(query)}&limit=20`, {
                headers: { "Accept": "application/json" }
            });
            const data = await res.json();
            if (!res.ok) throw new Error(getSafeErrorMessage(data, "Skills could not be loaded."));

            const items = Array.isArray(data) ? data : (data.items || []);
            skillResults.innerHTML = "";
            if (items.length === 0) {
                skillResults.innerHTML = "<li>No matching skills found.</li>";
                return;
            }
            items.forEach(skill => {
                const li = document.createElement("li");
                li.textContent = `${skill.name}${skill.category ? `(${skill.category})` : ""}`;
                skillResults.appendChild(li);
            });
        } catch (err) {
            skillResults.innerHTML = `<li class="error">${err.message}</li>`;
        }
    }, 250);
});

// 3. Generate Recommendations[cite: 2, 15]
const generateRecsBtn = document.getElementById("generate-recs-btn");
const recStatus = document.getElementById("rec-status");
const recResults = document.getElementById("rec-results");

generateRecsBtn.addEventListener("click", async () => {
    const targetRoleId = document.getElementById("target-role").value.trim();
    if (!targetRoleId) {
        recStatus.textContent = "Please enter a valid target role UUID.";
        recStatus.className = "status-msg error";
        return;
    }

    generateRecsBtn.disabled = true;
    recStatus.textContent = "Requesting recommendations...";
    recStatus.className = "status-msg";
    recResults.innerHTML = "";

    try {
        const res = await fetch(`${API_BASE}/recommendations`, { method: "POST", headers: defaultHeaders, body: JSON.stringify({ target_role_id: targetRoleId }) }); const data = await res.json(); if (!res.ok) throw new Error(getSafeErrorMessage(data, "Recommendations could not be loaded."));  recStatus.textContent = "Recommendations retrieved."; recStatus.classList.add("success"); recResults.innerHTML = `<pre>${JSON.stringify(data, null, 2)}</pre>`;
    } catch (err) {
        recStatus.textContent = err.message;
        recStatus.classList.add("error");
    } finally {
        generateRecsBtn.disabled = false;
    }
});

// Initial load
loadUsers();
