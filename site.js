const main = document.querySelector("main");

function showMessage(text) {
  main.querySelector(".alert")?.remove();
  const alert = document.createElement("div");
  alert.className = "alert alert-danger";
  alert.textContent = text;
  main.prepend(alert);
  alert.scrollIntoView({ block: "center" });
}

function login(email, password) {
  const startPage = startPages[email.trim().toLowerCase()];
  if (!startPage || password !== samplePassword) {
    showMessage("Email or password is wrong.");
    return;
  }
  const lastSearch = sessionStorage.getItem("lastSearch");
  sessionStorage.removeItem("lastSearch");
  const role = startPage.split("/")[0];
  location.href = lastSearch && role !== "admin" ? `${role}/search.html${lastSearch}` : startPage;
}

function showReport(month) {
  if (!month || reportMonths.includes(month)) {
    location.href = month ? `reports-${month}.html` : "reports.html";
    return;
  }
  main.querySelector("h2").textContent = `Bookings by room type, ${month}`;
  main.querySelector("tbody").innerHTML = '<tr><td colspan="4">No bookings in this month.</td></tr>';
}

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (event.defaultPrevented) return;
  if (form.id === "login") {
    event.preventDefault();
    login(form.email.value, form.password.value);
  } else if (form.id === "report") {
    event.preventDefault();
    showReport(form.month.value);
  } else if (form.method === "post") {
    event.preventDefault();
    showMessage("This copy of the site has no database, so your change is not saved.");
  }
});

document.querySelectorAll("[data-email]").forEach((button) => {
  button.addEventListener("click", () => login(button.dataset.email, samplePassword));
});

if (document.querySelector(".hero")) {
  const [today, tomorrow] = [0, 1].map((days) => new Date(Date.now() + days * 86400000).toLocaleDateString("sv-SE"));
  document.getElementById("check_in").value = today;
  document.getElementById("check_out").value = tomorrow;
  const currentHour = String(new Date().getHours()).padStart(2, "0") + ":00";
  document.getElementById("check_in_time").value = currentHour > "14:00" ? currentHour : "14:00";
}
