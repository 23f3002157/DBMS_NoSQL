const api = {
  files: "/api/files",
  users: "/api/users",
  rag: "/api/rag",
};

const fileList = document.querySelector("#file-list");
const userList = document.querySelector("#user-list");
const uploadForm = document.querySelector("#upload-form");
const userForm = document.querySelector("#user-form");
const askForm = document.querySelector("#ask-form");
const ragResult = document.querySelector("#rag-result");

document
  .querySelector("#refresh-files")
  .addEventListener("click", () => loadFiles(true));
document
  .querySelector("#refresh-users")
  .addEventListener("click", () => loadUsers(true));

document.querySelectorAll("[data-scroll]").forEach((button) => {
  button.addEventListener("click", () => {
    const target = document.querySelector(button.dataset.scroll);
    if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
  });
});

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(uploadForm);
  disableForm(uploadForm, true);
  try {
    await request(api.files, { method: "POST", body: formData });
    uploadForm.reset();
    await loadFiles();
    alert("File uploaded and indexed.");
  } catch (error) {
    alert(error.message);
  } finally {
    disableForm(uploadForm, false);
  }
});

userForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(userForm));
  try {
    await request(api.users, {
      method: "POST",
      body: JSON.stringify(payload),
      headers: { "Content-Type": "application/json" },
    });
    userForm.reset();
    await loadUsers();
  } catch (error) {
    alert(error.message);
  }
});

askForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(askForm));
  setRagResult("<p>Retrieving context...</p>", true);
  try {
    const data = await request(api.rag, {
      method: "POST",
      body: JSON.stringify(payload),
      headers: { "Content-Type": "application/json" },
    });
    const markup = `
      <div class="answer">
        <h3>Answer</h3>
        <p>${data.answer}</p>
      </div>
      <div class="sources">
        <h4>Sources</h4>
        <ul>${data.sources.map((src) => `<li>${src}</li>`).join("")}</ul>
      </div>
    `;
    setRagResult(markup, false);
  } catch (error) {
    setRagResult(`<p class="error">${error.message}</p>`, false);
  }
});

fileList.addEventListener("click", async (event) => {
  const row = event.target.closest(".tile");
  if (!row) return;
  const id = row.dataset.id;
  if (event.target.dataset.action === "delete") {
    if (!confirm("Delete this file and its knowledge?")) return;
    await request(`${api.files}/${id}`, { method: "DELETE" });
    await loadFiles();
  }
  if (event.target.dataset.action === "edit") {
    const filename = prompt("New filename", row.dataset.filename);
    if (filename === null) return;
    const description = prompt(
      "New description",
      row.dataset.description || ""
    );
    if (description === null) return;
    await request(`${api.files}/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename, description }),
    });
    await loadFiles();
  }
});

userList.addEventListener("click", async (event) => {
  const row = event.target.closest(".tile");
  if (!row) return;
  const id = row.dataset.id;
  if (event.target.dataset.action === "delete") {
    if (!confirm("Delete this user?")) return;
    await request(`${api.users}/${id}`, { method: "DELETE" });
    await loadUsers();
  }
  if (event.target.dataset.action === "edit") {
    const name = prompt("Name", row.dataset.name);
    if (name === null) return;
    const email = prompt("Email", row.dataset.email);
    if (email === null) return;
    const role = prompt("Role", row.dataset.role);
    if (role === null) return;
    await request(`${api.users}/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, role }),
    });
    await loadUsers();
  }
});

async function loadFiles(showToast = false) {
  const files = await request(api.files);
  const template = document.querySelector("#file-row-template");
  fileList.innerHTML = "";
  if (!files.length) {
    renderEmpty(fileList, "No files yet. Upload to seed the knowledge base.");
    return;
  }
  files.forEach((file) => {
    const node = template.content.cloneNode(true);
    const row = node.querySelector(".tile");
    row.dataset.id = file.id;
    row.dataset.filename = file.filename;
    row.dataset.description = file.description || "";
    node.querySelector('[data-field="filename"]').textContent = file.filename;
    node.querySelector('[data-field="meta"]').textContent = `${file.content_type} · ${formatBytes(file.size)} · ${new Date(file.uploaded_at).toLocaleString()}`;
    fileList.appendChild(node);
  });
  if (showToast) notify("Files refreshed");
}

async function loadUsers(showToast = false) {
  const users = await request(api.users);
  const template = document.querySelector("#user-row-template");
  userList.innerHTML = "";
  if (!users.length) {
    renderEmpty(userList, "Add teammates to assign ownership.");
    return;
  }
  users.forEach((user) => {
    const node = template.content.cloneNode(true);
    const row = node.querySelector(".tile");
    row.dataset.id = user.id;
    row.dataset.name = user.name;
    row.dataset.email = user.email;
    row.dataset.role = user.role;
    node.querySelector('[data-field="name"]').textContent = `${user.name} · ${user.role}`;
    node.querySelector('[data-field="details"]').textContent = `${user.email} · ${new Date(user.created_at).toLocaleDateString()}`;
    userList.appendChild(node);
  });
  if (showToast) notify("Users refreshed");
}

async function request(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || err.message || "Request failed");
  }
  if (response.status === 204) return null;
  return response.json();
}

function disableForm(form, state) {
  [...form.elements].forEach((el) => (el.disabled = state));
}

function formatBytes(bytes) {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${(bytes / Math.pow(k, i)).toFixed(1)} ${sizes[i]}`;
}

loadFiles();
loadUsers();

function renderEmpty(container, message) {
  const empty = document.createElement("div");
  empty.className = "tile empty-state";
  empty.innerHTML = `<p>${message}</p>`;
  container.appendChild(empty);
}

function setRagResult(html, isLoading) {
  ragResult.innerHTML = html;
  ragResult.classList.toggle("empty", isLoading);
}

function notify(text) {
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = text;
  document.body.appendChild(toast);
  requestAnimationFrame(() => toast.classList.add("show"));
  setTimeout(() => {
    toast.classList.remove("show");
    toast.addEventListener("transitionend", () => toast.remove(), {
      once: true,
    });
  }, 2000);
}

