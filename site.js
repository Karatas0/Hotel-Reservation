const main = document.querySelector("main");
const query = new URLSearchParams(location.search);
const inFolder = /\/(guest|staff|admin)\//.test(location.pathname);

function showMessage(text) {
  main.querySelector(".alert")?.remove();
  const alert = document.createElement("div");
  alert.className = "alert alert-danger";
  alert.textContent = text;
  main.prepend(alert);
  alert.scrollIntoView({ block: "center" });
}

function dayText(daysFromToday) {
  const day = new Date();
  day.setDate(day.getDate() + daysFromToday);
  return day.toLocaleDateString("sv-SE");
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

function showFreeRooms() {
  const results = document.getElementById("results");
  const checkIn = query.get("check_in");
  const checkOut = query.get("check_out");
  const people = Number(query.get("people")) || 1;
  document.getElementById("check_in").value = checkIn;
  document.getElementById("check_out").value = checkOut;
  document.getElementById("people").value = people;

  if (!(dayText(0) <= checkIn && checkIn < checkOut)) {
    showMessage("Check-in cannot be in the past and check-out must be after check-in.");
    return;
  }

  const nights = Math.round((new Date(checkOut) - new Date(checkIn)) / 86400000);
  const takenRooms = bookedDates
    .filter(([room, start, end]) => start < checkOut && end > checkIn)
    .map(([room]) => room);

  for (const row of [...results.querySelectorAll("tbody tr")]) {
    const [room, type, capacity, price, total] = row.cells;
    if (takenRooms.includes(room.textContent) || Number(capacity.textContent) < people) {
      row.remove();
    } else {
      total.textContent = (Number(price.textContent) * nights).toFixed(2);
    }
  }
  if (!results.querySelector("tbody tr")) {
    results.querySelector("tbody").innerHTML = '<tr><td colspan="6">No free room for these dates.</td></tr>';
  }
  results.querySelector("th:nth-child(5)").textContent = `Total (${nights} nights)`;
  results.hidden = false;
  if (!inFolder) sessionStorage.setItem("lastSearch", location.search);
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
  document.getElementById("check_in").value = dayText(0);
  document.getElementById("check_out").value = dayText(1);
}

if (document.getElementById("results") && query.has("check_in")) showFreeRooms();
