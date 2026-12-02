const API_BASE = "http://127.0.0.1:5000";

const defaultHeaders = {
    "Accept": "application/json",
    "Content-Type": "application/json"
};

let currentUser = null;
let profileSkills = [];

function getSafeErrorMessage(data, fallback) {
    if (data && data.error && data.error.message) {
        return data.error.message;
    }
    if (data && typeof data.error === "string") {
        return data.error;
    }
    if (data && data.message) {
        return data.message;
    }
    return fallback;
}

function renderProfileSkills() {
    const container = document.getElementById("profile-skills-list");
    if (!container) return;

    container.innerHTML = "";
    if (!Array.isArray(profileSkills) || profileSkills.length === 0) {
        container.innerHTML = "<li>No saved skills yet.</li>";
        return;
    }

    profileSkills.forEach(skill => {
        const name = typeof skill === "string" ? skill : (skill.name || skill.skill_name || "");
        if (!name) return;
        const li = document.createElement("li");
        li.textContent = name;
        container.appendChild(li);
    });
}

async function hydrateUserSkills(sessionData) {
    if (!sessionData) return;

    const params = new URLSearchParams();
    if (sessionData.profile_id != null) params.set("profile_id", String(sessionData.profile_id));
    if (sessionData.employee_id != null) params.set("employee_id", String(sessionData.employee_id));
    if (sessionData.user_id != null) params.set("user_id", String(sessionData.user_id));
    if (sessionData.email) params.set("email", String(sessionData.email));

    try {
        const query = params.toString();
        const url = query ? `${API_BASE}/profile/skills?${query}` : `${API_BASE}/profile/skills`;
        const res = await fetch(url, {
            method: "GET",
            headers: { "Accept": "application/json" }
        });
        if (res.ok) {
            const data = await res.json();
            const loaded = data.saved_skills || data.skills || [];
            profileSkills = Array.isArray(loaded) ? loaded : [];
            renderProfileSkills();
            return;
        }
    } catch (err) {
        console.error(err);
    }

    const fallback = sessionData.saved_skills || sessionData.skills || [];
    profileSkills = Array.isArray(fallback) ? fallback : [];
    renderProfileSkills();
}

async function saveProfileSkills(skillsList) {
    const payload = {
        skills: skillsList,
        profile_id: currentUser?.profile_id,
        employee_id: currentUser?.employee_id,
        user_id: currentUser?.user_id,
        email: currentUser?.email
    };

    const res = await fetch(`${API_BASE}/profile/skills`, {
        method: "PUT",
        headers: defaultHeaders,
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) {
        throw new Error(getSafeErrorMessage(data, "Failed to save skills."));
    }

    const saved = data.saved_skills || data.skills || skillsList;
    profileSkills = Array.isArray(saved) ? saved : [];
    renderProfileSkills();
    return profileSkills;
}

// Login Handler
const loginForm = document.getElementById("login-form");
const loginStatus = document.getElementById("login-status");

if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const emailInput = document.getElementById("login-email");
        const passwordInput = document.getElementById("login-password");
        const email = emailInput ? emailInput.value.trim() : "";
        const password = passwordInput ? passwordInput.value : "";

        if (loginStatus) {
            loginStatus.textContent = "Logging in...";
            loginStatus.className = "status-msg";
        }

        try {
            const res = await fetch(`${API_BASE}/login`, {
                method: "POST",
                headers: defaultHeaders,
                body: JSON.stringify({ email, password })
            });
            const data = await res.json();
            if (!res.ok) {
                throw new Error(getSafeErrorMessage(data, "Login failed."));
            }

            currentUser = { ...data, email };
            await hydrateUserSkills(currentUser);

            if (loginStatus) {
                loginStatus.textContent = `Logged in as ${email}`;
                loginStatus.classList.add("success");
            }
        } catch (err) {
            if (loginStatus) {
                loginStatus.textContent = err.message;
                loginStatus.classList.add("error");
            }
        }
    });
}

// Profile Skills Form Handler
const saveSkillsForm = document.getElementById("save-skills-form");
const saveSkillsBtn = document.getElementById("save-skills-btn");
const profileSkillInput = document.getElementById("profile-skill-input");
const profileSkillsStatus = document.getElementById("profile-skills-status");

if (saveSkillsForm) {
    saveSkillsForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const rawText = profileSkillInput ? profileSkillInput.value.trim() : "";
        const parsed = rawText
            ? rawText.split(",").map(s => s.trim()).filter(Boolean)
            : [...profileSkills];

        const mergedList = [...profileSkills];
        parsed.forEach(item => {
            if (!mergedList.some(existing => String(existing).toLowerCase() === item.toLowerCase())) {
                mergedList.push(item);
            }
        });

        if (saveSkillsBtn) saveSkillsBtn.disabled = true;
        if (profileSkillsStatus) {
            profileSkillsStatus.textContent = "Saving skills...";
            profileSkillsStatus.className = "status-msg";
        }

        try {
            await saveProfileSkills(mergedList);
            if (profileSkillInput) profileSkillInput.value = "";
            if (profileSkillsStatus) {
                profileSkillsStatus.textContent = "Profile skills saved successfully.";
                profileSkillsStatus.classList.add("success");
            }
        } catch (err) {
            if (profileSkillsStatus) {
                profileSkillsStatus.textContent = err.message;
                profileSkillsStatus.classList.add("error");
            }
        } finally {
            if (saveSkillsBtn) saveSkillsBtn.disabled = false;
        }
    });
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
        const res = await fetch(`${API_BASE}/users`, { headers: { "Accept": "application/json" } });
        const data = await res.json();
        if (!res.ok) throw new Error(getSafeErrorMessage(data, "Could not load users."));

        usersList.innerHTML = "";
        if (data.length === 0) {
            usersList.innerHTML = "<li>No users registered yet.</li>";
            return;
        }
        data.forEach(user => {
            const li = document.createElement("li");
            li.textContent = `${user.email} (${user.role}) — ID:${user.id}`;
            usersList.appendChild(li);
        });
    } catch (err) {
        usersList.innerHTML = `<li class="error">${err.message}</li>`;
    }
}

createUserForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    createUserBtn.disabled = true;
    userStatus.textContent = "Creating account...";
    userStatus.className = "status-msg";

    const email = document.getElementById("user-email").value.trim();
    const role = document.getElementById("user-role").value;

    try {
        const res = await fetch(`${API_BASE}/users`, {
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

// 2. Debounced Skill Search (Minimum 2 chars, 250ms debounce)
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

// 3. Generate Recommendations
const generateRecsBtn = document.getElementById("generate-recs-btn");
const recStatus = document.getElementById("rec-status");
const recResults = document.getElementById("rec-results");

generateRecsBtn.addEventListener("click", async () => {
    const targetRoleValue = document.getElementById("target-role").value.trim();
    if (!targetRoleValue) {
        recStatus.textContent = "Please enter a valid target role.";
        recStatus.className = "status-msg error";
        return;
    }

    generateRecsBtn.disabled = true;
    recStatus.textContent = "Requesting recommendations...";
    recStatus.className = "status-msg";
    recResults.innerHTML = "";

    try {
        const payload = {
            target_role: targetRoleValue,
            target_role_id: targetRoleValue,
            current_skills: profileSkills,
            profile_id: currentUser?.profile_id,
            employee_id: currentUser?.employee_id,
            user_id: currentUser?.user_id,
            email: currentUser?.email
        };

        const res = await fetch(`${API_BASE}/recommendations`, {
            method: "POST",
            headers: defaultHeaders,
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (!res.ok) throw new Error(getSafeErrorMessage(data, "Recommendations could not be loaded."));

        recStatus.textContent = "Recommendations retrieved.";
        recStatus.classList.add("success");
        recResults.innerHTML = `<pre>${JSON.stringify(data, null, 2)}</pre>`;
    } catch (err) {
        recStatus.textContent = err.message;
        recStatus.classList.add("error");
    } finally {
        generateRecsBtn.disabled = false;
    }
});

// Initial load
loadUsers();
